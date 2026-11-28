from tests.conftest import login_headers

SEARCH = {"industry": "restaurant", "location": "Nashik"}


def search(client, headers, **overrides):
    return client.get("/api/discover", params={**SEARCH, **overrides}, headers=headers)


# ---------- discovery ----------

def test_discover_requires_login(client):
    assert client.get("/api/discover", params=SEARCH).status_code == 401


def test_discover_returns_deduplicated_scored_results(client, headers):
    response = search(client, headers)
    assert response.status_code == 200
    data = response.json()

    assert len(data) == 24                      # 28 CSV rows - 4 duplicates
    scores = [b["score"] for b in data]
    assert scores == sorted(scores, reverse=True)
    assert data[0]["score"] == 100.0
    assert data[0]["breakdown"]                 # the "why" is included
    assert all(b["id"] for b in data)           # saved, so each has a real id
    assert sum("Sai Palace" in b["name"] for b in data) == 1   # merged into one


def test_other_industries_and_cities(client, headers):
    assert len(search(client, headers, industry="cafe").json()) == 5
    assert len(search(client, headers, industry="salon").json()) == 3
    assert len(search(client, headers, location="Pune").json()) == 2


def test_no_matches_gives_empty_list(client, headers):
    response = search(client, headers, industry="hospital")
    assert response.status_code == 200
    assert response.json() == []


def test_missing_parameters_are_rejected(client, headers):
    assert client.get("/api/discover", headers=headers).status_code == 422
    assert search(client, headers, industry="").status_code == 422


def test_repeat_search_does_not_duplicate_businesses(client, headers):
    first = {b["id"] for b in search(client, headers).json()}
    second = {b["id"] for b in search(client, headers).json()}
    assert first == second


# ---------- profiles ----------

def create_profile(client, headers, criteria=None, name="No site"):
    return client.post(
        "/api/profiles",
        json={"name": name,
            "criteria": criteria if criteria is not None else [{"rule": "no_website", "weight": 10}]},
        headers=headers,
    )


def test_profile_changes_the_scores(client, headers):
    profile = create_profile(client, headers)
    assert profile.status_code == 201

    data = search(client, headers, profile_id=profile.json()["id"]).json()
    # Only one rule: a business either has a website (0) or doesn't (100).
    assert {b["score"] for b in data} == {0.0, 100.0}


def test_profile_round_trip(client, headers):
    criteria = [
        {"rule": "rating_range", "weight": 20, "min": 3.0, "max": 4.5},
        {"rule": "category_match", "weight": 25, "value": "restaurant"},
    ]
    created = create_profile(client, headers, criteria).json()
    listed = client.get("/api/profiles", headers=headers).json()
    assert [p["id"] for p in listed] == [created["id"]]
    assert listed[0]["criteria"][0]["min"] == 3.0
    assert listed[0]["criteria"][1]["value"] == "restaurant"


def test_invalid_profiles_are_rejected(client, headers):
    bad_rule = create_profile(client, headers, [{"rule": "made_up", "weight": 10}])
    bad_range = create_profile(client, headers,
                               [{"rule": "rating_range", "weight": 10, "min": 5, "max": 3}])
    no_rules = create_profile(client, headers, [])
    assert bad_rule.status_code == bad_range.status_code == 422
    assert no_rules.status_code == 422


def test_profiles_are_private(client, headers):
    profile_id = create_profile(client, headers).json()["id"]
    other = login_headers(client, "other@example.com")

    assert client.get("/api/profiles", headers=other).json() == []
    assert search(client, other, profile_id=profile_id).status_code == 404


def test_unknown_profile_is_404(client, headers):
    assert search(client, headers, profile_id=9999).status_code == 404