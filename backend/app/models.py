from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Float, DateTime
from sqlalchemy.orm import relationship
from backend.app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    solved_problems = relationship("UserSolvedProblem", back_populates="user", cascade="all, delete-orphan")


class Problem(Base):
    __tablename__ = "problems"

    id = Column(Integer, primary_key=True, index=True)
    lc_id = Column(Integer, index=True, nullable=True)
    slug = Column(String, unique=True, index=True, nullable=False)
    title = Column(String, nullable=False)
    difficulty = Column(String, nullable=False)
    is_premium = Column(Boolean, default=False)

    # Relationships
    tags = relationship("ProblemTag", back_populates="problem", cascade="all, delete-orphan")
    companies = relationship("CompanyProblem", back_populates="problem", cascade="all, delete-orphan")
    solved_by_users = relationship("UserSolvedProblem", back_populates="problem", cascade="all, delete-orphan")


class ProblemTag(Base):
    __tablename__ = "problem_tags"

    problem_id = Column(Integer, ForeignKey("problems.id", ondelete="CASCADE"), primary_key=True)
    tag_name = Column(String, primary_key=True, index=True)

    # Relationships
    problem = relationship("Problem", back_populates="tags")


class CompanyProblem(Base):
    __tablename__ = "company_problems"

    id = Column(Integer, primary_key=True, index=True)
    company = Column(String, index=True, nullable=False)
    problem_id = Column(Integer, ForeignKey("problems.id", ondelete="CASCADE"), nullable=False)
    frequency_pct = Column(Float, nullable=False)
    acceptance_pct = Column(Float, nullable=True)
    time_window = Column(String, index=True, nullable=False)  # e.g., '6mo', '1yr', '2yr', 'alltime'

    # Relationships
    problem = relationship("Problem", back_populates="companies")


class UserSolvedProblem(Base):
    __tablename__ = "user_solved_problems"

    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    problem_id = Column(Integer, ForeignKey("problems.id", ondelete="CASCADE"), primary_key=True)
    status = Column(String(10), nullable=False, default="solved")
    solved_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="solved_problems")
    problem = relationship("Problem", back_populates="solved_by_users")
