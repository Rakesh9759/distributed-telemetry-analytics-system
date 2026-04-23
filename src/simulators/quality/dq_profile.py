import random
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List, Tuple

if TYPE_CHECKING:
    from simulators.base.csv_writer import CSVWriter


BASE_DIR = Path("data/simulated_v3")
BASE_DIR.mkdir(parents=True, exist_ok=True)

RUN_CONTINUOUSLY = True
DEFAULT_RUNTIME_SECONDS = 300


DQ_PROFILE = {
    "null_rate": {
        "telemetry": 0.06,
        "logs": 0.10,
        "app": 0.08,
        "network": 0.05,
    },
    "late_event_rate": 0.07,
    "late_event_max_delay_minutes": 15,
    "duplicate_rate": 0.03,
    "schema_drift_rate": 0.02,
    "log_burst_rate": 0.08,
    "log_burst_size": (3, 8),
    "cascade_rate": 0.05,
    "cascade_decay_seconds": 30,
}

DIRTY_PROFILE = {
    "enabled": True,
    "missing_prob": 0.20,
    "type_error_prob": 0.15,
    "value_error_prob": 0.25,
    "interdependency_prob": 0.20,
    "edge_case_prob": 0.03,
    "empty_record_prob": 0.004,
    "sparse_record_prob": 0.015,
    "duplicate_id_prob": 0.02,
    "nested_structure_prob": 0.03,
}

TARGET_FIELDS = [
    "device_id",
    "device_name",
    "device_model",
    "device_version",
    "year",
    "country",
    "city",
    "timestamp",
]

LOCATIONS: List[Tuple[str, str, str]] = (
    [("Atlanta", "United States", "US")] * 2
    + [("Austin", "United States", "US")] * 2
    + [("Boston", "United States", "US")] * 2
    + [("Chicago", "United States", "US")] * 3
    + [("Dallas", "United States", "US")] * 2
    + [("Denver", "United States", "US")] * 1
    + [("Detroit", "United States", "US")] * 1
    + [("Houston", "United States", "US")] * 2
    + [("Los Angeles", "United States", "US")] * 3
    + [("Miami", "United States", "US")] * 2
    + [("Minneapolis", "United States", "US")] * 1
    + [("Nashville", "United States", "US")] * 1
    + [("New York", "United States", "US")] * 4
    + [("Philadelphia", "United States", "US")] * 2
    + [("Phoenix", "United States", "US")] * 1
    + [("Portland", "United States", "US")] * 1
    + [("San Francisco", "United States", "US")] * 3
    + [("Seattle", "United States", "US")] * 2
    + [("Washington DC", "United States", "US")] * 2
    + [("Bangalore", "India", "IN")] * 3
    + [("Chennai", "India", "IN")] * 2
    + [("Delhi", "India", "IN")] * 3
    + [("Hyderabad", "India", "IN")] * 2
    + [("Kolkata", "India", "IN")] * 1
    + [("Mumbai", "India", "IN")] * 3
    + [("Pune", "India", "IN")] * 2
    + [("Birmingham", "United Kingdom", "UK")] * 1
    + [("Edinburgh", "United Kingdom", "UK")] * 1
    + [("Leeds", "United Kingdom", "UK")] * 1
    + [("London", "United Kingdom", "UK")] * 3
    + [("Manchester", "United Kingdom", "UK")] * 2
    + [("Beijing", "China", "CN")] * 2
    + [("Chengdu", "China", "CN")] * 1
    + [("Guangzhou", "China", "CN")] * 1
    + [("Shanghai", "China", "CN")] * 3
    + [("Shenzhen", "China", "CN")] * 2
)

COMMON_DIRTY_FIELDS = [
    "timestamp",
    "device_name",
    "device_model",
    "device_version",
    "year",
]

TELEMETRY_FIELDS = [
    "event_id",
    "event_ts",
    "ingestion_ts",
    "device_id",
    "user_id",
    "session_id",
    "device_type",
    "model",
    "os_family",
    "os_version",
    "city",
    "country",
    "country_code",
    "cpu_ticks_user",
    "cpu_ticks_system",
    "cpu_ticks_idle",
    "memory_used_mb",
    "memory_total_mb",
    "battery_current_mah",
    "battery_design_mah",
    "disk_read_bytes",
    "disk_write_bytes",
    "network_latency_ms",
    "temperature_c",
    "thermal_state",
] + COMMON_DIRTY_FIELDS

LOG_FIELDS = [
    "event_id",
    "event_ts",
    "ingestion_ts",
    "device_id",
    "user_id",
    "session_id",
    "device_type",
    "model",
    "os_version",
    "city",
    "country",
    "country_code",
    "event_type",
    "severity",
    "component",
    "correlation_id",
    "message",
    "raw_payload_json",
] + COMMON_DIRTY_FIELDS

APP_FIELDS = [
    "event_id",
    "event_ts",
    "ingestion_ts",
    "device_id",
    "user_id",
    "session_id",
    "device_type",
    "city",
    "country",
    "country_code",
    "app_name",
    "event_name",
    "screen_name",
    "action_duration_ms",
    "api_latency_ms",
    "purchase_amount",
    "network_type",
    "success_flag",
] + COMMON_DIRTY_FIELDS

NETWORK_FIELDS = [
    "event_id",
    "event_ts",
    "ingestion_ts",
    "device_id",
    "user_id",
    "session_id",
    "device_type",
    "city",
    "country",
    "country_code",
    "network_type",
    "latency_ms",
    "jitter_ms",
    "signal_strength_dbm",
    "degradation_flag",
    "packets_sent",
    "packets_received",
    "bytes_transferred",
    "duration_ms",
] + COMMON_DIRTY_FIELDS

DEVICE_FIELDS = [
    "device_id",
    "user_id",
    "device_type",
    "model",
    "os_family",
    "os_version",
    "city",
    "country",
    "country_code",
    "release_year",
]


def random_location() -> Tuple[str, str, str]:
    return random.choice(LOCATIONS)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def make_uuid(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def maybe_null(value: Any, rate: float) -> Any:
    return None if random.random() < rate else value


def add_ingestion_lag(event_ts_iso: str) -> str:
    event_ts = datetime.fromisoformat(event_ts_iso)
    if random.random() < DQ_PROFILE["late_event_rate"]:
        lag = timedelta(minutes=random.uniform(1, DQ_PROFILE["late_event_max_delay_minutes"]))
    else:
        lag = timedelta(seconds=random.uniform(0.05, 3.0))
    return (event_ts + lag).isoformat()


def maybe_drift_schema(row: Dict[str, Any], drift_fields: List[Tuple[str, Any]]) -> Dict[str, Any]:
    if random.random() < DQ_PROFILE["schema_drift_rate"]:
        drift_type = random.choice(["extra_field", "type_coerce"])
        if drift_type == "extra_field":
            row["_unexpected_field"] = random.choice(["debug_v3", "legacy_mode", "beta_flag"])
        elif drift_type == "type_coerce" and drift_fields:
            fname, bad_val = random.choice(drift_fields)
            if fname in row and row[fname] is not None:
                row[fname] = bad_val
    return row


def maybe_duplicate(row: Dict[str, Any], writer: "CSVWriter") -> None:
    if random.random() < DQ_PROFILE["duplicate_rate"]:
        dup = dict(row)
        dup["ingestion_ts"] = utc_now_iso()
        writer.write_row(dup)
