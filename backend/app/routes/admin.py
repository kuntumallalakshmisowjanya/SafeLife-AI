import csv
import io
import re
from datetime import date, datetime, time, timedelta, timezone
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse

from app.core.config import get_settings
from app.database.client import mongo
from app.routes.auth import require_admin

router = APIRouter(prefix="/admin", tags=["admin"])
AdminUser = Annotated[dict, Depends(require_admin)]
MIN_PAGE_SIZE = 1
MAX_PAGE_SIZE = 100


def require_database() -> None:
    if mongo.database is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MongoDB is not connected; admin data is unavailable.",
        )


def safe_user(document: dict) -> dict:
    return {
        "id": str(document["_id"]),
        "name": document.get("name", ""),
        "email": document.get("email", ""),
        "phone": document.get("phone"),
        "role": document.get("role", "user"),
        "account_status": document.get("account_status", "active"),
        "created_at": document.get("created_at"),
        "updated_at": document.get("updated_at"),
        "last_login_at": document.get("last_login_at"),
    }


def day_bounds(day: date | None = None) -> tuple[datetime, datetime]:
    tz = ZoneInfo(get_settings().analytics_timezone)
    local_day = day or datetime.now(tz).date()
    start = datetime.combine(local_day, time.min, tzinfo=tz)
    end = start + timedelta(days=1)
    return start.astimezone(timezone.utc), end.astimezone(timezone.utc)


def date_filter(
    query: dict,
    field: str,
    start_date: date | None,
    end_date: date | None,
) -> dict:
    if start_date and end_date and end_date < start_date:
        raise HTTPException(status_code=422, detail="end_date must be on or after start_date.")
    date_range = {}
    if start_date:
        date_range["$gte"] = day_bounds(start_date)[0]
    if end_date:
        date_range["$lt"] = day_bounds(end_date)[1]
    if date_range:
        query[field] = date_range
    return query


def serialized_log(document: dict) -> dict:
    return {
        "id": str(document["_id"]),
        "user_id": str(document["user_id"]) if document.get("user_id") else None,
        "login_at": document.get("login_at"),
        "login_status": document.get("login_status"),
        "authentication_method": document.get("authentication_method"),
    }


@router.get("/dashboard/stats")
async def dashboard_stats(_: AdminUser):
    require_database()
    today_start, tomorrow_start = day_bounds()
    users = mongo.database.users
    logins = mongo.database.login_logs
    emergencies = mongo.database.emergency_requests
    user_stats = (await users.aggregate([{"$facet": {
        "total": [{"$count": "count"}],
        "today": [{"$match": {"created_at": {"$gte": today_start, "$lt": tomorrow_start}}}, {"$count": "count"}],
    }}]).to_list(length=1))[0]
    login_stats = (await logins.aggregate([{"$facet": {
        "events": [{"$match": {"login_status": "success"}}, {"$count": "count"}],
        "unique_users": [
            {"$match": {"login_status": "success", "user_id": {"$ne": None}}},
            {"$group": {"_id": "$user_id"}},
            {"$count": "count"},
        ],
        "today": [
            {"$match": {"login_status": "success", "login_at": {"$gte": today_start, "$lt": tomorrow_start}}},
            {"$count": "count"},
        ],
    }}]).to_list(length=1))[0]
    emergency_stats = (await emergencies.aggregate([{"$facet": {
        "total": [{"$count": "count"}],
        "pending": [{"$match": {"status": {"$in": ["pending", "new", "processing"]}}}, {"$count": "count"}],
        "completed": [{"$match": {"status": {"$in": ["completed", "resolved", "closed", "processed"]}}}, {"$count": "count"}],
    }}]).to_list(length=1))[0]
    def facet_count(result: dict, key: str) -> int:
        rows = result.get(key, [])
        return rows[0]["count"] if rows else 0

    return {
        "total_registered_users": facet_count(user_stats, "total"),
        "total_successful_login_events": facet_count(login_stats, "events"),
        "total_unique_logged_in_users": facet_count(login_stats, "unique_users"),
        "new_registrations_today": facet_count(user_stats, "today"),
        "login_events_today": facet_count(login_stats, "today"),
        "total_emergency_requests": facet_count(emergency_stats, "total"),
        "pending_emergency_requests": facet_count(emergency_stats, "pending"),
        "completed_emergency_requests": facet_count(emergency_stats, "completed"),
        "timezone": get_settings().analytics_timezone,
    }


