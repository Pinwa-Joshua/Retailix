from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Category, Product, StockEntry


class ProductForm(forms.ModelForm):
    price = forms.DecimalField(min_value=0, max_digits=10, decimal_places=2)
    quantity = forms.DecimalField(min_value=0, max_digits=10, decimal_places=2)
    low_stock_threshold = forms.DecimalField(min_value=0, max_digits=10, decimal_places=2)

    class Meta:
        model = Product
        fields = ("name", "category", "price", "quantity", "unit", "low_stock_threshold")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g. Brown rice"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields.pop("quantity")


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "description")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
        }


class StockEntryForm(forms.ModelForm):
    quantity_added = forms.DecimalField(min_value=0.01, max_digits=10, decimal_places=2)

    class Meta:
        model = StockEntry
        fields = ("quantity_added",)


class EmployeeCreationForm(UserCreationForm):
    email = forms.EmailField(required=False)
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email")


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email")
