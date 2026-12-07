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
        cls.test_email = "e2e_master_2026@example.com"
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
        self.assertGreaterEqual(body["total_foods"], 140)

        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)
        self.assertEqual(self.client.get("/api/admin/users").status_code, 401)
        self.assertEqual(self.client.get("/api/admin/analytics").status_code, 401)

    def test_02_signup_login_logout_cross_device_and_profile(self):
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
            self.assertEqual(signup_resp.status_code, 400)
            login_resp = self.client.post(
                "/api/auth/login",
                json={"email": self.test_email, "password": self.test_password},
            )
            self.assertEqual(login_resp.status_code, 200)
            token = login_resp.json()["access_token"]

        headers = {"Authorization": f"Bearer {token}"}
        dup = self.client.post(
            "/api/auth/signup",
            json={"full_name": "Dup", "email": self.test_email, "password": self.test_password},
        )
        self.assertEqual(dup.status_code, 400)

        me = self.client.get("/api/auth/me", headers=headers)
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["email"], self.test_email)

        upd = self.client.put("/api/auth/me", headers=headers, json={"daily_protein_target": 120.0})
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.json()["daily_protein_target"], 120.0)

        out = self.client.post("/api/auth/logout", headers=headers)
        self.assertEqual(out.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me", headers=headers).status_code, 401)

        login2 = self.client.post(
            "/api/auth/login",
            json={"email": self.test_email, "password": self.test_password},
        )
        self.assertEqual(login2.status_code, 200)
        self.assertEqual(login2.json()["user"]["daily_protein_target"], 120.0)
        self.__class__.user_token = login2.json()["access_token"]

    def test_03_global_food_search_multilingual_and_24_nutrients(self):
        for q in ["Idli", "இட்லி", "தோசை", "சோயா", "muttai", "kollu", "Salmon", "Jollof", "Makhana", "Kimchi"]:
            r = self.client.get(f"/api/foods?search={q}")
            self.assertEqual(r.status_code, 200, f"Search failed for {q}")
            self.assertGreater(len(r.json()), 0, f"Expected DB match for '{q}'")

        # Check Almonds has Vitamin E, Magnesium, Water, Zinc
        alm = self.client.get("/api/foods?search=Almonds").json()[0]
        self.assertIsNotNone(alm["vitamin_e_mg"])
        self.assertIsNotNone(alm["water_g"])
        self.assertIsNotNone(alm["zinc_mg"])

    def test_04_scanner_image_multi_plate_per_100g_and_history(self):
        headers = {"Authorization": f"Bearer {self.__class__.user_token}"}
        img_buf = self._create_dummy_image()

        scan_r = self.client.post(
            "/api/scanner/scan-image",
            headers=headers,
            files={"file": ("plate.jpg", img_buf, "image/jpeg")},
            data={
                "custom_hint": "Steamed Idli, Sambar",
                "portion_multiplier": "1.0",
                "scan_mode": "upload",
                "preparation_style": "cooked",
            },
        )
        self.assertEqual(scan_r.status_code, 200)
        data = scan_r.json()
        self.assertTrue(data["is_multi_food_plate"])
        self.assertGreaterEqual(len(data["recognized_items"]), 2)
        self.assertIn("per_100g", data)
        self.assertIn("water_g", data["per_100g"])
        self.assertIn("zinc_mg", data["per_100g"])
        scan_id = data["scan_id"]
        self.assertIsNotNone(scan_id)

        # Correct food & edit portion
        corr_r = self.client.post(
            "/api/scanner/confirm-plate",
            headers=headers,
            json={
                "scan_id": scan_id,
                "items": [
                    {"food_name": "Raw Almonds", "portion_multiplier": 1.0, "preparation_style": "raw"},
                    {"food_name": "Whole Chicken Egg (Boiled Large)", "portion_multiplier": 2.0, "preparation_style": "cooked"},
                ],
                "scan_mode": "correction",
            },
        )
        self.assertEqual(corr_r.status_code, 200)
        self.assertGreater(corr_r.json()["protein"], 15.0)
        self.assertIsNotNone(corr_r.json()["vitamin_e_mg"])

        hist = self.client.get("/api/scanner/history", headers=headers)
        self.assertEqual(hist.status_code, 200)
        self.assertTrue(any(h["id"] == scan_id and h["is_corrected"] for h in hist.json()))

    def test_05_assistant_english_tamil_tanglish_and_module5_questions(self):
        headers = {"Authorization": f"Bearer {self.__class__.user_token}"}

        queries = [
            ("What are the nutrients in almonds?", "en"),
            ("How much protein is in 100g of soya chunks?", "en"),
            ("What are the benefits of spinach?", "en"),
            ("Tell me the nutrition details of dosa.", "en"),
            ("How much fiber does an apple contain?", "en"),
            ("What nutrients are available in chicken?", "en"),
            ("Explain the nutrition of traditional Tamil foods.", "en"),
            ("இந்த உணவில் எவ்வளவு protein இருக்கு?", "ta"),
            ("Soya chunks-ku alternative enna?", "tanglish"),
        ]
        for msg, expected_lang in queries:
            r = self.client.post("/api/assistant/chat", headers=headers, json={"message": msg})
            self.assertEqual(r.status_code, 200, f"Assistant failed for: {msg}")
            body = r.json()
            self.assertEqual(body["language_detected"], expected_lang)
            self.assertTrue(len(body["reply"]) > 20)

        # Verify 100g scaling for Soya Chunks (52g protein per 100g dry)
        r_100 = self.client.post(
            "/api/assistant/chat",
            headers=headers,
            json={"message": "How much protein is in 100g of soya chunks?"},
        )
        self.assertIn("52", r_100.json()["reply"])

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
        self.assertEqual(len(gen.json()["meals"]), 4)

    def test_07_admin_authorization_analytics_upload_and_crud(self):
        user_headers = {"Authorization": f"Bearer {self.__class__.user_token}"}
        self.assertEqual(self.client.get("/api/admin/users", headers=user_headers).status_code, 403)
        self.assertEqual(self.client.get("/api/admin/analytics", headers=user_headers).status_code, 403)

        adm_login = self.client.post(
            "/api/auth/login",
            json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
        )
        self.assertEqual(adm_login.status_code, 200)
        adm_headers = {"Authorization": f"Bearer {adm_login.json()['access_token']}"}

        # Admin stats & analytics
        stats_r = self.client.get("/api/admin/stats", headers=adm_headers)
        self.assertEqual(stats_r.status_code, 200)
        self.assertIn("daily_scans", stats_r.json())
        self.assertIn("weekly_scans", stats_r.json())
        self.assertIn("monthly_scans", stats_r.json())

        ana_r = self.client.get("/api/admin/analytics", headers=adm_headers)
        self.assertEqual(ana_r.status_code, 200)
        self.assertIn("daily_scan_series", ana_r.json())
        self.assertIn("frequently_scanned_foods", ana_r.json())

        # User list & activity
        users_r = self.client.get(f"/api/admin/users?search={self.test_email}", headers=adm_headers)
        self.assertEqual(users_r.status_code, 200)
        uid = users_r.json()[0]["id"]

        act_r = self.client.get(f"/api/admin/users/{uid}/activity", headers=adm_headers)
        self.assertEqual(act_r.status_code, 200)
        self.assertGreater(len(act_r.json()["scans"]), 0)

        # Admin image upload
        img_buf = self._create_dummy_image()
        up_r = self.client.post(
            "/api/admin/upload-image",
            headers=adm_headers,
            files={"file": ("food.jpg", img_buf, "image/jpeg")},
        )
        self.assertEqual(up_r.status_code, 200)
        self.assertTrue(up_r.json()["image_url"].startswith("data:image/jpeg;base64,"))

        # Admin Food CRUD with 24 nutrients
        f_create = self.client.post(
            "/api/admin/foods",
            headers=adm_headers,
            json={
                "name": "E2E Test Millet Bowl",
                "tamil_name": "தினை பவுல்",
                "region_origin": "Tamil Nadu",
                "category": "Traditional Indian foods",
                "calories": 240,
                "protein": 12,
                "carbs": 38,
                "fats": 4,
                "fiber": 6,
                "zinc_mg": 1.8,
                "vitamin_e_mg": 0.9,
                "water_g": 120,
                "nutrition_source": "ICMR-NIN IFCT 2017",
                "image_url": up_r.json()["image_url"],
            },
        )
        self.assertEqual(f_create.status_code, 200)
        fid = f_create.json()["id"]
        self.assertEqual(f_create.json()["zinc_mg"], 1.8)

        f_del = self.client.delete(f"/api/admin/foods/{fid}", headers=adm_headers)
        self.assertEqual(f_del.status_code, 200)


if __name__ == "__main__":
    unittest.main()
