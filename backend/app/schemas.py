import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field

# ----------------------------------------------------
# Shared Config
# ----------------------------------------------------
class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

# ----------------------------------------------------
# User Schemas
# ----------------------------------------------------
class UserBase(BaseSchema):
    email: str

class UserCreate(UserBase):
    password: str = Field(..., min_length=6)
    role: str = Field("editor", pattern="^(admin|editor)$")

class UserResponse(UserBase):
    id: int
    role: str
    created_at: datetime.datetime

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class LoginRequest(BaseModel):
    email: str
    password: str

# ----------------------------------------------------
# Artwork Schemas
# ----------------------------------------------------
class ArtworkBase(BaseSchema):
    type: str = Field(..., pattern="^(poster|banner|thumbnail)$")
    filepath: str

class ArtworkResponse(ArtworkBase):
    id: int
    episode_id: int
    width: Optional[int] = None
    height: Optional[int] = None
    file_size_kb: Optional[float] = None
    created_at: datetime.datetime

# ----------------------------------------------------
# Episode Schemas
# ----------------------------------------------------
class EpisodeBase(BaseSchema):
    title: str
    episode_number: int = Field(..., ge=1)
    content_group: str
    language: str
    duration: Optional[int] = Field(None, ge=0) # duration in seconds
    status: str = Field("draft", pattern="^(draft|published)$")

class EpisodeCreate(EpisodeBase):
    pass

class EpisodeUpdate(BaseSchema):
    title: Optional[str] = None
    episode_number: Optional[int] = None
    content_group: Optional[str] = None
    language: Optional[str] = None
    duration: Optional[int] = None
    status: Optional[str] = Field(None, pattern="^(draft|published)$")

class EpisodeResponse(EpisodeBase):
    id: int
    season_id: int
    artworks: List[ArtworkResponse] = []
    created_at: datetime.datetime
    updated_at: datetime.datetime

# ----------------------------------------------------
# Season Schemas
# ----------------------------------------------------
class SeasonBase(BaseSchema):
    season_number: int = Field(..., ge=0)
    title: str

class SeasonCreate(SeasonBase):
    pass

class SeasonUpdate(BaseSchema):
    season_number: Optional[int] = None
    title: Optional[str] = None

class SeasonResponse(SeasonBase):
    id: int
    show_id: int
    episodes: List[EpisodeResponse] = []
    created_at: datetime.datetime
    updated_at: datetime.datetime

# ----------------------------------------------------
# Show Schemas
# ----------------------------------------------------
class ShowBase(BaseSchema):
    title: str
    synopsis: str
    section: Optional[str] = None
    category: Optional[str] = None
    status: str = Field("draft", pattern="^(draft|published)$")

class ShowCreate(ShowBase):
    pass

class ShowUpdate(BaseSchema):
    title: Optional[str] = None
    synopsis: Optional[str] = None
    section: Optional[str] = None
    category: Optional[str] = None
    status: Optional[str] = Field(None, pattern="^(draft|published)$")

class ShowResponse(ShowBase):
    id: int
    seasons: List[SeasonResponse] = []
    created_at: datetime.datetime
    updated_at: datetime.datetime

# ----------------------------------------------------
# PublishRun & Validation Schemas
# ----------------------------------------------------
class PublishRunResponse(BaseSchema):
    id: int
    published_by_id: Optional[int]
    timestamp: datetime.datetime
    status: str
    error_message: Optional[str]

class ValidationErrorItem(BaseModel):
    entity: str          # "show", "season", "episode", "artwork"
    entity_id: int
    field: str
    message: str
    action: str

class ValidationReportResponse(BaseModel):
    can_publish: bool
    errors: List[ValidationErrorItem]
