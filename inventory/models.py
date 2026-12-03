from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone


UNIT_CHOICES = [
    ("pieces", "Pieces"),
    ("packs", "Packs"),
    ("bottles", "Bottles"),
    ("cartons", "Cartons"),
    ("kg", "Kilograms"),
    ("litres", "Litres"),
    ("tins", "Tins"),
    ("bars", "Bars"),
    ("tubes", "Tubes"),
    ("rolls", "Rolls"),
]


class Category(models.Model):
    class Meta:
        verbose_name_plural = "Categories"

    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name

class Product(models.Model):
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    date_added = models.DateTimeField(default=timezone.now, editable=False)
    low_stock_threshold = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=10,
        validators=[MinValueValidator(0)],
    )
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    unit = models.CharField(max_length=20, choices=UNIT_CHOICES)

    @property
    def is_out_of_stock(self):
        return self.quantity <= 0

    @property
    def is_low_stock(self):
        return 0 < self.quantity <= self.low_stock_threshold

    def __str__(self):
        return self.name

class StockEntry(models.Model):
    class Meta:
        verbose_name_plural = "Stock Entries"

    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity_added = models.DecimalField(max_digits=10, decimal_places=2)
    date_added = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product.name} - {self.quantity_added} added"