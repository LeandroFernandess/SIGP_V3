"""Rotas de ``/api/v1/health/``."""

from django.urls import path
from rest_framework.routers import SimpleRouter

from health import views

router = SimpleRouter()
router.register("exams", views.ExamViewSet, basename="health-exam")

urlpatterns = [
    path("markers/", views.MarkerViewSet.as_view({"get": "list"}), name="health-markers"),
    path(
        "markers/<int:pk>/",
        views.MarkerViewSet.as_view({"patch": "partial_update"}),
        name="health-marker",
    ),
    path(
        "markers/<int:pk>/merge/",
        views.MarkerViewSet.as_view({"post": "merge"}),
        name="health-marker-merge",
    ),
    path(
        "markers/<int:pk>/history/",
        views.MarkerViewSet.as_view({"get": "history"}),
        name="health-marker-history",
    ),
    path("compare/exams/", views.CompareExamsView.as_view(), name="health-compare-exams"),
    path("compare/periods/", views.ComparePeriodsView.as_view(), name="health-compare-periods"),
    path("options/", views.OptionsView.as_view(), name="health-options"),
    *router.urls,
]
