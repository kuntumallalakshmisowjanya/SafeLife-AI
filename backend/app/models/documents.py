from datetime import datetime
from typing import NotRequired, TypedDict


class UserDocument(TypedDict):
    name: str
    email: str
    phone: NotRequired[str | None]
    password_hash: str
    role: str
    account_status: str
    created_at: datetime
    updated_at: datetime
    last_login_at: NotRequired[datetime | None]
    _id: NotRequired[object]


class EmergencyContactDocument(TypedDict):
    user_id: str
    contact_name: str
    phone_number: str
    relationship: str
    created_at: datetime
    _id: NotRequired[object]


class EmergencyLocationDocument(TypedDict):
    latitude: float
    longitude: float
    consent: bool


class EmergencyRequestDocument(TypedDict):
    request_id: str
    user_id: NotRequired[str]
    emergency_type: str
    description: str
    location_consent: bool
    location: EmergencyLocationDocument | None
    status: str
    created_at: datetime
    updated_at: datetime
    _id: NotRequired[object]


class LoginLogDocument(TypedDict):
    user_id: NotRequired[object | None]
    login_at: datetime
    login_status: str
    session_id: str
    authentication_method: str
    _id: NotRequired[object]


class EmergencyHistoryDocument(TypedDict):
    emergency_request_id: str
    user_id: str
    emergency_type: str
    status: str
    created_at: datetime
    _id: NotRequired[object]


class NotificationDocument(TypedDict):
    user_id: str
    emergency_request_id: NotRequired[str | None]
    notification_type: str
    recipient_hash: str
    message_hash: str
    approval_status: str
    delivery_status: str
    provider: NotRequired[str]
    provider_reference: NotRequired[str]
    created_at: datetime
    updated_at: datetime
    _id: NotRequired[object]


class AgentLogDocument(TypedDict):
    emergency_request_id: str
    agent_name: str
    execution_status: str
    execution_time: float
    created_at: datetime
    _id: NotRequired[object]


class AdminAuditLogDocument(TypedDict):
    admin_user_id: str
    action: str
    target_type: str
    target_id: str
    created_at: datetime
    metadata: NotRequired[dict]
    _id: NotRequired[object]
