from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db.models import Count, DecimalField, F, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import supplier_required
from myshop.cart.cart import Cart
from myshop.cart.form import CartAddProductForm

from .forms import FeedbackForm, SupplierProductForm
from .models import Category, Product


def _apply_cart_quantities(products, cart):
    for product in products:
        product.stock = cart.get_product_quantity(product)
    return products


def product_list(request, category_slug=None):
    cart = Cart(request)
    categories = Category.objects.all().order_by("name")
    products = Product.objects.filter(available=True).select_related("category", "supplier")
    is_home = (
        request.resolver_match is not None
        and request.resolver_match.url_name == "product_list"
    )

    if is_home:
        products = products.filter(is_popular=True).order_by("name")[:6]
        products = _apply_cart_quantities(products, cart)
        context = {
            "categories": categories,
            "products": products,
        }
        return render(request, "shop/product/list.html", context)

    category = None

    if category_slug:
        category = get_object_or_404(categories, slug=category_slug)
        products = products.filter(category=category)

    query = request.GET.get("q", "").strip()
    if query:
        products = products.filter(name__icontains=query)

    popular_only = request.GET.get("popular") == "1"
    if popular_only:
        products = products.filter(is_popular=True)

    sort_map = {
        "name": "name",
        "-name": "-name",
        "price": "price",
        "-price": "-price",
    }
    sort = request.GET.get("sort", "name")
    ordering = sort_map.get(sort, "name")
    sort = sort if sort in sort_map else "name"
    products = products.order_by(ordering)

    paginator = Paginator(products, 9)
    page_obj = paginator.get_page(request.GET.get("page"))
    products = _apply_cart_quantities(page_obj.object_list, cart)

    total_pages = page_obj.paginator.num_pages
    if total_pages <= 5:
        page_numbers = range(1, total_pages + 1)
    else:
        start_page = max(page_obj.number - 2, 1)
        end_page = min(start_page + 4, total_pages)
        start_page = max(end_page - 4, 1)
        page_numbers = range(start_page, end_page + 1)

    query_params = request.GET.copy()
    query_params.pop("page", None)
    querystring = query_params.urlencode()

    context = {
        "categories": categories,
        "category": category,
        "products": page_obj.object_list,
        "page_obj": page_obj,
        "query": query,
        "sort": sort,
        "popular_only": popular_only,
        "querystring": querystring,
        "page_numbers": page_numbers,
        "sort_options": [
            ("name", "A-Z"),
            ("-name", "Z-A"),
            ("price", "Price: low first"),
            ("-price", "Price: high first"),
        ],
    }
    return render(request, "shop/product/catalog.html", context)


def product_detail(request, id, slug):
    cart = Cart(request)
    product_queryset = Product.objects.select_related("category", "supplier")
    if not (
        request.user.is_authenticated
        and Product.objects.filter(
            id=id,
            slug=slug,
            supplier=request.user,
        ).exists()
    ):
        product_queryset = product_queryset.filter(available=True)
    product = get_object_or_404(
        product_queryset,
        id=id,
        slug=slug,
    )
    product.stock = cart.get_product_quantity(product)
    cart_product_form = CartAddProductForm()
    return render(
        request,
        "shop/product/detail.html",
        {
            "product": product,
            "cart_product_form": cart_product_form,
        },
    )


@supplier_required
def supplier_dashboard(request):
    products = Product.objects.filter(supplier=request.user).select_related("category")
    product_stats = products.annotate(
        sold_quantity=Coalesce(Sum("order_items__quantity"), 0),
        revenue=Coalesce(
            Sum(
                F("order_items__quantity") * F("order_items__price"),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            ),
            Value(Decimal("0.00")),
        ),
        total_orders=Count("order_items__order", distinct=True),
    ).order_by("-sold_quantity", "name")

    totals = product_stats.aggregate(
        total_products=Count("id"),
        active_products=Count("id", filter=Q(available=True)),
        total_sold=Coalesce(Sum("sold_quantity"), 0),
        total_revenue=Coalesce(
            Sum("revenue"),
            Value(Decimal("0.00")),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        ),
    )
    totals["hidden_products"] = totals["total_products"] - totals["active_products"]

    return render(
        request,
        "shop/supplier/dashboard.html",
        {
            "products": product_stats,
            "totals": totals,
        },
    )


@supplier_required
def supplier_product_create(request):
    if request.method == "POST":
        form = SupplierProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.supplier = request.user
            product.save()
            messages.success(request, "Товар добавлен.")
            return redirect("shop:supplier_dashboard")
    else:
        form = SupplierProductForm()

    return render(
        request,
        "shop/supplier/product_form.html",
        {
            "form": form,
            "page_title": "Добавить товар",
            "submit_label": "Создать товар",
        },
    )


@supplier_required
def supplier_product_edit(request, product_id):
    product = get_object_or_404(Product, id=product_id, supplier=request.user)
    if request.method == "POST":
        form = SupplierProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, "Товар обновлен.")
            return redirect("shop:supplier_dashboard")
    else:
        form = SupplierProductForm(instance=product)

    return render(
        request,
        "shop/supplier/product_form.html",
        {
            "form": form,
            "page_title": "Редактировать товар",
            "submit_label": "Сохранить изменения",
            "product": product,
        },
    )


@supplier_required
def supplier_product_toggle(request, product_id):
    product = get_object_or_404(Product, id=product_id, supplier=request.user)
    product.available = not product.available
    product.save(update_fields=["available"])
    if product.available:
        messages.success(request, "Товар снова открыт в каталоге.")
    else:
        messages.success(request, "Товар скрыт из каталога.")
    return redirect("shop:supplier_dashboard")


@supplier_required
@require_POST
def supplier_product_delete(request, product_id):
    product = get_object_or_404(Product, id=product_id, supplier=request.user)
    product_name = product.name
    if product.order_items.exists():
        messages.error(
            request,
            "Нельзя удалить товар, по которому уже были заказы. Скройте его из каталога вместо удаления.",
        )
        return redirect("shop:supplier_dashboard")

    product.delete()
    messages.success(request, f"Товар «{product_name}» удален.")
    return redirect("shop:supplier_dashboard")


def feedback(request):
    if request.method == "POST":
        form = FeedbackForm(request.POST)
        if form.is_valid():
            cleaned = form.cleaned_data
            recipient = getattr(settings, "FEEDBACK_EMAIL", settings.DEFAULT_FROM_EMAIL)
            body = (
                f"Name: {cleaned['name']}\n"
                f"Email: {cleaned['email']}\n"
                f"Subject: {cleaned['subject']}\n\n"
                f"{cleaned['message']}"
            )
            try:
                send_mail(
                    subject=f"[MyShop] {cleaned['subject']}",
                    message=body,
                    from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
                    recipient_list=[recipient],
                    fail_silently=False,
                )
            except Exception as exc:
                error_message = "Failed to send the email. Check email settings in settings.py."
                if settings.DEBUG:
                    error_message = f"{error_message} Error: {exc}"
                messages.error(request, error_message)
            else:
                messages.success(
                    request,
                    "Message sent successfully. Thank you for the feedback.",
                )
                return redirect("shop:feedback")
    else:
        form = FeedbackForm()

    return render(request, "shop/feedback.html", {"form": form})
