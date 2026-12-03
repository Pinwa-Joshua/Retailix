from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.models import Group
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, F, Q, Sum
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from sales.models import Sale

from .forms import CategoryForm, EmployeeCreationForm, ProductForm, StockEntryForm, UserProfileForm
from .models import Category, Product, StockEntry
from .permissions import owner_required

User = get_user_model()


@login_required
def dashboard(request):
    query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "").strip()
    products = Product.objects.select_related("category").order_by("name")
    if query:
        products = products.filter(Q(name__icontains=query) | Q(category__name__icontains=query))
    if category_id.isdigit():
        products = products.filter(category_id=category_id)

    categories = Category.objects.order_by("name")
    recent_products = Product.objects.select_related("category").order_by("-date_added")[:5]
    recent_sales = Sale.objects.prefetch_related("items__product").order_by("-date")[:5]
    context = {
        "products": Paginator(products, 8).get_page(request.GET.get("page")),
        "categories": categories,
        "selected_category": category_id,
        "query": query,
        "recent_products": recent_products,
        "recent_sales": recent_sales,
        "total_products": Product.objects.count(),
        "in_stock_products": Product.objects.filter(quantity__gt=0).count(),
        "low_stock_products": Product.objects.filter(
            quantity__gt=0, quantity__lte=F("low_stock_threshold")
        ).count(),
        "out_of_stock_products": Product.objects.filter(quantity__lte=0).count(),
        "total_sales_count": Sale.objects.count(),
        "total_sales": Sale.objects.aggregate(
            total=Sum(F("items__quantity") * F("items__unit_price"))
        )["total"]
        or 0,
    }
    return render(request, "dashboard.html", context)


@login_required
@permission_required("inventory.view_product", raise_exception=True)
def product_list(request):
    query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "").strip()
    products = Product.objects.select_related("category").order_by("name")
    if query:
        products = products.filter(Q(name__icontains=query) | Q(category__name__icontains=query))
    if category_id.isdigit():
        products = products.filter(category_id=category_id)
    context = {
        "products": Paginator(products, 20).get_page(request.GET.get("page")),
        "categories": Category.objects.order_by("name"),
        "selected_category": category_id,
        "query": query,
    }
    return render(request, "inventory/product_list.html", context)


@login_required
@permission_required("inventory.view_product", raise_exception=True)
def product_detail(request, pk):
    product = get_object_or_404(Product.objects.select_related("category"), pk=pk)
    stock_entries = product.stockentry_set.order_by("-date_added")[:10]
    return render(
        request,
        "inventory/product_detail.html",
        {"product": product, "stock_entries": stock_entries},
    )


@login_required
@permission_required("inventory.add_product", raise_exception=True)
def product_create(request):
    form = ProductForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            product = form.save()
            if product.quantity > 0:
                StockEntry.objects.create(product=product, quantity_added=product.quantity)
        messages.success(request, f"{product.name} was added to inventory.")
        return redirect("product_detail", pk=product.pk)
    return render(
        request,
        "inventory/form.html",
        {"form": form, "title": "Add product", "submit_label": "Add product"},
    )


@login_required
@permission_required("inventory.change_product", raise_exception=True)
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, instance=product)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"{product.name} was updated.")
        return redirect("product_detail", pk=product.pk)
    return render(
        request,
        "inventory/form.html",
        {"form": form, "title": f"Edit {product.name}", "submit_label": "Save changes"},
    )


@login_required
@permission_required("inventory.delete_product", raise_exception=True)
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        name = product.name
        try:
            product.delete()
        except ProtectedError:
            messages.error(request, "This product has stock or sales history and cannot be deleted.")
            return redirect("product_detail", pk=product.pk)
        messages.success(request, f"{name} was deleted.")
        return redirect("product_list")
    return render(
        request,
        "inventory/confirm_delete.html",
        {"object": product, "title": "Delete product"},
    )


