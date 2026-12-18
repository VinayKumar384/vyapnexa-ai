"""Metrics are checked against numbers worked out by hand, not against the code under test."""

from fastapi.testclient import TestClient
from httpx import Response

HEADER = "Invoice No,Date,Item,Category,Qty,Rate\n"
FILE_A = HEADER + (
    "1001,01/03/2025,Rice,Grocery,2,100\n"  # 200
    "1001,01/03/2025,Dal,Grocery,1,150\n"  # 150
    "1002,02/03/2025,Soap,Care,3,40\n"  # 120
    "1003,05/03/2025,Rice,Grocery,1,100\n"  # 100
)
# Overlaps file A on the 1003 line, adds one new line (2 x 150 = 300).
FILE_B = HEADER + ("1003,05/03/2025,Rice,Grocery,1,100\n1004,06/03/2025,Dal,Grocery,2,150\n")


def _upload(client: TestClient, name: str, text: str) -> Response:
    return client.post("/api/v1/datasets/upload", files={"file": (name, text.encode(), "text/csv")})


def _kpis(client: TestClient, **params: str) -> dict[str, dict[str, float | None]]:
    body = client.get("/api/v1/metrics/overview", params=params).json()
    return {k["key"]: k for k in body["kpis"]}


def test_overview_is_empty_before_any_upload(api_client: TestClient) -> None:
    body = api_client.get("/api/v1/metrics/overview").json()
    assert body["has_data"] is False
    assert body["kpis"] == []


def test_kpis_match_hand_calculation(api_client: TestClient) -> None:
    _upload(api_client, "a.csv", FILE_A)
    kpis = _kpis(api_client)

    assert kpis["revenue"]["value"] == 570.0  # 200 + 150 + 120 + 100
    assert kpis["orders"]["value"] == 3
    assert kpis["units"]["value"] == 7  # 2 + 1 + 3 + 1
    assert kpis["aov"]["value"] == 190.0  # 570 / 3
    assert kpis["revenue"]["previous"] is None  # nothing before 1 March


def test_top_products_categories_and_trend(api_client: TestClient) -> None:
    _upload(api_client, "a.csv", FILE_A)
    body = api_client.get("/api/v1/metrics/overview").json()

    products = [(p["product"], p["revenue"], p["units"]) for p in body["top_products"]]
    assert products == [("Rice", 300.0, 3.0), ("Dal", 150.0, 1.0), ("Soap", 120.0, 3.0)]
    assert body["top_products"][0]["share_pct"] == 52.6  # 300 / 570

    assert [(c["category"], c["revenue"]) for c in body["categories"]] == [
        ("Grocery", 450.0),
        ("Care", 120.0),
    ]
    assert [(t["date"], t["revenue"], t["orders"]) for t in body["trend"]] == [
        ("2025-03-01", 350.0, 1),
        ("2025-03-02", 120.0, 1),
        ("2025-03-05", 100.0, 1),
    ]


def test_date_filter_and_previous_period_comparison(api_client: TestClient) -> None:
    _upload(api_client, "a.csv", FILE_A)
    body = api_client.get(
        "/api/v1/metrics/overview", params={"start": "2025-03-02", "end": "2025-03-05"}
    ).json()
    kpis = {k["key"]: k for k in body["kpis"]}

    assert kpis["revenue"]["value"] == 220.0  # soap 120 + rice 100
    assert kpis["orders"]["value"] == 2
    # Previous period = the 4 days before: 26 Feb to 1 Mar, which holds order 1001 (350).
    assert body["range"]["previous_start"] == "2025-02-26"
    assert body["range"]["previous_end"] == "2025-03-01"
    assert kpis["revenue"]["previous"] == 350.0
    assert kpis["revenue"]["change_pct"] == -37.1  # (220 - 350) / 350


def test_range_is_clamped_to_available_data_and_validated(api_client: TestClient) -> None:
    _upload(api_client, "a.csv", FILE_A)
    body = api_client.get(
        "/api/v1/metrics/overview", params={"start": "2020-01-01", "end": "2030-01-01"}
    ).json()
    assert body["range"]["start"] == "2025-03-01"
    assert body["range"]["end"] == "2025-03-05"

    bad = api_client.get(
        "/api/v1/metrics/overview", params={"start": "2025-03-05", "end": "2025-03-01"}
    )
    assert bad.status_code == 422


def test_overlapping_upload_does_not_double_count(api_client: TestClient) -> None:
    _upload(api_client, "a.csv", FILE_A)
    second = _upload(api_client, "b.csv", FILE_B).json()

    assert second["rows_in"] == 2
    assert second["rows_clean"] == 1
    assert second["duplicates_removed"] == 1
    assert second["reason_counts"] == {"already_loaded": 1}
    assert second["rows_in"] == (
        second["rows_clean"] + second["duplicates_removed"] + second["rows_rejected"]
    )
    # 570 from file A + 300 new line from file B. The overlapping 100 is not added again.
    assert _kpis(api_client)["revenue"]["value"] == 870.0


def test_evidence_recomputes_the_number_from_raw_rows(api_client: TestClient) -> None:
    _upload(api_client, "a.csv", FILE_A)
    for metric, expected in [("revenue", 570.0), ("orders", 3), ("units", 7), ("aov", 190.0)]:
        body = api_client.get("/api/v1/metrics/evidence", params={"metric": metric}).json()
        assert body["value"] == expected
        assert body["recomputed_value"] == expected
        assert body["verified"] is True
        assert body["rows_used"] == 4

    body = api_client.get("/api/v1/metrics/evidence", params={"metric": "revenue"}).json()
    assert body["formula"] == "SUM(line_total)"
    top = body["sample"][0]
    assert (top["filename"], top["source_row"], top["line_total"]) == ("a.csv", 2, 200.0)


def test_evidence_errors(api_client: TestClient) -> None:
    assert (
        api_client.get("/api/v1/metrics/evidence", params={"metric": "revenue"}).status_code == 404
    )
    _upload(api_client, "a.csv", FILE_A)
    assert (
        api_client.get("/api/v1/metrics/evidence", params={"metric": "profit"}).status_code == 404
    )


def test_demo_dataset_totals_are_consistent(api_client: TestClient) -> None:
    api_client.post("/api/v1/datasets/demo")
    body = api_client.get("/api/v1/metrics/overview").json()
    kpis = {k["key"]: k for k in body["kpis"]}

    assert kpis["revenue"]["value"] == 1431113.0  # also verified on PostgreSQL
    assert round(sum(t["revenue"] for t in body["trend"]), 2) == 1431113.0
    assert round(sum(c["revenue"] for c in body["categories"]), 2) == 1431113.0
    assert len(body["top_products"]) == 10
    evidence = api_client.get("/api/v1/metrics/evidence", params={"metric": "revenue"}).json()
    assert evidence["verified"] is True
    assert evidence["rows_used"] == 2978
