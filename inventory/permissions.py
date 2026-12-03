from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def owner_required(view_func):
    @login_required
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not (request.user.is_superuser or request.user.groups.filter(name="Owner").exists()):
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapped
