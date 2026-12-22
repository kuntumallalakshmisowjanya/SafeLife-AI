from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import app
from app.routes import hospitals


class FakeGoogleResponse:
    status_code = 200

    def __init__(self, payload: dict, status_code: int) -> None:
        self.payload = payload
        self.status_code = status_code

    def json(self) -> dict:
        return self.payload


class FakeGoogleClient:
    payload = {}
    request_url = ""
    request_headers = {}
    request_body = {}
    response_status = 200

    def __init__(self, timeout: int) -> None:
        assert timeout == 15

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        return None

    async def post(self, url: str, headers: dict, json: dict) -> FakeGoogleResponse:
        type(self).request_url = url
        type(self).request_headers = headers
        type(self).request_body = json
        return FakeGoogleResponse(type(self).payload, type(self).response_status)

    async def get(self, url: str, headers: dict) -> FakeGoogleResponse:
        type(self).request_url = url
        type(self).request_headers = headers
        return FakeGoogleResponse(type(self).payload, type(self).response_status)


def test_nearby_hospitals_returns_map_and_review_details(monkeypatch) -> None:
    monkeypatch.setattr(
        hospitals,
        "get_settings",
        lambda: SimpleNamespace(google_places_api_key="server-only-key", google_maps_api_key=""),
    )
    monkeypatch.setattr(hospitals.httpx, "AsyncClient", FakeGoogleClient)
    FakeGoogleClient.payload = {
        "places": [{
            "id": "place-123",
            "displayName": {"text": "Central Hospital"},
            "formattedAddress": "Main Road",
            "location": {"latitude": 17.4, "longitude": 78.4},
            "rating": 4.5,
            "userRatingCount": 120,
            "businessStatus": "OPERATIONAL",
            "currentOpeningHours": {"openNow": True},
        }],
    }

    response = TestClient(app).get(
        "/api/hospitals/nearby",
        params={"latitude": 17.3, "longitude": 78.3},
    )

    assert response.status_code == 200
    hospital = response.json()["hospitals"][0]
    assert hospital["latitude"] == 17.4
    assert hospital["longitude"] == 78.4
    assert hospital["user_ratings_total"] == 120
    assert hospital["business_status"] == "OPERATIONAL"
    assert FakeGoogleClient.request_url == f"{hospitals.PLACES_API_URL}:searchNearby"
    assert FakeGoogleClient.request_headers["X-Goog-Api-Key"] == "server-only-key"
    assert "places.id" in FakeGoogleClient.request_headers["X-Goog-FieldMask"]
    assert FakeGoogleClient.request_body["includedTypes"] == ["hospital"]
    assert FakeGoogleClient.request_body["locationRestriction"]["circle"]["radius"] == 5000


def test_hospital_details_requests_rating_and_opening_hours(monkeypatch) -> None:
    monkeypatch.setattr(
        hospitals,
        "get_settings",
        lambda: SimpleNamespace(google_places_api_key="server-only-key", google_maps_api_key=""),
    )
    monkeypatch.setattr(hospitals.httpx, "AsyncClient", FakeGoogleClient)
    FakeGoogleClient.payload = {
        "displayName": {"text": "Central Hospital"},
        "formattedAddress": "Main Road",
        "nationalPhoneNumber": "+1 234 567 890",
        "websiteUri": "https://hospital.example",
        "rating": 4.5,
        "userRatingCount": 120,
        "businessStatus": "OPERATIONAL",
        "currentOpeningHours": {"openNow": True},
        "regularOpeningHours": {"weekdayDescriptions": ["Monday: Open 24 hours"]},
    }

    response = TestClient(app).get("/api/hospitals/place-123")

    assert response.status_code == 200
    assert response.json()["rating"] == 4.5
    assert response.json()["formatted_address"] == "Main Road"
    assert response.json()["formatted_phone_number"] == "+1 234 567 890"
    assert response.json()["website"] == "https://hospital.example"
    assert response.json()["opening_hours"]["open_now"] is True
    assert response.json()["opening_hours"]["weekday_text"] == ["Monday: Open 24 hours"]
    assert FakeGoogleClient.request_url == f"{hospitals.PLACES_API_URL}/place-123"
    assert FakeGoogleClient.request_headers["X-Goog-Api-Key"] == "server-only-key"
    assert "rating" in FakeGoogleClient.request_headers["X-Goog-FieldMask"]
    assert "userRatingCount" in FakeGoogleClient.request_headers["X-Goog-FieldMask"]
    assert "internationalPhoneNumber" in FakeGoogleClient.request_headers["X-Goog-FieldMask"]


def test_hospital_details_falls_back_to_international_phone(monkeypatch) -> None:
    monkeypatch.setattr(
        hospitals,
        "get_settings",
        lambda: SimpleNamespace(google_places_api_key="server-only-key", google_maps_api_key=""),
    )
    monkeypatch.setattr(hospitals.httpx, "AsyncClient", FakeGoogleClient)
    FakeGoogleClient.payload = {"internationalPhoneNumber": "+44 20 1234 5678"}

    response = TestClient(app).get("/api/hospitals/place-123")

    assert response.status_code == 200
    assert response.json()["formatted_phone_number"] == "+44 20 1234 5678"


def test_nearby_hospitals_explains_google_places_denial(monkeypatch) -> None:
    monkeypatch.setattr(
        hospitals,
        "get_settings",
        lambda: SimpleNamespace(google_places_api_key="server-only-key", google_maps_api_key=""),
    )
    monkeypatch.setattr(hospitals.httpx, "AsyncClient", FakeGoogleClient)
    FakeGoogleClient.payload = {
        "error": {
            "status": "PERMISSION_DENIED",
            "message": "API is not enabled.",
        }
    }
    FakeGoogleClient.response_status = 403

    response = TestClient(app).get(
        "/api/hospitals/nearby",
        params={"latitude": 17.3, "longitude": 78.3},
    )

    assert response.status_code == 502
    assert "Places API (New)" in response.json()["detail"]
