import signal
import threading


class GracefulShutdown:
    def __init__(self) -> None:
        self.stop_event = threading.Event()
        signal.signal(signal.SIGINT, self._handle_signal)
        signal.signal(signal.SIGTERM, self._handle_signal)

    def _handle_signal(self, signum, frame) -> None:
        print(f"Received signal {signum}. Stopping simulators...")
        self.stop_event.set()
