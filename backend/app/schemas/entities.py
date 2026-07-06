from typing import Optional
from app.schemas.base import BaseSchema, UUIDSchema, TimestampSchema, SoftDeleteSchema
from app.models.entities import ProcessingStatus

class CompanyBase(BaseSchema):
    name: str
    linkedin_url: Optional[str] = None
    reputation_tier: Optional[int] = None

class CompanyCreate(CompanyBase):
    pass

class CompanyUpdate(CompanyBase):
    name: Optional[str] = None

class CompanyResponse(CompanyBase, UUIDSchema, TimestampSchema, SoftDeleteSchema):
    pass

class RawPostBase(BaseSchema):
    linkedin_post_id: str
    author_name: Optional[str] = None
    author_profile_url: Optional[str] = None
    post_text: str
    raw_html: str
    processing_status: ProcessingStatus = ProcessingStatus.PENDING

class RawPostCreate(RawPostBase):
    pass

class RawPostUpdate(RawPostBase):
    pass

class RawPostResponse(RawPostBase, UUIDSchema, TimestampSchema, SoftDeleteSchema):
    pass
