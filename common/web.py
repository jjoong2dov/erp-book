"""화면 공통: 업무 오류를 화면 메시지로."""
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme

from .services import BusinessError



def guarded(perm):
    """로그인 + 기능 권한 + 업무 오류 처리를 한 번에."""
    def deco(view):
        @login_required
        @permission_required(perm, raise_exception=True)
        @wraps(view)
        def inner(request, *a, **kw):
            try:
                return view(request, *a, **kw)
            except BusinessError as e:
                messages.error(request, str(e))
                back = request.META.get('HTTP_REFERER')
                # 직전 화면이 우리 사이트일 때만 돌아간다(바깥 주소로 보내지 않게)
                if not url_has_allowed_host_and_scheme(back, allowed_hosts={request.get_host()},
                                                       require_https=request.is_secure()):
                    back = 'home'
                return redirect(back)
        return inner
    return deco
