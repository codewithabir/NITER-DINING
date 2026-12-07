from django.contrib import admin

from .models import MealToken, MealVerificationLog

admin.site.register(MealToken)
admin.site.register(MealVerificationLog)
