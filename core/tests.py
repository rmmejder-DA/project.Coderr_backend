"""Tests for shared helper functions."""
from django.test import SimpleTestCase

from core.utils import parse_int_param, parse_ordering


class ParseIntParamTests(SimpleTestCase):
    """Covers numeric and non-numeric query parameter values."""

    def test_returns_integer_for_digits(self):
        self.assertEqual(parse_int_param({'creator_id': '12'}, 'creator_id'), 12)

    def test_returns_none_for_missing_or_non_numeric_values(self):
        self.assertIsNone(parse_int_param({}, 'creator_id'))
        self.assertIsNone(parse_int_param({'creator_id': 'abc'}, 'creator_id'))


class ParseOrderingTests(SimpleTestCase):
    """Covers allowed, descending and unsupported ordering values."""

    allowed = {'rating': 'rating', 'min_price': 'lowest_price'}

    def test_maps_allowed_field_with_direction(self):
        self.assertEqual(parse_ordering('rating', self.allowed, 'x'), 'rating')
        self.assertEqual(parse_ordering('-min_price', self.allowed, 'x'), '-lowest_price')

    def test_falls_back_to_default_for_unknown_field(self):
        self.assertEqual(parse_ordering('password', self.allowed, '-rating'), '-rating')
        self.assertEqual(parse_ordering('', self.allowed, '-rating'), '-rating')
