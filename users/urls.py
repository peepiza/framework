from django.urls import path, include
from django.views.generic import TemplateView
from .views import RegisterView, ProfileView, ProfileEditView

urlpatterns = [
    path(
        "register/",
        RegisterView.as_view(),
        name="register"),
    path(
        "register/done/",
        TemplateView.as_view(
            template_name="registration/registration_done.html"),
        name="registration_done"),
    path(
        "profile/",
        ProfileView.as_view(),
        name="profile"),
    path(
        "profile/edit/",
        ProfileEditView.as_view(),
        name="profile_edit"),
    path(
        "",
        include("django.contrib.auth.urls")),
]
