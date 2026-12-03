from django.contrib import admin

from .models import (
    Cart,
    Order,
    OrderItem,
    Product,
    ProductImage,
    Review,
    SizeVariant,
    WishList,
)

admin.site.register(
    (
        Product,
        Order,
        OrderItem,
        WishList,
        Cart,
        Review,
        SizeVariant,
        ProductImage,
    )
)
