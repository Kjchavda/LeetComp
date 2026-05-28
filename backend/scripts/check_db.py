import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.database import engine
from sqlalchemy import text

def main():
    print("Checking indexes on 'problems' table in NeonDB...")
    try:
        with engine.connect() as conn:
            res = conn.execute(text("""
                SELECT indexname, indexdef 
                FROM pg_indexes 
                WHERE tablename = 'problems';
            """))
            rows = res.fetchall()
            if not rows:
                print("No indexes found or table 'problems' does not exist.")
            for row in rows:
                print(f"Index: {row[0]}")
                print(f"Def: {row[1]}")
    except Exception as e:
        print(f"Error checking indexes: {e}")

if __name__ == "__main__":
    main()
