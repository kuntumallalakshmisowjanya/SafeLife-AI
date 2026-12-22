from datetime import datetime, timezone
from functools import wraps
from time import perf_counter
from langgraph.graph import END, StateGraph
from typing import TypedDict


class EmergencyState(TypedDict, total=False):
    description: str
    category: str
    language: str
    location: dict | None
    urgency: str
    guidance: str
    selected_agents: list[str]
    hospital_results: list[dict]
    logs: list[dict]
    assistance: dict


def emergency_detection(state: EmergencyState) -> EmergencyState:
    text = state.get("description", "").lower()
    category = state.get("category")
    if not category:
        if any(word in text for word in ("heart", "chest", "bleeding", "breathing", "hospital", "medical", "accident")):
            category = "medical"
        elif any(word in text for word in ("crash", "collision", "vehicle", "road")):
            category = "road_accident"
        elif any(word in text for word in ("harassment", "stalk", "unsafe", "women", "attack")):
            category = "women_safety"
        elif any(word in text for word in ("elder", "senior", "old age", "grand", "caregiver")):
            category = "elderly"
        else:
            category = "other"
    return {**state, "category": category, "logs": [{"agent": "emergency_detection", "status": "succeeded"}]}


def situation_analysis(state: EmergencyState) -> EmergencyState:
    text = state.get("description", "").lower()
    high_risk = any(word in text for word in ("unconscious", "not breathing", "severe", "bleeding", "fire", "weapon"))
    urgency = "critical" if high_risk else "urgent" if len(text) > 20 else "standard"
    guidance = (
        "Call 112 now if there is immediate danger. This platform provides assistance information "
        "but does not replace emergency medical or professional services."
    )
    return {**state, "urgency": urgency, "guidance": guidance, "logs": state.get("logs", []) + [{"agent": "situation_analysis", "status": "succeeded"}]}


def location_agent(state: EmergencyState) -> EmergencyState:
    location = state.get("location")
    valid_location = bool(location and location.get("consent"))
    return {**state, "location": location if valid_location else None, "logs": state.get("logs", []) + [{"agent": "location", "status": "succeeded"}]}


def conditional_route(state: EmergencyState) -> str:
    category = state["category"]
    if category == "medical":
        return "hospital_finder"
    if category in ("road_accident", "women_safety", "elderly", "other"):
        return "communication"
    return "response_coordinator"


def hospital_finder(state: EmergencyState) -> EmergencyState:
    return {
        **state,
        "hospital_results": [],
        "selected_agents": ["emergency_detection", "situation_analysis", "location", "hospital_finder", "communication", "response_coordinator"],
        "logs": state.get("logs", []) + [{"agent": "hospital_finder", "status": "succeeded", "result": "real_places_lookup_pending_configuration"}],
    }


def communication(state: EmergencyState) -> EmergencyState:
    selected_agents = state.get("selected_agents", [])
    if not selected_agents:
        selected_agents = ["emergency_detection", "situation_analysis", "location"]
    if "communication" not in selected_agents:
        selected_agents = selected_agents + ["communication"]
    if "response_coordinator" not in selected_agents:
        selected_agents = selected_agents + ["response_coordinator"]
    return {
        **state,
        "selected_agents": selected_agents,
        "logs": state.get("logs", []) + [{"agent": "communication", "status": "awaiting_user_approval"}],
    }


def response_coordinator(state: EmergencyState) -> EmergencyState:
    category_actions = {
        "medical": [
            "Stay with the person if it is safe, and follow instructions from the 112 dispatcher.",
            "Do not delay professional care while using this app.",
        ],
        "road_accident": [
            "Keep yourself away from traffic and other hazards.",
            "Do not move an injured person unless remaining there creates immediate danger.",
        ],
        "women_safety": [
            "Move toward a safer, public place if you can do so without increasing danger.",
            "Avoid confronting the threat; contact 112 or a trusted person.",
        ],
        "elderly": [
            "Stay with the person if it is safe and share their location with responders.",
            "Tell responders about known medical conditions or medicines if available.",
        ],
        "other": [
            "Move away from immediate hazards if you can do so safely.",
            "Contact 112 if anyone is in immediate danger or needs urgent help.",
        ],
    }
    result = {
        "guidance": state["guidance"],
        "recommended_actions": category_actions[state["category"]],
        "urgency": state["urgency"],
        "category": state["category"],
        "location_shared": bool(state.get("location")),
        "hospitals": state.get("hospital_results", []),
        "notification_status": "not_sent",
    }
    return {
        **state,
        "assistance": result,
        "selected_agents": state.get("selected_agents", ["emergency_detection", "situation_analysis", "response_coordinator"]),
        "logs": state.get("logs", []) + [{"agent": "response_coordinator", "status": "succeeded"}],
    }


def measure_execution(node):
    @wraps(node)
    def measured(state: EmergencyState) -> EmergencyState:
        started = perf_counter()
        result = node(state)
        logs = list(result.get("logs", []))
        if logs:
            logs[-1] = {
                **logs[-1],
                "execution_time": perf_counter() - started,
                "created_at": datetime.now(timezone.utc),
            }
        return {**result, "logs": logs}

    return measured


def build_emergency_graph():
    graph = StateGraph(EmergencyState)
    graph.add_node("emergency_detection", measure_execution(emergency_detection))
    graph.add_node("situation_analysis", measure_execution(situation_analysis))
    graph.add_node("location", measure_execution(location_agent))
    graph.add_node("hospital_finder", measure_execution(hospital_finder))
    graph.add_node("communication", measure_execution(communication))
    graph.add_node("response_coordinator", measure_execution(response_coordinator))
    graph.set_entry_point("emergency_detection")
    graph.add_edge("emergency_detection", "situation_analysis")
    graph.add_edge("situation_analysis", "location")
    graph.add_conditional_edges("location", conditional_route)
    graph.add_edge("hospital_finder", "communication")
    graph.add_edge("communication", "response_coordinator")
    graph.add_edge("response_coordinator", END)
    return graph.compile()


emergency_graph = build_emergency_graph()
