"""Models for orders placed by customers on offer details."""
from django.conf import settings
from django.db import models

from offers_app.models import OfferDetail


class Order(models.Model):
    """An order that copies the chosen offer detail, so later offer edits do not change it."""

    class Status(models.TextChoices):
        """Lifecycle states of an order."""

        IN_PROGRESS = 'in_progress', 'In progress'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'

    customer_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='customer_orders',
        verbose_name='customer user',
    )
    business_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='business_orders',
        verbose_name='business user',
    )
    offer_detail = models.ForeignKey(
        OfferDetail,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='orders',
        verbose_name='offer detail',
    )
    title = models.CharField(max_length=255, verbose_name='title')
    revisions = models.IntegerField(verbose_name='revisions')
    delivery_time_in_days = models.PositiveIntegerField(verbose_name='delivery time in days')
    price = models.PositiveIntegerField(verbose_name='price')
    features = models.JSONField(default=list, verbose_name='features')
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.IN_PROGRESS,
        verbose_name='status',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='created at')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='updated at')

    class Meta:
        verbose_name = 'order'
        verbose_name_plural = 'orders'
        ordering = ['-created_at']

    def __str__(self):
        return f'Order {self.pk}: {self.title}'
