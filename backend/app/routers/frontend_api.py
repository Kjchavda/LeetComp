from collections import defaultdict
from datetime import datetime
from typing import List, Optional, Literal
from fastapi import APIRouter, Depends, Query, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import func, case
from sqlalchemy.orm import Session

from backend.app import models
from backend.app.database import get_db
from backend.app.auth import get_current_user

router = APIRouter(tags=["Frontend API"])

# Pydantic Schemas for Frontend API
class CompanyResponse(BaseModel):
    slug: str
    name: str
    total: int
    solved: int
    attempted: int

class ProblemResponse(BaseModel):
    id: int
    lc_id: Optional[int]
    slug: str
    title: str
    difficulty: str
    acceptance_pct: float
    frequency_pct: float
    is_premium: bool
    tags: List[str]
    companies: Optional[List[str]] = None

class AttemptResponse(BaseModel):
    problem_id: int
    status: str

class AttemptRequest(BaseModel):
    problem_id: int
    status: Literal["todo", "attempted", "solved"]

class DifficultyDetail(BaseModel):
    solved: int
    attempted: int
    total: int

class TagStat(BaseModel):
    tag: str
    solved: int
    attempted: int
    total: int

class CompanyProgress(BaseModel):
    slug: str
    name: str
    solved: int
    attempted: int
    total: int

class StatsResponse(BaseModel):
    total_solved: int
    total_attempted: int
    by_difficulty: dict[str, DifficultyDetail]
    by_tag: List[TagStat]
    by_company: List[CompanyProgress]


