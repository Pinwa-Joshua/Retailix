from django.contrib.auth.models import Group, Permission
from django.db.models.signals import post_migrate


def configure_inventory_roles(sender, **kwargs):
    owner, _ = Group.objects.get_or_create(name="Owner")
    employee, _ = Group.objects.get_or_create(name="Employee")
    app_permissions = Permission.objects.filter(
        content_type__app_label__in=("inventory", "sales")
    )
    employee_codenames = {
        "view_category",
        "view_product",
        "view_stockentry",
        "add_sale",
        "view_sale",
        "add_saleitem",
        "view_saleitem",
    }
    owner.permissions.set(app_permissions)
    employee.permissions.set(app_permissions.filter(codename__in=employee_codenames))


post_migrate.connect(
    configure_inventory_roles,
    dispatch_uid="inventory.configure_inventory_roles",
)
