from django.contrib import admin

from .models import Announcement, DiningSettings

admin.site.register(DiningSettings)
admin.site.register(Announcement)
