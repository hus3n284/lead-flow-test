from tests.conftest import login_headers

SEARCH = {"industry": "restaurant", "location": "Nashik"}


def first_business_id(client, headers, index=0):
    results = client.get("/api/discover", params=SEARCH, headers=headers).json()
    return results[index]["id"]


def save(client, headers, business_id):
    return client.post("/api/leads", json={"business_id": business_id}, headers=headers)


def test_leads_require_login(client):
    assert client.get("/api/leads").status_code == 401
    assert client.get("/api/analytics/stats").status_code == 401


def test_save_and_list_lead(client, headers):
    bid = first_business_id(client, headers)
    response = save(client, headers, bid)
    assert response.status_code == 201
    lead = response.json()
    assert lead["status"] == "NEW"
    assert lead["business"]["id"] == bid
    assert lead["score"] is not None

    listed = client.get("/api/leads", headers=headers).json()
    assert [l["id"] for l in listed] == [lead["id"]]


def test_cannot_save_same_business_twice(client, headers):
    bid = first_business_id(client, headers)
    assert save(client, headers, bid).status_code == 201
    assert save(client, headers, bid).status_code == 409


def test_unknown_business_gives_404(client, headers):
    assert save(client, headers, 999999).status_code == 404


def test_update_status_and_filter(client, headers):
    lead = save(client, headers, first_business_id(client, headers)).json()

    changed = client.patch(f"/api/leads/{lead['id']}/status",
                           json={"status": "contacted"}, headers=headers)
    assert changed.status_code == 200
    assert changed.json()["status"] == "CONTACTED"

    assert len(client.get("/api/leads", params={"status": "CONTACTED"}, headers=headers).json()) == 1
    assert client.get("/api/leads", params={"status": "NEW"}, headers=headers).json() == []


def test_invalid_status_is_rejected(client, headers):
    lead = save(client, headers, first_business_id(client, headers)).json()
    response = client.patch(f"/api/leads/{lead['id']}/status",
                            json={"status": "WHATEVER"}, headers=headers)
    assert response.status_code == 422


def test_add_note(client, headers):
    lead = save(client, headers, first_business_id(client, headers)).json()
    response = client.post(f"/api/leads/{lead['id']}/notes",
                           json={"text": "Call Monday", "follow_up_date": "2026-12-01"},
                           headers=headers)
    assert response.status_code == 201
    assert response.json()["text"] == "Call Monday"

    notes = client.get("/api/leads", headers=headers).json()[0]["notes"]
    assert [n["text"] for n in notes] == ["Call Monday"]


def test_empty_note_is_rejected(client, headers):
    lead = save(client, headers, first_business_id(client, headers)).json()
    response = client.post(f"/api/leads/{lead['id']}/notes", json={"text": ""}, headers=headers)
    assert response.status_code == 422


def test_users_cannot_touch_each_others_leads(client, headers):
    lead = save(client, headers, first_business_id(client, headers)).json()
    other = login_headers(client, email="other@example.com")

    assert client.get("/api/leads", headers=other).json() == []
    assert client.patch(f"/api/leads/{lead['id']}/status",
                        json={"status": "LOST"}, headers=other).status_code == 404
    assert client.post(f"/api/leads/{lead['id']}/notes",
                       json={"text": "hi"}, headers=other).status_code == 404


def test_search_and_min_score_filters(client, headers):
    results = client.get("/api/discover", params=SEARCH, headers=headers).json()
    save(client, headers, results[0]["id"])
    name_part = results[0]["name"].split()[0]

    assert len(client.get("/api/leads", params={"search": name_part}, headers=headers).json()) == 1
    assert client.get("/api/leads", params={"search": "zzzzz"}, headers=headers).json() == []
    assert client.get("/api/leads", params={"minScore": 101}, headers=headers).status_code == 422


def test_stats(client, headers):
    empty = client.get("/api/analytics/stats", headers=headers).json()
    assert empty["total"] == 0 and empty["conversion_rate"] == 0

    lead = save(client, headers, first_business_id(client, headers)).json()
    client.patch(f"/api/leads/{lead['id']}/status", json={"status": "CONVERTED"}, headers=headers)

    stats = client.get("/api/analytics/stats", headers=headers).json()
    assert stats["total"] == 1
    assert stats["by_status"] == {"CONVERTED": 1}
    assert stats["conversion_rate"] == 100
    assert stats["by_category"] == {"restaurant": 1}
