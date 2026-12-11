from .models import PartnerPrice


def price_on(partner, item, kind, day):
    """그 날짜에 적용되는 거래처별 단가. 없으면 None."""
    p = PartnerPrice.objects.filter(partner=partner, item=item, kind=kind, period__contains=day).first()
    return p.price if p else None
