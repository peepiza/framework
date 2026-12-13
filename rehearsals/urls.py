"""Маршруты приложения rehearsals."""
from django.urls import path
from . import views

app_name = "rehearsals"

urlpatterns = [
    path("", views.RehearsalListView.as_view(), name="rehearsals"),
    path("statistics/", views.statistics, name="statistics"),
    path("new/", views.RehearsalCreateView.as_view(), name="rehearsal_create"),
    path("<int:rehearsal_id>/", views.RehearsalDetailView.as_view(), name="rehearsal_detail"),
    path("<int:rehearsal_id>/edit/", views.RehearsalUpdateView.as_view(), name="rehearsal_edit"),
    path("<int:rehearsal_id>/cancel/", views.rehearsal_cancel, name="rehearsal_cancel"),
]
