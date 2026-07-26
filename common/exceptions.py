from rest_framework import status


class AppException(Exception):
    """
    Base exception for all business-logic errors in this project.
    Raise this (or a subclass) anywhere in views/services when a request
    is well-formed but violates a business rule — e.g. trying to process
    an order that's already CONFIRMED. DRF's built-in exceptions are for
    request-shape problems (bad auth, missing permissions); this is for
    domain-rule problems.
    """

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "An application error occurred."

    def __init__(self, detail: str = None, status_code: int = None):
        self.detail = detail or self.default_detail
        if status_code is not None:
            self.status_code = status_code
        super().__init__(self.detail)


class OrderNotProcessableError(AppException):
    """Raised when trying to act on an order that's in the wrong state."""
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Order is not in a processable state."