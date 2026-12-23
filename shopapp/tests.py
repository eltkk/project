from django.contrib.auth.models import Permission, User
from django.test import TestCase
from django.urls import reverse

from shopapp.models import Product


class ProductCreateViewTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.editor = User.objects.create_user(username="editor")
        cls.editor.user_permissions.add(
            Permission.objects.get(content_type__app_label="shopapp", codename="add_product")
        )
        cls.viewer = User.objects.create_user(username="viewer")

    def test_create_product(self):
        self.client.force_login(self.editor)
        response = self.client.post(
            reverse("shopapp:product_create"),
            {"name": "Test Product", "price": "123.45", "description": "Test description", "discount": 10},
        )
        self.assertRedirects(response, reverse("shopapp:products_list"))
        self.assertTrue(Product.objects.filter(name="Test Product").exists())

    def test_create_product_requires_permission(self):
        self.client.force_login(self.viewer)
        response = self.client.post(reverse("shopapp:product_create"), {"name": "Test Product"})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Product.objects.filter(name="Test Product").exists())

    def test_api_write_requires_permission(self):
        self.client.force_login(self.viewer)
        response = self.client.post(reverse("shopapp:product-list"), {"name": "Test Product"})
        self.assertEqual(response.status_code, 403)


class ProductDetailsTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.product = Product.objects.create(name="Best Product")

    def test_get_product(self):
        response = self.client.get(reverse("shopapp:product_details", kwargs={"pk": self.product.pk}))
        self.assertEqual(response.status_code, 200)

    def test_get_product_and_check_links(self):
        response = self.client.get(reverse("shopapp:product_details", kwargs={"pk": self.product.pk}))
        self.assertContains(response, self.product.name)


class ProductsListTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        Product.objects.create(name="Visible Product")
        Product.objects.create(name="Archived Product", archived=True)

    def test_products(self):
        response = self.client.get(reverse("shopapp:products_list"))
        self.assertQuerySetEqual(
            response.context["products"],
            Product.objects.filter(archived=False),
        )
        self.assertTemplateUsed(response, "shopapp/products-list.html")


class OrdersListViewTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="test_customer")

    def test_orders_view(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("shopapp:orders_list"))
        self.assertContains(response, "Orders")

    def test_orders_view_not_authenticated(self):
        response = self.client.get(reverse("shopapp:orders_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/myauth/login/", response.url)


class ProductsExportViewTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        Product.objects.create(name="First Product", price="10.00")
        Product.objects.create(name="Second Product", price="20.00", archived=True)

    def test_get_products_view(self):
        response = self.client.get(reverse("shopapp:products-export"))
        self.assertEqual(response.status_code, 200)
        expected_data = [
            {"pk": product.pk, "name": product.name, "price": str(product.price), "archived": product.archived}
            for product in Product.objects.order_by("pk")
        ]
        self.assertEqual(response.json(), {"products": expected_data})
