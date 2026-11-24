"""Models for service offers and their pricing tiers."""
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Offer(models.Model):
    """A service offer created by a business user."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='offers',
        verbose_name='business user',
    )
    title = models.CharField(max_length=255, verbose_name='title')
    description = models.TextField(blank=True, default='', verbose_name='description')
    image = models.ImageField(upload_to='offers/', blank=True, null=True, verbose_name='image')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='created at')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='updated at')

    class Meta:
        verbose_name = 'offer'
        verbose_name_plural = 'offers'
        ordering = ['-updated_at']

    def __str__(self):
        return self.title


class OfferDetail(models.Model):
    """One pricing tier (basic, standard or premium) of an offer."""

    class OfferType(models.TextChoices):
        """The three tiers every offer must provide."""

        BASIC = 'basic', 'Basic'
        STANDARD = 'standard', 'Standard'
        PREMIUM = 'premium', 'Premium'

    offer = models.ForeignKey(
        Offer,
        on_delete=models.CASCADE,
        related_name='details',
        verbose_name='offer',
    )
    offer_type = models.CharField(max_length=20, choices=OfferType.choices, verbose_name='offer type')
    title = models.CharField(max_length=255, verbose_name='title')
    revisions = models.IntegerField(
        validators=[MinValueValidator(-1)],
        verbose_name='revisions',
        help_text='Number of revisions; -1 means unlimited.',
    )
    delivery_time_in_days = models.PositiveIntegerField(verbose_name='delivery time in days')
    price = models.PositiveIntegerField(verbose_name='price')
    features = models.JSONField(default=list, verbose_name='features')

    class Meta:
        verbose_name = 'offer detail'
        verbose_name_plural = 'offer details'
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(fields=['offer', 'offer_type'], name='unique_offer_type_per_offer'),
        ]

    def __str__(self):
        return f'{self.offer.title} ({self.get_offer_type_display()})'
