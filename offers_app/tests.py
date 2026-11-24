"""Tests for offer endpoints."""
from rest_framework.test import APIClient, APITestCase

from core.factories import authenticated_client, create_user
from profile_app.models import Profile


def tier(offer_type, price=100, delivery=7):
    """Build one pricing tier as sent by the frontend."""
    return {
        'offer_type': offer_type,
        'title': f'{offer_type.title()} package',
        'revisions': 2,
        'delivery_time_in_days': delivery,
        'price': price,
        'features': ['Logo'],
    }


def offer_payload(title='Logo design', prices=(100, 200, 300), deliveries=(3, 5, 7)):
    """Build a complete offer with all three tiers."""
    types = ['basic', 'standard', 'premium']
    details = [tier(t, price=p, delivery=d) for t, p, d in zip(types, prices, deliveries)]
    return {'title': title, 'description': 'Desc', 'details': details}


def ids(response):
    """Return the offer ids from a paginated response."""
    return [item['id'] for item in response.data['results']]


class OfferApiTests(APITestCase):
    """Covers creation, pagination, filters, ordering and ownership of offers."""

    def setUp(self):
        self.business = create_user('biz', Profile.UserType.BUSINESS)
        self.other_business = create_user('other', Profile.UserType.BUSINESS)
        self.customer = create_user('cust', Profile.UserType.CUSTOMER)
        self.business_client = authenticated_client(self.business)

    def create_offer(self, client=None, **kwargs):
        """POST an offer and return the response."""
        return (client or self.business_client).post('/api/offers/', offer_payload(**kwargs), format='json')

    def test_business_user_creates_offer_with_summary_fields(self):
        response = self.create_offer()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(response.data['details']), 3)
        self.assertEqual(response.data['min_price'], 100)
        self.assertEqual(response.data['min_delivery_time'], 3)

    def test_customer_cannot_create_offer(self):
        response = self.create_offer(client=authenticated_client(self.customer))
        self.assertEqual(response.status_code, 403)

    def test_anonymous_user_cannot_list_offers(self):
        response = APIClient().get('/api/offers/')
        self.assertEqual(response.status_code, 401)

    def test_offer_requires_all_three_tiers(self):
        payload = offer_payload()
        payload['details'] = payload['details'][:2]
        response = self.business_client.post('/api/offers/', payload, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('details', response.data)

    def test_list_is_paginated_with_six_items_per_page(self):
        for index in range(7):
            self.create_offer(title=f'Offer {index}')
        first_page = self.business_client.get('/api/offers/').data
        self.assertEqual(first_page['count'], 7)
        self.assertEqual(len(first_page['results']), 6)
        self.assertIsNotNone(first_page['next'])
        second_page = self.business_client.get('/api/offers/?page=2').data
        self.assertEqual(len(second_page['results']), 1)

    def test_filters_by_creator_search_and_max_delivery_time(self):
        first = self.create_offer(title='Logo design').data['id']
        second = self.create_offer(
            client=authenticated_client(self.other_business),
            title='Website',
            deliveries=(10, 10, 10),
        ).data['id']
        self.assertEqual(ids(self.business_client.get(f'/api/offers/?creator_id={self.business.pk}')), [first])
        self.assertEqual(ids(self.business_client.get('/api/offers/?search=website')), [second])
        self.assertEqual(ids(self.business_client.get('/api/offers/?max_delivery_time=5')), [first])

    def test_empty_filter_values_are_ignored(self):
        self.create_offer()
        self.create_offer(client=authenticated_client(self.other_business))
        response = self.business_client.get('/api/offers/?creator_id=&search=&ordering=&max_delivery_time=')
        self.assertEqual(response.data['count'], 2)

    def test_orders_by_lowest_price(self):
        expensive = self.create_offer(title='Expensive', prices=(500, 600, 700)).data['id']
        cheap = self.create_offer(title='Cheap', prices=(50, 60, 70)).data['id']
        self.assertEqual(ids(self.business_client.get('/api/offers/?ordering=min_price')), [cheap, expensive])
        self.assertEqual(ids(self.business_client.get('/api/offers/?ordering=-min_price')), [expensive, cheap])

    def test_owner_updates_offer_and_its_tiers(self):
        offer_id = self.create_offer().data['id']
        payload = offer_payload(title='New title', prices=(150, 200, 300))
        response = self.business_client.patch(f'/api/offers/{offer_id}/', payload, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['title'], 'New title')
        self.assertEqual(response.data['min_price'], 150)

    def test_other_business_user_cannot_update_offer(self):
        offer_id = self.create_offer().data['id']
        client = authenticated_client(self.other_business)
        response = client.patch(f'/api/offers/{offer_id}/', {'title': 'Hijacked'}, format='json')
        self.assertEqual(response.status_code, 403)

    def test_owner_deletes_offer(self):
        offer_id = self.create_offer().data['id']
        response = self.business_client.delete(f'/api/offers/{offer_id}/')
        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.business_client.get('/api/offers/').data['count'], 0)

    def test_single_tier_endpoint_returns_its_detail(self):
        data = self.create_offer().data
        basic_id = data['details'][0]['id']
        response = self.business_client.get(f'/api/offerdetails/{basic_id}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['offer_type'], 'basic')
        self.assertEqual(self.business_client.get('/api/offerdetails/999999/').status_code, 404)
