from typing import Optional, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app import schemas, crud, auth

router = APIRouter(prefix="/api/companies", tags=["Companies"])

@router.get("", response_model=List[schemas.CompanySummary])
def list_companies(db: Session = Depends(get_db)):
    """
    Get a list of all unique companies with their question counts.
    """
    return crud.get_companies_summary(db)

@router.get("/{company_name}/problems", response_model=schemas.CompanyProblemsListResponse)
def get_company_problems(
    company_name: str,
    time_window: Optional[str] = Query(None, description="Filter by recency (e.g., '30days', '3mo', '6mo', 'more_6mo', 'alltime')"),
    difficulty: Optional[str] = Query(None, description="Filter by difficulty (e.g., 'Easy', 'Medium', 'Hard')"),
    tag: Optional[str] = Query(None, description="Filter by topic tag (e.g., 'Array', 'String')"),
    premium: str = Query("all", description="Filter by premium status ('all', 'true', 'false')"),
    solved: str = Query("all", description="Filter by solved status ('all', 'solved', 'unsolved')"),
    sort_by: str = Query("frequency", description="Sort criteria ('frequency', 'difficulty_asc', 'difficulty_desc')"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user=Depends(auth.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    Fetch questions for a specific company with advanced filtering, sorting, pagination,
    and optional user-specific solved-state tracking.
    """
    user_id = current_user.id if current_user else None
    
    problems_list, total = crud.get_company_problems(
        db=db,
        company_name=company_name,
        time_window=time_window,
        difficulty=difficulty,
        tag=tag,
        premium=premium,
        solved=solved,
        user_id=user_id,
        sort_by=sort_by,
        limit=limit,
        offset=offset
    )
    
    return schemas.CompanyProblemsListResponse(
        company=company_name,
        problems=problems_list,
        total=total,
        offset=offset,
        limit=limit
    )