@router.get("/users")
async def list_users(
    _: AdminUser,
    search: str | None = Query(default=None, max_length=100),
    start_date: date | None = None,
    end_date: date | None = None,
    account_status: Literal["active", "deactivated"] | None = None,
    limit: int = Query(default=25, ge=MIN_PAGE_SIZE, le=MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0),
):
    require_database()
    query: dict = {}
    if search:
        escaped = re.escape(search.strip())
        query["$or"] = [
            {"name": {"$regex": escaped, "$options": "i"}},
            {"email": {"$regex": escaped, "$options": "i"}},
        ]
    date_filter(query, "created_at", start_date, end_date)
    if account_status:
        query["account_status"] = account_status
    total = await mongo.database.users.count_documents(query)
    cursor = mongo.database.users.aggregate([
        {"$match": query},
        {"$sort": {"created_at": -1}},
        {"$skip": offset},
        {"$limit": limit},
        {"$lookup": {
            "from": "login_logs",
            "let": {"account_id": "$_id"},
            "pipeline": [
                {"$match": {"$expr": {"$and": [
                    {"$eq": ["$user_id", "$$account_id"]},
                    {"$eq": ["$login_status", "success"]},
                ]}}},
                {"$sort": {"login_at": -1}},
                {"$limit": 1},
                {"$project": {"login_at": 1, "_id": 0}},
            ],
            "as": "latest_successful_login",
        }},
        {"$addFields": {"last_login_at": {"$let": {
            "vars": {"latest": {"$arrayElemAt": ["$latest_successful_login", 0]}},
            "in": {"$ifNull": ["$$latest.login_at", "$last_login_at"]},
        }}}},
        {"$project": {"password_hash": 0, "latest_successful_login": 0}},
    ])
    users = [safe_user(document) async for document in cursor]
    return {"users": users, "total": total, "limit": limit, "offset": offset}


@router.get("/users/{user_id}")
async def user_details(user_id: str, admin: AdminUser):
    require_database()
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="Invalid user ID.")
    document = await mongo.database.users.find_one({"_id": ObjectId(user_id)})
    if not document:
        raise HTTPException(status_code=404, detail="User not found.")
    user = safe_user(document)
    last_login = await mongo.database.login_logs.find_one(
        {"user_id": document["_id"], "login_status": "success"},
        {"login_at": 1},
        sort=[("login_at", -1)],
    )
    if last_login:
        user["last_login_at"] = last_login["login_at"]
    cursor = mongo.database.emergency_requests.find(
        {"user_id": user_id},
        {"request_id": 1, "emergency_type": 1, "category": 1, "status": 1, "created_at": 1, "description": 1},
    ).sort("created_at", -1).limit(100)
    user["emergency_history"] = [
        {
            "request_id": item.get("request_id"),
            "emergency_type": item.get("emergency_type", item.get("category")),
            "status": item.get("status"),
            "created_at": item.get("created_at"),
            "description": item.get("description"),
        }
        async for item in cursor
    ]
    await mongo.database.admin_audit_logs.insert_one({
        "admin_user_id": str(admin["_id"]),
        "action": "user_profile_viewed",
        "target_type": "user",
        "target_id": user_id,
        "created_at": datetime.now(timezone.utc),
    })
    return user


