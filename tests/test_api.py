"""End-to-end API tests for ExamSetu (OTP Auth, Admin User CRUD, Admin Question CRUD, Mock Tests, 1-mark scoring)."""

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from config import AppConfig
from seed_data import get_seed_questions
from server import create_server


class ExamSetuApiTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmpdir = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls.tmpdir.name) / "test_examsetu.db"
        cls.cfg = AppConfig(
            db_backend="sqlite",
            mysql_host="127.0.0.1",
            mysql_port=3306,
            mysql_user="root",
            mysql_password="",
            mysql_database="examsetu",
            sqlite_path=cls.db_path,
            host="127.0.0.1",
            port=0,
        )
        cls.srv = create_server(cls.cfg)
        cls.port = cls.srv.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.tmpdir.cleanup()

    def _req(self, method: str, path: str, body: dict | None = None, token: str | None = None) -> tuple[int, dict]:
        headers = {}
        data = None
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            try:
                return err.code, json.loads(err.read().decode("utf-8"))
            finally:
                err.close()

    def _login(self, username: str, password: str) -> str:
        status, data = self._req("POST", "/api/auth/login", {"username": username, "password": password})
        self.assertEqual(status, 200)
        return data["token"]

    def test_01_seed_minimum_counts_and_health(self):
        status, health = self._req("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(health["ok"])

        status, qdata = self._req("GET", "/api/questions?scope=verified")
        self.assertEqual(status, 200)
        verified = qdata["questions"]
        self.assertTrue(all(q["status"] == "verified" and q["marks"] == 1 for q in verified))

        gk_qs = [q for q in verified if q["subject"] == "gk"]
        cbse_sci_qs = [
            q for q in verified
            if q["exam_category"] == "school_exam" and q["exam_name"] == "CBSE" and q["grade"] == "Class 10" and q["subject"] == "science"
        ]
        patwari_qs = [q for q in verified if q["exam_name"] == "Patwari"]

        self.assertGreaterEqual(len(gk_qs), 4)
        self.assertGreaterEqual(len(cbse_sci_qs), 4)
        self.assertGreaterEqual(len(patwari_qs), 8)
        self.assertTrue(any(q.get("image_data") for q in verified))
        self.assertTrue(any(q.get("content_gu") for q in verified))

    def test_02_otp_registration_and_password_reset_via_mobile(self):
        # 1. Request registration OTP
        status, otp_res = self._req(
            "POST",
            "/api/auth/send-otp",
            {"mobile_number": "+91 98765 43210", "purpose": "register"},
        )
        self.assertEqual(status, 200)
        otp_code = otp_res["demo_otp"]
        self.assertEqual(len(otp_code), 6)

        # Wrong OTP fails
        status, _ = self._req(
            "POST",
            "/api/auth/verify-otp-register",
            {
                "mobile_number": "9876543210",
                "otp_code": "000000",
                "username": "aman_otp",
                "display_name": "Aman Tiwari",
                "preferred_medium": "hi",
                "password": "pass1234",
            },
        )
        self.assertEqual(status, 400)

        # Valid OTP registers & logs in
        status, reg = self._req(
            "POST",
            "/api/auth/verify-otp-register",
            {
                "mobile_number": "9876543210",
                "otp_code": otp_code,
                "username": "aman_otp",
                "display_name": "Aman Tiwari",
                "preferred_medium": "hi",
                "password": "pass1234",
            },
        )
        self.assertEqual(status, 201)
        self.assertEqual(reg["user"]["mobile_number"], "9876543210")

        # Can login using mobile number
        status, mob_login = self._req("POST", "/api/auth/login", {"username": "9876543210", "password": "pass1234"})
        self.assertEqual(status, 200)
        self.assertEqual(mob_login["user"]["username"], "aman_otp")

        # 2. Password reset via Mobile OTP
        status, reset_otp_res = self._req(
            "POST",
            "/api/auth/send-otp",
            {"mobile_number": "9876543210", "purpose": "reset_password"},
        )
        self.assertEqual(status, 200)
        reset_code = reset_otp_res["demo_otp"]

        status, reset_ok = self._req(
            "POST",
            "/api/auth/reset-password-otp",
            {"mobile_number": "9876543210", "otp_code": reset_code, "new_password": "newpass789"},
        )
        self.assertEqual(status, 200)
        self.assertTrue(reset_ok["ok"])

        # Old password must fail; new password succeeds
        status, _ = self._req("POST", "/api/auth/login", {"username": "aman_otp", "password": "pass1234"})
        self.assertEqual(status, 401)
        status, _ = self._req("POST", "/api/auth/login", {"username": "aman_otp", "password": "newpass789"})
        self.assertEqual(status, 200)

    def test_03_admin_user_management_add_deactivate_delete(self):
        admin_token = self._login("admin", "admin123")
        student_token = self._login("student1", "student123")

        # Student cannot access admin users
        status, _ = self._req("GET", "/api/admin/users", token=student_token)
        self.assertEqual(status, 403)

        # Admin creates a new user
        status, created = self._req(
            "POST",
            "/api/admin/users",
            {
                "username": "kavita_01",
                "display_name": "Kavita Joshi",
                "mobile_number": "9123456789",
                "role": "student",
                "preferred_medium": "en",
                "password": "secret123",
            },
            token=admin_token,
        )
        self.assertEqual(status, 201)
        uid = created["user"]["id"]
        self.assertTrue(created["user"]["is_active"])

        # User logs in
        k_token = self._login("kavita_01", "secret123")

        # Admin deactivates user -> existing token invalidated & login blocked
        status, deact = self._req("PATCH", f"/api/admin/users/{uid}", {"is_active": False}, token=admin_token)
        self.assertEqual(status, 200)
        self.assertFalse(deact["user"]["is_active"])

        status, _ = self._req("GET", "/api/auth/me", token=k_token)
        self.assertEqual(status, 401)

        status, _ = self._req("POST", "/api/auth/login", {"username": "kavita_01", "password": "secret123"})
        self.assertEqual(status, 403)

        # Admin reactivates user -> login works again
        status, react = self._req("PATCH", f"/api/admin/users/{uid}", {"is_active": True}, token=admin_token)
        self.assertEqual(status, 200)
        self.assertTrue(react["user"]["is_active"])
        _ = self._login("kavita_01", "secret123")

        # Admin deletes user
        status, del_res = self._req("DELETE", f"/api/admin/users/{uid}", token=admin_token)
        self.assertEqual(status, 200)
        self.assertTrue(del_res["ok"])

    def test_04_mock_tests_1_mark_and_review_explanations(self):
        student_token = self._login("student1", "student123")

        # School Exam: CBSE Class 10 Science
        status, cbse_start = self._req(
            "POST",
            "/api/mock-tests/start",
            {
                "exam_category": "school_exam",
                "exam_name": "CBSE",
                "grade": "Class 10",
                "medium": "en",
                "subject": "science",
                "topic": "all",
                "num_questions": 5,
            },
            token=student_token,
        )
        self.assertEqual(status, 201)
        mock_id = cbse_start["mock_test"]["id"]
        qs = cbse_start["questions"]
        self.assertEqual(len(qs), 5)

        _, all_verified = self._req("GET", "/api/questions?scope=verified&exam_name=CBSE")
        ans_lookup = {q["id"]: q for q in all_verified["questions"]}

        answers_payload = {}
        for idx, q in enumerate(qs):
            full_q = ans_lookup[q["id"]]
            if idx < 3:
                if full_q["qtype"] == "objective":
                    answers_payload[str(q["id"])] = {"selectedIndex": full_q["content_en"]["correctIndex"]}
                elif full_q["qtype"] == "true_false":
                    answers_payload[str(q["id"])] = {"selectedBool": full_q["content_en"]["correctBool"]}
                elif full_q["qtype"] in {"one_word", "fill_blank"}:
                    answers_payload[str(q["id"])] = {"text": full_q["content_en"]["answer"]}
                elif full_q["qtype"] == "matching":
                    answers_payload[str(q["id"])] = {"pairs": {str(i): i for i in range(len(full_q["content_en"]["pairs"]))}}
            elif idx == 3:
                if full_q["qtype"] == "objective":
                    answers_payload[str(q["id"])] = {"selectedIndex": (full_q["content_en"]["correctIndex"] + 1) % 4}
                elif full_q["qtype"] == "true_false":
                    answers_payload[str(q["id"])] = {"selectedBool": not full_q["content_en"]["correctBool"]}
                elif full_q["qtype"] in {"one_word", "fill_blank"}:
                    answers_payload[str(q["id"])] = {"text": "wrong_xyz"}
                elif full_q["qtype"] == "matching":
                    n = len(full_q["content_en"]["pairs"])
                    answers_payload[str(q["id"])] = {"pairs": {str(i): (i + 1) % n for i in range(n)}}

        status, submit_res = self._req(
            "POST",
            f"/api/mock-tests/{mock_id}/submit",
            {"answers": answers_payload, "time_taken_sec": 75},
            token=student_token,
        )
        self.assertEqual(status, 200)
        res = submit_res["result"]
        self.assertEqual(res["score"], 3)
        self.assertEqual(res["total_marks"], 5)
        self.assertEqual(res["marks_per_question"], 1)
        self.assertEqual(len(submit_res["review"]), 5)
        for item in submit_res["review"]:
            self.assertIn("explanation", item["question"]["content_en"])

    def test_05_student_submit_admin_verify_modify_delete(self):
        student_token = self._login("student2", "student123")
        admin_token = self._login("admin", "admin123")

        unique_topic = "Heredity & Evolution Review"
        status, created = self._req(
            "POST",
            "/api/questions",
            {
                "qtype": "objective",
                "exam_category": "school_exam",
                "exam_name": "CBSE",
                "grade": "Class 10",
                "subject": "science",
                "topic": unique_topic,
                "difficulty": "easy",
                "publish_immediately": True,
                "content_en": {
                    "prompt": "Who is known as the Father of Genetics?",
                    "options": ["Darwin", "Mendel", "Pasteur", "Hooke"],
                    "correctIndex": 1,
                    "explanation": "Gregor Mendel discovered the laws of inheritance.",
                },
            },
            token=student_token,
        )
        self.assertEqual(status, 201)
        q_id = created["question"]["id"]
        self.assertEqual(created["question"]["status"], "pending")

        # Admin verifies
        status, ver = self._req(
            "POST",
            f"/api/admin/questions/{q_id}/verify",
            {"action": "verify", "admin_note": "Approved"},
            token=admin_token,
        )
        self.assertEqual(status, 200)
        self.assertEqual(ver["question"]["status"], "verified")

        # Admin modifies verified question
        status, mod = self._req(
            "PUT",
            f"/api/questions/{q_id}",
            {
                "qtype": "objective",
                "exam_category": "school_exam",
                "exam_name": "CBSE",
                "grade": "Class 10",
                "subject": "science",
                "topic": unique_topic,
                "difficulty": "medium",
                "content_en": {
                    "prompt": "Who is called the Father of Modern Genetics?",
                    "options": ["Charles Darwin", "Gregor Mendel", "Louis Pasteur", "Robert Hooke"],
                    "correctIndex": 1,
                    "explanation": "Gregor Mendel formulated the laws of inheritance using pea plants.",
                },
            },
            token=admin_token,
        )
        self.assertEqual(status, 200)
        self.assertEqual(mod["question"]["difficulty"], "medium")

        # Admin deletes question
        status, deleted = self._req("DELETE", f"/api/questions/{q_id}", token=admin_token)
        self.assertEqual(status, 200)
        self.assertTrue(deleted["ok"])

        # Seed counts & SQL export check
        root = Path(__file__).resolve().parent.parent
        self.assertTrue((root / "sql" / "schema.sql").is_file())
        self.assertTrue((root / "sql" / "seed_questions.sql").is_file())
        self.assertGreaterEqual(len(get_seed_questions(1, 2, 3)), 30)

    def test_06_competitive_negative_marking_gujarati_photo_and_history_review(self):
        student_token = self._login("student1", "student123")
        admin_token = self._login("admin", "admin123")

        # Competitive exam in Gujarati medium -> +1 correct, -1 wrong
        status, comp_start = self._req(
            "POST",
            "/api/mock-tests/start",
            {
                "exam_category": "competitive",
                "exam_name": "General GK",
                "state_name": "National",
                "medium": "gu",
                "subject": "all",
                "topic": "all",
                "num_questions": 4,
            },
            token=student_token,
        )
        self.assertEqual(status, 201)
        self.assertEqual(comp_start["mock_test"]["negative_marks_per_wrong"], 1)
        self.assertEqual(comp_start["mock_test"]["per_question_time_sec"], 60)
        mock_id = comp_start["mock_test"]["id"]
        qs = comp_start["questions"]
        self.assertEqual(len(qs), 4)

        _, all_verified = self._req("GET", "/api/questions?scope=verified&exam_name=General+GK")
        ans_lookup = {q["id"]: q for q in all_verified["questions"]}

        # 1 correct (+1), 2 wrong (-2), 1 skipped (0) => total score = -1
        answers_payload = {}
        for idx, q in enumerate(qs):
            full_q = ans_lookup[q["id"]]
            c_gu = full_q["content_gu"]
            if idx == 0:
                if full_q["qtype"] == "objective":
                    answers_payload[str(q["id"])] = {"selectedIndex": c_gu["correctIndex"]}
                elif full_q["qtype"] == "true_false":
                    answers_payload[str(q["id"])] = {"selectedBool": c_gu["correctBool"]}
                elif full_q["qtype"] in {"one_word", "fill_blank"}:
                    answers_payload[str(q["id"])] = {"text": c_gu["answer"]}
                elif full_q["qtype"] == "matching":
                    answers_payload[str(q["id"])] = {"pairs": {str(i): i for i in range(len(c_gu["pairs"]))}}
            elif idx in (1, 2):
                if full_q["qtype"] == "objective":
                    answers_payload[str(q["id"])] = {"selectedIndex": (c_gu["correctIndex"] + 1) % 4}
                elif full_q["qtype"] == "true_false":
                    answers_payload[str(q["id"])] = {"selectedBool": not c_gu["correctBool"]}
                elif full_q["qtype"] in {"one_word", "fill_blank"}:
                    answers_payload[str(q["id"])] = {"text": "wrong_xyz"}
                elif full_q["qtype"] == "matching":
                    n = len(c_gu["pairs"])
                    answers_payload[str(q["id"])] = {"pairs": {str(i): (i + 1) % n for i in range(n)}}

        status, submit_res = self._req(
            "POST",
            f"/api/mock-tests/{mock_id}/submit",
            {"answers": answers_payload, "time_taken_sec": 95},
            token=student_token,
        )
        self.assertEqual(status, 200)
        res = submit_res["result"]
        self.assertEqual(res["score"], -1)
        self.assertEqual(res["correct_count"], 1)
        self.assertEqual(res["wrong_count"], 2)
        self.assertEqual(res["unanswered_count"], 1)

        # Check history summary and detail review endpoint
        status, hist = self._req("GET", "/api/mock-tests/history", token=student_token)
        self.assertEqual(status, 200)
        self.assertGreaterEqual(hist["summary"]["total_exams"], 2)
        self.assertIn("overall_percentage", hist["summary"])

        status, detail = self._req("GET", f"/api/mock-tests/{mock_id}", token=student_token)
        self.assertEqual(status, 200)
        self.assertEqual(detail["result"]["score"], -1)
        self.assertEqual(len(detail["review"]), 4)

        # Photo recognition objective question + fill_blank creation by Admin
        status, photo_q = self._req(
            "POST",
            "/api/questions",
            {
                "qtype": "objective",
                "exam_category": "school_exam",
                "exam_name": "GBSE",
                "grade": "Class 12",
                "stream": "Science",
                "subject": "physics",
                "topic": "Ray Optics",
                "difficulty": "easy",
                "publish_immediately": True,
                "image_data": "data:image/svg+xml;utf8,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20width%3D%2740%27%20height%3D%2740%27/%3E",
                "content_gu": {
                    "prompt": "દર્શાવેલ લેન્સનો પ્રકાર ઓળખો.",
                    "options": ["બહિર્ગોળ", "અંતર્ગોળ", "સમતલ", "નળાકાર"],
                    "correctIndex": 0,
                    "explanation": "મધ્યમાંથી જાડો લેન્સ બહિર્ગોળ હોય છે.",
                },
            },
            token=admin_token,
        )
        self.assertEqual(status, 201)
        self.assertEqual(photo_q["question"]["exam_name"], "GBSE")
        self.assertEqual(photo_q["question"]["stream"], "Science")
        self.assertTrue(photo_q["question"]["image_data"].startswith("data:image/svg+xml"))

    def test_07_ip_subject_class_11_12_all_streams_and_pending_queue(self):
        admin_token = self._login("admin", "admin123")

        # Verify newly seeded pending questions are present for admin confirmation
        status, pending = self._req("GET", "/api/questions?scope=admin_queue&status=pending", token=admin_token)
        self.assertEqual(status, 200)
        ip_pending = [q for q in pending["questions"] if q["subject"] == "ip"]
        self.assertGreaterEqual(len(ip_pending), 6)
        self.assertGreaterEqual(len(pending["questions"]), 14)

        # Verify an IP question with stream='All' works across Science, Commerce, and Humanities mock tests
        sample_ip = ip_pending[0]
        status, ver = self._req(
            "POST",
            f"/api/admin/questions/{sample_ip['id']}/verify",
            {"action": "verify", "admin_note": "Verified IP"},
            token=admin_token,
        )
        self.assertEqual(status, 200)
        self.assertEqual(ver["question"]["status"], "verified")

        for stream_name in ("Science", "Commerce", "Humanities"):
            status, mock_ip = self._req(
                "POST",
                "/api/mock-tests/start",
                {
                    "exam_category": "school_exam",
                    "exam_name": sample_ip["exam_name"],
                    "grade": sample_ip["grade"],
                    "stream": stream_name,
                    "medium": "en",
                    "subject": "ip",
                    "topic": "all",
                    "num_questions": 5,
                },
                token=admin_token,
            )
            self.assertEqual(status, 201)
            self.assertGreaterEqual(len(mock_ip["questions"]), 1)

    def test_08_cbse_it_402_class10_pyq_table_and_pending_questions(self):
        admin_token = self._login("admin", "admin123")
        status, pending = self._req("GET", "/api/questions?scope=admin_queue&status=pending", token=admin_token)
        self.assertEqual(status, 200)
        it_qs = [q for q in pending["questions"] if q["subject"] == "it_402" and q["grade"] == "Class 10"]
        self.assertEqual(len(it_qs), 50)

        from db import get_connection
        conn = get_connection(self.cfg)
        try:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM cbse_it_class10_20yr_pyq").fetchone()
            self.assertEqual(int(row["cnt"]), 50)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
