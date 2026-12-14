"""화면을 실제로 눌러 보는 시험: 로그인 → 발주 → 결재 → 입고 → 수주 → 출고 → 수금."""
import datetime as dt

from django.core.management import call_command
from django.test import TestCase

from accounts.models import User
from finance.models import TradeVoucher
from inventory.models import StockBalance
from purchase.models import PurchaseOrder
from sales.models import SalesOrder

from .factories import sample_trades

PW = 'demo-pass-2027'
TODAY = dt.date.today().isoformat()


def lines(*rows):
    d = {'form-TOTAL_FORMS': '5', 'form-INITIAL_FORMS': '0', 'form-MIN_NUM_FORMS': '0', 'form-MAX_NUM_FORMS': '1000'}
    for i, (item, qty, price) in enumerate(rows):
        d.update({f'form-{i}-item': item, f'form-{i}-qty': qty, f'form-{i}-price': price})
    return d


class WebFlowTest(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)
        self.u = {u.username: u for u in User.objects.all()}

    def login(self, name):
        self.client.logout()
        self.assertTrue(self.client.login(username=name, password=PW))

    def test_full_flow_through_screens(self):
        from masters.models import Item, Partner, Warehouse
        pen, v1, c1 = Item.objects.get(code='P001'), Partner.objects.get(code='V001'), Partner.objects.get(code='C001')
        wh = Warehouse.objects.get(code='W1')

        self.login('kim')
        r = self.client.post('/po/new/', {'partner': v1.pk, 'order_date': TODAY, **lines((pen.pk, 100, 300))})
        po = PurchaseOrder.objects.get()
        self.assertRedirects(r, f'/po/{po.pk}/')
        self.client.post(f'/po/{po.pk}/submit/', {'approver': [self.u['lee'].pk]})
        doc = po.approvals.get()

        self.login('lee')
        self.assertContains(self.client.get('/approval/'), po.doc_no)
        self.client.post(f'/approval/{doc.pk}/approve/', {'comment': '좋습니다'})
        po.refresh_from_db()
        self.assertEqual(po.status, 'APPROVED')

        self.login('han')
        self.client.post(f'/po/{po.pk}/receipt/', {'day': TODAY, 'warehouse': wh.pk, f'qty_{po.lines.get().pk}': 100})
        rc = po.receipts.get()
        self.client.post(f'/receipt/{rc.pk}/confirm/', {'rkey': 'a1'})
        self.assertEqual(StockBalance.objects.get(item=pen).qty, 100)

        self.login('park')
        self.client.post('/so/new/', {'partner': c1.pk, 'order_date': TODAY, **lines((pen.pk, 40, 500))})
        so = SalesOrder.objects.get()
        self.client.post(f'/so/{so.pk}/confirm/')

        self.login('han')
        self.client.post(f'/so/{so.pk}/shipment/', {'day': TODAY, 'warehouse': wh.pk, f'qty_{so.lines.get().pk}': 40})
        sh = so.shipments.get()
        self.client.post(f'/shipment/{sh.pk}/confirm/', {'rkey': 'b1'})
        r = self.client.post(f'/shipment/{sh.pk}/confirm/', {'rkey': 'b1'}, follow=True)  # 두 번 누름
        self.assertContains(r, '이미 처리한 요청')
        self.assertEqual(StockBalance.objects.get(item=pen).qty, 60)

        self.login('choi')
        self.client.post('/payments/new/', {'kind': 'IN', 'partner': c1.pk, 'day': TODAY, 'amount': 10000})
        from finance.models import Payment
        p = Payment.objects.get()
        v = TradeVoucher.objects.get(kind='SALES')
        self.client.post(f'/payments/{p.pk}/', {f'amt_{v.pk}': 10000})
        self.assertContains(self.client.get('/balances/'), '12,000')  # 22,000 - 10,000

    def test_permissions_and_scope(self):
        self.login('park')
        self.assertEqual(self.client.get('/po/').status_code, 403)       # 영업은 발주 못 봄
        self.assertEqual(self.client.get('/vouchers/').status_code, 403)
        self.client.logout()
        self.assertRedirects(self.client.get('/po/'), '/login/?next=/po/')

    def test_other_users_order_hidden(self):
        from masters.models import Item, Partner
        pen, c1 = Item.objects.get(code='P001'), Partner.objects.get(code='C001')
        self.login('park')
        self.client.post('/so/new/', {'partner': c1.pk, 'order_date': TODAY, **lines((pen.pk, 1, 500))})
        so = SalesOrder.objects.get()
        park2 = User.objects.create_user('jung', password=PW, department=self.u['park'].department)
        park2.groups.set(self.u['park'].groups.all())
        self.login('jung')                                               # 데이터 범위 OWN(기본)
        self.assertEqual(self.client.get(f'/so/{so.pk}/').status_code, 404)

    def test_retired_user_open_session_is_cut(self):
        self.login('kim')
        self.assertEqual(self.client.get('/po/').status_code, 200)
        u = self.u['kim']
        u.is_active = False                     # 퇴사 처리
        u.save()
        self.assertRedirects(self.client.get('/po/'), '/login/?next=/po/')  # 이미 열린 로그인도 끊김

    def test_retired_user_cannot_login(self):
        u = self.u['kim']
        u.is_active = False
        u.save()
        self.assertFalse(self.client.login(username='kim', password=PW))

    def test_price_overlap_message_on_screen(self):
        from masters.models import Item, Partner
        pen, v1 = Item.objects.get(code='P001'), Partner.objects.get(code='V001')
        self.login('choi')
        d = {'partner': v1.pk, 'item': pen.pk, 'kind': 'BUY', 'price': 500, 'start': '2027-01-01', 'end': '2027-07-01'}
        self.assertRedirects(self.client.post('/prices/new/', d), '/prices/')
        r = self.client.post('/prices/new/', {**d, 'start': '2027-06-01', 'end': ''})
        self.assertContains(r, '적용 기간이 겹치는 단가')
        self.assertRedirects(self.client.post('/prices/new/', {**d, 'start': '2027-07-01', 'end': ''}), '/prices/')


