from typing import Optional, List
from sqlalchemy.orm import Session, joinedload, selectinload
from sqlalchemy import func
from backend.app import models, schemas, auth

# --- User & Auth Operations ---
def get_user_by_email(db: Session, email: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.email == email).first()

def create_user(db: Session, user_in: schemas.UserCreate) -> models.User:
    hashed_pwd = auth.get_password_hash(user_in.password)
    db_user = models.User(
        email=user_in.email,
        hashed_password=hashed_pwd
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


# --- Company Summaries ---
def get_companies_summary(db: Session) -> List[schemas.CompanySummary]:
    # Query distinct problem counts grouped by company
    results = (
        db.query(
            models.CompanyProblem.company,
            func.count(models.CompanyProblem.problem_id.distinct()).label("count")
        )
        .group_by(models.CompanyProblem.company)
        .order_by(models.CompanyProblem.company.asc())
        .all()
    )
    
    return [
        schemas.CompanySummary(name=row[0], problem_count=row[1])
        for row in results
    ]


# --- Problem Queries with Advanced Filters ---
def get_company_problems(
    db: Session,
    company_name: str,
    time_window: Optional[str] = None,
    difficulty: Optional[str] = None,
    tag: Optional[str] = None,
    premium: Optional[str] = "all",  # "all", "true", "false"
    solved: Optional[str] = "all",    # "all", "solved", "unsolved"
    user_id: Optional[int] = None,
    sort_by: str = "frequency",      # "frequency", "difficulty_asc", "difficulty_desc"
    limit: int = 50,
    offset: int = 0
):
    # Eagerly load problem and problem tags to avoid N+1 queries
    query = (
        db.query(models.CompanyProblem)
        .join(models.Problem)
        .options(
            joinedload(models.CompanyProblem.problem).selectinload(models.Problem.tags)
        )
        .filter(models.CompanyProblem.company == company_name)
    )

    # Filter: time_window
    if time_window:
        query = query.filter(models.CompanyProblem.time_window == time_window)

    # Filter: difficulty
    if difficulty:
        query = query.filter(models.Problem.difficulty == difficulty)

    # Filter: topic tag
    if tag:
        query = query.filter(
            models.Problem.id.in_(
                db.query(models.ProblemTag.problem_id).filter(models.ProblemTag.tag_name == tag)
            )
        )

    # Filter: premium
    if premium == "true":
        query = query.filter(models.Problem.is_premium == True)
    elif premium == "false":
        query = query.filter(models.Problem.is_premium == False)

    # Filter: solved status (requires user_id)
    if user_id:
        solved_subquery = db.query(models.UserSolvedProblem.problem_id).filter(
            models.UserSolvedProblem.user_id == user_id
        )
        if solved == "solved":
            query = query.filter(models.Problem.id.in_(solved_subquery))
        elif solved == "unsolved":
            query = query.filter(~models.Problem.id.in_(solved_subquery))
    elif solved == "solved":
        # If user is not logged in but filters by solved, return empty
        return [], 0

    # Sorting
    if sort_by == "frequency":
        query = query.order_by(models.CompanyProblem.frequency_pct.desc())
    elif sort_by == "difficulty_asc":
        # Order by Easy first, then Medium, then Hard
        query = query.order_by(
            func.case(
                (models.Problem.difficulty == "Easy", 1),
                (models.Problem.difficulty == "Medium", 2),
                (models.Problem.difficulty == "Hard", 3),
                else_=4
            )
        )
    elif sort_by == "difficulty_desc":
        query = query.order_by(
            func.case(
                (models.Problem.difficulty == "Hard", 1),
                (models.Problem.difficulty == "Medium", 2),
                (models.Problem.difficulty == "Easy", 3),
                else_=4
            )
        )

    # Get total count before pagination
    total_count = query.count()

    # Pagination
    results = query.offset(offset).limit(limit).all()

    # If user_id is provided, check which problems are solved by this user
    solved_set = set()
    if user_id:
        solved_records = (
            db.query(models.UserSolvedProblem.problem_id)
            .filter(models.UserSolvedProblem.user_id == user_id)
            .all()
        )
        solved_set = {r[0] for r in solved_records}

    # Format output
    problems_out = []
    for cp in results:
        prob = cp.problem
        problems_out.append(
            schemas.CompanyProblemResponse(
                id=prob.id,
                lc_id=prob.lc_id,
                slug=prob.slug,
                title=prob.title,
                difficulty=prob.difficulty,
                is_premium=prob.is_premium,
                tags=[t.tag_name for t in prob.tags],
                solved=prob.id in solved_set,
                frequency_pct=cp.frequency_pct,
                time_window=cp.time_window
            )
        )

    return problems_out, total_count


# --- Solved Questions Tracker ---
def toggle_problem_solved(db: Session, problem_id: int, user_id: int, solved: bool) -> bool:
    # Verify problem exists
    prob = db.query(models.Problem).filter(models.Problem.id == problem_id).first()
    if not prob:
        raise ValueError("Problem not found.")

    record = (
        db.query(models.UserSolvedProblem)
        .filter(
            models.UserSolvedProblem.user_id == user_id,
            models.UserSolvedProblem.problem_id == problem_id
        )
        .first()
    )

    if solved:
        if not record:
            new_solved = models.UserSolvedProblem(user_id=user_id, problem_id=problem_id)
            db.add(new_solved)
            db.commit()
        return True
    else:
        if record:
            db.delete(record)
            db.commit()
        return False


# --- Stats Dashboard ---
def get_user_dashboard_stats(db: Session, user_id: int) -> schemas.StatsResponse:
    # 1. Total unique problems in DB
    total_problems = db.query(models.Problem).count()

    # 2. Solved count for this user
    solved_count = (
        db.query(models.UserSolvedProblem)
        .filter(models.UserSolvedProblem.user_id == user_id)
        .count()
    )

    solve_rate = (solved_count / total_problems * 100) if total_problems > 0 else 0.0

    # 3. Solved vs Total by difficulty
    # Easy problems
    easy_total = db.query(models.Problem).filter(models.Problem.difficulty == "Easy").count()
    easy_solved = (
        db.query(models.UserSolvedProblem)
        .join(models.Problem)
        .filter(
            models.UserSolvedProblem.user_id == user_id,
            models.Problem.difficulty == "Easy"
        )
        .count()
    )

    # Medium problems
    medium_total = db.query(models.Problem).filter(models.Problem.difficulty == "Medium").count()
    medium_solved = (
        db.query(models.UserSolvedProblem)
        .join(models.Problem)
        .filter(
            models.UserSolvedProblem.user_id == user_id,
            models.Problem.difficulty == "Medium"
        )
        .count()
    )

    # Hard problems
    hard_total = db.query(models.Problem).filter(models.Problem.difficulty == "Hard").count()
    hard_solved = (
        db.query(models.UserSolvedProblem)
        .join(models.Problem)
        .filter(
            models.UserSolvedProblem.user_id == user_id,
            models.Problem.difficulty == "Hard"
        )
        .count()
    )

    return schemas.StatsResponse(
        total_problems=total_problems,
        solved_count=solved_count,
        solve_rate_pct=round(solve_rate, 2),
        by_difficulty={
            "Easy": schemas.DifficultyStat(solved=easy_solved, total=easy_total),
            "Medium": schemas.DifficultyStat(solved=medium_solved, total=medium_total),
            "Hard": schemas.DifficultyStat(solved=hard_solved, total=hard_total),
        }
    )
