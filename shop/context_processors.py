from django.contrib.staticfiles import finders
from django.templatetags.static import static

from .models import Category


EXTERNAL_CATEGORY_ICONS = {
    'electronics': 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/icons/cpu.svg',
    'elektronika': 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/icons/cpu.svg',
    'accessories': 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/icons/watch.svg',
    'home': 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/icons/house.svg',
    'dom-i-kuhnya': 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/icons/house.svg',
    'noutbuki': 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/icons/laptop.svg',
    'telefony': 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/icons/phone.svg',
    'kompyutry': 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/icons/pc-display-horizontal.svg',
    'sports': 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/icons/activity.svg',
    'sport': 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/icons/activity.svg',
    'books': 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/icons/book.svg',
    'knigi': 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/icons/book.svg',
    'auto': 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/icons/car-front.svg',
    'gaming': 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/icons/controller.svg',
    'office': 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/icons/briefcase.svg',
    'odezhda': 'https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.5/icons/bag.svg',
}

POPULAR_SLUGS = ['noutbuki', 'office', 'electronics']
POPULAR_CATEGORY_BACKGROUNDS = {
    'noutbuki': 'linear-gradient(135deg, #dbeafe, #eff6ff)',
    'office': 'linear-gradient(135deg, #dcfce7, #f0fdf4)',
    'electronics': 'linear-gradient(135deg, #ede9fe, #f5f3ff)',
    'elektronika': 'linear-gradient(135deg, #ede9fe, #f5f3ff)',
}


def _get_category_icon(slug):
    for extension in ('svg', 'png', 'jpg', 'jpeg', 'webp'):
        relative_path = f'shop/img/categories/{slug}.{extension}'
        if finders.find(relative_path):
            return static(relative_path)
    return EXTERNAL_CATEGORY_ICONS.get(slug)


def categories(request):
    cats = Category.objects.all().order_by('name')
    category_menu = []

    for category in cats:
        icon = _get_category_icon(category.slug)
        category_menu.append(
            {
                'name': category.name,
                'slug': category.slug,
                'url': category.get_absolute_url(),
                'icon': icon,
                'background': POPULAR_CATEGORY_BACKGROUNDS.get(
                    category.slug,
                    'linear-gradient(135deg, #e2e8f0, #f8fafc)',
                ),
            }
        )

    popular_categories = [
        category for category in category_menu if category['slug'] in POPULAR_SLUGS
    ]

    return {
        'categories': cats,
        'category_icons': EXTERNAL_CATEGORY_ICONS,
        'category_menu': category_menu,
        'popular_categories': popular_categories,
    }
