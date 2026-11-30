def test_discipline_crud_and_summary(client, auth_headers):
    # Create
    res = client.post(
        "/disciplines",
        json={"name": "Cálculo I", "passing_grade": 6.0},
        headers=auth_headers,
    )
    assert res.status_code == 201
    discipline = res.json()
    did = discipline["id"]
    assert discipline["summary"]["status"] == "no_assessments"

    # Add assessments
    r1 = client.post(
        f"/disciplines/{did}/assessments",
        json={"title": "Prova 1", "exam_date": "2026-04-10", "weight": 40, "score": 7.0},
        headers=auth_headers,
    )
    assert r1.status_code == 201
    r2 = client.post(
        f"/disciplines/{did}/assessments",
        json={"title": "Prova 2", "exam_date": "2026-06-10", "weight": 60, "score": None},
        headers=auth_headers,
    )
    assert r2.status_code == 201

    # Read detail with calculated needed score
    res = client.get(f"/disciplines/{did}", headers=auth_headers)
    assert res.status_code == 200
    body = res.json()
    summary = body["summary"]
    assert summary["graded_weight"] == 40.0
    assert summary["total_weight"] == 100.0
    # required_total = 6*100 = 600; achieved = 7*40 = 280; remaining 60 => (320/60)=5.33
    assert summary["needed_score_on_remaining"] == 5.33
    assert summary["status"] == "in_progress"

    # Update assessment score so student passes
    a2_id = r2.json()["id"]
    res = client.put(
        f"/disciplines/{did}/assessments/{a2_id}",
        json={"score": 6.0},
        headers=auth_headers,
    )
    assert res.status_code == 200
    res = client.get(f"/disciplines/{did}", headers=auth_headers)
    assert res.json()["summary"]["status"] == "passed"

    # Update discipline
    res = client.put(
        f"/disciplines/{did}",
        json={"name": "Cálculo II", "passing_grade": 7.0},
        headers=auth_headers,
    )
    assert res.status_code == 200
    assert res.json()["name"] == "Cálculo II"

    # Delete assessment and discipline
    res = client.delete(f"/disciplines/{did}/assessments/{a2_id}", headers=auth_headers)
    assert res.status_code == 204
    res = client.delete(f"/disciplines/{did}", headers=auth_headers)
    assert res.status_code == 204
    res = client.get(f"/disciplines/{did}", headers=auth_headers)
    assert res.status_code == 404


def test_disciplines_are_user_scoped(client):
    # user A
    client.post("/auth/register", json={"name": "A", "email": "a@ex.com", "password": "secret123"})
    ta = client.post(
        "/auth/login",
        data={"username": "a@ex.com", "password": "secret123"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    ).json()["access_token"]
    ha = {"Authorization": f"Bearer {ta}"}
    res = client.post("/disciplines", json={"name": "Fisica", "passing_grade": 6.0}, headers=ha)
    did = res.json()["id"]

    # user B
    client.post("/auth/register", json={"name": "B", "email": "b@ex.com", "password": "secret123"})
    tb = client.post(
        "/auth/login",
        data={"username": "b@ex.com", "password": "secret123"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    ).json()["access_token"]
    hb = {"Authorization": f"Bearer {tb}"}

    # B cannot see A's discipline
    res = client.get(f"/disciplines/{did}", headers=hb)
    assert res.status_code == 404
