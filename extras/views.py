from django.core.exceptions import ImproperlyConfigured
from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from core.utils.api_responses import error_response
from store.permissions import IsAdminOrReadOnly

from .models import CarouselBanner, EventSaleBanner, InstagramPost
from .serializers import (
    CarouselBannerSerializer,
    EventSaleBannerSerializer,
    InstagramPostSerializer,
)
from .services.instagram import InstagramAPIError, fetch_instagram_posts


class InstagramFeedSyncView(APIView):
    permission_classes = (permissions.IsAdminUser,)

    @extend_schema(
        request=None,
        responses={
            200: inline_serializer(
                name="InstagramFeedSyncResponse",
                fields={
                    "message": serializers.CharField(),
                    "saved_count": serializers.IntegerField(),
                    "items": serializers.ListField(
                        child=InstagramPostSerializer(), read_only=True
                    )
                },
            )
        },
    )
    def post(self, request):
        try:
            saved_count, items = fetch_instagram_posts()
        except ImproperlyConfigured as exc:
            return error_response(
                str(exc),
                code="service_unavailable",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except InstagramAPIError as exc:
            return error_response(
                str(exc),
                code="upstream_error",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(
            {
                "message": "Instagram feed synchronized.",
                "saved_count": saved_count,
                "items": items,
            },
            status=status.HTTP_200_OK,
        )


class InstagramFeedViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = (permissions.AllowAny,)
    serializer_class = InstagramPostSerializer

    def get_queryset(self) -> QuerySet[InstagramPost]:  # type: ignore
        queryset = InstagramPost.objects.order_by("-timestamp")
        return queryset[:9] if self.action == "list" else queryset


class CarouselBannerViewSet(viewsets.ModelViewSet):
    serializer_class = CarouselBannerSerializer
    permission_classes = (IsAdminOrReadOnly,)

    def get_queryset(self) -> QuerySet[CarouselBanner]:  # type: ignore
        queryset = CarouselBanner.objects.all()
        if not self.request.user.is_staff:
            queryset = queryset.filter(is_active=True)
        return queryset


class EventSaleBannerViewSet(viewsets.ModelViewSet):
    serializer_class = EventSaleBannerSerializer
    permission_classes = (IsAdminOrReadOnly,)

    def get_queryset(self) -> QuerySet[EventSaleBanner]:  # type: ignore
        queryset = EventSaleBanner.objects.all()
        if not self.request.user.is_staff:
            queryset = queryset.filter(is_active=True)
        return queryset
