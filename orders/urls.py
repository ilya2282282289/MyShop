from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("create/", views.order_create, name="order_create"),
    path("my/", views.order_list, name="order_list"),
    path("qr/<str:qr_token>/", views.order_qr, name="order_qr"),
    path("code/<str:qr_token>/", views.order_code_detail, name="order_code_detail"),
]