@router.get("/companies", response_model=List[CompanyResponse])
def get_companies(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get a list of distinct company slugs with total problem counts
    and solved/attempted counts for the current user.
    """
    # Outer join company_problems with user solved problems for high-performance aggregate counts.
    stats_query = db.query(
        models.CompanyProblem.company,
        func.count(func.distinct(models.CompanyProblem.problem_id)).label("total"),
        func.count(func.distinct(case(
            {models.UserSolvedProblem.status == 'solved': models.CompanyProblem.problem_id}
        ))).label("solved"),
        func.count(func.distinct(case(
            {models.UserSolvedProblem.status == 'attempted': models.CompanyProblem.problem_id}
        ))).label("attempted")
    ).outerjoin(
        models.UserSolvedProblem,
        (models.UserSolvedProblem.problem_id == models.CompanyProblem.problem_id) & 
        (models.UserSolvedProblem.user_id == current_user.id)
    ).group_by(models.CompanyProblem.company).all()

    results = []
    for company, total, solved, attempted in stats_query:
        results.append(CompanyResponse(
            slug=company,
            name=company.replace("-", " ").title(),
            total=total,
            solved=solved,
            attempted=attempted
        ))
    
    # Sort alphabetically by name
    results.sort(key=lambda x: x.name)
    return results


@router.get("/problems")
def get_problems(
    company: str = Query(..., description="Company slug, or 'all' for all problems"),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Fetch problems filtered by company slug (or all problems if company='all').
    Implements N+1 query prevention pattern.
    """
    if company == "all":
        # 1. Fetch unique problems and calculate frequency/acceptance rates
        problems_data = db.query(
            models.Problem.id,
            models.Problem.lc_id,
            models.Problem.slug,
            models.Problem.title,
            models.Problem.difficulty,
            models.Problem.is_premium,
            func.max(models.CompanyProblem.frequency_pct).label("frequency_pct"),
            func.max(models.CompanyProblem.acceptance_pct).label("acceptance_pct")
        ).join(models.CompanyProblem, models.Problem.id == models.CompanyProblem.problem_id)\
         .group_by(models.Problem.id).all()
        
        # To populate company list without N+1, load all company mappings once in python
        relations = db.query(models.CompanyProblem.problem_id, models.CompanyProblem.company).all()
        relations_map = defaultdict(list)
        for pid, comp in relations:
            relations_map[pid].append(comp)
    else:
        # Join problems + company_problems filtered by company slug
        problems_data = db.query(
            models.Problem.id,
            models.Problem.lc_id,
            models.Problem.slug,
            models.Problem.title,
            models.Problem.difficulty,
            models.Problem.is_premium,
            models.CompanyProblem.frequency_pct.label("frequency_pct"),
            models.CompanyProblem.acceptance_pct.label("acceptance_pct")
        ).join(models.CompanyProblem, models.Problem.id == models.CompanyProblem.problem_id)\
         .filter(models.CompanyProblem.company == company).all()

    if not problems_data:
        return []

    # 2. Prevent N+1 queries for topic tags: fetch tags in one query
    problem_ids = [p.id for p in problems_data]
    tags = db.query(models.ProblemTag)\
             .filter(models.ProblemTag.problem_id.in_(problem_ids)).all()
    tag_map = defaultdict(list)
    for t in tags:
        tag_map[t.problem_id].append(t.tag_name)

    # 3. Assemble response
    results = []
    for p in problems_data:
        p_res = {
            "id": p.id,
            "lc_id": p.lc_id,
            "slug": p.slug,
            "title": p.title,
            "difficulty": p.difficulty.lower(), # Lowercase matches DifficultyBadge mapping
            "acceptance_pct": round(p.acceptance_pct or 0.0, 1),
            "frequency_pct": round(p.frequency_pct or 0.0, 1),
            "is_premium": p.is_premium,
            "tags": tag_map[p.id]
        }
        if company == "all":
            # Map unique list of companies
            p_res["companies"] = sorted(list(set(relations_map[p.id])))
        results.append(p_res)

    return results


@router.get("/attempts", response_model=List[AttemptResponse])
def get_attempts(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all solve attempts for the current user.
    """
    rows = db.query(models.UserSolvedProblem)\
             .filter_by(user_id=current_user.id).all()
    return [AttemptResponse(problem_id=r.problem_id, status=r.status) for r in rows]


@router.post("/attempts", response_model=AttemptResponse)
def post_attempt(
    body: AttemptRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update solve attempt state (cycles between: todo, attempted, solved).
    """
    existing = db.query(models.UserSolvedProblem).filter_by(
        user_id=current_user.id, problem_id=body.problem_id
    ).first()

    if body.status == "todo":
        if existing:
            db.delete(existing)
    elif existing:
        existing.status = body.status
        existing.solved_at = datetime.utcnow()
    else:
        # Double check if problem exists
        problem = db.query(models.Problem).filter_by(id=body.problem_id).first()
        if not problem:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Problem with ID {body.problem_id} not found."
            )
        db.add(models.UserSolvedProblem(
            user_id=current_user.id,
            problem_id=body.problem_id,
            status=body.status
        ))
    
    db.commit()
    return AttemptResponse(problem_id=body.problem_id, status=body.status)


@router.get("/stats", response_model=StatsResponse)
def get_stats(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get aggregated dashboard stats. Maximum 3 queries DB-side.
    """
    # Query 1: Total & Solved/Attempted counts grouped by difficulty
    diff_stats = db.query(
        models.Problem.difficulty,
        func.count(models.Problem.id).label("total"),
        func.sum(case({models.UserSolvedProblem.status == "solved": 1}, else_=0)).label("solved"),
        func.sum(case({models.UserSolvedProblem.status == "attempted": 1}, else_=0)).label("attempted")
    ).outerjoin(
        models.UserSolvedProblem,
        (models.UserSolvedProblem.problem_id == models.Problem.id) & 
        (models.UserSolvedProblem.user_id == current_user.id)
    ).group_by(models.Problem.difficulty).all()

    total_solved = 0
    total_attempted = 0
    by_difficulty = {
        "easy": DifficultyDetail(solved=0, attempted=0, total=0),
        "medium": DifficultyDetail(solved=0, attempted=0, total=0),
        "hard": DifficultyDetail(solved=0, attempted=0, total=0)
    }

    for diff_name, total, solved, attempted in diff_stats:
        diff_lower = diff_name.lower()
        if diff_lower in by_difficulty:
            by_difficulty[diff_lower] = DifficultyDetail(
                solved=int(solved or 0),
                attempted=int(attempted or 0),
                total=int(total or 0)
            )
            total_solved += int(solved or 0)
            total_attempted += int(attempted or 0)

    # Query 2: Topic stats (Topic Tag level aggregates)
    tag_stats = db.query(
        models.ProblemTag.tag_name,
        func.count(models.ProblemTag.problem_id).label("total"),
        func.sum(case({models.UserSolvedProblem.status == "solved": 1}, else_=0)).label("solved"),
        func.sum(case({models.UserSolvedProblem.status == "attempted": 1}, else_=0)).label("attempted")
    ).join(models.Problem, models.Problem.id == models.ProblemTag.problem_id)\
     .outerjoin(
        models.UserSolvedProblem, 
        (models.UserSolvedProblem.problem_id == models.Problem.id) & 
        (models.UserSolvedProblem.user_id == current_user.id)
    ).group_by(models.ProblemTag.tag_name).all()

    by_tag = []
    for tag_name, total, solved, attempted in tag_stats:
        by_tag.append(TagStat(
            tag=tag_name,
            solved=int(solved or 0),
            attempted=int(attempted or 0),
            total=int(total or 0)
        ))
    
    # Sort by weakest topics first: (total - solved) DESC
    by_tag.sort(key=lambda x: (x.total - x.solved), reverse=True)

    # Query 3: Company-wise progress counts
    company_stats = db.query(
        models.CompanyProblem.company,
        func.count(func.distinct(models.CompanyProblem.problem_id)).label("total"),
        func.count(func.distinct(case(
            {models.UserSolvedProblem.status == "solved": models.CompanyProblem.problem_id}
        ))).label("solved"),
        func.count(func.distinct(case(
            {models.UserSolvedProblem.status == "attempted": models.CompanyProblem.problem_id}
        ))).label("attempted")
    ).outerjoin(
        models.UserSolvedProblem,
        (models.UserSolvedProblem.problem_id == models.CompanyProblem.problem_id) & 
        (models.UserSolvedProblem.user_id == current_user.id)
    ).group_by(models.CompanyProblem.company).all()

    by_company = []
    for company, total, solved, attempted in company_stats:
        by_company.append(CompanyProgress(
            slug=company,
            name=company.replace("-", " ").title(),
            solved=solved,
            attempted=attempted,
            total=total
        ))
    
    # Sort alphabetically by name
    by_company.sort(key=lambda x: x.name)

    return StatsResponse(
        total_solved=total_solved,
        total_attempted=total_attempted,
        by_difficulty=by_difficulty,
        by_tag=by_tag,
        by_company=by_company
    )
