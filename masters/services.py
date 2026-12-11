from .models import PartnerPrice


def price_on(partner, item, kind, day):
    """그 날짜에 적용되는 거래처별 단가. 없으면 None."""
    p = PartnerPrice.objects.filter(partner=partner, item=item, kind=kind, period__contains=day).first()
    return p.price if p else None


def end_price(price_id, end, user):
    """적용 중인 단가에 끝 날짜를 정한다(새 단가를 넣기 전에). 끝 날짜는 그날을 포함하지 않는다."""
    from django.db import transaction
    from django.db.backends.postgresql.psycopg_any import DateRange
    from common.services import BusinessError, audit
    with transaction.atomic():
        p = PartnerPrice.objects.select_for_update().get(pk=price_id)
        start, old_end = p.period.lower, p.period.upper
        if end <= start:
            raise BusinessError('끝 날짜는 적용 시작일보다 뒤여야 합니다.')
        if old_end is not None and end > old_end:
            raise BusinessError('이미 정한 끝 날짜보다 늘릴 수 없습니다. 새 단가로 넣으세요.')
        p.period, p.updated_by = DateRange(start, end, '[)'), user
        p.save(update_fields=['period', 'updated_by', 'updated_at'])
        audit(user, 'END_PRICE', p, before={'end': old_end and old_end.isoformat()}, after={'end': end.isoformat()})
        return p
