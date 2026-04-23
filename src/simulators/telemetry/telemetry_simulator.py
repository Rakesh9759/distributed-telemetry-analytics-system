import random
from typing import Any, Dict

from simulators.base.base_simulator import BaseSimulator
from simulators.core.device_registry import BATTERY_DESIGN_MAH, DEVICE_CONSTRAINTS, MEMORY_TOTAL_MB
from simulators.quality.dq_profile import DQ_PROFILE, add_ingestion_lag, make_uuid, maybe_drift_schema, maybe_null, utc_now_iso


class TelemetrySimulator(BaseSimulator):
    def generate_row(self) -> Dict[str, Any]:
        device = self.registry.random_device()
        session = self.session_manager.get_or_create_session(device)
        null_rate = DQ_PROFILE["null_rate"]["telemetry"]
        cascade_active = self.cascade.is_active(device.device_id)

        cpu_scale = DEVICE_CONSTRAINTS[device.device_type]["cpu_scale"]
        total_ticks = max(1, int(random.gauss(10_000 * cpu_scale, 500)))
        base_user_pct = {"iphone": 0.30, "ipad": 0.32, "mac": 0.38, "watch": 0.22}[device.device_type]
        base_sys_pct = {"iphone": 0.08, "ipad": 0.09, "mac": 0.12, "watch": 0.06}[device.device_type]
        user_frac = max(0.01, min(0.95, random.gauss(base_user_pct, 0.10)))
        sys_frac = max(0.01, min(0.30, random.gauss(base_sys_pct, 0.04)))
        idle_frac = max(0.0, 1.0 - user_frac - sys_frac)
        cpu_ticks_user = int(total_ticks * user_frac)
        cpu_ticks_system = int(total_ticks * sys_frac)
        cpu_ticks_idle = int(total_ticks * idle_frac)

        mem_total = MEMORY_TOTAL_MB[device.device_type]
        base_used = {"iphone": 0.58, "ipad": 0.52, "mac": 0.65, "watch": 0.45}[device.device_type]
        memory_used_mb = int(mem_total * max(0.1, min(0.98, random.gauss(base_used, 0.10))))

        design_mah = BATTERY_DESIGN_MAH[device.device_type]
        base_health = {"iphone": 0.87, "ipad": 0.90, "mac": 0.91, "watch": 0.84}[device.device_type]
        battery_current_mah = int(design_mah * max(0.70, min(1.0, random.gauss(base_health, 0.06))))

        base_read = {"iphone": 15, "ipad": 20, "mac": 80, "watch": 5}[device.device_type]
        base_write = {"iphone": 8, "ipad": 12, "mac": 40, "watch": 2}[device.device_type]
        disk_read_bytes = max(0, int(random.gauss(base_read * 1_048_576, base_read * 524_288)))
        disk_write_bytes = max(0, int(random.gauss(base_write * 1_048_576, base_write * 262_144)))

        base_latency = {"iphone": 55, "ipad": 48, "mac": 32, "watch": 70}[device.device_type]
        network_latency_ms = max(1, random.gauss(base_latency, 30))
        temperature_c = max(24, random.gauss(45 if device.device_type == "mac" else 38, 8))

        approx_cpu_pct = (cpu_ticks_user + cpu_ticks_system) / total_ticks
        thermal_state = "nominal"
        if approx_cpu_pct > 0.85 or temperature_c > 52:
            thermal_state = random.choice(["elevated", "serious", "critical"])

        stress_threshold = 0.12 if cascade_active else 0.04
        if random.random() < stress_threshold:
            cpu_ticks_user = min(
                int(total_ticks * 0.95), cpu_ticks_user + int(total_ticks * random.uniform(0.10, 0.30))
            )
            cpu_ticks_idle = max(0, total_ticks - cpu_ticks_user - cpu_ticks_system)
            memory_used_mb = min(mem_total, int(memory_used_mb * random.uniform(1.1, 1.3)))
            temperature_c += random.uniform(5, 12)
            network_latency_ms += random.uniform(100, 250)
            thermal_state = random.choice(["serious", "critical"])
            if random.random() < DQ_PROFILE["cascade_rate"]:
                self.cascade.register(device.device_id)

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
            "os_family": device.os_family,
            "os_version": device.os_version,
            "city": device.city,
            "country": device.country,
            "country_code": device.country_code,
            "cpu_ticks_user": maybe_null(cpu_ticks_user, null_rate),
            "cpu_ticks_system": maybe_null(cpu_ticks_system, null_rate),
            "cpu_ticks_idle": maybe_null(cpu_ticks_idle, null_rate),
            "memory_used_mb": maybe_null(memory_used_mb, null_rate),
            "memory_total_mb": mem_total,
            "battery_current_mah": maybe_null(battery_current_mah, null_rate),
            "battery_design_mah": design_mah,
            "disk_read_bytes": maybe_null(disk_read_bytes, null_rate * 1.5),
            "disk_write_bytes": maybe_null(disk_write_bytes, null_rate * 1.5),
            "network_latency_ms": maybe_null(round(network_latency_ms, 2), null_rate),
            "temperature_c": maybe_null(round(temperature_c, 2), null_rate * 0.5),
            "thermal_state": thermal_state,
        }
        row = maybe_drift_schema(row, drift_fields=[("cpu_ticks_user", "N/A"), ("network_latency_ms", "timeout")])
        return self.finalize_row(row, device)
