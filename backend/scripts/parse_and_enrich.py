import os
import sys
import csv
import json
import time
import requests

# Add the parent directory of this script (the 'backend' directory) to sys.path
# so that python can import the 'app' module directly.
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from app.config import settings
from app.database import Base, engine, SessionLocal
from app.models import Problem, ProblemTag, CompanyProblem

# Constants
CACHE_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "leetcode_cache.json")
REPO_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "repo")
LEETCODE_GRAPHQL_URL = "https://leetcode.com/graphql"
RATE_LIMIT_DELAY = 1.2  # Seconds to wait between GraphQL requests

# GraphQL Query
GRAPHQL_QUERY = """
query questionData($titleSlug: String!) {
  question(titleSlug: $titleSlug) {
    questionId
    title
    titleSlug
    difficulty
    topicTags { name slug }
    hints
    isPaidOnly
    stats
  }
}
"""

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
    "Content-Type": "application/json",
    "Referer": "https://leetcode.com"
}

def load_cache():
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading cache: {e}. Starting fresh.")
    return {}

def save_cache(cache):
    os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Error saving cache: {e}")

def parse_csv_files():
    print("Step 1: Parsing CSV files...")
    if not os.path.exists(REPO_DIR):
        raise FileNotFoundError(f"Repository not found at {REPO_DIR}. Run clone_repo.py first.")

    unique_problems = {}  # slug -> csv_data
    company_problems_list = []  # list of dicts

    # Walk through the repository directories
    for root, dirs, files in os.walk(REPO_DIR):
        # Skip hidden directories like .git
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        
        # Get the relative directory name as company slug
        rel_path = os.path.relpath(root, REPO_DIR)
        if rel_path == ".":
            continue
            
        company_name = rel_path.replace(os.sep, "/").split("/")[0]
        
        for file in files:
            if not file.endswith(".csv"):
                continue
                
            file_path = os.path.join(root, file)
            
            # Map filename to time_window
            # thirty-days.csv -> 30days, three-months.csv -> 3mo, six-months.csv -> 6mo, more-than-six-months.csv -> more_6mo, all.csv -> alltime
            time_window_map = {
                "thirty-days.csv": "30days",
                "three-months.csv": "3mo",
                "six-months.csv": "6mo",
                "more-than-six-months.csv": "more_6mo",
                "all.csv": "alltime"
            }
            time_window = time_window_map.get(file, file.replace(".csv", ""))

            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    # Detect delimiter, LeetCode premium files usually use standard comma
                    reader = csv.DictReader(f)
                    
                    # Verify headers
                    headers = reader.fieldnames
                    if not headers or "URL" not in headers or "Title" not in headers:
                        # Some files might have different headers or format
                        continue
                        
                    for row in reader:
                        url = row.get("URL", "").strip()
                        if not url or "leetcode.com/problems/" not in url:
                            continue
                            
                        # Extract clean slug
                        slug = url.rstrip("/").split("/")[-1].strip()
                        if not slug:
                            continue
                            
                        lc_id_raw = row.get("ID", "")
                        lc_id = int(lc_id_raw) if lc_id_raw.isdigit() else None
                        title = row.get("Title", "").strip()
                        difficulty = row.get("Difficulty", "").strip()
                        
                        acceptance_raw = row.get("Acceptance %", "").replace("%", "").strip()
                        frequency_raw = row.get("Frequency %", "").replace("%", "").strip()
                        
                        try:
                            frequency = float(frequency_raw) if frequency_raw else 0.0
                        except ValueError:
                            frequency = 0.0

                        try:
                            acceptance = float(acceptance_raw) if acceptance_raw else None
                        except ValueError:
                            acceptance = None

                        # Store unique problems
                        if slug not in unique_problems:
                            unique_problems[slug] = {
                                "lc_id": lc_id,
                                "title": title,
                                "difficulty": difficulty,
                                "is_premium": False  # Default to False, LeetCode API will enrich
                            }
                        elif lc_id and not unique_problems[slug]["lc_id"]:
                            # Enrich with lc_id if found in another file
                            unique_problems[slug]["lc_id"] = lc_id

                        # Store company relation
                        company_problems_list.append({
                            "company": company_name,
                            "slug": slug,
                            "frequency_pct": frequency,
                            "acceptance_pct": acceptance,
                            "time_window": time_window
                        })
            except Exception as e:
                print(f"Error parsing file {file_path}: {e}")

    print(f"Parsed {len(unique_problems)} unique problems and {len(company_problems_list)} company-problem relationships.")
    return unique_problems, company_problems_list

