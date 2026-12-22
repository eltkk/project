from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from .models import Order
from .serializers import OrderSerializer
from .views import UserOrdersExportView


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class UserOrdersTestCase(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        user_model = get_user_model()
        self.viewer = user_model.objects.create_user(username="viewer", is_staff=True, is_superuser=True)
        self.owner = user_model.objects.create_user(username="owner")
        self.other = user_model.objects.create_user(username="other")
        self.first = Order.objects.create(user=self.owner, delivery_address="Owner address")
        self.second = Order.objects.create(user=self.owner, delivery_address="Second address")
        self.third = Order.objects.create(user=self.other, delivery_address="Other address")

    def url(self, name, user):
        return reverse(f"shopapp:{name}", kwargs={"user_id": user.pk})

    def test_anonymous_access(self):
        for name in ("user_orders_list", "user_orders_export"):
            self.assertEqual(self.client.get(self.url(name, self.owner)).status_code, 302)

    def test_list_cache_is_per_owner(self):
        self.client.force_login(self.viewer)
        response = self.client.get(self.url("user_orders_list", self.owner))
        self.assertContains(response, "Owner address")
        self.assertNotContains(response, "Other address")
        self.assertContains(response, "owner")
        response = self.client.get(self.url("user_orders_list", self.other))
        self.assertContains(response, "Other address")
        self.assertNotContains(response, "Owner address")

    def test_other_user_cannot_access_orders_even_after_cache_is_filled(self):
        self.client.force_login(self.viewer)
        self.client.get(self.url("user_orders_export", self.owner))
        self.client.force_login(self.other)
        for name in ("user_orders_list", "user_orders_export"):
            self.assertEqual(self.client.get(self.url(name, self.owner)).status_code, 403)
        own_orders = self.client.get(self.url("user_orders_export", self.other))
        self.assertEqual(own_orders.status_code, 200)
        self.assertEqual(own_orders.json()["orders"][0]["pk"], self.third.pk)

    def test_unknown_owner(self):
        self.client.force_login(self.viewer)
        for name in ("user_orders_list", "user_orders_export"):
            url = reverse(f"shopapp:{name}", kwargs={"user_id": 999999})
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_export_is_sorted_and_filtered(self):
        self.client.force_login(self.viewer)
        response = self.client.get(self.url("user_orders_export", self.owner))
        expected = OrderSerializer(Order.objects.filter(user=self.owner).order_by("pk"), many=True).data
        self.assertEqual(response.json(), {"orders": list(expected)})
        other_response = self.client.get(self.url("user_orders_export", self.other))
        self.assertEqual(other_response.json()["orders"][0]["pk"], self.third.pk)

    def test_export_cache_hit_uses_no_database_queries(self):
        request = RequestFactory().get(self.url("user_orders_export", self.owner))
        request.user = self.viewer
        view = UserOrdersExportView.as_view()
        first_response = view(request, user_id=self.owner.pk)
        with self.assertNumQueries(0):
            second_response = view(request, user_id=self.owner.pk)
        self.assertEqual(first_response.content, second_response.content)

    def test_empty_export_is_cached(self):
        request = RequestFactory().get(self.url("user_orders_export", self.viewer))
        request.user = self.viewer
        view = UserOrdersExportView.as_view()
        first_response = view(request, user_id=self.viewer.pk)
        with self.assertNumQueries(0):
            second_response = view(request, user_id=self.viewer.pk)
        self.assertEqual(first_response.content, second_response.content)
        self.assertJSONEqual(second_response.content, {"orders": []})