class EveryPageOpensTest(TestCase):
    """메뉴의 모든 화면이 관리자에게 열리는지(템플릿 오류를 잡는 그물)."""

    def test_pages(self):
        call_command('seed_demo', verbosity=0)
        sample_trades()
        from finance import services as fs
        from masters.models import Item, Partner
        from purchase.models import PurchaseOrder
        self.client.login(username='admin', password=PW)
        admin = User.objects.get(username='admin')
        pay = fs.record_payment('OUT', Partner.objects.get(code='V001'), dt.date(2027, 3, 2), 1000, admin)
        po = PurchaseOrder.objects.get()
        urls = ['/', '/partners/', '/partners/new/', f'/partners/{Partner.objects.first().pk}/',
                '/items/', '/items/new/', f'/items/{Item.objects.first().pk}/', '/prices/', '/prices/new/',
                '/po/', '/po/new/', f'/po/{po.pk}/', '/so/', '/so/new/', '/stock/',
                f'/stock/{Item.objects.get(code="P001").pk}/ledger/', '/approval/', '/vouchers/',
                '/balances/', '/payments/new/', f'/payments/{pay.pk}/', '/login/',
                '/stock/movement/', '/returns/', '/adjust/new/', '/counts/', '/close/', '/audit/',
                '/stock/?xlsx=1', '/vouchers/?xlsx=1', '/stock/movement/?xlsx=1',
                f'/receipt/{po.receipts.get().pk}/return/']
        for u in urls:
            with self.subTest(url=u):
                self.assertEqual(self.client.get(u).status_code, 200, u)


class Ch13ScreensTest(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)
        sample_trades()
        self.client.login(username='han', password=PW)

    def test_purchase_return_adjust_count(self):
        from masters.models import Item, Warehouse
        from purchase.models import Receipt
        pen, wh = Item.objects.get(code='P001'), Warehouse.objects.get(code='W1')
        rc = Receipt.objects.get()
        line = rc.lines.get(item=pen)
        self.assertContains(self.client.get('/po/%d/' % rc.order_id), '반품')
        r = self.client.post(f'/receipt/{rc.pk}/return/', {'day': '2027-03-03', 'reason': '불량', f'qty_{line.pk}': 10}, follow=True)
        self.assertContains(r, '반품을 확정')
        self.assertEqual(StockBalance.objects.get(item=pen).qty, 90)
        r = self.client.post('/adjust/new/', {'day': '2027-03-03', 'warehouse': wh.pk, 'item': pen.pk, 'qty': -2, 'reason': 'BROKEN'}, follow=True)
        self.assertContains(r, '재고 조정을 반영')
        self.assertEqual(StockBalance.objects.get(item=pen).qty, 88)
        r = self.client.post('/counts/open/', {'day': '2027-03-04', 'warehouse': wh.pk}, follow=True)
        self.assertContains(r, '실사를 시작')
        from inventory.models import StockCount
        c = StockCount.objects.get()
        data = {f'cnt_{l.pk}': (85 if l.item_id == pen.pk else l.book_qty) for l in c.lines.all()}
        half = {k: v for k, v in data.items() if k == f'cnt_{c.lines.get(item=pen).pk}'}
        r = self.client.post(f'/counts/{c.pk}/', {**half, 'confirm': '1'}, follow=True)   # 다 세지 않고 확정
        self.assertContains(r, '센 수량은 저장했습니다')
        self.assertEqual(c.lines.get(item=pen).counted_qty, 85)                    # 넣은 수량은 남는다
        self.client.post(f'/counts/{c.pk}/', {**data, 'confirm': '1'})
        self.assertEqual(StockBalance.objects.get(item=pen).qty, 85)
        for u in ['/returns/', '/adjust/new/', '/counts/', f'/counts/{c.pk}/']:
            self.assertEqual(self.client.get(u).status_code, 200, u)


