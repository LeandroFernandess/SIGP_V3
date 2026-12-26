"""Rotas de ``/api/v1/ai/``."""

from django.urls import path

from ai import views

urlpatterns = [
    path("status/", views.AIStatusView.as_view(), name="ai-status"),
    path("consents/", views.AIConsentsView.as_view(), name="ai-consents"),
]
