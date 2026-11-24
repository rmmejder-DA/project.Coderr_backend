"""Admin configuration for offers."""
from django.contrib import admin

from offers_app.models import Offer, OfferDetail


class OfferDetailInline(admin.TabularInline):
    """Edits the pricing tiers inside the offer form."""

    model = OfferDetail
    extra = 0


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    """Lists and searches offers."""

    list_display = ['title', 'user', 'updated_at']
    search_fields = ['title', 'description']
    inlines = [OfferDetailInline]
