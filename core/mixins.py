"""Helper mixin for providing example data in BrowsableAPI forms."""
import json
from rest_framework.renderers import BrowsableAPIRenderer


class ExampleDataMixin:
    """Mixin that provides example data for POST/PATCH forms in BrowsableAPI."""

    def get_initial_data(self):
        """Override this to provide example data for BrowsableAPI forms."""
        return {}

    def get_serializer(self, *args, **kwargs):
        """Pre-fill form with example data for BrowsableAPI requests."""
        # Only inject data when rendering the form (no args, no data) and for POST/PATCH
        if not args and 'data' not in kwargs and self.request.method in ('POST', 'PATCH', 'PUT'):
            initial_data = self.get_initial_data()
            if initial_data:
                kwargs['data'] = initial_data
        
        return super().get_serializer(*args, **kwargs)

