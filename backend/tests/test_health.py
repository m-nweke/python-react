def test_health_returns_ok(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json["status"] == "ok"


def test_health_reports_database_reachable(client, db):
    assert client.get("/api/health").json["database"] == "ok"


def test_openapi_spec_is_served(client):
    spec = client.get("/api/openapi.json")

    assert spec.status_code == 200
    assert "/api/health" in spec.json["paths"]


def test_unknown_route_uses_error_envelope(client):
    response = client.get("/api/does-not-exist")

    assert response.status_code == 404
    assert response.json["error"]["code"] == "not_found"
    assert response.json["error"]["details"] == []


def test_wrong_method_uses_error_envelope(client):
    response = client.post("/api/health")

    assert response.status_code == 405
    assert response.json["error"]["code"] == "method_not_allowed"
