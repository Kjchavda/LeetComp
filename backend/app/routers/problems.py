from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app import schemas, crud, auth

router = APIRouter(prefix="/api/problems", tags=["Problems & Tracking"])

@router.post("/{problem_id}/solve")
def mark_problem_solved(
    problem_id: int,
    current_user=Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """
    Mark a LeetCode problem as solved for the logged-in user.
    """
    try:
        solved = crud.toggle_problem_solved(db, problem_id=problem_id, user_id=current_user.id, solved=True)
        return {
            "problem_id": problem_id,
            "solved": solved,
            "message": "Problem successfully marked as solved."
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )

@router.delete("/{problem_id}/solve")
def unmark_problem_solved(
    problem_id: int,
    current_user=Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """
    Unmark a LeetCode problem as solved for the logged-in user.
    """
    try:
        solved = crud.toggle_problem_solved(db, problem_id=problem_id, user_id=current_user.id, solved=False)
        return {
            "problem_id": problem_id,
            "solved": solved,
            "message": "Problem successfully unmarked as solved."
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.get("/dashboard/stats", response_model=schemas.StatsResponse)
def get_user_stats(
    current_user=Depends(auth.get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get aggregated dashboard statistics for the logged-in user,
    including solve rates and easy/medium/hard breakdowns.
    """
    return crud.get_user_dashboard_stats(db, user_id=current_user.id)
