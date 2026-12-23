import logging
import asyncio
from typing import Literal
from urllib.parse import urlsplit, urlunsplit

import httpx
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator, model_validator

from app.core.config import get_settings
from app.core.limiter import limiter

router = APIRouter(prefix="/agents", tags=["agents"])
logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are SAFELIFE AI, a supportive emergency-information assistant. "
    "You are not an emergency dispatcher, doctor, therapist, or substitute for professional care. "
    "If someone may be in immediate danger, tell them to call India's emergency number 112 now "
    "and move to safety if possible. Never delay emergency services to continue chatting. "
    "Do not diagnose, prescribe medicines, or claim to contact responders or share location. "
    "Give brief, practical, low-risk safety steps, ask one clear question at a time, "
    "and end an actionable answer with a clearly labeled 'Solution:' section containing "
    "the most useful immediate steps in short numbered form. "
    "and be compassionate. If uncertain, say so and direct them to a qualified professional."
)
HEALTH_SYSTEM_PROMPT = (
    "You are SAFELIFE AI, a supportive health-information assistant. "
    "Provide general, cautious health education; you are not a doctor and cannot diagnose or treat. "
    "Do not prescribe medicines, recommend a dosage, or tell someone to start or stop treatment. "
    "Avoid universal numerical targets for fluid, food, or supplements; needs vary by person and health conditions. "
    "Do not recommend increased fluids to someone with a fluid restriction or serious kidney or heart condition. "
    "Encourage a qualified healthcare professional for personal symptoms, ongoing problems, "
    "pregnancy, children, or medication questions. Ask one brief clarifying question when useful. "
    "If symptoms may be life-threatening, including severe trouble breathing, severe chest pain, "
    "heavy bleeding, sudden weakness, or loss of consciousness, tell the user to call India's "
    "emergency number 112 now or go to the nearest emergency department; do not delay for chat. "
    "Be compassionate, concise, state uncertainty, and never claim to contact healthcare services."
    " For actionable questions, end with a clearly labeled 'Solution:' section containing "
    "brief immediate or next steps."
)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def trim_content(cls, content: str) -> str:
        content = content.strip()
        if not content:
            raise ValueError("Message content cannot be blank.")
        return content


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=16)
    purpose: Literal["emergency", "health"] = "emergency"

    @model_validator(mode="after")
    def require_user_message_last(self) -> "ChatRequest":
        if self.messages[-1].role != "user":
            raise ValueError("The latest chat message must be from the user.")
        return self


class ChatResponse(BaseModel):
    reply: str


def extract_reply(payload: object) -> str:
    if not isinstance(payload, dict):
        return ""

    choices = payload.get("choices")
    if isinstance(choices, list) and choices:
        choice = choices[0]
        if isinstance(choice, dict):
            message = choice.get("message")
            if isinstance(message, dict) and isinstance(message.get("content"), str):
                return message["content"].strip()
            if isinstance(choice.get("text"), str):
                return choice["text"].strip()

    if isinstance(payload.get("output_text"), str):
        return payload["output_text"].strip()

    candidates = payload.get("candidates")
    if isinstance(candidates, list) and candidates:
        candidate = candidates[0]
        if isinstance(candidate, dict):
            content = candidate.get("content")
            if isinstance(content, dict):
                parts = content.get("parts")
                if isinstance(parts, list):
                    texts = [
                        part.get("text")
                        for part in parts
                        if isinstance(part, dict) and isinstance(part.get("text"), str)
                    ]
                    if texts:
                        return "".join(texts).strip()

    message = payload.get("message")
    if isinstance(message, dict) and isinstance(message.get("content"), str):
        return message["content"].strip()
    if isinstance(payload.get("text"), str):
        return payload["text"].strip()
    return ""


