import json
import random
from typing import Any, Dict, List, Optional

from simulators.base.base_simulator import BaseSimulator
from simulators.quality.dq_profile import DQ_PROFILE, add_ingestion_lag, make_uuid, maybe_drift_schema, maybe_null, utc_now_iso


class LogSimulator(BaseSimulator):
    def generate_rows(self) -> List[Dict[str, Any]]:
        rows = [self.generate_row()]
        device_id = rows[0].get("device_id") if rows else None
        if random.random() < DQ_PROFILE["log_burst_rate"] and device_id:
            burst_size = random.randint(*DQ_PROFILE["log_burst_size"])
            device = self.registry.device_by_id.get(device_id)
            if device:
                for _ in range(burst_size):
                    rows.append(self._generate_for_device(device, severity_override="high"))
        return rows

    def generate_row(self) -> Dict[str, Any]:
        return self._generate_for_device(self.registry.random_device())

    def _generate_for_device(self, device, severity_override: Optional[str] = None) -> Dict[str, Any]:
        null_rate = DQ_PROFILE["null_rate"]["logs"]
        cascade_active = self.cascade.is_active(device.device_id)

        event_types = [
            ("app_warning", "low"),
            ("network_timeout", "medium"),
            ("thermal_throttle", "high"),
            ("app_crash", "critical"),
            ("background_restart", "medium"),
            ("sync_failure", "high"),
        ]
        weights = [5, 15, 25, 30, 10, 15] if cascade_active else [35, 20, 10, 8, 15, 12]
        event_type, severity = random.choices(population=event_types, weights=weights, k=1)[0]
        if severity_override:
            severity = severity_override

        correlation_id = None
        if event_type in {"thermal_throttle", "app_crash", "network_timeout"}:
            correlation_id = make_uuid("corr")

        messages = {
            "app_warning": "Foreground app exceeded expected memory envelope",
            "network_timeout": "Upstream service request timed out after retry budget",
            "thermal_throttle": "Device entered thermal mitigation mode",
            "app_crash": "Application terminated unexpectedly due to fatal exception",
            "background_restart": "Background service restarted after watchdog trigger",
            "sync_failure": "Synchronization job failed with transient dependency error",
        }

        session = self.session_manager.get_or_create_session(device)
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
            "model": device.model,
            "os_version": device.os_version,
            "city": device.city,
            "country": device.country,
            "country_code": device.country_code,
            "event_type": event_type,
            "severity": severity,
            "component": maybe_null(
                random.choice(["kernel", "SpringBoard", "networkd", "mediaserverd", "app_runtime", "backupd"]),
                null_rate,
            ),
            "correlation_id": maybe_null(correlation_id, null_rate * 0.5),
            "message": messages[event_type],
            "raw_payload_json": maybe_null(
                json.dumps(
                    {
                        "retry_count": random.randint(0, 5),
                        "error_code": random.choice([101, 203, 408, 500, 503]),
                        "build_number": random.choice(["22A100", "22A114", "22B302"]),
                    }
                ),
                null_rate * 0.3,
            ),
        }
        row = maybe_drift_schema(row, drift_fields=[("severity", 99), ("event_type", "UNKNOWN")])
        return self.finalize_row(row, device)
