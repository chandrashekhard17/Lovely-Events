# Menu API tests: GET /api/menu, PUT /api/menu/{id}, POST /api/menu, admin verify
import os
import pytest
import requests
from pathlib import Path
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
FE_ENV = dotenv_values(ROOT / "frontend" / ".env")
BE_ENV = dotenv_values(ROOT / "backend" / ".env")
BASE_URL = (os.environ.get("REACT_APP_BACKEND_URL") or FE_ENV.get("REACT_APP_BACKEND_URL") or "http://localhost:8000").rstrip("/")
ADMIN_KEY = os.environ.get("ADMIN_KEY") or BE_ENV.get("ADMIN_KEY", "")
H = {"X-Admin-Key": ADMIN_KEY}

EXPECTED = {"beeda": 9, "icecream": 27, "kids": 5, "traditional": 12, "drinks": 27, "fruits": 9, "specialfruits": 11}


@pytest.fixture(scope="module")
def menu():
    r = requests.get(f"{BASE_URL}/api/menu")
    assert r.status_code == 200
    return r.json()


# Menu listing
class TestMenuGet:
    def test_total_and_unique(self, menu):
        ids = [i["id"] for i in menu["items"]]
        assert len(ids) >= 100
        assert len(ids) == len(set(ids))

    def test_category_counts(self, menu):
        for cat, n in EXPECTED.items():
            assert len([i for i in menu["items"] if i["category"] == cat]) == n, cat

    def test_categories_list(self, menu):
        assert [c["id"] for c in menu["categories"]] == list(EXPECTED.keys())

    def test_icecream_subcats(self, menu):
        ic = [i for i in menu["items"] if i["category"] == "icecream"]
        assert len([i for i in ic if i["subcategory"] == "Scoop & Slice"]) == 20
        cup = sorted(i["name"] for i in ic if i["subcategory"] == "Cup")
        assert cup == sorted(["Vanilla", "Strawberry", "Butterscotch", "Orange", "Pineapple", "Custard Apple", "Jackfruit"])

    def test_no_dup_names_within_category(self, menu):
        keys = [(i["category"], i.get("subcategory"), i["name"].lower()) for i in menu["items"]]
        assert len(keys) == len(set(keys))

    def test_no_mongo_id(self, menu):
        assert all("_id" not in i for i in menu["items"])


# Admin auth
class TestAdminAuth:
    def test_verify_no_key(self):
        assert requests.get(f"{BASE_URL}/api/admin/verify").status_code == 401

    def test_verify_wrong_key(self):
        assert requests.get(f"{BASE_URL}/api/admin/verify", headers={"X-Admin-Key": "wrong"}).status_code == 401

    def test_verify_ok(self):
        r = requests.get(f"{BASE_URL}/api/admin/verify", headers=H)
        assert r.status_code == 200 and r.json()["ok"] is True

    def test_put_no_key(self):
        assert requests.put(f"{BASE_URL}/api/menu/fruits-apple", json={"price": "1"}).status_code == 401

    def test_post_no_key(self):
        assert requests.post(f"{BASE_URL}/api/menu", json={"name": "TEST_x", "category": "fruits"}).status_code == 401


# Update flow (reverted)
class TestMenuUpdate:
    def test_update_and_revert(self, menu):
        orig = next(i for i in menu["items"] if i["id"] == "fruits-papaya")
        r = requests.put(f"{BASE_URL}/api/menu/fruits-papaya", json={"price": "55", "available": False}, headers=H)
        try:
            assert r.status_code == 200
            assert r.json()["price"] == "55" and r.json()["available"] is False
            g = requests.get(f"{BASE_URL}/api/menu").json()["items"]
            p = next(i for i in g if i["id"] == "fruits-papaya")
            assert p["price"] == "55" and p["available"] is False
        finally:
            rv = requests.put(f"{BASE_URL}/api/menu/fruits-papaya",
                              json={"price": orig["price"], "available": orig["available"]}, headers=H)
            assert rv.status_code == 200
            assert rv.json()["price"] == orig["price"] and rv.json()["available"] == orig["available"]

    def test_update_404(self):
        assert requests.put(f"{BASE_URL}/api/menu/nope-xyz", json={"price": "1"}, headers=H).status_code == 404

    def test_update_empty_400(self):
        assert requests.put(f"{BASE_URL}/api/menu/fruits-apple", json={}, headers=H).status_code == 400


# Create flow
class TestMenuCreate:
    def test_create_and_duplicate(self):
        payload = {"name": "TEST_Zz Drink", "category": "drinks"}
        r = requests.post(f"{BASE_URL}/api/menu", json=payload, headers=H)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["id"] == "drinks-test-zz-drink" and d["available"] is True and "_id" not in d
        g = requests.get(f"{BASE_URL}/api/menu").json()["items"]
        assert any(i["id"] == d["id"] for i in g)
        r2 = requests.post(f"{BASE_URL}/api/menu", json=payload, headers=H)
        assert r2.status_code == 409

    def test_duplicate_seed_item(self):
        r = requests.post(f"{BASE_URL}/api/menu", json={"name": "Apple", "category": "fruits"}, headers=H)
        assert r.status_code == 409

    def test_unknown_category(self):
        r = requests.post(f"{BASE_URL}/api/menu", json={"name": "TEST_q", "category": "bogus"}, headers=H)
        assert r.status_code == 400
