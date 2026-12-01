import io
import os
import sys
import unittest
from pathlib import Path
from PIL import Image
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.main import app, startup_db_seed  # noqa: E402
from app.config import settings  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.models import User  # noqa: E402


class DhasaEndToEndTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        startup_db_seed()
        cls.client = TestClient(app)
        cls.test_email = "e2e_user_2026@example.com"
        cls.test_password = "StrongPassword123!"

    @classmethod
    def tearDownClass(cls):
        db = SessionLocal()
        try:
            u = db.query(User).filter(User.email == cls.test_email).first()
            if u:
                db.delete(u)
                db.commit()
        finally:
            db.close()

    def _create_dummy_image(self):
        img = Image.new("RGB", (64, 64), color=(210, 210, 200))
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        buf.seek(0)
        return buf

    def test_01_health_and_unauthenticated_protection(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["status"], "healthy")
        self.assertGreaterEqual(body["total_foods"], 130)

        # Private endpoints must reject unauthenticated requests
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)
        self.assertEqual(self.client.get("/api/admin/users").status_code, 401)

    def test_02_signup_login_logout_cross_device_and_profile(self):
        # Signup or login cleanly
        signup_resp = self.client.post(
            "/api/auth/signup",
            json={
                "full_name": "E2E Tester",
                "email": self.test_email,
                "password": self.test_password,
            },
        )
        if signup_resp.status_code == 200:
            token = signup_resp.json()["access_token"]
            self.assertNotIn("hashed_password", signup_resp.json()["user"])
        else:
            # Already exists from prior run -> verify duplicate validation
            self.assertEqual(signup_resp.status_code, 400)
            login_resp = self.client.post(
                "/api/auth/login",
                json={"email": self.test_email, "password": self.test_password},
            )
            self.assertEqual(login_resp.status_code, 200)
            token = login_resp.json()["access_token"]

        headers = {"Authorization": f"Bearer {token}"}

        # Duplicate email rejected
        dup = self.client.post(
            "/api/auth/signup",
            json={"full_name": "Dup", "email": self.test_email, "password": self.test_password},
        )
        self.assertEqual(dup.status_code, 400)

        # Profile GET & PUT
        me = self.client.get("/api/auth/me", headers=headers)
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["email"], self.test_email)

        upd = self.client.put("/api/auth/me", headers=headers, json={"daily_protein_target": 120.0})
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.json()["daily_protein_target"], 120.0)

        # Logout revokes current token
        out = self.client.post("/api/auth/logout", headers=headers)
        self.assertEqual(out.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me", headers=headers).status_code, 401)

        # Login from "another device" works with same email + password
        login2 = self.client.post(
            "/api/auth/login",
            json={"email": self.test_email, "password": self.test_password},
        )
        self.assertEqual(login2.status_code, 200)
        self.assertEqual(login2.json()["user"]["daily_protein_target"], 120.0)
        self.__class__.user_token = login2.json()["access_token"]

    def test_03_global_food_search_multilingual(self):
        for q in ["Idli", "இட்லி", "தோசை", "சோயா", "muttai", "kollu", "Salmon", "Jollof"]:
            r = self.client.get(f"/api/foods?search={q}")
            self.assertEqual(r.status_code, 200, f"Search failed for {q}")
            self.assertGreater(len(r.json()), 0, f"Expected DB match for '{q}'")

        for reg in ["Tamil Nadu", "Asia", "Europe", "America", "Africa"]:
            r = self.client.get(f"/api/foods?region={reg}")
            self.assertEqual(r.status_code, 200)
            self.assertGreater(len(r.json()), 0, f"Expected foods for region '{reg}'")

    def test_04_scanner_image_multi_plate_correction_and_history(self):
        headers = {"Authorization": f"Bearer {self.__class__.user_token}"}
        img_buf = self._create_dummy_image()

        # Upload image with multi-food hint
        scan_r = self.client.post(
            "/api/scanner/scan-image",
            headers=headers,
            files={"file": ("plate.jpg", img_buf, "image/jpeg")},
            data={"custom_hint": "Steamed Idli, Sambar", "portion_multiplier": "1.0", "scan_mode": "upload"},
        )
        self.assertEqual(scan_r.status_code, 200)
        data = scan_r.json()
        self.assertTrue(data["is_multi_food_plate"])
        self.assertGreaterEqual(len(data["recognized_items"]), 2)
        scan_id = data["scan_id"]
        self.assertIsNotNone(scan_id)

        # Correct food & edit portion
        corr_r = self.client.post(
            "/api/scanner/confirm-plate",
            headers=headers,
            json={
                "scan_id": scan_id,
                "items": [
                    {"food_name": "Steamed Idli", "portion_multiplier": 1.5},
                    {"food_name": "Whole Chicken Egg (Boiled Large)", "portion_multiplier": 2.0},
                ],
                "scan_mode": "correction",
            },
        )
        self.assertEqual(corr_r.status_code, 200)
        self.assertGreater(corr_r.json()["protein"], 15.0)

        # Scan history persisted
        hist = self.client.get("/api/scanner/history", headers=headers)
        self.assertEqual(hist.status_code, 200)
        self.assertTrue(any(h["id"] == scan_id and h["is_corrected"] for h in hist.json()))

    def test_05_assistant_english_tamil_tanglish_and_followup(self):
        headers = {"Authorization": f"Bearer {self.__class__.user_token}"}

        # 1. English
        r_en = self.client.post("/api/assistant/chat", headers=headers, json={"message": "How much protein is in Soya Chunks?"})
        self.assertEqual(r_en.status_code, 200)
        self.assertEqual(r_en.json()["language_detected"], "en")
        self.assertIn("Soya", r_en.json()["reply"])

        # 2. Tamil
        r_ta = self.client.post("/api/assistant/chat", headers=headers, json={"message": "இந்த உணவில் எவ்வளவு protein இருக்கு?"})
        self.assertEqual(r_ta.status_code, 200)
        self.assertEqual(r_ta.json()["language_detected"], "ta")

        # 3. Tanglish
        r_tg = self.client.post("/api/assistant/chat", headers=headers, json={"message": "Soya chunks-ku alternative enna?"})
        self.assertEqual(r_tg.status_code, 200)
        self.assertEqual(r_tg.json()["language_detected"], "tanglish")
        self.assertTrue(len(r_tg.json()["reply"]) > 20)

        # 4. History persisted
        hist = self.client.get("/api/assistant/history", headers=headers)
        self.assertEqual(hist.status_code, 200)
        self.assertGreaterEqual(len(hist.json()), 6)

    def test_06_diet_charts_and_recommendations(self):
        headers = {"Authorization": f"Bearer {self.__class__.user_token}"}

        rec = self.client.post(
            "/api/recommendations",
            headers=headers,
            json={"dietary_preference": "vegetarian", "daily_budget_inr": 180.0},
        )
        self.assertEqual(rec.status_code, 200)
        self.assertGreater(len(rec.json()["recommended_meals"]), 0)

        gen = self.client.post(
            "/api/diet-charts/generate",
            headers=headers,
            json={"dietary_preference": "vegetarian", "region_style": "South Indian & Tamil", "target_calories": 2000, "target_protein": 85},
        )
        self.assertEqual(gen.status_code, 200)
        chart = gen.json()
        self.assertEqual(len(chart["meals"]), 4)

        # Replace meal
        rep = self.client.post(
            "/api/diet-charts/replace-meal",
            headers=headers,
            json={
                "slot": "Lunch",
                "current_food_name": chart["meals"][1]["name"],
                "dietary_preference": "vegetarian",
                "region_style": "South Indian & Tamil",
            },
        )
        self.assertEqual(rep.status_code, 200)

        # Save, list, delete
        sv = self.client.post(
            "/api/diet-charts",
            headers=headers,
            json={
                "title": "E2E Veg Chart",
                "dietary_preference": "vegetarian",
                "region_style": "South Indian & Tamil",
                "budget_tier": "affordable",
                "target_calories": 2000,
                "target_protein": 85,
                "chart_data": chart,
            },
        )
        self.assertEqual(sv.status_code, 200)
        chart_id = sv.json()["id"]

        listed = self.client.get("/api/diet-charts", headers=headers)
        self.assertEqual(listed.status_code, 200)
        self.assertTrue(any(c["id"] == chart_id for c in listed.json()))

        deleted = self.client.delete(f"/api/diet-charts/{chart_id}", headers=headers)
        self.assertEqual(deleted.status_code, 200)

    def test_07_admin_authorization_and_crud(self):
        user_headers = {"Authorization": f"Bearer {self.__class__.user_token}"}
        # Regular user must get 403
        self.assertEqual(self.client.get("/api/admin/users", headers=user_headers).status_code, 403)
        self.assertEqual(
            self.client.post("/api/admin/foods", headers=user_headers, json={"name": "Hack Food"}).status_code,
            403,
        )

        # Admin login
        adm_login = self.client.post(
            "/api/auth/login",
            json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
        )
        self.assertEqual(adm_login.status_code, 200)
        adm_headers = {"Authorization": f"Bearer {adm_login.json()['access_token']}"}

        # Admin stats & user search (never expose hashed_password)
        users_r = self.client.get(f"/api/admin/users?search={self.test_email}", headers=adm_headers)
        self.assertEqual(users_r.status_code, 200)
        users = users_r.json()
        self.assertEqual(len(users), 1)
        self.assertNotIn("hashed_password", users[0])
        self.assertNotIn("password", users[0])

        # Suspend & reactivate user
        uid = users[0]["id"]
        susp = self.client.patch(f"/api/admin/users/{uid}", headers=adm_headers, json={"account_status": "suspended"})
        self.assertEqual(susp.status_code, 200)
        blocked_login = self.client.post(
            "/api/auth/login",
            json={"email": self.test_email, "password": self.test_password},
        )
        self.assertEqual(blocked_login.status_code, 403)

        act = self.client.patch(f"/api/admin/users/{uid}", headers=adm_headers, json={"account_status": "active"})
        self.assertEqual(act.status_code, 200)

        # Admin Food CRUD
        f_create = self.client.post(
            "/api/admin/foods",
            headers=adm_headers,
            json={
                "name": "E2E Test Millet Bowl",
                "tamil_name": "தினை பவுல்",
                "region_origin": "Tamil Nadu",
                "calories": 240,
                "protein": 12,
                "carbs": 38,
                "fats": 4,
                "fiber": 6,
                "nutrition_source": "ICMR-NIN IFCT 2017",
            },
        )
        self.assertEqual(f_create.status_code, 200)
        fid = f_create.json()["id"]

        f_upd = self.client.put(f"/api/admin/foods/{fid}", headers=adm_headers, json={"protein": 14.5})
        self.assertEqual(f_upd.status_code, 200)
        self.assertEqual(f_upd.json()["protein"], 14.5)

        f_del = self.client.delete(f"/api/admin/foods/{fid}", headers=adm_headers)
        self.assertEqual(f_del.status_code, 200)


if __name__ == "__main__":
    unittest.main()
