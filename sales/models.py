from django.db import models
from django.db.models import Sum
from inventory.models import Product


class Sale(models.Model):
    date = models.DateTimeField(auto_now_add=True)

    @property
    def total(self):
        return self.items.aggregate(total=Sum(models.F("quantity") * models.F("unit_price")))["total"] or 0

    def __str__(self):
        return f"Sale {self.id}"


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.product.name} - {self.quantity}"

    @property
    def line_total(self):
        return self.quantity * self.unit_price
