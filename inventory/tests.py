from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from .models import Category, Product, StockEntry


class InventoryWorkflowTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="StrongPass123!")
        self.owner.groups.add(Group.objects.get(name="Owner"))
        self.employee = User.objects.create_user(username="employee", password="StrongPass123!")
        self.employee.groups.add(Group.objects.get(name="Employee"))
        self.category = Category.objects.create(name="Pantry")
        self.product = Product.objects.create(
            name="Rice",
            price=Decimal("3.50"),
            quantity=Decimal("5.00"),
            low_stock_threshold=Decimal("5.00"),
            category=self.category,
            unit="kg",
        )

    def test_employee_can_view_but_cannot_manage_products_or_stock(self):
        self.client.force_login(self.employee)

        self.assertEqual(self.client.get(reverse("product_list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("product_detail", args=[self.product.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("category_list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("stock_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("stock_history")).status_code, 200)
        self.assertEqual(self.client.get(reverse("product_create")).status_code, 403)
        self.assertEqual(self.client.get(reverse("product_delete", args=[self.product.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("category_create")).status_code, 403)
        self.assertEqual(self.client.get(reverse("stock_entry_create", args=[self.product.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("employee_list")).status_code, 403)

    def test_stock_entry_increases_quantity_and_is_recorded(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("stock_entry_create", args=[self.product.pk]),
            {"quantity_added": "2.50"},
        )

        self.assertRedirects(response, reverse("stock_dashboard"))
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, Decimal("7.50"))
        self.assertEqual(StockEntry.objects.get().quantity_added, Decimal("2.50"))

    def test_new_product_initial_quantity_is_logged_as_stock(self):
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("product_create"),
            {
                "name": "Oats",
                "category": self.category.pk,
                "price": "4.25",
                "quantity": "12.50",
                "unit": "packs",
                "low_stock_threshold": "3.00",
            },
        )

        product = Product.objects.get(name="Oats")
        self.assertRedirects(response, reverse("product_detail", args=[product.pk]))
        self.assertEqual(product.stockentry_set.get().quantity_added, Decimal("12.50"))

    def test_product_edit_does_not_allow_untracked_quantity_changes(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse("product_edit", args=[self.product.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("quantity", response.context["form"].fields)

    def test_category_with_products_cannot_be_deleted(self):
        self.client.force_login(self.owner)

        response = self.client.post(reverse("category_delete", args=[self.category.pk]))

        self.assertRedirects(response, reverse("category_list"))
        self.assertTrue(Category.objects.filter(pk=self.category.pk).exists())
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())

    def test_dashboard_marks_quantity_at_threshold_as_low_stock(self):
        self.client.force_login(self.owner)

        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["low_stock_products"], 1)

    def test_owner_management_pages_render(self):
        self.client.force_login(self.owner)
        urls = [
            reverse("dashboard"),
            reverse("product_list"),
            reverse("product_detail", args=[self.product.pk]),
            reverse("product_create"),
            reverse("product_edit", args=[self.product.pk]),
            reverse("category_list"),
            reverse("category_create"),
            reverse("category_edit", args=[self.category.pk]),
            reverse("stock_dashboard"),
            reverse("stock_history"),
            reverse("stock_entry_create", args=[self.product.pk]),
            reverse("employee_list"),
            reverse("employee_create"),
            reverse("profile"),
            reverse("sale_create"),
            reverse("sale_list"),
            reverse("password_change"),
        ]

        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
