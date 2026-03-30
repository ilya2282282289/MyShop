from django.contrib import admin

from .models import CartItem


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ["user", "product", "quantity", "updated"]
    list_filter = ["updated"]
    search_fields = ["user__username", "product__name"]

