"""연습용 거래: 발주 한 건(볼펜 100·노트 50)을 결재·입고까지.
python manage.py shell < scripts/ch03_sample_trades.py"""
import datetime as dt

from accounts.models import User
from masters.models import Item, Partner, Warehouse
from purchase import services as ps

D = dt.date(2027, 3, 2)
kim, lee, han = (User.objects.get(username=u) for u in ('kim', 'lee', 'han'))
pen, note = Item.objects.get(code='P001'), Item.objects.get(code='N001')
po = ps.create_order(Partner.objects.get(code='V001'), D, [(pen, 100, 500), (note, 50, 1200)], kim)
ps.submit_order(po.pk, kim)
ps.approve_order(po.pk, lee)
lines = list(po.lines.order_by('line_no'))
r = ps.create_receipt(po.pk, Warehouse.objects.get(code='W1'), D, [(lines[0], 100), (lines[1], 30)], han)
ps.confirm_receipt(r.pk, han)
print(po.doc_no, '발주와', r.doc_no, '입고를 만들었습니다.')
