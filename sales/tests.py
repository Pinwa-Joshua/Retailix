from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from inventory.models import Category, Product

from .models import Sale, SaleItem


class SalesWorkflowTests(TestCase):
    def setUp(self):
        employee_group = Group.objects.get(name="Employee")
        self.employee = User.objects.create_user(username="employee", password="StrongPass123!")
        self.employee.groups.add(employee_group)
        category = Category.objects.create(name="Drinks")
        self.water = Product.objects.create(
            name="Water",
            price=Decimal("1.25"),
            quantity=Decimal("20.00"),
            category=category,
            unit="bottles",
        )
        self.juice = Product.objects.create(
            name="Juice",
            price=Decimal("2.50"),
            quantity=Decimal("10.00"),
            category=category,
            unit="bottles",
        )

    def test_employee_records_multiple_items_without_deducting_stock(self):
        self.client.force_login(self.employee)
        response = self.client.post(
            reverse("sale_create"),
            {
                "form-TOTAL_FORMS": "2",
                "form-INITIAL_FORMS": "0",
                "form-MIN_NUM_FORMS": "0",
                "form-MAX_NUM_FORMS": "1000",
                "form-0-product": str(self.water.pk),
                "form-0-quantity": "2.00",
                "form-1-product": str(self.juice.pk),
                "form-1-quantity": "3.00",
            },
        )

        sale = Sale.objects.get()
        self.assertRedirects(response, reverse("sale_detail", args=[sale.pk]))
        self.assertEqual(sale.items.count(), 2)
        self.assertEqual(sale.total, Decimal("10.00"))
        self.water.refresh_from_db()
        self.juice.refresh_from_db()
        self.assertEqual(self.water.quantity, Decimal("20.00"))
        self.assertEqual(self.juice.quantity, Decimal("10.00"))

        history = self.client.get(reverse("sale_list"), {"q": "Water"})
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.context["sales"][0].total_amount, Decimal("10.0000"))

    def test_historical_unit_price_does_not_change_with_product_price(self):
        self.client.force_login(self.employee)
        self.client.post(
            reverse("sale_create"),
            {
                "form-TOTAL_FORMS": "1",
                "form-INITIAL_FORMS": "0",
                "form-MIN_NUM_FORMS": "0",
                "form-MAX_NUM_FORMS": "1000",
                "form-0-product": str(self.water.pk),
                "form-0-quantity": "4.00",
            },
        )
        item = SaleItem.objects.get()

        self.water.price = Decimal("8.00")
        self.water.save(update_fields=["price"])
        item.refresh_from_db()

        self.assertEqual(item.unit_price, Decimal("1.25"))
        self.assertEqual(item.line_total, Decimal("5.00"))

    def test_employee_cannot_open_owner_employee_management(self):
        self.client.force_login(self.employee)

        self.assertEqual(self.client.get(reverse("employee_list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("employee_create")).status_code, 403)

    def test_invalid_sales_date_filter_is_reported_without_server_error(self):
        self.client.force_login(self.employee)

        response = self.client.get(reverse("sale_list"), {"start": "not-a-date"})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["filters"].errors)
