"""
MealType, Menu, and MenuItem models.
- Lunch and Dinner are maintained separately via MealType.
- A Menu is unique per (meal_date, meal_type).
"""
from django.conf import settings
from django.db import models


class MealType(models.Model):
    class Code(models.TextChoices):
        LUNCH = "LUNCH", "Lunch"
        DINNER = "DINNER", "Dinner"

    code = models.CharField(max_length=16, choices=Code.choices, unique=True)
    name = models.CharField(max_length=50)
    request_cutoff_time = models.TimeField(
        help_text="Default daily cutoff time for requesting this meal."
    )
    service_start_time = models.TimeField(
        help_text="Time when dining counter opens for this meal."
    )
    service_end_time = models.TimeField(
        help_text="Time when dining counter closes for this meal."
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "meal_types"
        ordering = ["id"]

    def __str__(self) -> str:
        return self.name


class Menu(models.Model):
    meal_date = models.DateField(db_index=True)
    meal_type = models.ForeignKey(
        MealType,
        on_delete=models.PROTECT,
        related_name="menus",
    )
    title = models.CharField(max_length=150, blank=True, default="")
    notes = models.TextField(blank=True, default="")
    is_published = models.BooleanField(default=False, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_menus",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "menus"
        ordering = ["-meal_date", "meal_type_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["meal_date", "meal_type"],
                name="uq_menu_date_meal_type",
            ),
        ]
        indexes = [
            models.Index(
                fields=["meal_date", "is_published"], name="idx_menu_date_pub"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.meal_date} — {self.meal_type.name}"


class MenuItem(models.Model):
    menu = models.ForeignKey(
        Menu,
        on_delete=models.CASCADE,
        related_name="items",
    )
    item_name = models.CharField(max_length=120)
    description = models.TextField(blank=True, default="")
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = "menu_items"
        ordering = ["sort_order", "id"]

    def __str__(self) -> str:
        return self.item_name
