import requests
import sys

BASE_URL = "http://127.0.0.1:8000"

def run_test():
    print("==================================================")
    print("STARTING FRONTEND API CONTRACT VERIFICATION SUITE")
    print("==================================================")

    session = requests.Session()

    # 1. Sign up test user (ignores 400 if already exists)
    print("\n[TEST] 1. Signup / Verification of Test User...")
    signup_data = {
        "email": "tester@example.com",
        "password": "securepassword123"
    }
    try:
        res = session.post(f"{BASE_URL}/api/auth/signup", json=signup_data)
        print(f"Signup Status: {res.status_code}")
        assert res.status_code in (201, 400), "Signup failed unexpectedly"
        print("PASS: Signup check complete.")
    except Exception as e:
        print(f"FAIL: Signup check: {e}")
        sys.exit(1)

    # 2. Login to get authentication cookie
    print("\n[TEST] 2. Login & Session Creation...")
    try:
        res = session.post(f"{BASE_URL}/api/auth/login", json=signup_data)
        print(f"Login Status: {res.status_code}")
        assert res.status_code == 200, "Login failed"
        cookies = session.cookies.get_dict()
        assert "access_token" in cookies, "access_token cookie not found in response"
        print(f"PASS: Session established successfully! Cookies: {cookies}")
    except Exception as e:
        print(f"FAIL: Login check: {e}")
        sys.exit(1)

    # 3. GET /companies
    print("\n[TEST] 3. GET /companies (Company summary list)...")
    try:
        res = session.get(f"{BASE_URL}/companies")
        print(f"Status: {res.status_code}")
        assert res.status_code == 200, "GET /companies failed"
        companies = res.json()
        assert isinstance(companies, list), "Response is not a list"
        assert len(companies) > 0, "No companies found"
        
        first = companies[0]
        print(f"First Company Sample: {first}")
        for key in ["slug", "name", "total", "solved", "attempted"]:
            assert key in first, f"Missing key '{key}' in company object"
        print("PASS: GET /companies validated successfully.")
    except Exception as e:
        print(f"FAIL: GET /companies check: {e}")
        sys.exit(1)

    # 4. GET /problems?company={slug}
    company_slug = companies[0]["slug"]
    print(f"\n[TEST] 4. GET /problems?company={company_slug} (Specific company problems list)...")
    try:
        res = session.get(f"{BASE_URL}/problems", params={"company": company_slug})
        print(f"Status: {res.status_code}")
        assert res.status_code == 200, "GET /problems?company failed"
        problems = res.json()
        assert isinstance(problems, list), "Response is not a list"
        assert len(problems) > 0, "No problems found"
        
        first_prob = problems[0]
        print(f"First Problem Sample: {first_prob}")
        for key in ["id", "lc_id", "slug", "title", "difficulty", "acceptance_pct", "frequency_pct", "is_premium", "tags"]:
            assert key in first_prob, f"Missing key '{key}' in problem object"
        assert "companies" not in first_prob, "Field 'companies' should be omitted when company is specific"
        
        # Save a test problem ID to cycle attempt state
        test_problem_id = first_prob["id"]
        print(f"PASS: GET /problems?company={company_slug} validated successfully.")
    except Exception as e:
        print(f"FAIL: GET /problems?company check: {e}")
        sys.exit(1)

    # 5. GET /problems?company=all
    print("\n[TEST] 5. GET /problems?company=all (All problems list)...")
    try:
        res = session.get(f"{BASE_URL}/problems", params={"company": "all"})
        print(f"Status: {res.status_code}")
        assert res.status_code == 200, "GET /problems?company=all failed"
        all_problems = res.json()
        assert isinstance(all_problems, list), "Response is not a list"
        assert len(all_problems) > len(problems), "Deduplicated all-count should be large"
        
        first_all = all_problems[0]
        print(f"Deduplicated Problem Sample: {first_all}")
        for key in ["id", "lc_id", "slug", "title", "difficulty", "acceptance_pct", "frequency_pct", "is_premium", "tags", "companies"]:
            assert key in first_all, f"Missing key '{key}' in deduplicated problem object"
        assert isinstance(first_all["companies"], list), "Field 'companies' is not a list"
        assert len(first_all["companies"]) > 0, "Deduplicated problem should have companies mapped"
        print("PASS: GET /problems?company=all validated successfully.")
    except Exception as e:
        print(f"FAIL: GET /problems?company=all check: {e}")
        sys.exit(1)

    # 6. Lifecycle: GET /attempts -> POST attempted -> GET (confirm) -> POST todo -> GET (confirm)
    print("\n[TEST] 6. Attempt Lifecycle (POST attempted -> GET -> POST todo -> GET)...")
    try:
        # Check initial attempts
        res = session.get(f"{BASE_URL}/attempts")
        assert res.status_code == 200
        initial_attempts = res.json()
        print(f"Initial user attempts count: {len(initial_attempts)}")
        
        # Verify problem is not already attempted/solved
        is_already_tracked = any(a["problem_id"] == test_problem_id for a in initial_attempts)
        if is_already_tracked:
            # Clear it first to ensure clean state
            print("Test problem is already tracked, clearing it to 'todo' first...")
            session.post(f"{BASE_URL}/attempts", json={"problem_id": test_problem_id, "status": "todo"})

        # Step A: POST attempted
        print(f"Marking problem ID {test_problem_id} as 'attempted'...")
        res = session.post(f"{BASE_URL}/attempts", json={"problem_id": test_problem_id, "status": "attempted"})
        assert res.status_code == 200, "POST attempt as 'attempted' failed"
        assert res.json()["status"] == "attempted"
        
        # Step B: GET /attempts and confirm present
        res = session.get(f"{BASE_URL}/attempts")
        attempts = res.json()
        match = next((a for a in attempts if a["problem_id"] == test_problem_id), None)
        assert match is not None, "Attempt not found in list"
        assert match["status"] == "attempted", f"Incorrect status: {match['status']}"
        print("Subtest: 'attempted' status successfully saved and retrieved.")

        # Step C: POST todo (delete)
        print(f"Cycling problem ID {test_problem_id} back to 'todo' (delete record)...")
        res = session.post(f"{BASE_URL}/attempts", json={"problem_id": test_problem_id, "status": "todo"})
        assert res.status_code == 200, "POST attempt as 'todo' failed"
        assert res.json()["status"] == "todo"

        # Step D: GET /attempts and confirm absent
        res = session.get(f"{BASE_URL}/attempts")
        attempts = res.json()
        match = next((a for a in attempts if a["problem_id"] == test_problem_id), None)
        assert match is None, "Attempt was not deleted and is still present"
        print("Subtest: 'todo' status successfully deleted record from database.")
        print("PASS: Attempt lifecycle validated successfully.")
    except Exception as e:
        print(f"FAIL: Attempt lifecycle check: {e}")
        sys.exit(1)

    # 7. GET /stats
    print("\n[TEST] 7. GET /stats (Checking dynamic aggregations)...")
    try:
        res = session.get(f"{BASE_URL}/stats")
        print(f"Status: {res.status_code}")
        assert res.status_code == 200, "GET /stats failed"
        stats = res.json()
        print(f"Sample Stats Response keys: {list(stats.keys())}")
        
        for key in ["total_solved", "total_attempted", "by_difficulty", "by_tag", "by_company"]:
            assert key in stats, f"Missing key '{key}' in stats object"
        
        # Check by_difficulty sub-keys
        for diff in ["easy", "medium", "hard"]:
            assert diff in stats["by_difficulty"], f"Missing difficulty key '{diff}'"
            for key in ["solved", "attempted", "total"]:
                assert key in stats["by_difficulty"][diff], f"Missing key '{key}' in difficulty {diff}"

        # Check by_tag sample
        if len(stats["by_tag"]) > 0:
            first_tag = stats["by_tag"][0]
            print(f"First Tag Stat Sample: {first_tag}")
            for key in ["tag", "solved", "attempted", "total"]:
                assert key in first_tag, f"Missing key '{key}' in tag stat"
            # Ensure sort order: weakest topics first ((total - solved) DESC)
            for j in range(len(stats["by_tag"]) - 1):
                t1 = stats["by_tag"][j]
                t2 = stats["by_tag"][j + 1]
                assert (t1["total"] - t1["solved"]) >= (t2["total"] - t2["solved"]), "by_tag is not sorted by weakest first"
        
        # Check by_company sample
        if len(stats["by_company"]) > 0:
            first_comp = stats["by_company"][0]
            print(f"First Company Stat Sample: {first_comp}")
            for key in ["slug", "name", "solved", "attempted", "total"]:
                assert key in first_comp, f"Missing key '{key}' in company stat"
                
        print("PASS: GET /stats validated successfully.")
    except Exception as e:
        print(f"FAIL: GET /stats check: {e}")
        sys.exit(1)

    print("\n==================================================")
    print("SUCCESS: ALL FRONTEND ENDPOINTS VERIFIED SUCCESSFULLY!")
    print("==================================================")

if __name__ == "__main__":
    run_test()
