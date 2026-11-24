"""Models for user profiles."""
from django.conf import settings
from django.db import models


class Profile(models.Model):
    """Gives a user a role (business or customer) and public profile details."""

    class UserType(models.TextChoices):
        """Roles a user can take on the platform."""

        BUSINESS = 'business', 'Business'
        CUSTOMER = 'customer', 'Customer'

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
        verbose_name='user',
    )
    type = models.CharField(max_length=20, choices=UserType.choices, verbose_name='type')
    file = models.ImageField(upload_to='profiles/', blank=True, null=True, verbose_name='profile picture')
    description = models.TextField(blank=True, default='', verbose_name='description')
    tel = models.CharField(max_length=32, blank=True, default='', verbose_name='phone number')
    location = models.CharField(max_length=255, blank=True, default='', verbose_name='location')
    working_hours = models.CharField(max_length=100, blank=True, default='', verbose_name='working hours')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='created at')

    class Meta:
        verbose_name = 'profile'
        verbose_name_plural = 'profiles'
        ordering = ['user__username']

    def __str__(self):
        return f'{self.user.username} ({self.get_type_display()})'
