from django.db.models import Q, QuerySet
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import generics, permissions, serializers, viewsets
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.utils.payment_verification import verify_payment

from .models import (
    Cart,
    Order,
    Product,
    SizeVariant,
    WishList,
)
from .pagination import CursorPaginationExt
from .permissions import (
    IsAdminOrReadOnly,
)
from .serializers import (
    CartSerializer,
    CheckoutSerializer,
    OrderDetailSerializer,
    PaymentVerificationSerializer,
    ProductSerializer,
    SizeVariantSerializer,
    WishListSerializer,
)


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = (IsAdminOrReadOnly,)
    lookup_field = "slug"
    pagination_class = CursorPaginationExt

    def get_queryset(self) -> QuerySet[Product]:  # type: ignore
        queryset = Product.objects.all()
        if not self.request.user.is_staff:
            queryset = queryset.filter(is_active=True).prefetch_related("size_variants", "images")
        return queryset


class CartViewSet(viewsets.ModelViewSet):
    pagination_class = CursorPaginationExt
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = CartSerializer
    ordering = "pk"

    def get_queryset(self) -> QuerySet[Cart]:  # type: ignore
        if getattr(self, "swagger_fake_view", False):
            return Cart.objects.none()
        return Cart.objects.filter(user=self.request.user).prefetch_related("items")


class WishListViewset(viewsets.ModelViewSet):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = WishListSerializer
    pagination_class = CursorPaginationExt
    ordering = "-added_at"

    def get_queryset(self) -> QuerySet[WishList]:  # type: ignore
        if getattr(self, "swagger_fake_view", False):
            return WishList.objects.none()
        return WishList.objects.filter(user=self.request.user).select_related("product")


class SizeVariantViewSet(viewsets.ModelViewSet):
    serializer_class = SizeVariantSerializer
    permission_classes = (IsAdminOrReadOnly,)

    def get_queryset(self) -> QuerySet[SizeVariant]:  # type: ignore
        return SizeVariant.objects.filter(product__is_active=True)



class SearchViewSet(viewsets.GenericViewSet):
    permission_classes = (permissions.AllowAny,)
    serializer_class = ProductSerializer
    pagination_class = CursorPaginationExt
    ordering = "-created_at"

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="q",
                type=str,
                required=False,
                description="Search term to match product name or description.",
            )
        ]
    )
    def list(self, request: Request) -> Response:
        query = request.query_params.get("q", "")
        products = Product.objects.filter(
            Q(name__icontains=query) | Q(description__icontains=query), is_active=True
        )
        page = self.paginate_queryset(products)
        serializer = ProductSerializer(page, many=True, context={"request": request})
        return self.get_paginated_response(serializer.data)


class NewlyLaunched(viewsets.GenericViewSet):
    permission_classes = (permissions.AllowAny,)
    serializer_class = ProductSerializer
    pagination_class = CursorPaginationExt
    ordering = "-created_at"

    def list(self, request: Request) -> Response:
        products = Product.objects.filter(is_active=True)
        page = self.paginate_queryset(products)
        serializer = ProductSerializer(page, many=True, context={"request": request})
        return self.get_paginated_response(serializer.data)


class OrderHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = CursorPaginationExt
    serializer_class = OrderDetailSerializer

    def get_queryset(self) -> QuerySet[Order]:  # type: ignore
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
        return (
            Order.objects.filter(user=self.request.user)
            .select_related("user")
            .prefetch_related("items__variant__product")
        )


class CheckoutView(generics.CreateAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = CheckoutSerializer


class VerifyPaymentAPIView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(
        request=PaymentVerificationSerializer,
        responses={
            200: inline_serializer(
                name="PaymentVerificationResponse",
                fields={
                    "message": serializers.CharField(),
                    "order": OrderDetailSerializer(),
                },
            )
        },
    )
    def post(self, request):
        return verify_payment(request)

