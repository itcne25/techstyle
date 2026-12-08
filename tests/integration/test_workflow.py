from sqlalchemy import text

import database


def test_user_registration_flow(client):
    """Test complete user registration workflow"""
    # Test registration with missing fields returns 200
    rv = client.post("/register")
    assert rv.status_code == 200

    # Test registration form submission with full data
    rv = client.post(
        "/register",
        data={
            "username": "testuser",
            "email": "test@example.com",
            "password": "testpassword",
        },
    )
    assert rv.status_code == 302
    login = client.post("/login", data={"username": "testuser", "password": "testpassword"})
    assert login.status_code == 302
    duplicate = client.post("/register", data={
        "username": "testuser", "email": "test@example.com", "password": "another",
    })
    assert duplicate.status_code == 200
    assert b"already taken" in duplicate.data


def test_legacy_password_is_upgraded_after_login(client):
    with database.engine.begin() as db:
        db.execute(text("INSERT INTO users (username, email, password) "
                        "VALUES ('legacy', 'legacy@example.test', 'scrypt:old-password')"))
    bad_login = client.post("/login", data={"username": "legacy", "password": "wrong"})
    assert bad_login.status_code == 200
    credentials = {"username": "legacy", "password": "scrypt:old-password"}
    assert client.post("/login", data=credentials).status_code == 302
    with database.engine.connect() as db:
        query = text("SELECT password FROM users WHERE username = 'legacy'")
        stored = db.execute(query).scalar_one()
    assert stored.startswith("scrypt:32768:8:1$")
    assert client.post("/login", data=credentials).status_code == 302
