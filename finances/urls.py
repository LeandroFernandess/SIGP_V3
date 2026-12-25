"""Rotas de ``/api/v1/finances/``."""

from django.urls import path

from finances import views

urlpatterns = [
    path("summary/", views.SummaryView.as_view(), name="finances-summary"),
    path("accounts/", views.AccountsView.as_view(), name="finances-accounts"),
    path("transactions/", views.TransactionsView.as_view(), name="finances-transactions"),
    path("bills/", views.BillsView.as_view(), name="finances-bills"),
    path("bills/<int:pk>/", views.BillDetailView.as_view(), name="finances-bill"),
    path("installments/", views.InstallmentsView.as_view(), name="finances-installments"),
    path("investments/", views.InvestmentsView.as_view(), name="finances-investments"),
    path("loans/", views.LoansView.as_view(), name="finances-loans"),
    path("sync/", views.SyncView.as_view(), name="finances-sync"),
]
