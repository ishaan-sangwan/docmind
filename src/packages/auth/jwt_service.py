from datetime import UTC, datetime, timedelta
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

    def create_token(self, user_id: str) -> str:
        expires = datetime.now(UTC) + timedelta(
            minutes=self._settings.JWT_EXPIRE_MINUTES
        )
        return jwt.encode(
            {"id": user_id, "exp": expires},
            self._settings.JWT_SECRET,
            algorithm="HS256",
        )

    def authenticate(self, authorization: str) -> AuthUser:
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
        except jwt.InvalidTokenError as e:
            raise HTTPException(status_code=401, detail="invalid token") from e


def get_user(authorization: Annotated[str, Header(...)]) -> AuthUser:
    service = JWTService(settings)
    return service.authenticate(authorization)


UserDeps = Annotated[AuthUser, Depends(get_user)]
