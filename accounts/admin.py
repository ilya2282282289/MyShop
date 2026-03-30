from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "city", "postal_code"]
    search_fields = ["user__username", "user__email", "city", "postal_code"]

