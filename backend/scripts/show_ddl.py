import sys
import os
import logging

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Enable SQLAlchemy logging to stdout
logging.basicConfig(level=logging.INFO)
logging.getLogger('sqlalchemy.engine').setLevel(logging.INFO)

from app.database import engine, Base
from app.models import Problem, ProblemTag, CompanyProblem, UserSolvedProblem, User

def main():
    print("Resetting database and logging DDL...")
    try:
        # Drop all tables raw and clean
        Base.metadata.drop_all(bind=engine)
        print("Dropped all tables. Recreating...")
        Base.metadata.create_all(bind=engine)
        print("Recreation done!")
    except Exception as e:
        print(f"Error during DDL execution: {e}")

if __name__ == "__main__":
    main()
