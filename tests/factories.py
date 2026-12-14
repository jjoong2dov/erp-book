import datetime as dt

from accounts.models import Department, User

D = dt.date(2027, 3, 2)


def base():
    dept = Department.objects.create(code='D10', name='영업팀')
    u1 = User.objects.create_user('kim', password='pw-12345678', department=dept)
    u2 = User.objects.create_user('lee', password='pw-12345678', department=dept)
    return dict(u1=u1, u2=u2)

