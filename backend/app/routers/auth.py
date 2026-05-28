from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session
from app.database import get_db
from app import schemas, crud, auth

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/signup", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def signup(user_in: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = crud.get_user_by_email(db, email=user_in.email)
    if db_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address already exists."
        )
    return crud.create_user(db, user_in=user_in)

@router.post("/login")
def login(response: Response, user_in: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = crud.get_user_by_email(db, email=user_in.email)
    if not db_user or not auth.verify_password(user_in.password, db_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password."
        )
    
    # Generate JWT token
    access_token = auth.create_access_token(data={"sub": db_user.email})
    
    # Set HTTP-Only Cookie
    # Dynamic settings for local development vs cross-site production (Vercel calling Render over HTTPS)
    import os
    is_prod = os.environ.get("RENDER") == "true" or os.environ.get("ENV") == "production"
    
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=is_prod,  # True in prod (requires HTTPS)
        samesite="none" if is_prod else "lax",  # cross-origin prod support
        max_age=86400 * 7,  # 7 days
    )
    
    return {
        "message": "Login successful",
        "email": db_user.email
    }

@router.post("/logout")
def logout(response: Response):
    import os
    is_prod = os.environ.get("RENDER") == "true" or os.environ.get("ENV") == "production"
    
    # Clear the cookie
    response.delete_cookie(
        key="access_token",
        httponly=True,
        secure=is_prod,
        samesite="none" if is_prod else "lax"
    )
    return {"message": "Logged out successfully"}

@router.get("/me", response_model=schemas.UserResponse)
def get_me(current_user=Depends(auth.get_current_user)):
    return current_user
