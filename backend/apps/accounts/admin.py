from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Batch, Student, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ["username", "full_name", "role", "is_active", "is_staff"]
    list_filter = ["role", "is_active"]
    fieldsets = UserAdmin.fieldsets + (("NITER", {"fields": ("role", "phone")}),)


@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    list_display = ["name", "year", "is_active"]


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ["student_id", "user", "batch", "dining_active"]
    list_filter = ["batch", "dining_active"]
    search_fields = ["student_id", "user__first_name", "user__last_name"]
