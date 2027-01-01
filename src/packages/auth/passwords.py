import asyncio
from functools import lru_cache

import bcrypt

# bcrypt rejects anything longer.
MAX_PASSWORD_BYTES = 72


def _hash(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


@lru_cache(maxsize=1)
def _dummy_hash() -> str:
    return _hash("dummy")


def _verify(password: str, hashed: str | None) -> bool:
    try:
        # With no user, check a dummy hash so timing doesn't reveal who has an account.
        matches = bcrypt.checkpw(password.encode(), (hashed or _dummy_hash()).encode())
    except ValueError:
        # The password is too long, or the stored value isn't a bcrypt hash.
        return False
    return matches and hashed is not None


# bcrypt is deliberately slow, so both run in a thread to keep the event loop free.
async def hash_password(password: str) -> str:
    return await asyncio.to_thread(_hash, password)


async def verify_password(password: str, hashed: str | None) -> bool:
    return await asyncio.to_thread(_verify, password, hashed)
