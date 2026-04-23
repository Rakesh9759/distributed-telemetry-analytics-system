import random
from typing import Any, Dict

from simulators.base.base_simulator import BaseSimulator
from simulators.core.device_registry import DEVICE_CONSTRAINTS
from simulators.quality.dq_profile import DQ_PROFILE, add_ingestion_lag, make_uuid, maybe_drift_schema, maybe_null, utc_now_iso


class AppSimulator(BaseSimulator):
    def generate_row(self) -> Dict[str, Any]:
        device = self.registry.random_device()
        session = self.session_manager.get_or_create_session(device)
        null_rate = DQ_PROFILE["null_rate"]["app"]
        constraints = DEVICE_CONSTRAINTS[device.device_type]
        cascade_active = self.cascade.is_active(device.device_id)

        event_name = random.choices(
            population=["app_open", "screen_view", "tap", "api_call", "media_play", "purchase", "app_close"],
            weights=[12, 26, 25, 18, 9, 2, 8],
            k=1,
        )[0]
        if event_name == "purchase" and not constraints["can_purchase"]:
            event_name = "tap"

        action_duration_ms = max(20, random.gauss(350, 220))
        api_base = 400 if cascade_active else 180
        api_latency_ms = max(5, random.gauss(api_base, 120)) if event_name == "api_call" else None
        screen_name = random.choice(["home", "feed", "player", "settings", "search", "checkout"])
        purchase_amount = round(max(0, random.gauss(9.99, 14.0)), 2) if event_name == "purchase" else None
        network_type = random.choice(constraints["network_types"])
        fail_rate = 0.15 if cascade_active else 0.03
        success_flag = 0 if random.random() < fail_rate else 1

        event_ts = utc_now_iso()
        row = {
            "event_id": make_uuid("evt"),
            "event_ts": event_ts,
            "timestamp": event_ts,
            "ingestion_ts": add_ingestion_lag(event_ts),
            "device_id": device.device_id,
            "user_id": device.user_id,
            "session_id": session.session_id,
            "device_type": device.device_type,
            "device_name": device.model,
            "device_model": device.model,
            "device_version": device.os_version,
            "year": device.release_year,
            "city": device.city,
            "country": device.country,
            "country_code": device.country_code,
            "app_name": session.app_name,
            "event_name": event_name,
            "screen_name": maybe_null(screen_name, null_rate * 0.5),
            "action_duration_ms": maybe_null(round(action_duration_ms, 2), null_rate),
            "api_latency_ms": maybe_null(round(api_latency_ms, 2), null_rate) if api_latency_ms is not None else None,
            "purchase_amount": purchase_amount,
            "network_type": network_type,
            "success_flag": success_flag,
        }
        row = maybe_drift_schema(
            row, drift_fields=[("action_duration_ms", "slow"), ("purchase_amount", "unknown")]
        )
        return self.finalize_row(row, device)
