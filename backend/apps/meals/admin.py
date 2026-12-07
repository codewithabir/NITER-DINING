from django.contrib import admin

from .models import MealRecord, MealRequest

admin.site.register(MealRequest)
admin.site.register(MealRecord)
