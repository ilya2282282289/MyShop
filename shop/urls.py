from django.urls import path, re_path

from .views import (
    feedback,
    product_detail,
    product_list,
    supplier_dashboard,
    supplier_product_create,
    supplier_product_delete,
    supplier_product_edit,
    supplier_product_toggle,
)

app_name = "shop"

urlpatterns = [
    path("", product_list, name="product_list"),
    path("catalog/", product_list, name="catalog"),
    path("feedback/", feedback, name="feedback"),
    path("supplier/products/", supplier_dashboard, name="supplier_dashboard"),
    path("supplier/products/add/", supplier_product_create, name="supplier_product_add"),
    path("supplier/products/<int:product_id>/edit/", supplier_product_edit, name="supplier_product_edit"),
    path("supplier/products/<int:product_id>/toggle/", supplier_product_toggle, name="supplier_product_toggle"),
    path("supplier/products/<int:product_id>/delete/", supplier_product_delete, name="supplier_product_delete"),
    re_path(r"^catalog/(?P<category_slug>[-\w]+)/$", product_list, name="product_list_by_category"),
    re_path(r"^product/(?P<id>\d+)/(?P<slug>[-\w]+)/$", product_detail, name="product_detail"),
]
