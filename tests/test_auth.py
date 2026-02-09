"""Tests for authentication endpoints and JWT handling."""
import pytest
from app.auth.jwt_handler import create_access_token, decode_access_token


class TestJWT:
    """Test JWT token creation and decoding."""

    def test_create_and_decode_token(self):
        """Round-trip: create a token and decode it back."""
        token = create_access_token(data={"sub": "testuser"})
        payload = decode_access_token(token)
        assert payload["sub"] == "testuser"

    def test_token_contains_expiry(self):
        """Token payload contains an 'exp' claim."""
        token = create_access_token(data={"sub": "testuser"})
        payload = decode_access_token(token)
        assert "exp" in payload

    def test_decode_invalid_token(self):
        """Decoding garbage raises JWTError."""
        from jose import JWTError

        with pytest.raises(JWTError):
            decode_access_token("invalid.token.here")

    def test_decode_tampered_token(self):
        """Modifying the payload invalidates the signature."""
        from jose import JWTError

        token = create_access_token(data={"sub": "testuser"})
        # Flip a character in the payload section
        parts = token.split(".")
        tampered = parts[0] + "." + parts[1][:-1] + ("A" if parts[1][-1] != "A" else "B") + "." + parts[2]
        with pytest.raises(JWTError):
            decode_access_token(tampered)


class TestLoginEndpoint:
    """Test POST /api/auth/login."""

    @pytest.mark.asyncio
    async def test_login_success(self, client):
        """Valid credentials return a JWT and user info."""
        response = await client.post("/api/auth/login", json={
            "username": "bob.engineer",
            "password": "engineer123",
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["user"]["username"] == "bob.engineer"
        assert data["user"]["role"] == "intern"
        assert data["user"]["company_id"] == "aurora_health"

    @pytest.mark.asyncio
    async def test_login_admin(self, client):
        """Admin user can log in and is_admin is True."""
        response = await client.post("/api/auth/login", json={
            "username": "alice.admin",
            "password": "admin123",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["user"]["is_admin"] is True
        assert data["user"]["company_name"] == "Aurora Health"

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client):
        """Wrong password returns 401."""
        response = await client.post("/api/auth/login", json={
            "username": "bob.engineer",
            "password": "wrongpassword",
        })
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_login_unknown_user(self, client):
        """Non-existent username returns 401."""
        response = await client.post("/api/auth/login", json={
            "username": "unknown.user",
            "password": "password",
        })
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_login_empty_body(self, client):
        """Missing fields returns 422 validation error."""
        response = await client.post("/api/auth/login", json={})
        assert response.status_code == 422


class TestMeEndpoint:
    """Test GET /api/auth/me."""

    @pytest.mark.asyncio
    async def test_me_authenticated(self, client, auth_headers_engineer):
        """Authenticated engineer can fetch their own profile."""
        response = await client.get("/api/auth/me", headers=auth_headers_engineer)
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "bob.engineer"
        assert data["company_name"] == "Aurora Health"
        assert data["role"] == "intern"
        assert data["is_admin"] is False

    @pytest.mark.asyncio
    async def test_me_admin(self, client, auth_headers_admin):
        """Authenticated admin can fetch their own profile."""
        response = await client.get("/api/auth/me", headers=auth_headers_admin)
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "alice.admin"
        assert data["is_admin"] is True

    @pytest.mark.asyncio
    async def test_me_vp(self, client, auth_headers_vp):
        """VP from a different company sees their own company info."""
        response = await client.get("/api/auth/me", headers=auth_headers_vp)
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "carol.vp"
        assert data["company_id"] == "meridian_financial"
        assert data["company_name"] == "Meridian Financial"

    @pytest.mark.asyncio
    async def test_me_no_token(self, client):
        """Request without a token returns 401."""
        response = await client.get("/api/auth/me")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_me_invalid_token(self, client):
        """Request with a garbage token returns 401."""
        response = await client.get("/api/auth/me", headers={
            "Authorization": "Bearer invalid.token.here",
        })
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_me_nonexistent_user_token(self, client):
        """A valid JWT for a deleted/non-existent user returns 401."""
        token = create_access_token(data={"sub": "ghost.user"})
        response = await client.get("/api/auth/me", headers={
            "Authorization": f"Bearer {token}",
        })
        assert response.status_code == 401
