from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class LoanCreate(BaseModel):
    item_name: str = Field(..., min_length=2, max_length=80)
    borrower_email: EmailStr
    days: int  = Field(..., ge=1, le=30)
    notes: str | None = Field(default=None, max_length=200)

    @field_validator("item_name")
    @classmethod
    def normalize_name(cls, value: str):
        new_value = value.strip()

        if not new_value:
            raise ValueError("Campo vacío.")
        if len(new_value) < 2:
            raise ValueError("Debe ingresar al menos dos caracteres validos (letras, números, etc.)")
        return new_value

class LoanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_name: str
    borrower_email: EmailStr
    days: int
    notes: str | None
    status: str
    created_at: datetime