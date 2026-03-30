from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render

from accounts.models import Profile
from myshop.cart.cart import Cart

from .forms import OrderCreateForm
from .models import Order, OrderItem
from .qr import qr_png_bytes


ORDER_SESSION_KEY = "my_order_ids"


def _get_allowed_order(request, qr_token):
    order = Order.objects.filter(qr_token=qr_token).prefetch_related("items__product").first()
    if order is None:
        raise Http404("Order not found")

    if request.user.is_staff:
        return order

    if order.user_id:
        if request.user.is_authenticated and order.user_id == request.user.id:
            return order
        raise Http404("Order not found")

    order_ids = request.session.get(ORDER_SESSION_KEY, [])
    if order.id in order_ids:
        return order
    raise Http404("Order not found")


@login_required
def order_create(request):
    cart = Cart(request)

    if len(cart) == 0:
        return redirect("cart:cart_detail")

    if request.method == "POST":
        form = OrderCreateForm(request.POST, user=request.user)
        if form.is_valid():
            order = form.save(commit=False)
            order.user = request.user
            order.save()
            for item in cart:
                OrderItem.objects.create(
                    order=order,
                    product=item["product"],
                    price=item["price"],
                    quantity=item["quantity"],
                )

            profile, _ = Profile.objects.get_or_create(user=request.user)
            request.user.first_name = order.first_name
            request.user.last_name = order.last_name
            request.user.email = order.email
            request.user.save(update_fields=["first_name", "last_name", "email"])

            profile.address = order.address
            profile.postal_code = order.postal_code
            profile.city = order.city
            profile.save()

            order_ids = request.session.get(ORDER_SESSION_KEY, [])
            if order.id not in order_ids:
                order_ids.insert(0, order.id)
                request.session[ORDER_SESSION_KEY] = order_ids

            cart.clear()
            messages.success(request, "Заказ сохранен в вашем аккаунте.")
            return render(request, "orders/order/created.html", {"order": order})
    else:
        form = OrderCreateForm(user=request.user)

    return render(
        request,
        "orders/order/create.html",
        {
            "cart": cart,
            "form": form,
        },
    )


@login_required
def order_list(request):
    orders = (
        Order.objects.filter(user=request.user)
        .prefetch_related("items__product")
        .order_by("-created")
    )
    return render(
        request,
        "orders/order/list.html",
        {
            "orders": orders,
        },
    )


def order_qr(request, qr_token):
    order = _get_allowed_order(request, qr_token)
    return HttpResponse(
        qr_png_bytes(order.get_qr_payload()),
        content_type="image/png",
    )


def order_code_detail(request, qr_token):
    order = _get_allowed_order(request, qr_token)
    return render(
        request,
        "orders/order/code_detail.html",
        {
            "order": order,
        },
    )
