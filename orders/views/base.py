from abc import ABC, abstractmethod
from rest_framework.views import APIView


class BaseAPIView(APIView, ABC):
    """
    Every view inherits from this. Forces subclasses to declare their
    serializer explicitly (fails fast at class-definition time if forgotten),
    and gives us one place to add cross-cutting view behavior later
    (e.g. common queryset filtering, request logging) without touching
    every individual view.
    """

    @abstractmethod
    def get_serializer_class(self):
        raise NotImplementedError