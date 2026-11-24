"""Admin configuration for reviews."""
from django.contrib import admin

from reviews_app.models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Lists reviews with their rating and participants."""

    list_display = ['id', 'business_user', 'reviewer', 'rating', 'updated_at']
    list_filter = ['rating']
    search_fields = ['business_user__username', 'reviewer__username']
