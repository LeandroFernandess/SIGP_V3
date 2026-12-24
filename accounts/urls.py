"""Rotas de ``/api/v1/auth/``."""

from django.urls import path

from accounts import views

urlpatterns = [
    path("session/", views.SessionView.as_view(), name="auth-session"),
    path("signup/", views.SignupView.as_view(), name="auth-signup"),
    path("login/", views.LoginView.as_view(), name="auth-login"),
    path("logout/", views.LogoutView.as_view(), name="auth-logout"),
    path("password/reset/", views.PasswordResetView.as_view(), name="auth-password-reset"),
    path(
        "password/reset/confirm/",
        views.PasswordResetConfirmView.as_view(),
        name="auth-password-reset-confirm",
    ),
    path("reauth/", views.ReauthView.as_view(), name="auth-reauth"),
    path("consent/", views.ConsentView.as_view(), name="auth-consent"),
    path("code/seen/", views.CodeSeenView.as_view(), name="auth-code-seen"),
    path("password/set/", views.PasswordSetView.as_view(), name="auth-password-set"),
    path("password/change/", views.PasswordChangeView.as_view(), name="auth-password-change"),
]
