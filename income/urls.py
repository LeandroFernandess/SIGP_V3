"""Rotas de ``/api/v1/income/``."""

from django.urls import path

from income.views import SalaryView

urlpatterns = [
    path("salary/", SalaryView.as_view(), name="income-salary"),
]
