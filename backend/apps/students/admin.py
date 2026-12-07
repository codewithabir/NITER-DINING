from django.contrib import admin

from .models import Batch, Student


@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "department", "intake_year", "is_active")
    search_fields = ("code", "name", "department")


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("student_id", "user", "batch", "hall_name", "room_number", "dining_active")
    list_filter = ("batch", "dining_active")
    search_fields = ("student_id", "user__full_name", "user__email")
