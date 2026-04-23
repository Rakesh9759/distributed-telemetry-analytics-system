import random
from typing import Any, Dict

from simulators.base.base_simulator import BaseSimulator
from simulators.core.device_registry import DEVICE_CONSTRAINTS
from simulators.quality.dq_profile import DQ_PROFILE, add_ingestion_lag, make_uuid, maybe_drift_schema, maybe_null, utc_now_iso


THROUGHPUT_BASELINE_BYTES = {
    "wifi": int(120e6 / 8),
    "ethernet": int(130e6 / 8),
    "5g": int(75e6 / 8),
    "lte": int(40e6 / 8),
}


class NetworkSimulator(BaseSimulator):
    def generate_row(self) -> Dict[str, Any]:
        device = self.registry.random_device()
        session = self.session_manager.get_or_create_session(device)
        null_rate = DQ_PROFILE["null_rate"]["network"]
        constraints = DEVICE_CONSTRAINTS[device.device_type]
        cascade_active = self.cascade.is_active(device.device_id)

        network_type = random.choice(constraints["network_types"])
        latency_base = {"wifi": 28, "5g": 42, "lte": 65, "ethernet": 15}[network_type]
        jitter_base = {"wifi": 7, "5g": 12, "lte": 20, "ethernet": 3}[network_type]
        latency_ms = max(1, random.gauss(latency_base, latency_base * 0.4))
        jitter_ms = max(0, random.gauss(jitter_base, jitter_base * 0.5))

        packets_sent = random.randint(800, 1200)
        base_loss = {"wifi": 0.005, "5g": 0.010, "lte": 0.020, "ethernet": 0.001}[network_type]
        loss_rate = max(0.0, random.gauss(base_loss, base_loss * 0.8))
        packets_received = int(packets_sent * (1 - loss_rate))

        base_bytes = THROUGHPUT_BASELINE_BYTES[network_type]
        bytes_transferred = max(0, int(random.gauss(base_bytes, base_bytes * 0.25)))
        duration_ms = random.randint(950, 1050)

        signal_strength_dbm = random.randint(-110, -45)
        degradation_flag = 0

        degrade_threshold = 0.30 if cascade_active else 0.06
        if random.random() < degrade_threshold:
            degradation_flag = 1
            latency_ms += random.uniform(80, 250)
            jitter_ms += random.uniform(20, 70)
            packets_received = max(0, int(packets_received * random.uniform(0.70, 0.90)))
            bytes_transferred = max(0, int(bytes_transferred * random.uniform(0.30, 0.70)))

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
            "network_type": network_type,
            "latency_ms": maybe_null(round(latency_ms, 2), null_rate),
            "jitter_ms": maybe_null(round(jitter_ms, 2), null_rate),
            "signal_strength_dbm": maybe_null(signal_strength_dbm, null_rate * 0.5),
            "degradation_flag": degradation_flag,
            "packets_sent": maybe_null(packets_sent, null_rate * 1.5),
            "packets_received": maybe_null(packets_received, null_rate * 1.5),
            "bytes_transferred": maybe_null(bytes_transferred, null_rate),
            "duration_ms": duration_ms,
        }
        row = maybe_drift_schema(row, drift_fields=[("latency_ms", "high"), ("bytes_transferred", "N/A")])
        return self.finalize_row(row, device)
