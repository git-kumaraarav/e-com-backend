from django.contrib import admin

from .models import CarouselBanner, EventSaleBanner, InstagramPost

admin.site.register((InstagramPost, CarouselBanner, EventSaleBanner))