def fetch_leetcode_metadata(slugs, max_new_fetches=None):
    print("Step 2: Fetching metadata from LeetCode GraphQL...")
    cache = load_cache()
    
    total = len(slugs)
    new_fetches = 0
    
    for i, slug in enumerate(slugs, 1):
        if max_new_fetches is not None and new_fetches >= max_new_fetches:
            print(f"Reached limit of {max_new_fetches} new fetches. Stopping fetches to seed database.")
            break
            
        if slug in cache:
            # Skip if already in cache and not null
            if cache[slug] is not None:
                continue
        
        # If not in cache, query LeetCode API
        print(f"[{i}/{total}] Querying GraphQL for slug: '{slug}'...")
        payload = {
            "query": GRAPHQL_QUERY,
            "variables": {"titleSlug": slug}
        }
        
        try:
            response = requests.post(LEETCODE_GRAPHQL_URL, json=payload, headers=HEADERS, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                question = data.get("data", {}).get("question")
                if question:
                    cache[slug] = {
                        "questionId": question.get("questionId"),
                        "title": question.get("title"),
                        "difficulty": question.get("difficulty"),
                        "isPaidOnly": question.get("isPaidOnly"),
                        "topicTags": [
                            {"name": tag.get("name"), "slug": tag.get("slug")}
                            for tag in question.get("topicTags", [])
                        ]
                    }
                    new_fetches += 1
                else:
                    print(f"Warning: LeetCode returned no question data for '{slug}' (might be premium/private or slug changed).")
                    cache[slug] = None  # Cache negative result to avoid re-fetching
            elif response.status_code == 429:
                print("Error: Received 429 Too Many Requests. Stopping fetches to avoid IP block. Please resume later.")
                save_cache(cache)
                break
            else:
                print(f"Error: Status code {response.status_code} for '{slug}'.")
                # Do not cache failed request status, so we retry next time
                
        except Exception as e:
            print(f"Exception during fetch for '{slug}': {e}")
            
        # Save cache periodically every 20 fetches
        if new_fetches > 0 and new_fetches % 20 == 0:
            save_cache(cache)
            print("Progress cache saved.")
            
        # Rate-limiting sleep
        time.sleep(RATE_LIMIT_DELAY)
        
    save_cache(cache)
    print("Metadata fetching step complete. Cache saved.")
    return cache

def seed_database(unique_problems, company_problems_list, enriched_metadata):
    print("Step 3: Seeding NeonDB Database...")
    
    # Create tables if they don't exist (e.g. users, problems, etc.)
    Base.metadata.create_all(bind=engine)
    print("Database tables verified/created.")
    
    db: Session = SessionLocal()
    try:
        # Clear mapping and tags tables to prevent stale relations
        print("Clearing company_problems and problem_tags tables...")
        db.query(CompanyProblem).delete()
        db.query(ProblemTag).delete()
        db.commit()

        # Build lookup for problems
        print("Processing problems...")
        
        # Load all existing problems in DB to perform upsert
        existing_problems = {p.slug: p for p in db.query(Problem).all()}
        
        db_problems = {}  # slug -> Problem object
        
        for slug, csv_data in unique_problems.items():
            metadata = enriched_metadata.get(slug)
            
            # Resolve properties favoring GraphQL API metadata
            title = csv_data["title"]
            lc_id = csv_data["lc_id"]
            difficulty = csv_data["difficulty"]
            is_premium = False  # Fallback standard
            
            tags = []
            
            if metadata:
                title = metadata.get("title") or title
                difficulty = metadata.get("difficulty") or difficulty
                is_premium = metadata.get("isPaidOnly", False)
                
                # Resolve lc_id
                q_id = metadata.get("questionId")
                if q_id and q_id.isdigit():
                    lc_id = int(q_id)
                
                tags = metadata.get("topicTags", [])

            # Check if problem already exists in db
            if slug in existing_problems:
                problem = existing_problems[slug]
                problem.title = title
                problem.lc_id = lc_id
                problem.difficulty = difficulty
                problem.is_premium = is_premium
            else:
                problem = Problem(
                    slug=slug,
                    title=title,
                    lc_id=lc_id,
                    difficulty=difficulty,
                    is_premium=is_premium
                )
                db.add(problem)
            
            db_problems[slug] = problem
            
        # Commit problems so they have primary key IDs
        db.commit()
        print("Problems table successfully updated.")

        # Build a single-query lookup dict of slug -> problem_id
        # This completely avoids N+1 queries when accessing problem.id in loops!
        print("Building problem slug-to-ID lookup map...")
        db_problem_ids = {slug: pid for slug, pid in db.query(Problem.slug, Problem.id).all()}

        # Seed tags
        print("Seeding problem_tags table...")
        tags_to_insert = []
        for slug, csv_data in unique_problems.items():
            prob_id = db_problem_ids.get(slug)
            if not prob_id:
                continue
            metadata = enriched_metadata.get(slug)
            if metadata and metadata.get("topicTags"):
                for tag in metadata["topicTags"]:
                    tags_to_insert.append(
                        ProblemTag(problem_id=prob_id, tag_name=tag["name"])
                    )
                    
        if tags_to_insert:
            # Chunk tag inserts (usually small, but safe)
            TAG_CHUNK = 5000
            for j in range(0, len(tags_to_insert), TAG_CHUNK):
                chunk = tags_to_insert[j:j+TAG_CHUNK]
                db.bulk_save_objects(chunk)
                db.commit()
            print(f"Seeded {len(tags_to_insert)} topic tags.")

        # Seed company problems mapping
        print("Seeding company_problems mapping table...")
        mappings_to_insert = []
        for mapping in company_problems_list:
            slug = mapping["slug"]
            prob_id = db_problem_ids.get(slug)
            if prob_id:
                mappings_to_insert.append(
                    CompanyProblem(
                        company=mapping["company"],
                        problem_id=prob_id,
                        frequency_pct=mapping["frequency_pct"],
                        acceptance_pct=mapping["acceptance_pct"],
                        time_window=mapping["time_window"]
                    )
                )
                
        if mappings_to_insert:
            # Chunk the inserts to prevent NeonDB connection timeout on single huge payloads
            CHUNK_SIZE = 5000
            total_mappings = len(mappings_to_insert)
            for j in range(0, total_mappings, CHUNK_SIZE):
                chunk = mappings_to_insert[j:j+CHUNK_SIZE]
                db.bulk_save_objects(chunk)
                db.commit()
                print(f"Committed mappings chunk {j // CHUNK_SIZE + 1}/{((total_mappings - 1) // CHUNK_SIZE) + 1} ({len(chunk)} records)...")
            
        print("Database seeding completed successfully!")
        
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise e
    finally:
        db.close()

def main():
    start_time = time.time()
    
    # 1. Parse CSVs
    unique_problems, company_problems_list = parse_csv_files()
    
    # 2. Enrich via LeetCode GraphQL (Optional dry-run test, we can limit fetches or fetch all)
    # To run a full fetch might take ~1.2s * 2500 problems = 50 minutes.
    # To make this process efficient and safe, we query GraphQL only for new problems.
    # For testing and immediate seeding, we limit to 30 new fetches. 
    # Change max_new_fetches=None to fetch all!
    slugs_to_enrich = list(unique_problems.keys())
    
    # Run enrichment
    enriched_metadata = fetch_leetcode_metadata(slugs_to_enrich, max_new_fetches=30)
    
    # 3. Seed NeonDB
    seed_database(unique_problems, company_problems_list, enriched_metadata)
    
    duration = time.time() - start_time
    print(f"Total time elapsed: {duration:.2f} seconds.")

if __name__ == "__main__":
    main()