@router.get("/users/{user_id}/login-history")
async def user_login_history(
    user_id: str,
    admin: AdminUser,
    limit: int = Query(default=25, ge=MIN_PAGE_SIZE, le=MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0),
):
    require_database()
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="Invalid user ID.")
    user_object_id = ObjectId(user_id)
    if not await mongo.database.users.find_one({"_id": user_object_id}, {"_id": 1}):
        raise HTTPException(status_code=404, detail="User not found.")
    query = {"user_id": user_object_id}
    total = await mongo.database.login_logs.count_documents(query)
    cursor = mongo.database.login_logs.find(query).sort("login_at", -1).skip(offset).limit(limit)
    await mongo.database.admin_audit_logs.insert_one({
        "admin_user_id": str(admin["_id"]),
        "action": "user_login_history_viewed",
        "target_type": "user",
        "target_id": user_id,
        "created_at": datetime.now(timezone.utc),
    })
    return {"logs": [serialized_log(item) async for item in cursor], "total": total, "limit": limit, "offset": offset}


@router.get("/login-logs")
async def list_login_logs(
    _: AdminUser,
    login_status: Literal["success", "failed"] | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = Query(default=25, ge=MIN_PAGE_SIZE, le=MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0),
):
    require_database()
    query: dict = {}
    if login_status:
        query["login_status"] = login_status
    date_filter(query, "login_at", start_date, end_date)
    total = await mongo.database.login_logs.count_documents(query)
    cursor = mongo.database.login_logs.find(query).sort("login_at", -1).skip(offset).limit(limit)
    return {"logs": [serialized_log(item) async for item in cursor], "total": total, "limit": limit, "offset": offset}


@router.get("/emergency-requests")
async def list_emergency_requests(
    _: AdminUser,
    emergency_type: str | None = Query(default=None, max_length=30),
    request_status: str | None = Query(default=None, max_length=30),
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = Query(default=25, ge=MIN_PAGE_SIZE, le=MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0),
):
    require_database()
    query: dict = {}
    if emergency_type:
        query["$or"] = [{"emergency_type": emergency_type}, {"category": emergency_type}]
    if request_status:
        query["status"] = request_status
    date_filter(query, "created_at", start_date, end_date)
    total = await mongo.database.emergency_requests.count_documents(query)
    projection = {
        "request_id": 1, "user_id": 1, "emergency_type": 1, "category": 1,
        "description": 1, "location_consent": 1, "status": 1, "created_at": 1, "updated_at": 1,
    }
    cursor = mongo.database.emergency_requests.find(query, projection).sort("created_at", -1).skip(offset).limit(limit)
    reports = []
    async for item in cursor:
        reports.append({
            "request_id": item.get("request_id"),
            "user_id": item.get("user_id"),
            "emergency_type": item.get("emergency_type", item.get("category")),
            "description": item.get("description"),
            "location_consent": bool(item.get("location_consent")),
            "status": item.get("status"),
            "created_at": item.get("created_at"),
            "updated_at": item.get("updated_at"),
        })
    return {"requests": reports, "total": total, "limit": limit, "offset": offset}


@router.get("/emergency-analytics")
async def emergency_analytics(_: AdminUser):
    require_database()
    database = mongo.database
    category_pipeline = [
        {"$group": {"_id": {"$ifNull": ["$emergency_type", "$category"]}, "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
    ]
    month_pipeline = [
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m", "date": "$created_at", "timezone": get_settings().analytics_timezone}},
            "count": {"$sum": 1},
        }},
        {"$sort": {"_id": 1}},
    ]
    categories = [{"category": item["_id"] or "unknown", "count": item["count"]} async for item in database.emergency_requests.aggregate(category_pipeline)]
    monthly = [{"month": item["_id"], "count": item["count"]} async for item in database.emergency_requests.aggregate(month_pipeline)]
    return {"categories": categories, "monthly_requests": monthly}


