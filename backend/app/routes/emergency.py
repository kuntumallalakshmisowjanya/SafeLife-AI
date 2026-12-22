from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status

from app.agents.workflow import emergency_graph
from app.database.client import mongo
from app.schemas.emergency import EmergencyReportRequest, EmergencyReportResponse
from app.routes.auth import get_current_user, get_optional_current_user

router = APIRouter(prefix="/emergency", tags=["emergency"])


@router.get("/history")
async def emergency_history(current_user: dict = Depends(get_current_user)):
    if mongo.database is None:
        return {"history": [], "database": "not_configured"}
    cursor = mongo.database.emergency_requests.find({"user_id": str(current_user["_id"])}).sort("created_at", -1).limit(50)
    history = []
    async for document in cursor:
        document["_id"] = str(document["_id"])
        history.append(document)
    return {"history": history}


@router.get("/{request_id}")
async def emergency_detail(request_id: str, current_user: dict = Depends(get_current_user)):
    if mongo.database is None:
        return {"request_id": request_id, "database": "not_configured"}
    document = await mongo.database.emergency_requests.find_one(
        {"request_id": request_id, "user_id": str(current_user["_id"])}
    )
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emergency request not found.")
    document["_id"] = str(document["_id"])
    return document


@router.post("/report", response_model=EmergencyReportResponse)
async def report(
    request: EmergencyReportRequest,
    current_user: dict | None = Depends(get_optional_current_user),
) -> EmergencyReportResponse:
    location = request.location.model_dump() if request.location and request.location.consent else None
    initial_state = {
        "description": request.description,
        "category": request.category,
        "language": request.language,
        "location": location,
    }
    final_state = await emergency_graph.ainvoke(initial_state)
    request_id = str(uuid4())
    database_status = "not_persisted"
    if mongo.database is not None:
        now = datetime.now(timezone.utc)
        user_id = str(current_user["_id"]) if current_user else None
        document = {
            "request_id": request_id,
            "user_id": user_id,
            "emergency_type": final_state["category"],
            "category": final_state["category"],
            "description": request.description,
            "language": request.language,
            "location_consent": bool(location),
            "location": location,
            "urgency": final_state["urgency"],
            "status": "processed",
            "agent_results": final_state["assistance"],
            "created_at": now,
            "updated_at": now,
        }
        await mongo.database.emergency_requests.insert_one(document)
        if user_id:
            await mongo.database.emergency_history.insert_one({
                "user_id": user_id,
                "emergency_request_id": request_id,
                "emergency_type": final_state["category"],
                "status": "processed",
                "created_at": now,
            })
        for log in final_state["logs"]:
            await mongo.database.agent_logs.insert_one({
                "emergency_request_id": request_id,
                "agent_name": log["agent"],
                "execution_status": log["status"],
                "execution_time": log["execution_time"],
                "created_at": log["created_at"],
            })
        database_status = "persisted"
    final_state["assistance"]["database_status"] = database_status
    return EmergencyReportResponse(
        request_id=request_id,
        category=final_state["category"],
        status="processed",
        urgency=final_state["urgency"],
        selected_agents=final_state["selected_agents"],
        assistance=final_state["assistance"],
    )
