"""Invoice input and output models with explicit demo calculation rules."""

from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Money = Annotated[Decimal, Field(ge=Decimal("0"), max_digits=14, decimal_places=2)]
Quantity = Annotated[Decimal, Field(gt=Decimal("0"), max_digits=12, decimal_places=3)]
CENT = Decimal("0.01")


class Party(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)
    tax_id: str | None = Field(default=None, max_length=40)
    email: str | None = Field(default=None, max_length=254)


class InvoiceLineCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    description: str = Field(min_length=1, max_length=250)
    quantity: Quantity
    unit_price: Money
    tax_amount: Money

    @field_validator("quantity", "unit_price", "tax_amount", mode="before")
    @classmethod
    def reject_float_money_inputs(cls, value: object) -> object:
        # JSON decimal values should be sent as strings to preserve base-10 intent.
        if isinstance(value, float):
            raise ValueError("Send decimal values as JSON strings, for example \"12.50\".")
        return value


class InvoiceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    reference_number: str = Field(min_length=1, max_length=80)
    seller: Party
    buyer: Party
    currency: str = Field(min_length=3, max_length=3)
    issue_date: date
    line_items: list[InvoiceLineCreate] = Field(min_length=1, max_length=200)
    total_amount: Money

    @field_validator("total_amount", mode="before")
    @classmethod
    def reject_float_total(cls, value: object) -> object:
        if isinstance(value, float):
            raise ValueError("Send decimal values as JSON strings, for example \"12.50\".")
        return value

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        normalized = value.upper()
        if not normalized.isalpha():
            raise ValueError("Currency must contain three letters.")
        return normalized

    @model_validator(mode="after")
    def verify_total(self) -> "InvoiceCreate":
        # Demo rule: round each quantity × unit price line extension to cents,
        # then add the client-provided per-line tax amounts.
        calculated = sum(
            (
                (item.quantity * item.unit_price).quantize(CENT, rounding=ROUND_HALF_UP)
                + item.tax_amount
                for item in self.line_items
            ),
            start=Decimal("0.00"),
        ).quantize(CENT, rounding=ROUND_HALF_UP)
        if self.total_amount != calculated:
            raise ValueError(f"total_amount must equal the calculated demo total ({calculated}).")
        return self


class InvoiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    reference_number: str
    seller: Party
    buyer: Party
    currency: str
    issue_date: date
    line_items: list[InvoiceLineCreate]
    total_amount: Decimal
    status: str
    processing_status: str
    created_at: datetime


class InvoiceList(BaseModel):
    items: list[InvoiceRead]
    page: int
    page_size: int
    total: int