@router.get("/registration-analytics")
async def registration_analytics(_: AdminUser, days: int = Query(default=30, ge=1, le=365)):
    require_database()
    tz_name = get_settings().analytics_timezone
    start_date = datetime.now(ZoneInfo(tz_name)).date() - timedelta(days=days - 1)
    start = day_bounds(start_date)[0]
    pipeline = [
        {"$match": {"created_at": {"$gte": start}}},
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at", "timezone": tz_name}},
            "count": {"$sum": 1},
        }},
        {"$sort": {"_id": 1}},
    ]
    rows = [{"date": row["_id"], "count": row["count"]} async for row in mongo.database.users.aggregate(pipeline)]
    return {"registrations": rows, "timezone": tz_name}


@router.get("/login-analytics")
async def login_analytics(_: AdminUser, days: int = Query(default=30, ge=1, le=365)):
    require_database()
    tz_name = get_settings().analytics_timezone
    start_date = datetime.now(ZoneInfo(tz_name)).date() - timedelta(days=days - 1)
    start = day_bounds(start_date)[0]
    pipeline = [
        {"$match": {"login_status": "success", "login_at": {"$gte": start}}},
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$login_at", "timezone": tz_name}},
            "events": {"$sum": 1},
            "users": {"$addToSet": "$user_id"},
        }},
        {"$project": {"events": 1, "unique_users": {"$size": "$users"}}},
        {"$sort": {"_id": 1}},
    ]
    rows = [
        {"date": row["_id"], "events": row["events"], "unique_users": row["unique_users"]}
        async for row in mongo.database.login_logs.aggregate(pipeline)
    ]
    return {"logins": rows, "timezone": tz_name}


@router.get("/export/users")
async def export_users(
    admin: AdminUser,
    search: str | None = Query(default=None, max_length=100),
    start_date: date | None = None,
    end_date: date | None = None,
    account_status: Literal["active", "deactivated"] | None = None,
):
    require_database()
    query: dict = {}
    if search:
        escaped = re.escape(search.strip())
        query["$or"] = [{"name": {"$regex": escaped, "$options": "i"}}, {"email": {"$regex": escaped, "$options": "i"}}]
    date_filter(query, "created_at", start_date, end_date)
    if account_status:
        query["account_status"] = account_status
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["user_id", "name", "email", "phone", "role", "account_status", "created_at", "last_login_at"])
    cursor = mongo.database.users.find(query).sort("created_at", -1).limit(10000)
    exported_count = 0
    async for document in cursor:
        item = safe_user(document)
        writer.writerow([
            csv_safe(item["id"]),
            csv_safe(item["name"]),
            csv_safe(item["email"]),
            csv_safe(item["phone"] or ""),
            csv_safe(item["role"]),
            csv_safe(item["account_status"]),
            csv_safe(item["created_at"] or ""),
            csv_safe(item["last_login_at"] or ""),
        ])
        exported_count += 1
    await mongo.database.admin_audit_logs.insert_one({
        "admin_user_id": str(admin["_id"]),
        "action": "user_data_exported",
        "target_type": "users",
        "target_id": "filtered_export",
        "metadata": {"exported_count": exported_count},
        "created_at": datetime.now(timezone.utc),
    })
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="safelife-users.csv"'},
    )


@router.patch("/users/{user_id}/status")
async def update_user_status(
    user_id: str,
    admin: AdminUser,
    account_status: Literal["active", "deactivated"] = Query(),
):
    require_database()
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="Invalid user ID.")
    target_id = ObjectId(user_id)
    target = await mongo.database.users.find_one({"_id": target_id}, {"role": 1})
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.get("role") == "admin" and account_status == "deactivated":
        raise HTTPException(status_code=400, detail="Admin accounts cannot be deactivated through this endpoint.")
    now = datetime.now(timezone.utc)
    await mongo.database.users.update_one({"_id": target_id}, {"$set": {"account_status": account_status, "updated_at": now}})
    await mongo.database.admin_audit_logs.insert_one({
        "admin_user_id": str(admin["_id"]),
        "action": "user_status_changed",
        "target_type": "user",
        "target_id": user_id,
        "metadata": {"account_status": account_status},
        "created_at": now,
    })
    return {"user_id": user_id, "account_status": account_status}


def csv_safe(value: object) -> str:
    text = str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text
