import random
import sys
import time
from dataclasses import asdict
from pathlib import Path
from typing import List

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from simulators.app.app_simulator import AppSimulator
from simulators.base.base_simulator import BaseSimulator
from simulators.base.csv_writer import CSVWriter
from simulators.base.shutdown import GracefulShutdown
from simulators.core.cascade_state import CascadeState
from simulators.core.device_registry import DeviceRegistry
from simulators.core.session_manager import SessionManager
from simulators.logs.log_simulator import LogSimulator
from simulators.network.network_simulator import NetworkSimulator
from simulators.quality.dirty_injector import DirtyDataInjector, build_dirty_config_from_args
from simulators.quality.dq_profile import (
    APP_FIELDS,
    BASE_DIR,
    DEFAULT_RUNTIME_SECONDS,
    DEVICE_FIELDS,
    LOG_FIELDS,
    NETWORK_FIELDS,
    RUN_CONTINUOUSLY,
    TELEMETRY_FIELDS,
)
from simulators.telemetry.telemetry_simulator import TelemetrySimulator


def write_device_registry_snapshot(registry: DeviceRegistry) -> None:
    writer = CSVWriter(BASE_DIR / "device_registry.csv", DEVICE_FIELDS)
    for device in registry.devices:
        writer.write_row(asdict(device))


def main(run_continuously: bool = RUN_CONTINUOUSLY, runtime_seconds: int = DEFAULT_RUNTIME_SECONDS) -> None:
    random.seed(42)
    shutdown = GracefulShutdown()
    registry = DeviceRegistry(num_users=20, max_devices_per_user=3)
    session_manager = SessionManager()
    cascade = CascadeState()
    injector = DirtyDataInjector(build_dirty_config_from_args(), registry)
    write_device_registry_snapshot(registry)

    countries = set(d.country for d in registry.devices)
    types = set(d.device_type for d in registry.devices)
    print(f"Device pool: {len(registry.devices)} devices | types: {types} | countries: {len(countries)}")
    print(
        "Dirty profile:",
        {
            "enabled": injector.config.enabled,
            "missing_prob": injector.config.missing_prob,
            "type_error_prob": injector.config.type_error_prob,
            "value_error_prob": injector.config.value_error_prob,
            "interdependency_prob": injector.config.interdependency_prob,
            "edge_case_prob": injector.config.edge_case_prob,
        },
    )

    simulators: List[BaseSimulator] = [
        TelemetrySimulator(
            name="telemetry_simulator",
            registry=registry,
            session_manager=session_manager,
            cascade=cascade,
            writer=CSVWriter(BASE_DIR / "telemetry_metrics.csv", TELEMETRY_FIELDS),
            shutdown=shutdown,
            min_interval=0.4,
            max_interval=1.2,
            injector=injector,
        ),
        LogSimulator(
            name="log_simulator",
            registry=registry,
            session_manager=session_manager,
            cascade=cascade,
            writer=CSVWriter(BASE_DIR / "system_logs.csv", LOG_FIELDS),
            shutdown=shutdown,
            min_interval=1.0,
            max_interval=3.0,
            injector=injector,
        ),
        AppSimulator(
            name="app_simulator",
            registry=registry,
            session_manager=session_manager,
            cascade=cascade,
            writer=CSVWriter(BASE_DIR / "app_events.csv", APP_FIELDS),
            shutdown=shutdown,
            min_interval=0.6,
            max_interval=1.8,
            injector=injector,
        ),
        NetworkSimulator(
            name="network_simulator",
            registry=registry,
            session_manager=session_manager,
            cascade=cascade,
            writer=CSVWriter(BASE_DIR / "network_metrics.csv", NETWORK_FIELDS),
            shutdown=shutdown,
            min_interval=0.7,
            max_interval=2.0,
            injector=injector,
        ),
    ]

    for sim in simulators:
        sim.start()

    if run_continuously:
        print("Simulators running. Press Ctrl+C to stop.")
        while not shutdown.stop_event.is_set():
            time.sleep(1)
    else:
        print(f"Simulators running for {runtime_seconds}s.")
        time.sleep(runtime_seconds)
        shutdown.stop_event.set()

    for sim in simulators:
        sim.join(timeout=5)

    print("All simulators stopped.")
    print(f"Output: {BASE_DIR.resolve()}")


if __name__ == "__main__":
    main()
