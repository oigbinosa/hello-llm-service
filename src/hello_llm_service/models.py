from datetime import date

from pydantic import BaseModel, Field


class ExtractRequest(BaseModel):
    email_text: str = Field(min_length=1)


class LineItem(BaseModel):
    description: str = Field(
        description="What is being ordered, including model numbers"
    )
    quantity: int = Field(ge=1, description="Number of units")


class PurchaseRequest(BaseModel):
    vendor: str = Field(description="Company supplying the items")
    items: list[LineItem] = Field(min_length=1)
    needed_by: date | None = Field(
        default=None,
        description="Deadline or delivery date (YYYY-MM-DD); null if none is stated",
    )
    confidence: float = Field(
        ge=0, le=1, description="How confident you are in this extraction, from 0 to 1"
    )
