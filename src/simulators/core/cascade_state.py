import threading
from datetime import datetime, timedelta, timezone
from typing import Dict

from simulators.quality.dq_profile import DQ_PROFILE


class CascadeState:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._active: Dict[str, datetime] = {}

    def register(self, device_id: str) -> None:
        expiry = datetime.now(timezone.utc) + timedelta(
            seconds=DQ_PROFILE["cascade_decay_seconds"]
        )
        with self._lock:
            self._active[device_id] = expiry

    def is_active(self, device_id: str) -> bool:
        now = datetime.now(timezone.utc)
        with self._lock:
            expiry = self._active.get(device_id)
            if expiry and now < expiry:
                return True
            if expiry:
                del self._active[device_id]
            return False
