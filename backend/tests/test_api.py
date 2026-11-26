from fastapi.testclient import TestClient
from app.main import app


def test_health_endpoint():
    with TestClient(app) as client:
        res = client.get("/api/v1/health")
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "ok"
        assert "fallback" in body["llmChain"]


def test_list_and_get_workspaces_match_frontend_contract():
    with TestClient(app) as client:
        res = client.get("/api/v1/workspaces")
        assert res.status_code == 200
        workspaces = res.json()
        assert len(workspaces) >= 5
        ids = {w["id"] for w in workspaces}
        assert {"algo", "db", "net", "linalg", "untitled"}.issubset(ids)

        algo_res = client.get("/api/v1/workspaces/algo")
        assert algo_res.status_code == 200
        algo = algo_res.json()
        assert algo["questionCount"] == 84
        assert algo["fileCount"] == 12
        assert algo["needsReview"] == 1
        assert algo["failed"] == 1
        assert len(algo["dossiers"]) == 2
        assert len(algo["predictions"]) == 4
        assert len(algo["practiceSet"]) == 8


def test_create_update_delete_workspace_and_search():
    with TestClient(app) as client:
        create_res = client.post(
            "/api/v1/workspaces",
            json={"name": "Operating Systems", "fileNames": ["OS_Final_2025.pdf"]},
        )
        assert create_res.status_code == 201
        created = create_res.json()
        ws_id = created["id"]
        assert created["name"] == "Operating Systems"
        assert created["fileCount"] == 1

        patch_res = client.patch(f"/api/v1/workspaces/{ws_id}", json={"name": "Advanced OS"})
        assert patch_res.status_code == 200
        assert patch_res.json()["name"] == "Advanced OS"

        search_res = client.get("/api/v1/search", params={"q": "Dijkstra"})
        assert search_res.status_code == 200
        assert len(search_res.json()) >= 2

        del_res = client.delete(f"/api/v1/workspaces/{ws_id}")
        assert del_res.status_code == 204
