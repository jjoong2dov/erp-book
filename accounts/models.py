from django.contrib.auth.models import AbstractUser
from django.db import models


class Department(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    # 2권에서 부서 트리로 넓힐 자리. 1권에서는 늘 비워 둔다.
    parent = models.ForeignKey('self', on_delete=models.PROTECT, null=True, blank=True,
                               related_name='children')
    is_active = models.BooleanField(default=True, db_default=True)

    def __str__(self):
        return self.name


class User(AbstractUser):
    employee_no = models.CharField(max_length=20, unique=True, null=True, blank=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, null=True, blank=True,
                                   related_name='members')
    position_code = models.CharField(max_length=30, blank=True)  # 공통 코드 POSITION
    retired_at = models.DateField(null=True, blank=True)


class DataScope(models.Model):
    """데이터 범위: 이 사용자가 남의 문서를 어디까지 볼 수 있나."""
    OWN, DEPT, ALL = 'OWN', 'DEPT', 'ALL'
    CHOICES = [(OWN, '내 것'), (DEPT, '내 부서'), (ALL, '전체')]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='data_scope')
    scope = models.CharField(max_length=4, choices=CHOICES, default=OWN, db_default=OWN)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(scope__in=['OWN', 'DEPT', 'ALL']),
                                              name='ck_data_scope')]
