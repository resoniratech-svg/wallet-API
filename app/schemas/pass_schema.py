from pydantic import BaseModel, Field


class LaundryPass(BaseModel):
    customer_name: str = Field(...)

    package_name: str = Field(...)

    package_id: str = Field(...)

    remaining_balance: str = Field(...)

    expiry_date: str = Field(...)

    qr_data: str = Field(...)
