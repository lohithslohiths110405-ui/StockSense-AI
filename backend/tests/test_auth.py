"""Authentication endpoint tests using an isolated SQLite database."""

from datetime import datetime, timezone
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.database.base import Base
from app.database.connection import get_db
from app.main import app
from app.models import PasswordResetToken, Prediction, User, Watchlist  # noqa: F401


class AuthEndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(cls.engine)
        cls.session_factory = sessionmaker(bind=cls.engine)

        def override_get_db():
            with cls.session_factory() as session:
                yield session

        app.dependency_overrides[get_db] = override_get_db
        cls.client = TestClient(app)
        cls.secret_patch = patch.object(
            settings,
            "jwt_secret_key",
            "test-only-secret-with-at-least-32-bytes",
        )
        cls.secret_patch.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.secret_patch.stop()
        app.dependency_overrides.clear()
        Base.metadata.drop_all(cls.engine)
        cls.engine.dispose()

    def test_registration_hashes_password_and_hides_hash(self) -> None:
        response = self.client.post(
            "/api/auth/register",
            json={
                "full_name": "Test User",
                "email": "auth@example.com",
                "password": "SecurePass1",
            },
        )
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("hashed_password", response.json())
        with self.session_factory() as session:
            user = session.query(User).filter_by(email="auth@example.com").one()
            self.assertNotEqual(user.hashed_password, "SecurePass1")
            self.assertTrue(user.hashed_password.startswith("$argon2"))

    def test_registration_preflight_allows_localhost_origin(self) -> None:
        response = self.client.options(
            "/api/auth/register",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers["access-control-allow-origin"],
            "http://localhost:5173",
        )
        self.assertEqual(response.headers["access-control-allow-credentials"], "true")
        self.assertIn("POST", response.headers["access-control-allow-methods"])

    def test_login_preflight_allows_loopback_origin_and_authorization_headers(self) -> None:
        response = self.client.options(
            "/api/auth/login",
            headers={
                "Origin": "http://127.0.0.1:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization, content-type",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers["access-control-allow-origin"],
            "http://127.0.0.1:5173",
        )
        self.assertEqual(response.headers["access-control-allow-credentials"], "true")
        allowed_headers = response.headers["access-control-allow-headers"].lower()
        self.assertIn("authorization", allowed_headers)
        self.assertIn("content-type", allowed_headers)

    def test_disallowed_origin_receives_no_cors_success_header(self) -> None:
        response = self.client.options(
            "/api/auth/login",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertNotIn("access-control-allow-origin", response.headers)

    def test_registration_response_allows_loopback_origin(self) -> None:
        response = self.client.post(
            "/api/auth/register",
            headers={"Origin": "http://127.0.0.1:5173"},
            json={
                "full_name": "CORS User",
                "email": "cors@example.com",
                "password": "SecurePass1",
            },
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.headers["access-control-allow-origin"],
            "http://127.0.0.1:5173",
        )
        self.assertEqual(response.headers["access-control-allow-credentials"], "true")

    def test_duplicate_email_is_rejected(self) -> None:
        payload = {
            "full_name": "Duplicate",
            "email": "duplicate@example.com",
            "password": "SecurePass1",
        }
        self.assertEqual(self.client.post("/api/auth/register", json=payload).status_code, 201)
        response = self.client.post("/api/auth/register", json=payload)
        self.assertEqual(response.status_code, 409)

    def test_login_and_protected_me_endpoint(self) -> None:
        self.client.post(
            "/api/auth/register",
            json={
                "full_name": "Login User",
                "email": "login@example.com",
                "password": "SecurePass1",
            },
        )
        response = self.client.post(
            "/api/auth/login",
            json={"email": "login@example.com", "password": "SecurePass1"},
        )
        self.assertEqual(response.status_code, 200)
        token = response.json()["access_token"]
        me = self.client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(me.status_code, 200)
        self.assertNotIn("hashed_password", me.json())

    def test_mobile_login_normalizes_formatting_and_keeps_email_login(self) -> None:
        registered = self.client.post(
            "/api/auth/register",
            json={
                "full_name": "Mobile Login",
                "email": "mobile-login@example.com",
                "mobile_number": "+1 (650) 555-0198",
                "password": "SecurePass1",
            },
        )
        self.assertEqual(registered.status_code, 201)
        with self.session_factory() as session:
            user = session.query(User).filter_by(email="mobile-login@example.com").one()
            self.assertEqual(user.mobile_number, "16505550198")

        mobile_login = self.client.post(
            "/api/auth/login",
            json={"identifier": "1-650-555-0198", "password": "SecurePass1"},
        )
        email_login = self.client.post(
            "/api/auth/login",
            json={"email": "mobile-login@example.com", "password": "SecurePass1"},
        )
        self.assertEqual(mobile_login.status_code, 200)
        self.assertEqual(email_login.status_code, 200)

    def test_duplicate_normalized_mobile_number_is_rejected(self) -> None:
        first = self.client.post(
            "/api/auth/register",
            json={
                "full_name": "First Mobile",
                "email": "first-mobile@example.com",
                "mobile_number": "+1 415-555-2671",
                "password": "SecurePass1",
            },
        )
        duplicate = self.client.post(
            "/api/auth/register",
            json={
                "full_name": "Second Mobile",
                "email": "second-mobile@example.com",
                "mobile_number": "14155552671",
                "password": "SecurePass1",
            },
        )
        self.assertEqual(first.status_code, 201)
        self.assertEqual(duplicate.status_code, 409)

    def test_password_reset_request_is_generic_and_token_is_hashed(self) -> None:
        self.client.post(
            "/api/auth/register",
            json={
                "full_name": "Reset Request",
                "email": "reset-request@example.com",
                "password": "SecurePass1",
            },
        )
        with patch("app.api.routes.auth.send_password_reset_email") as send_email:
            missing = self.client.post(
                "/api/auth/forgot-password",
                json={"email": "not-registered@example.com"},
            )
            existing = self.client.post(
                "/api/auth/forgot-password",
                json={"email": "reset-request@example.com"},
            )
        self.assertEqual(missing.status_code, 202)
        self.assertEqual(missing.json(), existing.json())
        send_email.assert_called_once()

        reset_url = send_email.call_args.args[1]
        token = parse_qs(urlparse(reset_url).query)["token"][0]
        with self.session_factory() as session:
            user = session.query(User).filter_by(email="reset-request@example.com").one()
            reset_record = session.query(PasswordResetToken).filter_by(user_id=user.id).one()
            self.assertNotEqual(reset_record.token_hash, token)
            self.assertEqual(len(reset_record.token_hash), 64)

    def test_password_reset_changes_password_and_rejects_reuse(self) -> None:
        self.client.post(
            "/api/auth/register",
            json={
                "full_name": "Reset Success",
                "email": "reset-success@example.com",
                "password": "SecurePass1",
            },
        )
        with patch("app.api.routes.auth.send_password_reset_email") as send_email:
            self.client.post(
                "/api/auth/forgot-password",
                json={"email": "reset-success@example.com"},
            )
        token = parse_qs(urlparse(send_email.call_args.args[1]).query)["token"][0]

        reset = self.client.post(
            "/api/auth/reset-password",
            json={"token": token, "new_password": "BetterPass2"},
        )
        self.assertEqual(reset.status_code, 200)
        self.assertEqual(
            self.client.post(
                "/api/auth/login",
                json={"identifier": "reset-success@example.com", "password": "SecurePass1"},
            ).status_code,
            401,
        )
        new_login = self.client.post(
            "/api/auth/login",
            json={"identifier": "reset-success@example.com", "password": "BetterPass2"},
        )
        self.assertEqual(new_login.status_code, 200)
        me = self.client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {new_login.json()['access_token']}"},
        )
        self.assertEqual(me.status_code, 200)

        reused = self.client.post(
            "/api/auth/reset-password",
            json={"token": token, "new_password": "AnotherPass3"},
        )
        self.assertEqual(reused.status_code, 400)

    def test_invalid_expired_and_weak_password_resets_are_rejected(self) -> None:
        self.assertEqual(
            self.client.post(
                "/api/auth/reset-password",
                json={"token": "invalid-token", "new_password": "BetterPass2"},
            ).status_code,
            400,
        )

        self.client.post(
            "/api/auth/register",
            json={
                "full_name": "Expired Reset",
                "email": "expired-reset@example.com",
                "password": "SecurePass1",
            },
        )
        with patch("app.api.routes.auth.send_password_reset_email") as send_email:
            self.client.post(
                "/api/auth/forgot-password",
                json={"email": "expired-reset@example.com"},
            )
        token = parse_qs(urlparse(send_email.call_args.args[1]).query)["token"][0]
        weak_password = self.client.post(
            "/api/auth/reset-password",
            json={"token": token, "new_password": "weakpassword"},
        )
        self.assertEqual(weak_password.status_code, 422)
        with self.session_factory() as session:
            user = session.query(User).filter_by(email="expired-reset@example.com").one()
            reset_record = session.query(PasswordResetToken).filter_by(user_id=user.id).one()
            reset_record.expires_at = datetime(2020, 1, 1, tzinfo=timezone.utc)
            session.commit()

        expired = self.client.post(
            "/api/auth/reset-password",
            json={"token": token, "new_password": "BetterPass2"},
        )
        self.assertEqual(expired.status_code, 400)

    def test_invalid_password_and_missing_token_are_rejected(self) -> None:
        self.client.post(
            "/api/auth/register",
            json={
                "full_name": "Invalid Password",
                "email": "invalid@example.com",
                "password": "SecurePass1",
            },
        )
        invalid = self.client.post(
            "/api/auth/login",
            json={"email": "invalid@example.com", "password": "WrongPass1"},
        )
        self.assertEqual(invalid.status_code, 401)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)

    def test_password_policy_is_enforced(self) -> None:
        response = self.client.post(
            "/api/auth/register",
            json={"full_name": "Weak", "email": "weak@example.com", "password": "password"},
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
