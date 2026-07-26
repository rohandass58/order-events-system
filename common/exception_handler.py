from rest_framework.views import exception_handler as drf_exception_handler
from rest_framework.exceptions import ValidationError, NotFound

from common.exceptions import AppException
from common.response import ApiResponse


def custom_exception_handler(exc, context):
    """
    Registered globally via REST_FRAMEWORK['EXCEPTION_HANDLER'] in settings.
    DRF calls this automatically whenever a view raises an exception —
    meaning individual views never need try/except for these cases.
    We just raise the right exception type and this converts it into
    our standard ApiResponse envelope.
    """
    response = drf_exception_handler(exc, context)

    if isinstance(exc, AppException):
        return ApiResponse.error(message=exc.detail, status_code=exc.status_code)

    if isinstance(exc, ValidationError):
        errors = exc.detail
        if isinstance(errors, dict):
            first_key = next(iter(errors.keys()))
            first_error = errors[first_key]
            errors = first_error[0] if isinstance(first_error, list) else first_error
        elif isinstance(errors, list):
            errors = errors[0] if errors else "Validation failed"
        return ApiResponse.validation_error(errors=errors, message=str(errors))

    if isinstance(exc, NotFound):
        return ApiResponse.not_found(message=str(exc.detail))

    if response is not None:
        detail = response.data.get("detail", str(response.data))
        status_code = response.status_code
        if status_code >= 500:
            return ApiResponse.server_error(message="Internal server error")
        return ApiResponse.error(message=str(detail), status_code=status_code)

    # exc wasn't handled by DRF at all (e.g. a raw Python exception like
    # KeyError leaking out of a view) — this is DRF's signal to fall back
    # to Django's default 500 handling. We return None here on purpose;
    # returning a fake success-shaped response for a truly unexpected
    # crash would hide bugs instead of surfacing them.
    return None