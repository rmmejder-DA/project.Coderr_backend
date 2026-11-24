"""Tests for order endpoints and order counts."""
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from core.factories import authenticated_client, create_user
from offers_app.models import Offer, OfferDetail
from orders_app.models import Order
from profile_app.models import Profile

User = get_user_model()


class OrderApiTests(APITestCase):
    """Covers order creation, visibility, status changes and counts."""

    def setUp(self):
        self.business = create_user('biz', Profile.UserType.BUSINESS)
        self.customer = create_user('cust', Profile.UserType.CUSTOMER)
        self.stranger = create_user('stranger', Profile.UserType.CUSTOMER)
        offer = Offer.objects.create(user=self.business, title='Logo design')
        self.detail = OfferDetail.objects.create(
            offer=offer,
            offer_type=OfferDetail.OfferType.BASIC,
            title='Basic',
            revisions=2,
            delivery_time_in_days=5,
            price=100,
            features=['Logo'],
        )
        self.customer_client = authenticated_client(self.customer)
        self.business_client = authenticated_client(self.business)

    def create_order(self):
        """POST an order for the test offer detail as the customer."""
        return self.customer_client.post('/api/orders/', {'offer_detail_id': self.detail.pk}, format='json')

    def test_customer_orders_snapshot_of_offer_detail(self):
        response = self.create_order()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['price'], 100)
        self.assertEqual(response.data['status'], Order.Status.IN_PROGRESS)
        self.assertEqual(response.data['business_user'], self.business.pk)
        self.detail.price = 999
        self.detail.save()
        order = Order.objects.get(pk=response.data['id'])
        self.assertEqual(order.price, 100)

    def test_business_user_cannot_place_order(self):
        response = self.business_client.post('/api/orders/', {'offer_detail_id': self.detail.pk}, format='json')
        self.assertEqual(response.status_code, 403)

    def test_unknown_offer_detail_is_rejected(self):
        response = self.customer_client.post('/api/orders/', {'offer_detail_id': 999999}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('offer_detail_id', response.data)

    def test_list_shows_orders_only_to_involved_users(self):
        self.create_order()
        self.assertEqual(self.customer_client.get('/api/orders/').data[0]['customer_user'], self.customer.pk)
        self.assertEqual(len(self.business_client.get('/api/orders/').data), 1)
        self.assertEqual(authenticated_client(self.stranger).get('/api/orders/').data, [])

    def test_business_user_updates_status(self):
        order_id = self.create_order().data['id']
        response = self.business_client.patch(f'/api/orders/{order_id}/', {'status': 'completed'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['status'], 'completed')

    def test_customer_cannot_update_status(self):
        order_id = self.create_order().data['id']
        response = self.customer_client.patch(f'/api/orders/{order_id}/', {'status': 'completed'}, format='json')
        self.assertEqual(response.status_code, 403)

    def test_invalid_status_is_rejected(self):
        order_id = self.create_order().data['id']
        response = self.business_client.patch(f'/api/orders/{order_id}/', {'status': 'unknown'}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_put_is_not_allowed_on_order(self):
        order_id = self.create_order().data['id']
        response = self.business_client.put(f'/api/orders/{order_id}/', {'status': 'completed'}, format='json')
        self.assertEqual(response.status_code, 405)

    def test_order_counts_follow_status_changes(self):
        order_id = self.create_order().data['id']
        self.assertEqual(self.customer_client.get(f'/api/order-count/{self.business.pk}/').data, {'order_count': 1})
        self.business_client.patch(f'/api/orders/{order_id}/', {'status': 'completed'}, format='json')
        self.assertEqual(self.customer_client.get(f'/api/order-count/{self.business.pk}/').data, {'order_count': 0})
        completed = self.customer_client.get(f'/api/completed-order-count/{self.business.pk}/')
        self.assertEqual(completed.data, {'completed_order_count': 1})

    def test_count_for_unknown_user_returns_404(self):
        missing_pk = User.objects.order_by('-pk').first().pk + 1
        response = self.customer_client.get(f'/api/order-count/{missing_pk}/')
        self.assertEqual(response.status_code, 404)
