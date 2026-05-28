import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import engine, Base
from app.models import User, Problem, ProblemTag, CompanyProblem, UserSolvedProblem


def main():
    print("Dropping all existing tables in NeonDB...")
    try:
        Base.metadata.drop_all(bind=engine)
        print("All tables dropped successfully!")
    except Exception as e:
        print(f"Error dropping tables: {e}")

if __name__ == "__main__":
    main()
