from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from myshop.cart.cart import Cart
from myshop.cart.form import CartAddProductForm

from .forms import FeedbackForm
from .models import Category, Product


def _apply_cart_quantities(products, cart):
    for product in products:
        product.stock = cart.get_product_quantity(product)
    return products


def product_list(request, category_slug=None):
    cart = Cart(request)
    categories = Category.objects.all().order_by("name")
    products = Product.objects.filter(available=True).select_related("category")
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
            ("name", "А-Я"),
            ("-name", "Я-А"),
            ("price", "Цена: ниже"),
            ("-price", "Цена: выше"),
        ],
    }
    return render(request, "shop/product/catalog.html", context)


def product_detail(request, id, slug):
    cart = Cart(request)
    product = get_object_or_404(
        Product.objects.select_related("category"),
        id=id,
        slug=slug,
        available=True,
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


def feedback(request):
    if request.method == "POST":
        form = FeedbackForm(request.POST)
        if form.is_valid():
            cleaned = form.cleaned_data
            recipient = getattr(settings, "FEEDBACK_EMAIL", settings.DEFAULT_FROM_EMAIL)
            body = (
                f"Имя: {cleaned['name']}\n"
                f"Email: {cleaned['email']}\n"
                f"Тема: {cleaned['subject']}\n\n"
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
                error_message = "Не удалось отправить письмо. Проверьте почтовые настройки в settings.py."
                if settings.DEBUG:
                    error_message = f"{error_message} Ошибка: {exc}"
                messages.error(request, error_message)
            else:
                messages.success(
                    request,
                    "Сообщение отправлено. Спасибо за обратную связь.",
                )
                return redirect("shop:feedback")
    else:
        form = FeedbackForm()

    return render(request, "shop/feedback.html", {"form": form})
