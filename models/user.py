from dataclasses import dataclass

@dataclass(frozen=True)
class User:
    id: int
    name: str
    email: str
    role: str
    nickname: str = ""
    bio: str = ""
    auth_version: int = 0
