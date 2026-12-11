import datetime as dt

from accounts.models import Department, User
from masters.models import Item, ItemCategory, Partner, Warehouse

D = dt.date(2027, 3, 2)


def base():
    dept = Department.objects.create(code='D10', name='영업팀')
    u1 = User.objects.create_user('kim', password='pw-12345678', department=dept)
    u2 = User.objects.create_user('lee', password='pw-12345678', department=dept)
    cat = ItemCategory.objects.create(code='C1', name='필기구')
    pen = Item.objects.create(code='P001', name='볼펜 검정', category=cat, unit_code='EA')
    note = Item.objects.create(code='N001', name='노트 A5', category=cat, unit_code='EA')
    buyer = Partner.objects.create(code='V001', name='가나문구', type='BUY')
    seller = Partner.objects.create(code='C001', name='다라상회', type='SELL')
    wh = Warehouse.objects.create(code='W1', name='본사 창고')
    return dict(u1=u1, u2=u2, pen=pen, note=note, buyer=buyer, seller=seller, wh=wh)


def sample_trades():
    """3장의 연습용 거래 스크립트를 시험 안에서 돌린다(안내 문장은 시험 출력에 안 보이게)."""
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        exec(open('scripts/ch03_sample_trades.py', encoding='utf-8').read(), {})
