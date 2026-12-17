from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Dataset, IngestionRun, Organization
from tests.conftest import SAMPLE_DIR

UPLOAD = "/api/v1/datasets/upload"


def _upload(client: TestClient, name: str, content: bytes) -> Response:
    return client.post(UPLOAD, files={"file": (name, content, "application/octet-stream")})


def test_demo_dataset_loads_once_and_is_then_reused(api_client: TestClient) -> None:
    first = api_client.post("/api/v1/datasets/demo")
    second = api_client.post("/api/v1/datasets/demo")

    assert first.status_code == 201
    assert second.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    body = first.json()
    assert body["status"] == "succeeded"
    accounted = body["rows_clean"] + body["duplicates_removed"] + body["rows_rejected"]
    assert body["rows_in"] == accounted
    assert body["column_mapping"]["order_id"] == "Invoice No"


def test_upload_returns_the_pipeline_result(api_client: TestClient, demo_csv: bytes) -> None:
    response = _upload(api_client, "my-shop.csv", demo_csv)

    assert response.status_code == 201
    body = response.json()
    assert body["filename"] == "my-shop.csv"
    assert body["quality_score"] == 96.6


def test_uploading_the_same_file_again_is_a_conflict_that_points_to_the_run(
    api_client: TestClient, demo_csv: bytes
) -> None:
    first = _upload(api_client, "a.csv", demo_csv).json()
    again = _upload(api_client, "b.csv", demo_csv)

    assert again.status_code == 409
    assert again.json()["detail"]["run_id"] == first["id"]


def test_bad_files_get_422_and_failed_runs_are_listed(api_client: TestClient) -> None:
    wrong_type = _upload(api_client, "notes.txt", b"hello")
    missing = _upload(api_client, "a.csv", b"Invoice,Date,Item,Qty\nA,01/01/2026,Rice,1\n")

    assert wrong_type.status_code == 422
    assert missing.status_code == 422
    assert "unit_price" in missing.json()["detail"]

    runs = api_client.get("/api/v1/runs").json()
    assert [r["status"] for r in runs] == ["failed"]
    assert "Missing required columns" in runs[0]["error_message"]


def test_files_over_the_size_limit_get_413(api_client: TestClient, settings: Settings) -> None:
    settings.max_upload_mb = 0

    assert _upload(api_client, "big.csv", b"x" * 10).status_code == 413


def test_removed_rows_are_paged_and_filterable(api_client: TestClient) -> None:
    run_id = api_client.post("/api/v1/datasets/demo").json()["id"]

    page = api_client.get(f"/api/v1/runs/{run_id}/removed", params={"limit": 10}).json()
    row_numbers = [item["row_number"] for item in page["items"]]
    assert page["total"] == 104  # 44 rejected + 60 duplicate copies
    assert len(row_numbers) == 10
    assert row_numbers == sorted(row_numbers)

    dates = api_client.get(
        f"/api/v1/runs/{run_id}/removed", params={"reason": "invalid_date", "limit": 200}
    ).json()
    assert dates["total"] == 15
    assert {item["reason"] for item in dates["items"]} == {"invalid_date"}
    assert "Date" in dates["items"][0]["raw_data"]

    copies = api_client.get(
        f"/api/v1/runs/{run_id}/removed", params={"reason": "duplicate", "limit": 1}
    ).json()
    assert copies["total"] == 60


def test_a_run_of_another_organization_is_not_visible(
    api_client: TestClient, engine: Engine
) -> None:
    with Session(engine) as session:
        other = Organization(name="Someone else")
        session.add(other)
        session.flush()
        dataset = Dataset(
            organization_id=other.id,
            original_filename="secret.csv",
            sha256="0" * 64,
            size_bytes=1,
            stored_path="x",
        )
        session.add(dataset)
        session.flush()
        run = IngestionRun(organization_id=other.id, dataset_id=dataset.id, status="succeeded")
        session.add(run)
        session.commit()
        foreign_id = run.id

    assert api_client.get(f"/api/v1/runs/{foreign_id}").status_code == 404
    assert api_client.get(f"/api/v1/runs/{foreign_id}/removed").status_code == 404
    assert api_client.get("/api/v1/runs").json() == []


def test_sample_data_files_exist() -> None:
    assert (SAMPLE_DIR / "demo_shop_sales.csv").exists()
    assert (SAMPLE_DIR / "demo_shop_sales.expected.json").exists()
