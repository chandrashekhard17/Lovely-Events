# Menu image tests: every item has a distinct, servable webp; startup re-seed of empty images; custom image/price preserved
import os
import hashlib
import subprocess
import time
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
FE_ENV = dotenv_values(ROOT / "frontend" / ".env")
BE_ENV = dotenv_values(ROOT / "backend" / ".env")
BASE_URL = (os.environ.get("REACT_APP_BACKEND_URL") or FE_ENV.get("REACT_APP_BACKEND_URL") or "http://localhost:8000").rstrip("/")
H = {"X-Admin-Key": os.environ.get("ADMIN_KEY") or BE_ENV.get("ADMIN_KEY", "")}


def get_items():
    r = requests.get(f"{BASE_URL}/api/menu", timeout=30)
    assert r.status_code == 200
    return {i["id"]: i for i in r.json()["items"]}


def restart_backend():
    subprocess.run(["sudo", "supervisorctl", "restart", "backend"], check=True, capture_output=True)
    for _ in range(60):
        try:
            if requests.get(f"{BASE_URL}/api/menu", timeout=5).status_code == 200:
                return
        except Exception:
            pass
        time.sleep(1)
    pytest.fail("backend did not come back")


# Image paths and files
class TestMenuImages:
    def test_all_items_have_image_path(self):
        items = get_items()
        seed = [i for i in items.values() if not i["id"].startswith("drinks-test")]
        assert len(seed) == 100, len(seed)
        for i in seed:
            assert i["image"] == f"/menu/{i['id']}.webp", (i["id"], i["image"])

    def test_all_images_served_and_distinct(self):
        items = [i for i in get_items().values() if not i["id"].startswith("drinks-test")]
        hashes = {}
        bad = []
        for i in items:
            r = requests.get(BASE_URL + i["image"], timeout=30)
            if r.status_code != 200 or "image/webp" not in r.headers.get("content-type", ""):
                bad.append((i["id"], r.status_code, r.headers.get("content-type")))
                continue
            assert r.content[:4] == b"RIFF" and r.content[8:12] == b"WEBP", i["id"]
            hashes[i["id"]] = hashlib.md5(r.content).hexdigest()
        assert not bad, bad
        assert len(set(hashes.values())) == len(hashes) == 100


# Startup robustness (reverts its own edits)
class TestStartupReseed:
    def test_empty_reassigned_custom_preserved(self):
        try:
            assert requests.put(f"{BASE_URL}/api/menu/beeda-sada-beeda", json={"image": ""}, headers=H).json()["image"] is None
            r = requests.put(f"{BASE_URL}/api/menu/kids-popcorn",
                             json={"image": "https://example.com/x.jpg", "price": "123"}, headers=H)
            assert r.status_code == 200 and r.json()["image"] == "https://example.com/x.jpg"
            restart_backend()
            items = get_items()
            assert items["beeda-sada-beeda"]["image"] == "/menu/beeda-sada-beeda.webp"
            assert items["kids-popcorn"]["image"] == "https://example.com/x.jpg"
            assert items["kids-popcorn"]["price"] == "123"
            assert len([i for i in items.values() if not i["id"].startswith("drinks-test")]) == 100
        finally:
            requests.put(f"{BASE_URL}/api/menu/beeda-sada-beeda", json={"image": "/menu/beeda-sada-beeda.webp"}, headers=H)
            rv = requests.put(f"{BASE_URL}/api/menu/kids-popcorn",
                              json={"image": "/menu/kids-popcorn.webp", "price": ""}, headers=H)
            assert rv.json()["image"] == "/menu/kids-popcorn.webp" and rv.json()["price"] is None
