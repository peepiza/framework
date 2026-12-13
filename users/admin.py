from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class ProjectUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Профиль", {"fields": ("name",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Профиль", {"fields": ("name", "email")}),)
    search_fields = (*UserAdmin.search_fields, "name")
