from rest_framework import serializers

from .models import CarouselBanner, EventSaleBanner, InstagramPost


class InstagramPostSerializer(serializers.ModelSerializer):
    saved_video = serializers.SerializerMethodField(read_only=True)

    def get_saved_video(self, obj: InstagramPost) -> str | None:
        if obj.video:
            request = self.context.get("request")
            return request.build_absolute_uri(obj.video.url) if request else obj.video.url
        return None

    class Meta:
        model = InstagramPost
        fields = ("id", "likes", "comments", "caption", "media_type", "permalink", "timestamp", "saved_video", "postimage")




class CarouselBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = CarouselBanner
        fields = "__all__"
        read_only_fields = ("id", "created_at")

    def validate(self, attrs: dict[str, object]) -> dict[str, object]:
        starts_at = attrs.get("starts_at", getattr(self.instance, "starts_at", None))
        ends_at = attrs.get("ends_at", getattr(self.instance, "ends_at", None))
        if starts_at and ends_at and starts_at >= ends_at:
            raise serializers.ValidationError(
                {"ends_at": "End time must be after start time."}
            )
        return attrs


class EventSaleBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventSaleBanner
        fields = (
            "id",
            "title",
            "imageUrl",
            "url",
            "altText",
            "description",
            "starts_at",
            "ends_at",
        )
        read_only_fields = ("id",)
