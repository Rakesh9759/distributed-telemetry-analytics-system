import random
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict

from simulators.core.device_registry import DEVICE_CONSTRAINTS, Device
from simulators.quality.dq_profile import make_uuid, utc_now_iso


@dataclass
class Session:
    session_id: str
    device_id: str
    app_name: str
    start_ts: str
    status: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class SessionManager:
    def __init__(self) -> None:
        self.device_sessions: Dict[str, Session] = {}

    def get_or_create_session(self, device: Device) -> Session:
        existing = self.device_sessions.get(device.device_id)
        if existing:
            age = (datetime.now(timezone.utc) - existing.created_at).total_seconds()
            if age < random.uniform(120, 1200) and random.random() > 0.1:
                return existing

        session = Session(
            session_id=make_uuid("sess"),
            device_id=device.device_id,
            app_name=random.choice(DEVICE_CONSTRAINTS[device.device_type]["apps"]),
            start_ts=utc_now_iso(),
            status="active",
        )
        self.device_sessions[device.device_id] = session
        return session
