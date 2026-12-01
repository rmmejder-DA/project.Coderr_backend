"""Tests for offer endpoints."""
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from core.factories import authenticated_client, create_user
from offers_app.models import Offer
from offers_app.api.serializers import OfferListSerializer, OfferDetailViewSerializer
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

    def test_list_includes_user_details(self):
        response = self.create_offer().data
        self.assertIn('user_details', response)
        self.assertEqual(response['user_details']['username'], 'biz')
        self.assertEqual(response['user_details']['first_name'], '')
        self.assertEqual(response['user_details']['last_name'], '')

    def test_filters_by_min_price(self):
        cheap = self.create_offer(title='Cheap', prices=(50, 60, 70)).data['id']
        expensive = self.create_offer(title='Expensive', prices=(500, 600, 700)).data['id']
        self.assertEqual(ids(self.business_client.get('/api/offers/?min_price=100')), [expensive])
        self.assertEqual(ids(self.business_client.get('/api/offers/?min_price=1')), [expensive, cheap])
        self.assertEqual(ids(self.business_client.get('/api/offers/?min_price=1000')), [])

    def test_customer_cannot_post_offer(self):
        response = self.create_offer(client=authenticated_client(self.customer))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_anonymous_user_can_get_offers_list(self):
        response = APIClient().get('/api/offers/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_post_offer_requires_all_three_tiers(self):
        payload = offer_payload()
        payload['details'] = payload['details'][:2]
        response = self.business_client.post('/api/offers/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_is_paginated_with_six_items_per_page(self):
        for index in range(7):
            self.create_offer(title=f'Offer {index}')
        first_page = self.business_client.get('/api/offers/').data
        self.assertEqual(first_page['count'], 7)
        self.assertEqual(len(first_page['results']), 6)
        self.assertIsNotNone(first_page['next'])
        second_page = self.business_client.get('/api/offers/?page=2').data
        self.assertEqual(len(second_page['results']), 1)

    def test_page_size_filter_overrides_default_pagination(self):
        for index in range(5):
            self.create_offer(title=f'Offer {index}')
        response = self.business_client.get('/api/offers/?page_size=1').data
        self.assertEqual(response['count'], 5)
        self.assertEqual(len(response['results']), 1)
        self.assertIsNotNone(response['next'])
        response = self.business_client.get('/api/offers/?page_size=3').data
        self.assertEqual(len(response['results']), 3)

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

    def test_invalid_filter_parameters_return_400(self):
        self.create_offer()
        response = self.business_client.get('/api/offers/?wrong_delivery_time=5')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.business_client.get('/api/offers/?delivery_time=5')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.business_client.get('/api/offers/?invalid_delivery_time=5')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_numeric_parameter_values_return_400(self):
        """Non-numeric values for numeric parameters should return 400."""
        self.create_offer()
        response = self.business_client.get('/api/offers/?max_delivery_time=test')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.business_client.get('/api/offers/?min_price=invalid')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response = self.business_client.get('/api/offers/?creator_id=abc')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_orders_by_lowest_price(self):
        expensive = self.create_offer(title='Expensive', prices=(500, 600, 700)).data['id']
        cheap = self.create_offer(title='Cheap', prices=(50, 60, 70)).data['id']
        self.assertEqual(ids(self.business_client.get('/api/offers/?ordering=min_price')), [cheap, expensive])
        self.assertEqual(ids(self.business_client.get('/api/offers/?ordering=-min_price')), [expensive, cheap])

    def test_owner_patch_offer_and_tiers(self):
        offer = Offer.objects.create(user=self.business, title='Original', description='Desc')
        payload = offer_payload(title='New title', prices=(150, 200, 300))
        response = self.business_client.patch(f'/api/offers/{offer.id}/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected_data = OfferListSerializer(Offer.objects.get(id=offer.id)).data
        self.assertDictEqual(response.data, expected_data)
        self.assertJSONEqual(response.content, expected_data)
        self.assertContains(response, 'title', status_code=200)

    def test_patch_offer_with_partial_details(self):
        """PATCH should allow updating only some details without all three tiers."""
        offer = Offer.objects.create(user=self.business, title='Original', description='Desc')
        # Create all three tiers initially
        payload = offer_payload(title='Original', prices=(100, 200, 300))
        self.business_client.patch(f'/api/offers/{offer.id}/', payload, format='json')
        
        # Now patch with only one detail (basic)
        partial_payload = {
            'title': 'Updated title',
            'description': 'Desc',
            'details': [
                {
                    'offer_type': 'basic',
                    'title': 'Basic Updated',
                    'revisions': 2,
                    'delivery_time_in_days': 3,
                    'price': 120,
                    'features': ['Logo'],
                }
            ]
        }
        response = self.business_client.patch(f'/api/offers/{offer.id}/', partial_payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify all three details still exist
        self.assertEqual(len(response.data['details']), 3)
        # Verify basic was updated
        basic = next(d for d in response.data['details'] if d['offer_type'] == 'basic')
        self.assertEqual(basic['price'], 120)
        # Verify standard and premium still exist with original values
        standard = next(d for d in response.data['details'] if d['offer_type'] == 'standard')
        self.assertEqual(standard['price'], 200)
        premium = next(d for d in response.data['details'] if d['offer_type'] == 'premium')
        self.assertEqual(premium['price'], 300)

    def test_other_business_user_cannot_patch_offer(self):
        offer = Offer.objects.create(user=self.business, title='Original', description='Desc')
        client = authenticated_client(self.other_business)
        response = client.patch(f'/api/offers/{offer.id}/', {'title': 'Hijacked'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_patch_returns_full_details_not_summary(self):
        offer = Offer.objects.create(user=self.business, title='Original', description='Desc')
        payload = offer_payload(title='Updated title')
        response = self.business_client.patch(f'/api/offers/{offer.id}/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected_data = OfferListSerializer(Offer.objects.get(id=offer.id)).data
        self.assertDictEqual(response.data, expected_data)
        self.assertJSONEqual(response.content, expected_data)
        self.assertContains(response, 'title', status_code=200)

    def test_owner_delete_offer(self):
        offer = Offer.objects.create(user=self.business, title='Original', description='Desc')
        response = self.business_client.delete(f'/api/offers/{offer.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertIsNone(response.data)

    def test_other_user_cannot_delete_offer(self):
        offer = Offer.objects.create(user=self.business, title='Original', description='Desc')
        other_client = authenticated_client(self.other_business)
        response = other_client.delete(f'/api/offers/{offer.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_delete_nonexistent_offer_returns_404(self):
        response = self.business_client.delete('/api/offers/999999/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_get_offerdetail_returns_its_detail(self):
        offer = Offer.objects.create(user=self.business, title='Logo design', description='Desc')
        payload = offer_payload()
        self.business_client.patch(f'/api/offers/{offer.id}/', payload, format='json')
        offer = Offer.objects.get(id=offer.id)
        basic_id = offer.details.first().id
        response = self.business_client.get(f'/api/offerdetails/{basic_id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], basic_id)
        self.assertContains(response, 'offer_type', status_code=200)

    def test_anonymous_user_cannot_get_offerdetail(self):
        offer = Offer.objects.create(user=self.business, title='Logo design', description='Desc')
        payload = offer_payload()
        self.business_client.patch(f'/api/offers/{offer.id}/', payload, format='json')
        offer = Offer.objects.get(id=offer.id)
        basic_id = offer.details.first().id
        response = APIClient().get(f'/api/offerdetails/{basic_id}/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_put_is_not_allowed_on_offer(self):
        offer = Offer.objects.create(user=self.business, title='Original', description='Desc')
        payload = offer_payload(title='Updated')
        response = self.business_client.put(f'/api/offers/{offer.id}/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        offer = Offer.objects.create(user=self.business, title='Logo design', description='Desc')
        payload = offer_payload()
        self.business_client.patch(f'/api/offers/{offer.id}/', payload, format='json')
        response = self.business_client.get(f'/api/offers/{offer.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('details', response.data)
        self.assertEqual(len(response.data['details']), 3)
        self.assertContains(response, 'details', status_code=200)

    def test_post_offer_requires_authentication(self):
        response = APIClient().post('/api/offers/', offer_payload(), format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_get_offer_by_id_returns_200(self):
        offer = Offer.objects.create(user=self.business, title='Logo design', description='Desc')
        payload = offer_payload()
        self.business_client.patch(f'/api/offers/{offer.id}/', payload, format='json')
        response = self.business_client.get(f'/api/offers/{offer.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Logo design')

    def test_anonymous_cannot_get_offer_by_id(self):
        offer = Offer.objects.create(user=self.business, title='Logo design', description='Desc')
        response = APIClient().get(f'/api/offers/{offer.id}/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_get_nonexistent_offer_returns_404(self):
        response = self.business_client.get('/api/offers/999999/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_patch_offer_with_incomplete_details_returns_400(self):
        """POST with incomplete details should return 400, but PATCH should allow partial updates."""
        # Test that POST requires all three tiers
        payload = offer_payload(title='Updated')
        payload['details'] = payload['details'][:2]
        response = self.business_client.post('/api/offers/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        
        # Test that PATCH allows partial detail updates
        offer = Offer.objects.create(user=self.business, title='Original', description='Desc')
        # Create all three tiers initially
        full_payload = offer_payload(title='Original')
        self.business_client.patch(f'/api/offers/{offer.id}/', full_payload, format='json')
        
        # Patch with incomplete details should succeed
        partial_payload = offer_payload(title='Updated')
        partial_payload['details'] = partial_payload['details'][:2]
        response = self.business_client.patch(f'/api/offers/{offer.id}/', partial_payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_patch_detail_without_offer_type_returns_400(self):
        offer = Offer.objects.create(user=self.business, title='Original', description='Desc')
        self.business_client.patch(f'/api/offers/{offer.id}/', offer_payload(), format='json')
        detail = tier('basic')
        del detail['offer_type']
        response = self.business_client.patch(f'/api/offers/{offer.id}/', {'details': [detail]}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_new_tier_with_missing_required_fields_returns_400(self):
        offer = Offer.objects.create(user=self.business, title='Original', description='Desc')
        detail = {'offer_type': 'basic', 'title': 'Basic', 'features': ['Logo']}
        response = self.business_client.patch(f'/api/offers/{offer.id}/', {'details': [detail]}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(offer.details.exists())

    def test_patch_nonexistent_offer_returns_404(self):
        response = self.business_client.patch('/api/offers/999999/', offer_payload(), format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_get_invalid_filter_parameters_returns_200(self):
        self.create_offer()
        response = self.business_client.get('/api/offers/?invalid_param=value')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_put_is_not_allowed_on_offer_detail(self):
        offer = Offer.objects.create(user=self.business, title='Logo design', description='Desc')
        payload = offer_payload()
        self.business_client.patch(f'/api/offers/{offer.id}/', payload, format='json')
        offer = Offer.objects.get(id=offer.id)
        basic_id = offer.details.first().id
        response = self.business_client.put(f'/api/offerdetails/{basic_id}/', {'offer_type': 'basic'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_post_is_not_allowed_on_offerdetail_list(self):
        response = self.business_client.post('/api/offerdetails/', {'offer_type': 'basic'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_patch_is_not_allowed_on_offerdetail(self):
        offer = Offer.objects.create(user=self.business, title='Logo design', description='Desc')
        payload = offer_payload()
        self.business_client.patch(f'/api/offers/{offer.id}/', payload, format='json')
        offer = Offer.objects.get(id=offer.id)
        basic_id = offer.details.first().id
        response = self.business_client.patch(f'/api/offerdetails/{basic_id}/', {'title': 'Updated'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
