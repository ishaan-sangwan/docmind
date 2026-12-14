from typing import Annotated

import jwt
from fastapi import Depends, Header, HTTPException

from docmind.config.settings import Settings, settings

from .base import AuthService
from .models import AuthUser


class NoBearerToken(Exception):
    pass


class JWTService(AuthService):
    def __init__(self, app_settings: Settings):
        self._settings = settings

    def authenticate_bearer(self, authorization: str) -> AuthUser:
        try:
            if not authorization.startswith("Bearer "):
                raise NoBearerToken

            token = authorization.split(" ")[1]
            decoded_json = jwt.decode(
                token, self._settings.JWT_SECRET, algorithms=["HS256"]
            )
            user = AuthUser.model_validate(decoded_json)
            return user
        except NoBearerToken as e:
            msg = "bearer token not found"
            raise HTTPException(status_code=401, detail=msg) from e


def get_user(authorization: Annotated[str, Header(...)]):
    service = JWTService(settings)
    return service.authenticate_bearer(authorization)


UserDeps = Annotated[AuthUser, Depends(get_user)]
