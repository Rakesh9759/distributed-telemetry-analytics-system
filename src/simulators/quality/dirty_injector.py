import random
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from simulators.core.device_registry import Device, DeviceRegistry
from simulators.quality.dq_profile import DIRTY_PROFILE, LOCATIONS, TARGET_FIELDS


@dataclass
class DirtyDataConfig:
    enabled: bool = True
    missing_prob: float = 0.20
    type_error_prob: float = 0.15
    value_error_prob: float = 0.25
    interdependency_prob: float = 0.20
    edge_case_prob: float = 0.03
    empty_record_prob: float = 0.004
    sparse_record_prob: float = 0.015
    duplicate_id_prob: float = 0.02
    nested_structure_prob: float = 0.03


class DirtyDataInjector:
    def __init__(self, config: DirtyDataConfig, registry: DeviceRegistry) -> None:
        self.config = config
        self.registry = registry
        self.seen_event_ids: List[str] = []
        self.city_to_country = {city: country for city, country, _ in LOCATIONS}
        self.country_to_cities: Dict[str, List[str]] = {}
        for city, country, _ in LOCATIONS:
            self.country_to_cities.setdefault(country, []).append(city)

    def inject(self, row: Dict[str, Any], device: Optional[Device] = None) -> Dict[str, Any]:
        if not self.config.enabled:
            self._remember_event_id(row)
            return row

        row = dict(row)
        self._ensure_alias_fields(row, device)

        if random.random() < self.config.empty_record_prob:
            return {}

        if random.random() < self.config.sparse_record_prob:
            row = self._make_sparse_record(row)

        self._inject_missing_and_nulls(row)
        self._inject_type_errors(row)
        self._inject_value_errors(row)
        self._inject_interdependency_issues(row, device)
        self._inject_edge_cases(row)

        self._remember_event_id(row)
        return row

    def _ensure_alias_fields(self, row: Dict[str, Any], device: Optional[Device]) -> None:
        row.setdefault("timestamp", row.get("event_ts"))
        row.setdefault("device_name", row.get("model") or (device.model if device else None))
        row.setdefault("device_model", row.get("model") or row.get("device_name"))
        row.setdefault("device_version", row.get("os_version") or (device.os_version if device else None))
        row.setdefault(
            "year",
            row.get("release_year")
            if row.get("release_year") is not None
            else (device.release_year if device else datetime.now(timezone.utc).year),
        )

    def _inject_missing_and_nulls(self, row: Dict[str, Any]) -> None:
        for field in TARGET_FIELDS:
            if random.random() >= self.config.missing_prob:
                continue
            strategy = random.choice(["missing", "null", "empty"])
            if strategy == "missing":
                row.pop(field, None)
            elif strategy == "null":
                row[field] = None
            else:
                row[field] = ""

    def _inject_type_errors(self, row: Dict[str, Any]) -> None:
        for field in TARGET_FIELDS:
            if random.random() >= self.config.type_error_prob:
                continue
            row[field] = self._bad_type_value(field, row.get(field))

    def _inject_value_errors(self, row: Dict[str, Any]) -> None:
        if random.random() >= self.config.value_error_prob:
            return

        corruption_actions = [
            "bad_country",
            "bad_city",
            "city_country_mismatch",
            "bad_year",
            "corrupt_id",
            "noise_strings",
            "bad_timestamp",
        ]
        for action in random.sample(corruption_actions, k=random.randint(1, 3)):
            if action == "bad_country":
                row["country"] = random.choice(["Untied Stetes", "Inda", "Narnia", "", "??"])
            elif action == "bad_city":
                row["city"] = random.choice(["New Yrk", "Bangaluru", "Atlantiss", "###", ""])
            elif action == "city_country_mismatch":
                random_city = random.choice(list(self.city_to_country.keys()))
                wrong_country = random.choice(
                    [c for c in self.country_to_cities if c != self.city_to_country[random_city]]
                )
                row["city"] = random_city
                row["country"] = wrong_country
            elif action == "bad_year":
                row["year"] = random.choice([9999, 1800, 2200, -42, "3025"])
            elif action == "corrupt_id":
                did = row.get("device_id")
                if isinstance(did, str) and did:
                    row["device_id"] = did[: random.randint(2, min(8, len(did)))] + "***"
                else:
                    row["device_id"] = random.choice(["broken-id", "dev_", "123", "?"])
            elif action == "noise_strings":
                for key in ["device_name", "device_model", "device_version"]:
                    if key in row and random.random() < 0.7:
                        row[key] = random.choice(["@@@", "###", "lorem_ipsum_noise", "\\x00\\x00"])
            elif action == "bad_timestamp":
                row["timestamp"] = random.choice(
                    [
                        "2026-99-99T25:61:61Z",
                        "2026-01",
                        "not-a-date",
                        int(time.time()),
                    ]
                )

    def _inject_interdependency_issues(self, row: Dict[str, Any], device: Optional[Device]) -> None:
        if random.random() >= self.config.interdependency_prob:
            return

        scenario = random.choice(
            [
                "missing_inferable_identity",
                "conflicting_model_version",
                "missing_country_inferable_from_city",
                "missing_city_inferable_from_country",
                "device_id_metadata_conflict",
            ]
        )

        if scenario == "missing_inferable_identity":
            if row.get("device_id"):
                row.pop("device_name", None)
                row.pop("device_model", None)
                row.pop("device_version", None)
        elif scenario == "conflicting_model_version":
            row["device_model"] = random.choice(
                [
                    "iPhone 2G",
                    "MacBook Air 2013",
                    "Galaxy S20",
                    "Unknown Device",
                ]
            )
            row["device_version"] = random.choice(["0.0", "99.9", "legacy", "beta-999"])
        elif scenario == "missing_country_inferable_from_city":
            city = row.get("city")
            if city in self.city_to_country:
                row["country"] = random.choice([None, ""])
        elif scenario == "missing_city_inferable_from_country":
            country = row.get("country")
            if isinstance(country, str) and country in self.country_to_cities:
                row["city"] = random.choice([None, ""])
        elif scenario == "device_id_metadata_conflict" and isinstance(row.get("device_id"), str):
            lookup = self.registry.device_by_id.get(row["device_id"])
            if lookup:
                row["device_model"] = random.choice(
                    [m for m in self.registry.all_models if m != lookup.model] or ["Unknown Device"]
                )
                row["year"] = random.choice([lookup.release_year - 8, lookup.release_year + 12, "future"])

    def _inject_edge_cases(self, row: Dict[str, Any]) -> None:
        if random.random() >= self.config.edge_case_prob:
            return

        case = random.choice(
            [
                "mostly_empty_record",
                "extreme_values",
                "duplicate_event_id",
            ]
        )

        if case == "mostly_empty_record":
            keys_to_keep = random.sample(list(row.keys()), k=min(len(row), random.randint(0, 3)))
            sparse = {k: row[k] for k in keys_to_keep}
            row.clear()
            row.update(sparse)
        elif case == "extreme_values":
            row["year"] = random.choice([10**6, -10**6])
            row["latency_ms"] = random.choice([10**9, -5])
            row["bytes_transferred"] = random.choice([10**15, -1])
            row["timestamp"] = random.choice([0, "0000-00-00T00:00:00", "9999-12-31T23:59:59Z"])
        elif case == "duplicate_event_id" and random.random() < self.config.duplicate_id_prob:
            if self.seen_event_ids:
                row["event_id"] = random.choice(self.seen_event_ids)

    def _make_sparse_record(self, row: Dict[str, Any]) -> Dict[str, Any]:
        if not row:
            return {}
        keys_to_keep = random.sample(list(row.keys()), k=max(1, min(3, len(row))))
        return {k: row[k] for k in keys_to_keep}

    def _remember_event_id(self, row: Dict[str, Any]) -> None:
        event_id = row.get("event_id")
        if isinstance(event_id, str) and event_id:
            self.seen_event_ids.append(event_id)
            if len(self.seen_event_ids) > 1000:
                self.seen_event_ids = self.seen_event_ids[-500:]

    def _bad_type_value(self, field: str, value: Any) -> Any:
        bad_types = {
            "year": ["2023", 2023.0, "twenty twenty", {"year": 2024}],
            "device_id": [123456, ["dev_bad_1"], {"id": "dev_foo"}, "malformed_uuid"],
            "country": [404, True, {"country": "US"}, ["US", "IN"]],
            "city": [777, False, {"city": "London"}, ["Chicago"]],
            "timestamp": ["2026-01", "bad-ts", int(time.time()), {"ts": "now"}],
            "device_name": [999, False, {"name": "iPhone"}, ["iPhone 15"]],
            "device_model": [11.7, True, {"model": "M3"}, ["MacBook Pro M3"]],
            "device_version": [1, 17.6, {"v": "18.1"}, ["18.1"]],
        }
        return random.choice(bad_types.get(field, [value]))


