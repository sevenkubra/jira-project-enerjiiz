from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.user import UserRole


class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)
    role: UserRole

    @field_validator("password")
    @classmethod
    def password_byte_limit(cls, value: str) -> str:
        # bcrypt en fazla 72 bayt kabul eder (Türkçe harfler 2 bayt sayılır).
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Şifre çok uzun (en fazla 72 bayt).")
        return value


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    full_name: str
    email: EmailStr
    role: UserRole
    created_at: datetime
