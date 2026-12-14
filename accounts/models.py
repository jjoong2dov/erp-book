from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """사번·부서·직급·퇴사일은 6장에서 붙인다. 첫 마이그레이션 전에 이 클래스부터 만들어 둔다."""