def build_dirty_config_from_args() -> DirtyDataConfig:
    import argparse

    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--missing-prob", type=float, default=DIRTY_PROFILE["missing_prob"])
    parser.add_argument("--type-error-prob", type=float, default=DIRTY_PROFILE["type_error_prob"])
    parser.add_argument("--value-error-prob", type=float, default=DIRTY_PROFILE["value_error_prob"])
    parser.add_argument("--interdependency-prob", type=float, default=DIRTY_PROFILE["interdependency_prob"])
    parser.add_argument("--edge-case-prob", type=float, default=DIRTY_PROFILE["edge_case_prob"])
    parser.add_argument("--disable-dirty-data", action="store_true")
    args, _ = parser.parse_known_args()

    return DirtyDataConfig(
        enabled=not args.disable_dirty_data,
        missing_prob=args.missing_prob,
        type_error_prob=args.type_error_prob,
        value_error_prob=args.value_error_prob,
        interdependency_prob=args.interdependency_prob,
        edge_case_prob=args.edge_case_prob,
        empty_record_prob=DIRTY_PROFILE["empty_record_prob"],
        sparse_record_prob=DIRTY_PROFILE["sparse_record_prob"],
        duplicate_id_prob=DIRTY_PROFILE["duplicate_id_prob"],
        nested_structure_prob=DIRTY_PROFILE["nested_structure_prob"],
    )
