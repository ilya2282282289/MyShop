from django.urls import path, re_path

from .views import feedback, product_detail, product_list

app_name = "shop"

urlpatterns = [
    path("", product_list, name="product_list"),
    path("catalog/", product_list, name="catalog"),
    path("feedback/", feedback, name="feedback"),
    re_path(r"^catalog/(?P<category_slug>[-\w]+)/$", product_list, name="product_list_by_category"),
    re_path(r"^product/(?P<id>\d+)/(?P<slug>[-\w]+)/$", product_detail, name="product_detail"),
]
