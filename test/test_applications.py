def create_company(client, headers, name="Spotify"):
    response = client.post(
        "/companies", json={"name": name}, headers=headers
    )
    return response.json()["id"]


def create_application(client, headers, company_id, **extra):
    body = {
        "company_id": company_id,
        "role_title": "Backend Developer",
        **extra,
    }
    return client.post("/applications", json=body, headers=headers)


def test_create_application(client, make_headers):
    headers = make_headers()
    company_id = create_company(client, headers)

    response = create_application(client, headers, company_id)

    assert response.status_code == 201
    body = response.json()
    assert body["role_title"] == "Backend Developer"
    assert body["status"] == "saved"


def test_application_for_unknown_company_is_404(client, make_headers):
    headers = make_headers()

    response = create_application(client, headers, company_id=9999)

    assert response.status_code == 404


def test_application_for_someone_elses_company_is_404(client, make_headers):
    alice = make_headers("alice@example.com")
    bob = make_headers("bob@example.com")
    alice_company = create_company(client, alice)

    response = create_application(client, bob, alice_company)

    assert response.status_code == 404


def test_invalid_status_is_rejected(client, make_headers):
    headers = make_headers()
    company_id = create_company(client, headers)

    response = create_application(
        client, headers, company_id, status="aplied"
    )

    assert response.status_code == 422


def test_update_application(client, make_headers):
    headers = make_headers()
    company_id = create_company(client, headers)
    app_id = create_application(client, headers, company_id).json()["id"]

    response = client.patch(
        f"/applications/{app_id}",
        json={"status": "interview"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "interview"
    assert response.json()["role_title"] == "Backend Developer"


def test_delete_application(client, make_headers):
    headers = make_headers()
    company_id = create_company(client, headers)
    app_id = create_application(client, headers, company_id).json()["id"]

    response = client.delete(f"/applications/{app_id}", headers=headers)
    assert response.status_code == 204

    response = client.get(f"/applications/{app_id}", headers=headers)
    assert response.status_code == 404


def test_cannot_touch_another_users_application(client, make_headers):
    alice = make_headers("alice@example.com")
    bob = make_headers("bob@example.com")
    company_id = create_company(client, alice)
    app_id = create_application(client, alice, company_id).json()["id"]

    assert client.get(
        f"/applications/{app_id}", headers=bob
    ).status_code == 404
    assert client.patch(
        f"/applications/{app_id}",
        json={"notes": "hacked"},
        headers=bob,
    ).status_code == 404
    assert client.delete(
        f"/applications/{app_id}", headers=bob
    ).status_code == 404

    assert client.get(
        f"/applications/{app_id}", headers=alice
    ).status_code == 200


def test_filter_by_status(client, make_headers):
    headers = make_headers()
    company_id = create_company(client, headers)
    create_application(client, headers, company_id, status="applied")
    create_application(client, headers, company_id, status="applied")
    create_application(client, headers, company_id, status="rejected")

    response = client.get(
        "/applications", params={"status": "applied"}, headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_analytics_summary(client, make_headers):
    headers = make_headers()
    company_id = create_company(client, headers)
    create_application(client, headers, company_id, status="applied")
    create_application(client, headers, company_id, status="applied")
    create_application(client, headers, company_id, status="rejected")

    response = client.get("/analytics/summary", headers=headers)

    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert response.json()["by_status"] == {"applied": 2, "rejected": 1}
