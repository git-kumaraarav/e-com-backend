from collections.abc import Mapping
from typing import Any

from drf_spectacular.openapi import AutoSchema
from drf_spectacular.plumbing import ComponentRegistry
from rest_framework import serializers
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler


class ApiErrorSerializer(serializers.Serializer):
    detail = serializers.CharField()
    code = serializers.CharField()
    errors = serializers.DictField(child=serializers.JSONField())


class ApiErrorAutoSchema(AutoSchema):
    def get_operation(
        self,
        path: str,
        path_regex: str,
        path_prefix: str,
        method: str,
        registry: ComponentRegistry,
    ) -> dict[str, Any] | None:
        operation = super().get_operation(
            path, path_regex, path_prefix, method, registry
        )
        if operation is None:
            return None

        error_component = self.resolve_serializer(
            ApiErrorSerializer, direction="response"
        )
        operation["responses"].setdefault(
            "default",
            {
                "description": "Standard API error response.",
                "content": {"application/json": {"schema": error_component.ref}},
            },
        )
        return operation


def error_response(detail: str, *, code: str, status_code: int) -> Response:
    return Response(
        {"detail": detail, "code": code, "errors": {}},
        status=status_code,
    )


def api_exception_handler(exc: Exception, context: dict) -> Response | None:
    response = drf_exception_handler(exc, context)
    if response is None:
        return None

    detail = getattr(exc, "detail", "Request failed.")
    errors = {}
    if isinstance(exc, ValidationError):
        code = "validation_error"
        if isinstance(detail, Mapping):
            errors = detail
            detail = "Validation failed."
        elif isinstance(detail, list):
            errors = {"non_field_errors": detail}
            detail = "Validation failed."
        else:
            detail = str(detail)
    elif isinstance(exc, APIException):
        code = str(exc.default_code)
        if isinstance(detail, Mapping):
            errors = {key: value for key, value in detail.items() if key != "detail"}
            detail = detail.get("detail", "Request failed.")
        else:
            detail = str(detail)
    else:
        code = "error"
        detail = str(detail)

    return Response(
        {
            "detail": str(detail),
            "code": code,
            "errors": errors,
        },
        status=response.status_code,
        headers=response.headers,
    )
