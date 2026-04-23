import random
import threading
import time
from typing import Any, Dict, List, Optional

from simulators.base.csv_writer import CSVWriter
from simulators.base.shutdown import GracefulShutdown
from simulators.core.cascade_state import CascadeState
from simulators.core.device_registry import Device, DeviceRegistry
from simulators.core.session_manager import SessionManager
from simulators.quality.dirty_injector import DirtyDataInjector
from simulators.quality.dq_profile import maybe_duplicate


class BaseSimulator(threading.Thread):
    def __init__(
        self,
        name: str,
        registry: DeviceRegistry,
        session_manager: SessionManager,
        cascade: CascadeState,
        writer: CSVWriter,
        shutdown: GracefulShutdown,
        min_interval: float,
        max_interval: float,
        injector: DirtyDataInjector,
    ) -> None:
        super().__init__(daemon=True)
        self.name = name
        self.registry = registry
        self.session_manager = session_manager
        self.cascade = cascade
        self.writer = writer
        self.shutdown = shutdown
        self.min_interval = min_interval
        self.max_interval = max_interval
        self.injector = injector
        self.emitted_rows = 0

    def run(self) -> None:
        print(f"Starting simulator: {self.name}")
        while not self.shutdown.stop_event.is_set():
            for row in self.generate_rows():
                self.writer.write_row(row)
                maybe_duplicate(row, self.writer)
                self.emitted_rows += 1
            time.sleep(random.uniform(self.min_interval, self.max_interval))
        print(f"Stopped simulator: {self.name} | rows={self.emitted_rows}")

    def finalize_row(self, row: Dict[str, Any], device: Optional[Device]) -> Dict[str, Any]:
        return self.injector.inject(row, device)

    def generate_rows(self) -> List[Dict[str, Any]]:
        return [self.generate_row()]

    def generate_row(self) -> Dict[str, Any]:
        raise NotImplementedError
