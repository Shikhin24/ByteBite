import uuid
from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class User(models.Model):
    username = models.CharField(max_length=20)
    password = models.CharField(max_length=128)
    email = models.EmailField(max_length=128, unique=True)
    mobile = models.CharField(max_length=10)
    address = models.TextField()
    is_manager = models.BooleanField(default=False)

    def __str__(self):
        return self.username


class Restaurant(models.Model):
    name = models.CharField(max_length=100)
    area = models.CharField(max_length=100)
    picture = models.URLField(max_length=2048)
    cuisine = models.CharField(max_length=200)
    rating = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(5)])
    location_url = models.URLField(max_length=500, blank=True, null=True)

    class Meta:
        unique_together = ("name", "area")

    def __str__(self):
        return self.name


class Item(models.Model):
    restaurant = models.ForeignKey(
        Restaurant, on_delete=models.CASCADE, related_name="items"
    )
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=200)
    price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    nonVeg = models.BooleanField(default=False)
    picture = models.URLField(max_length=2048)

    def __str__(self):
        return self.name


class CatalogPhoto(models.Model):
    """Keep compressed photos out of catalog reads and remove them with their owner."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    restaurant = models.OneToOneField(Restaurant, on_delete=models.CASCADE, null=True)
    item = models.OneToOneField(Item, on_delete=models.CASCADE, null=True)
    content = models.BinaryField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(restaurant__isnull=False, item__isnull=True)
                | models.Q(restaurant__isnull=True, item__isnull=False),
                name="one_catalog_photo_owner",
            )
        ]


class Cart(models.Model):
    customer = models.OneToOneField(User, on_delete=models.CASCADE, related_name="cart")
    restaurant = models.ForeignKey(
        Restaurant, on_delete=models.CASCADE, null=True, blank=True
    )

    def total_price(self):
        return sum(
            (
                ci.item.price * ci.quantity
                for ci in self.cart_items.select_related("item")
            ),
            Decimal("0.00"),
        )


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, related_name="cart_items", on_delete=models.CASCADE)
    item = models.ForeignKey(Item, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        unique_together = ("cart", "item")


class AdminActivity(models.Model):
    action = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.action


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Awaiting confirmation"
        DEMO = "demo", "Demo order"
        PAID = "paid", "Test payment confirmed"

    customer = models.ForeignKey(User, on_delete=models.PROTECT, related_name="orders")
    restaurant_name = models.CharField(max_length=100)
    address = models.CharField(max_length=500)
    total = models.DecimalField(max_digits=14, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    gateway_order = models.CharField(max_length=100, unique=True, null=True, blank=True)
    gateway_payment = models.CharField(
        max_length=100, unique=True, null=True, blank=True
    )

    class Meta:
        ordering = ("-created_at", "-pk")
        indexes = [models.Index(fields=["customer", "-created_at"])]

    def __str__(self):
        return f"Order #{self.pk} ({self.get_status_display()})"


class OrderLine(models.Model):
    """Keep the purchased description and price even after a dish is retired."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey(Item, on_delete=models.SET_NULL, null=True)
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()

    @property
    def subtotal(self):
        return self.quantity * self.price
