from rest_framework.response import Response
from rest_framework import status
from .constants import (
    RESPONSE_TYPE_SUCCESS,
    RESPONSE_TYPE_ERROR,
    RESPONSE_TYPE_VALIDATION_ERROR,
    RESPONSE_TYPE_NOT_FOUND,
    RESPONSE_TYPE_SERVER_ERROR,
)


class ApiResponse:
    """Standardized API response builder — every view returns through this,
    so every endpoint in the project produces the exact same JSON envelope."""

    @staticmethod
    def core_response(
        success: bool,
        message: str = "",
        data=None,
        errors=None,
        status_code: int = status.HTTP_200_OK,
        response_type: str = RESPONSE_TYPE_SUCCESS,
        code=None,
        **kwargs,
    ) -> Response:
        body = {"success": success, "type": response_type, "message": message}

        if data is not None:
            body["data"] = data
        if errors is not None:
            body["errors"] = errors
        if code is not None:
            body["code"] = code

        body.update(kwargs)  # e.g. pagination fields later: total, page, has_next
        return Response(body, status=status_code)

    # ── Success ──────────────────────────────────────────────

    @staticmethod
    def success(data=None, message="Success", status_code=status.HTTP_200_OK, **kwargs):
        return ApiResponse.core_response(
            success=True, message=message, data=data,
            status_code=status_code, response_type=RESPONSE_TYPE_SUCCESS, **kwargs,
        )

    @staticmethod
    def created(data=None, message="Created successfully"):
        return ApiResponse.core_response(
            success=True, message=message, data=data,
            status_code=status.HTTP_201_CREATED, response_type=RESPONSE_TYPE_SUCCESS,
        )

    # ── Error ────────────────────────────────────────────────

    @staticmethod
    def error(message="An error occurred", status_code=status.HTTP_400_BAD_REQUEST,
              errors=None, code=None, **kwargs):
        return ApiResponse.core_response(
            success=False, message=message, errors=errors,
            status_code=status_code, response_type=RESPONSE_TYPE_ERROR, code=code, **kwargs,
        )

    @staticmethod
    def validation_error(errors=None, message="Validation failed"):
        return ApiResponse.core_response(
            success=False, message=message, errors=errors,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            response_type=RESPONSE_TYPE_VALIDATION_ERROR,
        )

    @staticmethod
    def not_found(message="Resource not found"):
        return ApiResponse.core_response(
            success=False, message=message,
            status_code=status.HTTP_404_NOT_FOUND, response_type=RESPONSE_TYPE_NOT_FOUND,
        )


    # @staticmethod
    # def forbidden(message="Forbidden"):
    #     return ApiResponse.core_response(
    #         success=False, message=message,
    #         status_code=status.HTTP_403_FORBIDDEN, response_type=RESPONSE_TYPE_FORBIDDEN,
    #     )

    # @staticmethod
    # def throttled(message="Too many requests. Please slow down."):
    #     return ApiResponse.core_response(
    #         success=False, message=message,
    #         status_code=status.HTTP_429_TOO_MANY_REQUESTS, response_type=RESPONSE_TYPE_THROTTLED,
    #     )

    @staticmethod
    def server_error(message="Internal server error"):
        return ApiResponse.core_response(
            success=False, message=message,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, response_type=RESPONSE_TYPE_SERVER_ERROR,
        )