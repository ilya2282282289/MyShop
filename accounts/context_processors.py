from .models import Profile


def user_roles(request):
    is_supplier_account = False
    if request.user.is_authenticated:
        is_supplier_account = Profile.objects.filter(
            user=request.user,
            is_supplier=True,
        ).exists()
    return {"is_supplier_account": is_supplier_account}
