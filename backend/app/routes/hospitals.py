from urllib.parse import quote

import httpx
from fastapi import APIRouter, HTTPException, Query, status

from app.core.config import get_settings

router = APIRouter(prefix="/hospitals", tags=["hospitals"])

PLACES_API_URL = "https://places.googleapis.com/v1/places"
NEARBY_FIELD_MASK = (
    "places.id,places.displayName,places.formattedAddress,places.location,places.rating,"
    "places.userRatingCount,places.currentOpeningHours.openNow,places.businessStatus"
)
DETAILS_FIELD_MASK = (
    "id,displayName,formattedAddress,nationalPhoneNumber,internationalPhoneNumber,"
    "websiteUri,location,rating,userRatingCount,businessStatus,currentOpeningHours.openNow,"
    "currentOpeningHours.weekdayDescriptions,regularOpeningHours.weekdayDescriptions"
)
PLACES_ERROR_DETAILS = {
    "PERMISSION_DENIED": "Google Places denied the request. Enable Places API (New), check billing, and allow this backend in the API key restrictions.",
    "RESOURCE_EXHAUSTED": "Google Places quota has been reached. Check the project's API quota and billing.",
    "INVALID_ARGUMENT": "Google Places rejected the search parameters. Check the submitted location or place ID.",
    "UNAVAILABLE": "Google Places is temporarily unavailable. Please try again.",
}


def parse_google_response(response: httpx.Response) -> dict:
    try:
        payload = response.json()
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Google Places returned an invalid response.",
        ) from exc
    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Google Places returned an invalid response.",
        )
    return payload


def google_error_detail(payload: dict) -> str:
    error = payload.get("error", {})
    error_status = error.get("status") if isinstance(error, dict) else None
    return PLACES_ERROR_DETAILS.get(error_status, "Google Places request failed.")


@router.get("/nearby")
async def nearby_hospitals(
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
):
    settings = get_settings()
    api_key = settings.google_places_api_key or settings.google_maps_api_key
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google Places API is not configured.",
        )
    headers = {
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": NEARBY_FIELD_MASK,
    }
    body = {
        "includedTypes": ["hospital"],
        "maxResultCount": 20,
        "locationRestriction": {
            "circle": {
                "center": {"latitude": latitude, "longitude": longitude},
                "radius": 5000,
            }
        },
    }
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(f"{PLACES_API_URL}:searchNearby", headers=headers, json=body)
    except httpx.RequestError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Google Places is unreachable.") from exc
    payload = parse_google_response(response)
    if response.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=google_error_detail(payload),
        )
    hospitals = []
    for item in payload.get("places", []):
        location = item.get("location", {})
        current_hours = item.get("currentOpeningHours", {})
        display_name = item.get("displayName", {})
        hospitals.append({
            "place_id": item.get("id"),
            "name": display_name.get("text") if isinstance(display_name, dict) else None,
            "address": item.get("formattedAddress"),
            "latitude": location.get("latitude"),
            "longitude": location.get("longitude"),
            "rating": item.get("rating"),
            "user_ratings_total": item.get("userRatingCount"),
            "open_now": current_hours.get("openNow"),
            "business_status": item.get("businessStatus"),
        })
    return {"latitude": latitude, "longitude": longitude, "hospitals": hospitals, "configured": True}


@router.get("/directions")
async def hospital_directions(origin: str, destination: str):
    settings = get_settings()
    api_key = settings.google_routes_api_key or settings.google_maps_api_key
    if not api_key:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Google Routes API is not configured.")
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Directions provider is configured but the Routes API implementation is pending.",
    )


@router.get("/{place_id}")
async def hospital_details(place_id: str):
    settings = get_settings()
    api_key = settings.google_places_api_key or settings.google_maps_api_key
    if not api_key:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Google Places API is not configured.")
    headers = {
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": DETAILS_FIELD_MASK,
    }
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(
                f"{PLACES_API_URL}/{quote(place_id, safe='')}",
                headers=headers,
            )
    except httpx.RequestError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Google Places is unreachable.") from exc
    payload = parse_google_response(response)
    if response.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=google_error_detail(payload),
        )
    current_hours = payload.get("currentOpeningHours", {})
    regular_hours = payload.get("regularOpeningHours", {})
    display_name = payload.get("displayName", {})
    return {
        "name": display_name.get("text") if isinstance(display_name, dict) else None,
        "formatted_address": payload.get("formattedAddress"),
        "formatted_phone_number": payload.get("nationalPhoneNumber")
        or payload.get("internationalPhoneNumber"),
        "website": payload.get("websiteUri"),
        "rating": payload.get("rating"),
        "user_ratings_total": payload.get("userRatingCount"),
        "business_status": payload.get("businessStatus"),
        "opening_hours": {
            "open_now": current_hours.get("openNow"),
            "weekday_text": regular_hours.get("weekdayDescriptions")
            or current_hours.get("weekdayDescriptions", []),
        },
    }
