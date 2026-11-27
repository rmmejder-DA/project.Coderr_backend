"""Tests for order endpoints and order counts."""
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from core.factories import authenticated_client, create_user
from offers_app.models import Offer, OfferDetail
from orders_app.models import Order
from orders_app.api.serializers import OrderSerializer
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

    def test_post_creates_order_snapshot_of_offer_detail(self):
        response = self.create_order()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        expected_data = OrderSerializer(Order.objects.get(id=response.data['id'])).data
        self.assertDictEqual(response.data, expected_data)
        self.assertJSONEqual(response.content, expected_data)
        self.assertContains(response, 'price', status_code=201)
        # Verify order is snapshot at time of creation
        self.detail.price = 999
        self.detail.save()
        order = Order.objects.get(pk=response.data['id'])
        self.assertEqual(order.price, 100)

    def test_business_user_cannot_post_order(self):
        response = self.business_client.post('/api/orders/', {'offer_detail_id': self.detail.pk}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_post_unknown_offer_detail_is_rejected(self):
        response = self.customer_client.post('/api/orders/', {'offer_detail_id': 999999}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_shows_orders_only_to_involved_users(self):
        response = self.create_order()
        self.assertEqual(response.status_code, 201)
        self.assertIn('offer_type', response.data)
        self.assertEqual(response.data['offer_type'], OfferDetail.OfferType.BASIC)
        list_data = self.customer_client.get('/api/orders/').data[0]
        self.assertEqual(list_data['customer_user'], self.customer.pk)
        self.assertEqual(list_data['business_user'], self.business.pk)
        self.assertIn('offer_type', list_data)
        self.assertEqual(list_data['offer_type'], OfferDetail.OfferType.BASIC)
        self.assertEqual(len(self.business_client.get('/api/orders/').data), 1)
        self.assertEqual(authenticated_client(self.stranger).get('/api/orders/').data, [])

    def test_patch_updates_status(self):
        order = Order.objects.create(
            customer_user=self.customer,
            business_user=self.business,
            offer_detail=self.detail,
            title='Logo design',
            revisions=2,
            delivery_time_in_days=5,
            price=100,
            features=['Logo'],
            status=Order.Status.IN_PROGRESS
        )
        response = self.business_client.patch(f'/api/orders/{order.id}/', {'status': 'completed'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected_data = OrderSerializer(Order.objects.get(id=order.id)).data
        self.assertDictEqual(response.data, expected_data)
        self.assertJSONEqual(response.content, expected_data)
        self.assertContains(response, 'status', status_code=200)

    def test_customer_cannot_patch_status(self):
        order = Order.objects.create(
            customer_user=self.customer,
            business_user=self.business,
            offer_detail=self.detail,
            title='Logo design',
            revisions=2,
            delivery_time_in_days=5,
            price=100,
            features=['Logo'],
            status=Order.Status.IN_PROGRESS
        )
        response = self.customer_client.patch(f'/api/orders/{order.id}/', {'status': 'completed'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_patch_invalid_status_is_rejected(self):
        order = Order.objects.create(
            customer_user=self.customer,
            business_user=self.business,
            offer_detail=self.detail,
            title='Logo design',
            revisions=2,
            delivery_time_in_days=5,
            price=100,
            features=['Logo'],
            status=Order.Status.IN_PROGRESS
        )
        response = self.business_client.patch(f'/api/orders/{order.id}/', {'status': 'unknown'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_put_is_not_allowed_on_order(self):
        order = Order.objects.create(
            customer_user=self.customer,
            business_user=self.business,
            offer_detail=self.detail,
            title='Logo design',
            revisions=2,
            delivery_time_in_days=5,
            price=100,
            features=['Logo'],
            status=Order.Status.IN_PROGRESS
        )
        response = self.business_client.put(f'/api/orders/{order.id}/', {'status': 'completed'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_delete_is_not_allowed_on_order(self):
        order = Order.objects.create(
            customer_user=self.customer,
            business_user=self.business,
            offer_detail=self.detail,
            title='Logo design',
            revisions=2,
            delivery_time_in_days=5,
            price=100,
            features=['Logo'],
            status=Order.Status.IN_PROGRESS
        )
        response = self.business_client.delete(f'/api/orders/{order.id}/')
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_get_order_count_returns_200(self):
        order = Order.objects.create(
            customer_user=self.customer,
            business_user=self.business,
            offer_detail=self.detail,
            title='Logo design',
            revisions=2,
            delivery_time_in_days=5,
            price=100,
            features=['Logo'],
            status=Order.Status.IN_PROGRESS
        )
        response = self.customer_client.get(f'/api/order-count/{self.business.pk}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['order_count'], 1)
        self.assertContains(response, 'order_count', status_code=200)

    def test_get_order_count_returns_401_for_unauthenticated(self):
        from rest_framework.test import APIClient
        response = APIClient().get(f'/api/order-count/{self.business.pk}/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_get_completed_order_count_returns_401_for_unauthenticated(self):
        from rest_framework.test import APIClient
        response = APIClient().get(f'/api/completed-order-count/{self.business.pk}/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_get_completed_order_count_returns_404_for_unknown_user(self):
        missing_pk = User.objects.order_by('-pk').first().pk + 1
        response = self.customer_client.get(f'/api/completed-order-count/{missing_pk}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_anonymous_cannot_get_orders_list(self):
        from rest_framework.test import APIClient
        response = APIClient().get('/api/orders/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_anonymous_cannot_post_order(self):
        from rest_framework.test import APIClient
        response = APIClient().post('/api/orders/', {'offer_detail_id': self.detail.pk}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_anonymous_cannot_patch_order_status(self):
        from rest_framework.test import APIClient
        order = Order.objects.create(
            customer_user=self.customer,
            business_user=self.business,
            offer_detail=self.detail,
            title='Logo design',
            revisions=2,
            delivery_time_in_days=5,
            price=100,
            features=['Logo'],
            status=Order.Status.IN_PROGRESS
        )
        response = APIClient().patch(f'/api/orders/{order.id}/', {'status': 'completed'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_patch_nonexistent_order_returns_404(self):
        response = self.business_client.patch('/api/orders/999999/', {'status': 'completed'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_get_completed_order_count_returns_200(self):
        order = Order.objects.create(
            customer_user=self.customer,
            business_user=self.business,
            offer_detail=self.detail,
            title='Logo design',
            revisions=2,
            delivery_time_in_days=5,
            price=100,
            features=['Logo'],
            status=Order.Status.COMPLETED
        )
        response = self.customer_client.get(f'/api/completed-order-count/{self.business.pk}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['completed_order_count'], 1)
        self.assertContains(response, 'completed_order_count', status_code=200)

    def test_get_order_count_returns_404_for_unknown_user(self):
        missing_pk = User.objects.order_by('-pk').first().pk + 1
        response = self.customer_client.get(f'/api/order-count/{missing_pk}/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
