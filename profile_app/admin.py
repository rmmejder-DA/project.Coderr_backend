"""Admin configuration for user profiles."""
from django.contrib import admin

from profile_app.models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    """Lists profiles with their role and location."""

    list_display = ('user', 'type', 'location', 'created_at')
    list_filter = ('type',)
    search_fields = ('user__username', 'location')
