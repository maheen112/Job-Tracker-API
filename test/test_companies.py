def test_create_and_list_company(client, make_headers):
    headers = make_headers()

    response = client.post(
        "/companies", json={"name": "Spotify"}, headers=headers
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Spotify"
    assert response.json()["website"] is None

    response = client.get("/companies", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_company_not_visible_to_other_users(client, make_headers):
    alice = make_headers("alice@example.com")
    bob = make_headers("bob@example.com")

    client.post(
        "/companies", json={"name": "Alice's company"}, headers=alice
    )

    response = client.get("/companies", headers=bob)
    assert response.status_code == 200
    assert response.json() == []
