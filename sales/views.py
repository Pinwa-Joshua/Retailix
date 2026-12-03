from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.forms import formset_factory

from inventory.models import Product

from .forms import SaleFilterForm, SaleLineForm
from .models import Sale, SaleItem


@login_required
@permission_required("sales.add_sale", raise_exception=True)
@permission_required("sales.add_saleitem", raise_exception=True)
def sale_create(request):
    SaleLineFormSet = formset_factory(SaleLineForm, extra=1)
    formset = SaleLineFormSet(request.POST or None)
    if request.method == "POST" and formset.is_valid():
        lines = [
            form.cleaned_data
            for form in formset.forms
            if form.cleaned_data.get("product") and form.cleaned_data.get("quantity")
        ]
        if not lines:
            messages.error(request, "Add at least one product and quantity to record a sale.")
        else:
            with transaction.atomic():
                sale = Sale.objects.create()
                SaleItem.objects.bulk_create(
                    [
                        SaleItem(
                            sale=sale,
                            product=line["product"],
                            quantity=line["quantity"],
                            unit_price=line["product"].price,
                        )
                        for line in lines
                    ]
                )
            messages.success(request, "Sale recorded. Inventory quantities were not changed.")
            return redirect("sale_detail", pk=sale.pk)
    products = Product.objects.order_by("name").values("id", "price")
    product_prices = [{"id": item["id"], "price": str(item["price"])} for item in products]
    return render(
        request,
        "sales/sale_form.html",
        {"formset": formset, "product_prices": product_prices},
    )


@login_required
@permission_required("sales.view_sale", raise_exception=True)
def sale_list(request):
    filters = SaleFilterForm(request.GET or None)
    valid_filters = filters.is_valid()
    sales = Sale.objects.annotate(
        total_amount=Sum(F("items__quantity") * F("items__unit_price"))
    ).order_by("-date")
    query = filters.cleaned_data.get("q", "").strip() if valid_filters else ""
    start_date = filters.cleaned_data.get("start") if valid_filters else None
    end_date = filters.cleaned_data.get("end") if valid_filters else None
    if query:
        matching_sales = SaleItem.objects.filter(
            product__name__icontains=query
        ).values("sale_id")
        sales = sales.filter(pk__in=matching_sales)
    if start_date:
        sales = sales.filter(date__date__gte=start_date)
    if end_date:
        sales = sales.filter(date__date__lte=end_date)
    return render(
        request,
        "sales/sale_list.html",
        {
            "sales": Paginator(sales, 25).get_page(request.GET.get("page")),
            "filters": filters,
        },
    )


@login_required
@permission_required("sales.view_sale", raise_exception=True)
def sale_detail(request, pk):
    sale = get_object_or_404(Sale.objects.prefetch_related("items__product"), pk=pk)
    return render(request, "sales/sale_detail.html", {"sale": sale})
