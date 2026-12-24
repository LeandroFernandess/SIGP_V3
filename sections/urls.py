"""Rotas de ``/api/v1/sections/``."""

from django.urls import path

from sections import views

urlpatterns = [
    path("", views.SectionsView.as_view(), name="sections"),
    path("<str:key>/impact/", views.SectionImpactView.as_view(), name="section-impact"),
]
