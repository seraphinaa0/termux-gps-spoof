"""
Mock Server Injector.
Provides an in-memory buffer of the latest simulated location
for local HTTP REST, WebSocket, or SSE clients.
"""
from typing import Dict, Any, Optional
from injector.base import BaseInjector


class MockServerInjector(BaseInjector):
    def __init__(self, config: Dict[str, Any]):
        super().__init__("mock_server", config)
        self.latest_location: Optional[Dict[str, Any]] = None

    def start(self) -> bool:
        self.is_active = True
        return True

    def inject(self, location: Dict[str, Any]) -> bool:
        self.latest_location = location.copy()
        return True

    def get_latest_location(self) -> Optional[Dict[str, Any]]:
        return self.latest_location

    def stop(self):
        self.is_active = False
