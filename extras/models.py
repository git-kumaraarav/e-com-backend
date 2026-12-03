from django.db import models


class InstagramPost(models.Model):
    insta_id = models.CharField(max_length=255, unique=True)
    caption = models.TextField(blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    media_type = models.CharField(max_length=50)
    media_url = models.URLField(max_length=1000, blank=True, null=True)
    video = models.FileField(upload_to="instagram_media/", blank=True, null=True)
    thumbnail_url = models.URLField(max_length=1000, blank=True, null=True)
    permalink = models.URLField(max_length=1000)
    timestamp = models.DateTimeField()
    likes = models.PositiveBigIntegerField(default=0)
    comments = models.PositiveBigIntegerField(default=0)

    def __str__(self) -> str:
        return f"Instagram post {self.insta_id}"


class EventSaleBanner(models.Model):
    title = models.CharField(max_length=200)
    altText = models.CharField(max_length=300, blank=True)
    imageUrl = models.ImageField(upload_to="event_banners/")
    url = models.URLField(blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-starts_at",)

    def __str__(self) -> str:
        return self.title


class CarouselBanner(models.Model):
    title = models.CharField(max_length=200)
    altText = models.CharField(max_length=300, blank=True)
    imageUrl = models.ImageField(upload_to="banners/")
    url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-starts_at",)

    def __str__(self) -> str:
        return self.title
