from typing import Literal

from pydantic import BaseModel, Field, EmailStr, field_validator, ConfigDict

class _EmailInput(BaseModel):
    email : EmailStr

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        if isinstance(value, str):
            return value.strip().lower()
        return value

class UserCreate(_EmailInput):
    password : str = Field(min_length=8, max_length=128)

class LoginRequest(_EmailInput):
    password : str = Field(min_length=1, max_length=128)

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id : int
    email : str
    is_active : bool

class TokenOut(BaseModel):
    access_token : str
    token_type : Literal['bearer'] = "bearer"