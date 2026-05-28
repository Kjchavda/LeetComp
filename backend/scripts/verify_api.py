import requests
import sys

BASE_URL = "http://127.0.0.1:8000"

def test_api():
    print("==================================================")
    print("STARTING END-TO-END BACKEND API VERIFICATION")
    print("==================================================")

    session = requests.Session()

    # 1. Test Root
    print("\n1. Testing root welcome endpoint...")
    try:
        res = session.get(f"{BASE_URL}/")
        print(f"Status: {res.status_code}")
        print(f"Response: {res.json()}")
        assert res.status_code == 200
        assert res.json()["status"] == "online"
    except Exception as e:
        print(f"FAIL: Root welcome endpoint: {e}")
        sys.exit(1)

    # 2. Test User Signup
    print("\n2. Testing user signup...")
    signup_data = {
        "email": "tester@example.com",
        "password": "securepassword123"
    }
    try:
        # Create a fresh user. If already exists, we'll try login anyway
        res = session.post(f"{BASE_URL}/api/auth/signup", json=signup_data)
        print(f"Status: {res.status_code}")
        print(f"Response: {res.json()}")
        # Accept either 201 (Created) or 400 (if already seeded/exists from past runs)
        assert res.status_code in (201, 400)
    except Exception as e:
        print(f"FAIL: User signup: {e}")
        sys.exit(1)

    # 3. Test User Login
    print("\n3. Testing user login (retrieving secure HTTP-Only cookie)...")
    try:
        res = session.post(f"{BASE_URL}/api/auth/login", json=signup_data)
        print(f"Status: {res.status_code}")
        print(f"Response: {res.json()}")
        assert res.status_code == 200
        
        # Verify cookie is set
        cookies = session.cookies.get_dict()
        print(f"Captured Cookies: {cookies}")
        assert "access_token" in cookies
        print("Success: JWT Cookie stored successfully in session!")
    except Exception as e:
        print(f"FAIL: User login: {e}")
        sys.exit(1)

    # 4. Test Get Companies
    print("\n4. Testing GET /api/companies (listing seeded companies)...")
    try:
        res = session.get(f"{BASE_URL}/api/companies")
        print(f"Status: {res.status_code}")
        companies = res.json()
        print(f"Total Unique Companies Found: {len(companies)}")
        print(f"First 5 Companies: {companies[:5]}")
        assert res.status_code == 200
        assert len(companies) > 0
    except Exception as e:
        print(f"FAIL: Listing companies: {e}")
        sys.exit(1)

    # 5. Test Get Problems for a Company
    company_name = companies[0]["name"]
    print(f"\n5. Testing GET /api/companies/{company_name}/problems (filtering & pagination)...")
    try:
        res = session.get(f"{BASE_URL}/api/companies/{company_name}/problems", params={"limit": 5})
        print(f"Status: {res.status_code}")
        data = res.json()
        print(f"Total problems for {company_name}: {data['total']}")
        print(f"First problem in list: {data['problems'][0]}")
        assert res.status_code == 200
        assert len(data["problems"]) > 0
        
        problem_to_solve = data["problems"][0]
        problem_id = problem_to_solve["id"]
        problem_title = problem_to_solve["title"]
        print(f"Selected Problem to Test Solved Status: '{problem_title}' (id={problem_id}, solved={problem_to_solve['solved']})")
    except Exception as e:
        print(f"FAIL: Fetching company problems: {e}")
        sys.exit(1)

    # 6. Test Mark Problem as Solved
    print(f"\n6. Testing POST /api/problems/{problem_id}/solve (Mark as solved)...")
    try:
        res = session.post(f"{BASE_URL}/api/problems/{problem_id}/solve")
        print(f"Status: {res.status_code}")
        print(f"Response: {res.json()}")
        assert res.status_code == 200
        assert res.json()["solved"] == True

        # Verify dynamic company problems query now shows 'solved=True'
        res_verify = session.get(f"{BASE_URL}/api/companies/{company_name}/problems", params={"limit": 5})
        refreshed_problem = next(p for p in res_verify.json()["problems"] if p["id"] == problem_id)
        print(f"Refreshed Solved Status in Company query: {refreshed_problem['solved']}")
        assert refreshed_problem["solved"] == True
        print("Success: Problem solved state correctly updated dynamically!")
    except Exception as e:
        print(f"FAIL: Marking problem as solved: {e}")
        sys.exit(1)

    # 7. Test Dashboard Stats
    print("\n7. Testing GET /api/problems/dashboard/stats (checking dashboard aggregates)...")
    try:
        res = session.get(f"{BASE_URL}/api/problems/dashboard/stats")
        print(f"Status: {res.status_code}")
        stats = res.json()
        print(f"Stats: {stats}")
        assert res.status_code == 200
        assert stats["solved_count"] >= 1
        assert stats["solve_rate_pct"] > 0
    except Exception as e:
        print(f"FAIL: Fetching dashboard stats: {e}")
        sys.exit(1)

    # 8. Test Unmark Problem as Solved (Clean up)
    print(f"\n8. Testing DELETE /api/problems/{problem_id}/solve (Unmark as solved)...")
    try:
        res = session.delete(f"{BASE_URL}/api/problems/{problem_id}/solve")
        print(f"Status: {res.status_code}")
        print(f"Response: {res.json()}")
        assert res.status_code == 200
        assert res.json()["solved"] == False

        # Verify dashboard stats reset
        res_stats = session.get(f"{BASE_URL}/api/problems/dashboard/stats")
        assert res_stats.json()["solved_count"] == stats["solved_count"] - 1
        print("Success: Solved status cleanup verified!")
    except Exception as e:
        print(f"FAIL: Unmarking problem as solved: {e}")
        sys.exit(1)

    print("\n==================================================")
    print("SUCCESS: ALL BACKEND API ENDPOINTS VERIFIED FLawlessly!")
    print("==================================================")

if __name__ == "__main__":
    test_api()
