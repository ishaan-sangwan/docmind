from fastapi import APIRouter, HTTPException, status

from docmind.app.api.v1.users.models import CreateUser
from docmind.app.deps import UserDeps
from docmind.config.settings import settings
from docmind.db.services.users import EmailTaken
from docmind.utils.models import User
from packages.auth import JWTService

from .models import LoginRequest, TokenResponse

auth_router = APIRouter(prefix="/auth", tags=["auth"])


def issue_token(user: User) -> TokenResponse:
    if user.id is None:
        raise ValueError("cannot issue a token for a user without an id")
    return TokenResponse(
        access_token=JWTService(settings).create_token(user.id),
        expires_in=settings.JWT_EXPIRE_MINUTES * 60,
    )


@auth_router.post("/signup", status_code=status.HTTP_201_CREATED)
async def signup(request: CreateUser, users: UserDeps) -> TokenResponse:
    try:
        user = await users.create_user(User(**request.model_dump()))
    except EmailTaken as e:
        raise HTTPException(status_code=409, detail="email already registered") from e
    return issue_token(user)


@auth_router.post("/login")
async def login(request: LoginRequest, users: UserDeps) -> TokenResponse:
    user = await users.authenticate(request.email, request.password)
    if user is None:
        raise HTTPException(status_code=401, detail="incorrect email or password")
    return issue_token(user)
