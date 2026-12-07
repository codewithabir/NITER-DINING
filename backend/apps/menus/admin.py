from django.contrib import admin

from .models import MealType, Menu, MenuItem


class MenuItemInline(admin.TabularInline):
    model = MenuItem
    extra = 1


@admin.register(MealType)
class MealTypeAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "request_cutoff_time", "service_start_time", "service_end_time")


@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):
    list_display = ("meal_date", "meal_type", "title", "is_published", "created_by")
    list_filter = ("meal_type", "is_published", "meal_date")
    inlines = [MenuItemInline]
