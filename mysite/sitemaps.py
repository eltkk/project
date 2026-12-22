from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from shopapp.models import Product


class ShopSitemap(Sitemap):
    def items(self):
        return Product.objects.filter(archived=False)

    def location(self, item):
        return reverse("shopapp:product_details", kwargs={"pk": item.pk})


sitemaps = {"products": ShopSitemap}