class AttachExcelAuditTest(TestCase):
    def setUp(self):
        import tempfile
        from django.test import override_settings
        self.tmp = tempfile.TemporaryDirectory()
        self.ov = override_settings(MEDIA_ROOT=self.tmp.name)
        self.ov.enable()
        call_command('seed_demo', verbosity=0)
        self.u = {u.username: u for u in User.objects.all()}

    def tearDown(self):
        self.ov.disable()
        self.tmp.cleanup()

    def test_attachment_permissions(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from approval import services as ap
        from masters.models import Item, Partner
        from purchase import services as ps
        po = ps.create_order(Partner.objects.get(code='V001'), dt.date(2027, 3, 2),
                             [(Item.objects.get(code='P001'), 1, 500)], self.u['kim'])
        doc = ap.submit(po.pk, [self.u['lee']], self.u['kim'])
        self.client.login(username='kim', password=PW)
        r = self.client.post(f'/approval/{doc.pk}/attach/', {'file': SimpleUploadedFile('견적서.pdf', b'%PDF-1.4 test')}, follow=True)
        self.assertContains(r, '첨부했습니다')
        r = self.client.post(f'/approval/{doc.pk}/attach/', {'file': SimpleUploadedFile('run.exe', b'MZ')}, follow=True)
        self.assertContains(r, '올릴 수 없는 파일 형식')
        a = doc.attachments.get()
        self.client.login(username='lee', password=PW)            # 결재자: 받을 수 있음
        r = self.client.get(f'/attach/{a.pk}/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(b''.join(r.streaming_content), b'%PDF-1.4 test')
        self.client.login(username='park', password=PW)           # 상관없는 사람: 404
        self.assertEqual(self.client.get(f'/attach/{a.pk}/').status_code, 404)

    def test_excel_and_audit(self):
        sample_trades()
        self.client.login(username='han', password=PW)
        r = self.client.get('/stock/?xlsx=1')
        self.assertEqual(r['Content-Type'], 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        import io
        from openpyxl import load_workbook
        ws = load_workbook(io.BytesIO(r.content)).active
        self.assertEqual(ws['A1'].value, '품목 코드')
        self.assertEqual(ws.max_row, 3)   # 머리줄 + 볼펜·노트
        from masters.models import Item
        Item.objects.filter(code='P001').update(name='=1+1')     # '=' 로 시작하는 이름도
        ws = load_workbook(io.BytesIO(self.client.get('/stock/?xlsx=1').content)).active
        cell = next(c for c in ws['B'] if c.value == '=1+1')
        self.assertEqual(cell.data_type, 's')                     # 수식이 아니라 글자로 저장된다
        self.assertEqual(self.client.get('/audit/').status_code, 403)
        self.client.login(username='admin', password=PW)
        self.assertContains(self.client.get('/audit/?action=CONFIRM'), 'purchase_receipt')


class CloseAndVoucherTest(TestCase):
    def test_close_and_voucher_filter(self):
        call_command('seed_demo', verbosity=0)
        sample_trades()
        self.client.login(username='choi', password=PW)
        r = self.client.get('/vouchers/?kind=PURCHASE&start=2027-03-01&end=2027-03-31')
        self.assertContains(r, '86,000')        # 볼펜 100×500 + 노트 30×1,200
        r = self.client.get('/vouchers/?xlsx=1')
        self.assertEqual(r.status_code, 200)
        r = self.client.post('/close/', {'yyyymm': '2027-03'}, follow=True)
        self.assertContains(r, '마감했습니다')
        from finance import services as fs
        from common.services import BusinessError
        from masters.models import Partner
        with self.assertRaises(BusinessError):
            fs.record_payment('OUT', Partner.objects.get(code='V001'), dt.date(2027, 3, 31), 1, User.objects.get(username='choi'))
        self.client.login(username='admin', password=PW)
        for u in ['/admin/', '/admin/accounts/user/', '/admin/inventory/stockopening/', '/admin/finance/partneropeningbalance/', '/close/']:
            self.assertEqual(self.client.get(u).status_code, 200, u)


class MovementReportTest(TestCase):
    def test_movement_adds_up(self):
        call_command('seed_demo', verbosity=0)
        sample_trades()
        from inventory.views import movement_rows
        today = dt.date.today()
        rows = {r['item__code']: r for r in movement_rows(today, today)}
        pen = rows['P001']
        self.assertEqual(pen['open_qty'] + pen['in_qty'] + pen['out_qty'], pen['end_qty'])
        self.assertEqual(pen['end_qty'], StockBalance.objects.get(item__code='P001').qty)
        self.client.login(username='han', password=PW)
        self.assertContains(self.client.get('/stock/movement/'), '재고 수불부')
        self.assertEqual(self.client.get('/stock/movement/?xlsx=1').status_code, 200)


class MenuByPermissionTest(TestCase):
    def test_menu_follows_permissions(self):
        call_command('seed_demo', verbosity=0)
        self.client.login(username='han', password=PW)          # 창고
        home = self.client.get('/').content.decode()
        self.assertIn('재고 실사', home)
        self.assertNotIn('발주 작성', home)
        self.client.login(username='choi', password=PW)         # 재무
        home = self.client.get('/').content.decode()
        self.assertIn('월 마감', home)
        self.assertNotIn('>구매<', home)
        self.assertNotIn('재고 실사', home)
        self.assertNotIn('출고 기다리는 수주', home)


class ScopeOnChildDocsTest(TestCase):
    def test_receipt_of_hidden_order_is_404(self):
        call_command('seed_demo', verbosity=0)
        sample_trades()
        from purchase.models import Receipt
        rc = Receipt.objects.get()
        jung = User.objects.create_user('jung', password=PW)          # 범위 OWN, 창고 권한
        jung.groups.set(User.objects.get(username='han').groups.all())
        self.client.login(username='jung', password=PW)
        self.assertEqual(self.client.get(f'/receipt/{rc.pk}/return/').status_code, 404)
        self.assertEqual(self.client.post(f'/receipt/{rc.pk}/confirm/').status_code, 404)
        lim = User.objects.create_user('lim', password=PW)            # 범위 OWN, 구매 권한
        lim.groups.set(User.objects.get(username='kim').groups.all())
        self.client.login(username='lim', password=PW)
        self.assertEqual(self.client.post(f'/po/{rc.order_id}/submit/').status_code, 404)   # 남의 발주는 못 올린다


class PriceEndTest(TestCase):
    def test_end_then_new_price(self):
        call_command('seed_demo', verbosity=0)
        from masters.models import Item, Partner, PartnerPrice
        from masters.services import price_on
        v1, pen = Partner.objects.get(code='V001'), Item.objects.get(code='P001')
        from django.db.backends.postgresql.psycopg_any import DateRange
        old = PartnerPrice.objects.create(partner=v1, item=pen, kind='BUY', price=500,
                                          period=DateRange(dt.date(2027, 1, 1), None, '[)'))   # 계속 적용 중
        self.client.login(username='choi', password=PW)
        new = {'partner': v1.pk, 'item': pen.pk, 'kind': 'BUY', 'price': 550, 'start': '2027-07-01'}
        self.assertContains(self.client.post('/prices/new/', new), '겹치는 단가')
        r = self.client.post(f'/prices/{old.pk}/end/', {'end': '2027-07-01'}, follow=True)
        self.assertContains(r, '끝 날짜를 정했습니다')
        self.client.post('/prices/new/', new)
        self.assertEqual(price_on(v1, pen, 'BUY', dt.date(2027, 6, 30)), old.price)
        self.assertEqual(price_on(v1, pen, 'BUY', dt.date(2027, 7, 1)), 550)