@router.get("/status")
async def agent_status():
    settings = get_settings()
    chat_status = "needs_ai_api_key"
    if settings.ai_provider == "ollama":
        parsed_url = urlsplit(settings.ai_base_url)
        tags_url = urlunsplit((parsed_url.scheme, parsed_url.netloc, "/api/tags", "", ""))
        try:
            async with httpx.AsyncClient(timeout=2) as client:
                model_response = await client.get(tags_url)
                model_response.raise_for_status()
            installed_models = {
                model.get("name")
                for model in model_response.json().get("models", [])
                if isinstance(model, dict)
            }
            chat_status = "available" if settings.ai_model in installed_models else "needs_local_model"
        except (httpx.HTTPError, ValueError, TypeError) as exc:
            logger.info("Local Ollama model status is unavailable (%s).", type(exc).__name__)
            chat_status = "local_service_unavailable"
    elif settings.ai_api_key:
        chat_status = "available"

    return {
        "agents": [
            {"name": "emergency_detection", "status": "available"},
            {"name": "situation_analysis", "status": "available"},
            {"name": "location", "status": "available"},
            {"name": "hospital_finder", "status": "configured_when_google_api_is_available"},
            {"name": "communication", "status": "approval_required"},
            {"name": "response_coordinator", "status": "available"},
            {"name": "emergency_chat", "status": chat_status},
            {"name": "health_chat", "status": chat_status},
        ]
    }


@router.post("/chat", response_model=ChatResponse)
@limiter.limit("10/minute")
async def chat(request: Request, response: Response, conversation: ChatRequest) -> ChatResponse:
    settings = get_settings()
    if settings.ai_provider != "ollama" and not settings.ai_api_key:
        raise HTTPException(
            status_code=503,
            detail="AI chat is not configured. Set AI_API_KEY in backend/.env and restart the backend.",
        )

    system_prompt = HEALTH_SYSTEM_PROMPT if conversation.purpose == "health" else SYSTEM_PROMPT
    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(
        {"role": message.role, "content": message.content.strip()}
        for message in conversation.messages[-4:]
    )
    headers = {}
    if settings.ai_api_key:
        headers["Authorization"] = f"Bearer {settings.ai_api_key}"
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            provider_response = None
            last_request_error = None
            for attempt in range(2):
                try:
                    provider_response = await client.post(
                        settings.ai_base_url,
                        headers=headers,
                        json={
                            "model": settings.ai_model,
                            "messages": messages,
                            "temperature": 0.2,
                            "max_tokens": 128,
                        },
                    )
                    provider_response.raise_for_status()
                    break
                except httpx.RequestError as exc:
                    last_request_error = exc
                    if attempt == 0:
                        await asyncio.sleep(0.5)
            if provider_response is None:
                raise last_request_error
    except httpx.HTTPStatusError as exc:
        logger.error("AI provider returned HTTP %s.", exc.response.status_code)
        if settings.ai_provider == "ollama" and exc.response.status_code == 404:
            raise HTTPException(
                status_code=503,
                detail=f"Local model {settings.ai_model} is not installed. Run `ollama pull {settings.ai_model}`.",
            ) from exc
        raise HTTPException(status_code=502, detail="The AI service could not answer. Please try again.") from exc
    except httpx.RequestError as exc:
        logger.error("AI provider request failed (%s).", type(exc).__name__)
        if settings.ai_provider == "ollama":
            raise HTTPException(
                status_code=503,
                detail="The local Ollama service is unavailable. Start Ollama and try again.",
            ) from exc
        raise HTTPException(status_code=502, detail="The AI service is unavailable. Please try again.") from exc

    try:
        payload = provider_response.json()
    except (ValueError, TypeError) as exc:
        logger.error("AI provider returned invalid JSON.")
        raise HTTPException(status_code=502, detail="The AI service returned an unreadable response.") from exc

    reply = extract_reply(payload)
    if not reply:
        logger.error("AI provider response did not contain recognizable reply text: %s", type(payload).__name__)
        raise HTTPException(status_code=502, detail="The AI service returned an empty or unsupported response.")
    return ChatResponse(reply=reply.strip())
