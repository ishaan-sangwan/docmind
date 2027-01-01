from fastapi import APIRouter, HTTPException

from docmind.app.deps import UserDeps
from docmind.db.services.users import EmailTaken
from docmind.utils.models import User

from .models import CreateUser, ResponseUser

router = APIRouter(
    prefix="/users",
    tags=[
        "users",
    ],
)


@router.get(
    "/",
)
async def get_users(user_service: UserDeps):
    users = await user_service.list_users()
    return users


@router.post("/", description="create user")
async def create_users(user: CreateUser, user_service: UserDeps):
    user_data = User(**user.model_dump())
    try:
        created_user = await user_service.create_user(user_data)
    except EmailTaken as e:
        raise HTTPException(status_code=409, detail="email already registered") from e
    return created_user


@router.get("/{id}", response_model=ResponseUser)
async def get_user(id: str, user_service: UserDeps) -> ResponseUser | None:
    user = await user_service.get_user(id)
    if user:
        return ResponseUser(name=user.name, email=user.email, id=user.id)
    else:
        return None


@router.delete("/{id}")
async def delete_user(id: str, user_service: UserDeps):
    await user_service.delete_user(id)
