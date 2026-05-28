import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.database import engine
from sqlalchemy import text

def main():
    print("Executing database migration (Step 0)...")
    
    # 1. Run migration commands
    migration_sql = """
    ALTER TABLE user_solved_problems
      ADD COLUMN status VARCHAR(10) NOT NULL DEFAULT 'solved'
      CHECK (status IN ('attempted', 'solved'));
      
    CREATE INDEX idx_usp_user_id ON user_solved_problems(user_id);
    """
    
    verification_sql = """
    SELECT column_name, data_type, column_default 
    FROM information_schema.columns 
    WHERE table_name = 'user_solved_problems';
    """
    
    try:
        with engine.connect() as conn:
            # PostgreSQL requires commit for DDL, but SQLAlchemy connection automatically commits raw SQL outside trans or handles it.
            # Running with transaction is safer:
            with conn.begin():
                print("Adding 'status' column and creating index...")
                conn.execute(text(migration_sql))
                print("Migration DDL executed successfully!")
            
            # Verify columns
            print("\nVerifying 'user_solved_problems' table columns:")
            res = conn.execute(text(verification_sql))
            rows = res.fetchall()
            for row in rows:
                print(f"Column: {row[0]}, Type: {row[1]}, Default: {row[2]}")
                
    except Exception as e:
        print(f"Error during migration: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