@login_required
@permission_required("inventory.view_category", raise_exception=True)
def category_list(request):
    categories = Category.objects.annotate(product_count=Count("product")).order_by("name")
    return render(request, "inventory/category_list.html", {"categories": categories})


@login_required
@permission_required("inventory.add_category", raise_exception=True)
def category_create(request):
    form = CategoryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Category created.")
        return redirect("category_list")
    return render(
        request,
        "inventory/form.html",
        {"form": form, "title": "Add category", "submit_label": "Add category"},
    )


@login_required
@permission_required("inventory.change_category", raise_exception=True)
def category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk)
    form = CategoryForm(request.POST or None, instance=category)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"{category.name} was updated.")
        return redirect("category_list")
    return render(
        request,
        "inventory/form.html",
        {"form": form, "title": f"Edit {category.name}", "submit_label": "Save changes"},
    )


@login_required
@permission_required("inventory.delete_category", raise_exception=True)
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        name = category.name
        try:
            category.delete()
        except ProtectedError:
            messages.error(request, "A category with products cannot be deleted.")
            return redirect("category_list")
        messages.success(request, f"{name} was deleted.")
        return redirect("category_list")
    return render(
        request,
        "inventory/confirm_delete.html",
        {"object": category, "title": "Delete category"},
    )


@login_required
@permission_required("inventory.view_stockentry", raise_exception=True)
def stock_dashboard(request):
    products = Product.objects.select_related("category").order_by("quantity", "name")
    return render(request, "inventory/stock_dashboard.html", {"products": products})


@login_required
@permission_required("inventory.view_stockentry", raise_exception=True)
def stock_history(request):
    query = request.GET.get("q", "").strip()
    entries = StockEntry.objects.select_related("product").order_by("-date_added")
    if query:
        entries = entries.filter(product__name__icontains=query)
    return render(
        request,
        "inventory/stock_history.html",
        {"entries": Paginator(entries, 25).get_page(request.GET.get("page")), "query": query},
    )


@login_required
@permission_required("inventory.add_stockentry", raise_exception=True)
def stock_entry_create(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = StockEntryForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            product = Product.objects.select_for_update().get(pk=pk)
            entry = form.save(commit=False)
            entry.product = product
            entry.save()
            product.quantity += entry.quantity_added
            product.save(update_fields=["quantity"])
        messages.success(request, f"Added {entry.quantity_added} {product.unit} of {product.name}.")
        return redirect("stock_dashboard")
    return render(
        request,
        "inventory/form.html",
        {
            "form": form,
            "title": f"Restock {product.name}",
            "submit_label": "Record stock addition",
            "form_note": f"Current stock: {product.quantity} {product.unit}",
        },
    )


@owner_required
def employee_list(request):
    employees = User.objects.filter(groups__name="Employee", is_superuser=False).distinct().order_by(
        "username"
    )
    return render(request, "inventory/employee_list.html", {"employees": employees})


@owner_required
def employee_create(request):
    form = EmployeeCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        employee = form.save()
        employee.groups.add(Group.objects.get_or_create(name="Employee")[0])
        messages.success(request, f"Employee account {employee.username} was created.")
        return redirect("employee_list")
    return render(
        request,
        "inventory/employee_form.html",
        {"form": form, "title": "Add employee"},
    )


@owner_required
@require_POST
def employee_toggle_active(request, pk):
    employee = get_object_or_404(
        User.objects.filter(groups__name="Employee", is_superuser=False).distinct(),
        pk=pk,
    )
    employee.is_active = not employee.is_active
    employee.save(update_fields=["is_active"])
    status = "activated" if employee.is_active else "deactivated"
    messages.success(request, f"{employee.username} was {status}.")
    return redirect("employee_list")


@login_required
def profile(request):
    form = UserProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your account details were updated.")
        return redirect("profile")
    return render(request, "inventory/profile.html", {"form": form})
