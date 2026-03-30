import secrets
import string

from django.conf import settings
from django.db import models

from shop.models import Product


def generate_order_token():
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(8))


class Order(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="orders",
        on_delete=models.CASCADE,
        blank=True,
        null=True,
    )
    qr_token = models.CharField(
        max_length=8,
        unique=True,
        default=generate_order_token,
        editable=False,
    )
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    email = models.EmailField()
    address = models.CharField(max_length=250)
    postal_code = models.CharField(max_length=20)
    city = models.CharField(max_length=100)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    paid = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created"]
        verbose_name = "Order"
        verbose_name_plural = "Orders"

    def __str__(self):
        if self.user_id:
            return f"Order {self.id} for {self.user}"
        return f"Order {self.id}"

    def get_total_cost(self):
        return sum(item.get_cost() for item in self.items.all())

    def get_customer_initials(self):
        first = (self.first_name[:1] or "").upper()
        last = (self.last_name[:1] or "").upper()
        return f"{first}{last}" or "NN"

    def get_qr_payload(self):
        return f"MS|{self.get_customer_initials()}|{self.qr_token}"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        related_name="items",
        on_delete=models.CASCADE,
    )
    product = models.ForeignKey(
        Product,
        related_name="order_items",
        on_delete=models.CASCADE,
    )
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return str(self.id)

    def get_cost(self):
        return self.price * self.quantity
