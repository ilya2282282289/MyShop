from decimal import Decimal

from django.conf import settings

from shop.models import Product

from .models import CartItem


class Cart:
    def __init__(self, request):
        self.request = request
        self.session = request.session
        self.user = request.user

        if self.user.is_authenticated:
            self.cart = None
        else:
            cart = self.session.get(settings.CART_SESSION_ID)
            if not cart:
                cart = self.session[settings.CART_SESSION_ID] = {}
            self.cart = cart

    def add(self, product, quantity=1, update_quantity=False):
        if self.user.is_authenticated:
            item, created = CartItem.objects.get_or_create(user=self.user, product=product)
            if created and not update_quantity:
                item.quantity = 0
            if update_quantity:
                item.quantity = quantity
            else:
                item.quantity += quantity
            if item.quantity <= 0:
                item.delete()
            else:
                item.save()
            return

        product_id = str(product.id)
        if product_id not in self.cart:
            self.cart[product_id] = {"quantity": 0, "price": str(product.price)}

        if update_quantity:
            self.cart[product_id]["quantity"] = quantity
        else:
            self.cart[product_id]["quantity"] += quantity

        if self.cart[product_id]["quantity"] <= 0:
            del self.cart[product_id]
        self.save()

    def save(self):
        if self.user.is_authenticated:
            return
        self.session[settings.CART_SESSION_ID] = self.cart
        self.session.modified = True

    def remove(self, product):
        if self.user.is_authenticated:
            CartItem.objects.filter(user=self.user, product=product).delete()
            return

        product_id = str(product.id)
        if product_id in self.cart:
            del self.cart[product_id]
            self.save()

    def get_product_quantity(self, product):
        if self.user.is_authenticated:
            item = CartItem.objects.filter(user=self.user, product=product).first()
            return item.quantity if item else 0

        item = self.cart.get(str(product.id))
        if item is None:
            return 0
        return item.get("quantity", 0)

    def __iter__(self):
        if self.user.is_authenticated:
            items = CartItem.objects.filter(user=self.user).select_related(
                "product", "product__category"
            )
            for item in items:
                price = Decimal(item.product.price)
                yield {
                    "product": item.product,
                    "price": price,
                    "quantity": item.quantity,
                    "total_price": price * item.quantity,
                }
            return

        product_ids = self.cart.keys()
        products = Product.objects.filter(id__in=product_ids)

        cart_copy = {}
        for key, value in self.cart.items():
            cart_copy[key] = value.copy()

        for product in products:
            cart_copy[str(product.id)]["product"] = product

        for item in cart_copy.values():
            price = Decimal(item["price"])
            item["price"] = price
            item["total_price"] = price * item["quantity"]
            yield item

    def clear(self):
        if self.user.is_authenticated:
            CartItem.objects.filter(user=self.user).delete()
            return

        self.session.pop(settings.CART_SESSION_ID, None)
        self.session.modified = True

    def __len__(self):
        if self.user.is_authenticated:
            return sum(
                item.quantity
                for item in CartItem.objects.filter(user=self.user).only("quantity")
            )
        return sum(item["quantity"] for item in self.cart.values())

    def get_total_price(self):
        if self.user.is_authenticated:
            return sum(
                Decimal(item.product.price) * item.quantity
                for item in CartItem.objects.filter(user=self.user).select_related("product")
            )
        return sum(Decimal(item["price"]) * item["quantity"] for item in self.cart.values())

    def merge_session_cart(self):
        if not self.user.is_authenticated:
            return

        session_cart = self.session.get(settings.CART_SESSION_ID, {})
        if not session_cart:
            return

        products = Product.objects.filter(id__in=session_cart.keys())
        for product in products:
            quantity = int(session_cart[str(product.id)].get("quantity", 0))
            if quantity > 0:
                self.add(product=product, quantity=quantity)

        self.session.pop(settings.CART_SESSION_ID, None)
        self.session.modified = True
