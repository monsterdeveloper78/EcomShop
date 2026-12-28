from django.urls import path
from . import views

urlpatterns = [
    path("auth/otp/request/", views.otp_request, name="otp-request"),
    path("auth/otp/verify/", views.otp_verify, name="otp-verify"),
    path("auth/login/", views.password_login, name="password-login"),
    path("auth/logout/", views.logout_view, name="logout"),
    path("auth/me/", views.me_view, name="auth-me"),
    path("auth/addresses/", views.addresses_view, name="auth-addresses"),
]
