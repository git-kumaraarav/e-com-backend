import razorpay.errors
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response

from core.utils.api_responses import error_response
from core.utils.razorpay_client import client
from store.models import Order
from store.serializers import OrderDetailSerializer, PaymentVerificationSerializer


def verify_payment(request):
    serializer = PaymentVerificationSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    # 1. Fetch the order from YOUR database using the razorpay_order_id
    order = get_object_or_404(Order, id=data["order_id"], user=request.user)

    # Prevent duplicate processing if already marked paid
    if order.is_paid:
        return Response(
            {
                "message": "Payment already verified.",
                "order": OrderDetailSerializer(order).data,
            },
            status=status.HTTP_200_OK,
        )

    if not order.remote_order_id:
        return error_response(
            "Order does not have an associated Razorpay order ID.",
            code="payment_order_missing",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    # 2. Verify the HMAC-SHA256 signature using your DB's razorpay_order_id
    params_dict = {
        "razorpay_order_id": order.remote_order_id,
        "razorpay_payment_id": data["razorpay_payment_id"],
        "razorpay_signature": data["razorpay_signature"],
    }

    try:
        client.utility.verify_payment_signature(params_dict)
    except razorpay.errors.SignatureVerificationError:
        return error_response(
            "Payment signature verification failed.",
            code="invalid_payment_signature",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    # 3. Signature is valid — mark order as paid and save payment details
    order.remote_payment_id = data["razorpay_payment_id"]
    order.remote_payment_signature = data["razorpay_signature"]
    order.is_paid = True
    order.save(
        update_fields=["remote_payment_id", "remote_payment_signature", "is_paid"]
    )

    return Response(
        {
            "message": "Payment verified successfully.",
            "order": OrderDetailSerializer(order).data,
        },
        status=status.HTTP_200_OK,
    )