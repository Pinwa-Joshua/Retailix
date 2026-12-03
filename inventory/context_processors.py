def role_context(request):
    user = request.user
    return {
        "is_owner": user.is_authenticated
        and (user.is_superuser or user.groups.filter(name="Owner").exists())
    }
