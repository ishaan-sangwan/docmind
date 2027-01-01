from abc import ABC, abstractmethod

from .models import AuthUser


class AuthService(ABC):
    @abstractmethod
    def authenticate(self, authorization: str) -> AuthUser: ...
