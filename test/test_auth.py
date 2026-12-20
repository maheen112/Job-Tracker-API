USER = {"email": "test@example.com", "password": "password123"}

def test_register(client):
    response = client.post("/users", json=USER)

    assert response.status_code == 201
    body = response.json()
    assert body['email'] == USER['email']
    assert 'password' not in body
    assert 'password_hash not in body'


def test_duplicate_email(client):
    client.post('/users', json=USER)
    response = client.post("users", json=USER)

    assert response.status_code == 400


def test_login_success(client):
    client.post("/users", json=USER)

    response = client.post(
        "/login", data={
            "username": USER["email"],
            "password": USER["password"]
        }
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_wrong_passsword(client):
    client.post("/user", json=USER)    
    response = client.post(
    "/login", data={"username": USER["email"], "password": "wrongpassword"}
    )

    assert response.status_code == 401


def test_protected_endpoint_without_token(client):
    response = client.get("/companies")

    assert response.status_code == 401