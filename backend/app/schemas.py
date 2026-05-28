from datetime import datetime
from typing import Optional, List, Dict
from pydantic import BaseModel, ConfigDict

# --- User & Auth Schemas ---
class UserBase(BaseModel):
    email: str

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class Token(BaseModel):
    token_type: str = "bearer"

class TokenData(BaseModel):
    email: Optional[str] = None


# --- Problem & Tag Schemas ---
class ProblemTagBase(BaseModel):
    tag_name: str
    
    model_config = ConfigDict(from_attributes=True)


class ProblemBase(BaseModel):
    id: int
    lc_id: Optional[int] = None
    slug: str
    title: str
    difficulty: str
    is_premium: bool

    model_config = ConfigDict(from_attributes=True)


class ProblemResponse(ProblemBase):
    tags: List[str] = []
    solved: bool = False


class ProblemListResponse(BaseModel):
    problems: List[ProblemResponse]
    total: int
    offset: int
    limit: int


# --- Company Problem Mappings ---
class CompanyProblemResponse(ProblemResponse):
    frequency_pct: float
    time_window: str


class CompanyProblemsListResponse(BaseModel):
    company: str
    problems: List[CompanyProblemResponse]
    total: int
    offset: int
    limit: int


class CompanySummary(BaseModel):
    name: str
    problem_count: int


# --- Dashboard Stats ---
class DifficultyStat(BaseModel):
    solved: int
    total: int

class StatsResponse(BaseModel):
    total_problems: int
    solved_count: int
    solve_rate_pct: float
    by_difficulty: Dict[str, DifficultyStat]
