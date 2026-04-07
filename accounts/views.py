from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from myshop.cart.cart import Cart

from .forms import (
    ProfileForm,
    StyledAuthenticationForm,
    SupplierRegistrationForm,
    UserRegistrationForm,
)
from .models import Profile


def _register_user(request, form_class, template_name, success_message):
    if request.user.is_authenticated:
        return redirect("accounts:profile")

    if request.method == "POST":
        form = form_class(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            Cart(request).merge_session_cart()
            messages.success(request, success_message)
            return redirect("accounts:profile")
    else:
        form = form_class()

    return render(request, template_name, {"form": form})


def register(request):
    return _register_user(
        request,
        UserRegistrationForm,
        "accounts/register.html",
        "Аккаунт успешно создан.",
    )


def supplier_register(request):
    return _register_user(
        request,
        SupplierRegistrationForm,
        "accounts/register_supplier.html",
        "Аккаунт поставщика успешно создан.",
    )


def login_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:profile")

    if request.method == "POST":
        form = StyledAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            Cart(request).merge_session_cart()
            messages.success(request, "Вы вошли в аккаунт.")
            next_url = request.POST.get("next") or request.GET.get("next")
            if next_url:
                return redirect(next_url)
            return redirect("accounts:profile")
    else:
        form = StyledAuthenticationForm(request)

    return render(
        request,
        "accounts/login.html",
        {
            "form": form,
            "next": request.GET.get("next", ""),
        },
    )


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, "Вы вышли из аккаунта.")
    return redirect("shop:product_list")


@login_required
def profile(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = ProfileForm(request.POST, instance=profile, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Профиль обновлен.")
            return redirect("accounts:profile")
    else:
        form = ProfileForm(instance=profile, user=request.user)

    orders = request.user.orders.prefetch_related("items__product").order_by("-created")[:5]
    return render(
        request,
        "accounts/profile.html",
        {
            "form": form,
            "recent_orders": orders,
            "profile_obj": profile,
        },
    )
