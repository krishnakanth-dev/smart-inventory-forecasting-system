import unittest
from unittest.mock import patch

from app.config import Config

# Override database and secrets before creating the app.
Config.SQLALCHEMY_DATABASE_URI = "sqlite://"
Config.SQLALCHEMY_ENGINE_OPTIONS = {}
Config.SECRET_KEY = "test-secret-key-for-isolated-testing-2026"
Config.JWT_SECRET_KEY = "test-jwt-secret-key-for-isolated-testing-2026"

from app import create_app, db
from app.models import Business, User, RevokedToken
from werkzeug.security import generate_password_hash
from flask_jwt_extended import create_access_token, create_refresh_token

from app.routes.auth import validate_password_strength


class AuthenticationSafetyTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config.update(
            TESTING=True,
            JWT_SECRET_KEY="test-jwt-secret-key-for-isolated-testing-2026",
            SECRET_KEY="test-secret-key-for-isolated-testing-2026"
        )
        cls.app_context = cls.app.app_context()
        cls.app_context.push()
        db.create_all()

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        cls.app_context.pop()

    def setUp(self):
        db.session.query(RevokedToken).delete()
        db.session.query(User).delete()
        db.session.query(Business).delete()
        db.session.commit()

        self.business = Business(
            business_name="Test Store",
            email="store@example.com"
        )
        db.session.add(self.business)
        db.session.flush()

        self.user = User(
            business_id=self.business.business_id,
            full_name="Test Owner",
            email="owner@example.com",
            password_hash=generate_password_hash("StrongPass123!"),
            role="owner"
        )
        db.session.add(self.user)
        db.session.commit()

        self.client = self.app.test_client()

    def tokens(self):
        identity = str(self.user.user_id)
        claims = {
            "business_id": self.business.business_id,
            "role": "owner"
        }

        return (
            create_access_token(
                identity=identity,
                additional_claims=claims
            ),
            create_refresh_token(
                identity=identity,
                additional_claims=claims
            )
        )

    def test_password_strength_validation(self):
        self.assertIsNone(
            validate_password_strength("StrongPass123!")
        )
        self.assertIsNotNone(
            validate_password_strength("short")
        )
        self.assertIsNotNone(
            validate_password_strength("lowercase123!")
        )
        self.assertIsNotNone(
            validate_password_strength("UPPERCASE123!")
        )
        self.assertIsNotNone(
            validate_password_strength("NoNumbersHere!")
        )
        self.assertIsNotNone(
            validate_password_strength("NoSpecial123")
        )

    def test_login_success(self):
        response = self.client.post(
            "/api/auth/login",
            json={
                "email": "owner@example.com",
                "password": "StrongPass123!"
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("access_token", response.json)
        self.assertIn("refresh_token", response.json)

    def test_login_rejects_invalid_password(self):
        response = self.client.post(
            "/api/auth/login",
            json={
                "email": "owner@example.com",
                "password": "WrongPassword123!"
            }
        )

        self.assertEqual(response.status_code, 401)

    def test_profile_requires_valid_access_token(self):
        access_token, _ = self.tokens()

        response = self.client.get(
            "/api/auth/profile",
            headers={
                "Authorization": f"Bearer {access_token}"
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json["user"]["email"],
            "owner@example.com"
        )

        unauthorized = self.client.get(
            "/api/auth/profile"
        )

        self.assertEqual(unauthorized.status_code, 401)

    def test_refresh_rotates_and_revokes_old_token(self):
        _, refresh_token = self.tokens()

        response = self.client.post(
            "/api/auth/refresh",
            headers={
                "Authorization": f"Bearer {refresh_token}"
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("access_token", response.json)
        self.assertIn("refresh_token", response.json)

        revoked = RevokedToken.query.count()
        self.assertEqual(revoked, 1)

        reused = self.client.post(
            "/api/auth/refresh",
            headers={
                "Authorization": f"Bearer {refresh_token}"
            }
        )

        self.assertEqual(reused.status_code, 401)

    def test_logout_revokes_both_tokens(self):
        access_token, refresh_token = self.tokens()

        response = self.client.post(
            "/api/auth/logout",
            headers={
                "Authorization": f"Bearer {refresh_token}"
            },
            json={
                "access_token": access_token
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(RevokedToken.query.count(), 2)

        profile_response = self.client.get(
            "/api/auth/profile",
            headers={
                "Authorization": f"Bearer {access_token}"
            }
        )

        self.assertEqual(profile_response.status_code, 401)

        refresh_response = self.client.post(
            "/api/auth/refresh",
            headers={
                "Authorization": f"Bearer {refresh_token}"
            }
        )

        self.assertEqual(refresh_response.status_code, 401)

    def test_logout_rejects_missing_access_token(self):
        _, refresh_token = self.tokens()

        response = self.client.post(
            "/api/auth/logout",
            headers={
                "Authorization": f"Bearer {refresh_token}"
            },
            json={}
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(RevokedToken.query.count(), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
