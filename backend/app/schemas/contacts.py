from pydantic import BaseModel, ConfigDict, Field


class ContactCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    contact_name: str = Field(min_length=2, max_length=100, alias="name")
    phone_number: str = Field(min_length=7, max_length=30, alias="phone")
    relationship: str = Field(default="", max_length=50)
    is_primary: bool = False


class ContactResponse(ContactCreate):
    id: str
