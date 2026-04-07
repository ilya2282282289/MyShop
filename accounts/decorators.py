from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

from .models import Profile


def supplier_required(view_func):
    @login_required
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        profile = Profile.objects.filter(user=request.user, is_supplier=True).first()
        if profile is None:
            messages.error(request, "Only suppliers can access this section.")
            return redirect("accounts:profile")
        request.supplier_profile = profile
        return view_func(request, *args, **kwargs)

    return wrapped
