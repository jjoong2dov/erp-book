from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path

from common import views as cv

urlpatterns = [
    path('', cv.home, name='home'),
    path('login/', auth.LoginView.as_view(), name='login'),
    path('logout/', auth.LogoutView.as_view(), name='logout'),
    path('admin/', admin.site.urls),
]
