"""
Abstract Base Class for GPS Location Injectors.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any


class BaseInjector(ABC):
    """
    Abstract interface for location injection providers.
    """

    def __init__(self, name: str, config: Dict[str, Any]):
        self.name = name
        self.config = config
        self.is_active = False

    @abstractmethod
    def start(self) -> bool:
        """Initialize and start the injector."""
        pass

    @abstractmethod
    def inject(self, location: Dict[str, Any]) -> bool:
        """
        Inject a location update into Android system or destination.
        Location dict format:
        {
            'lat': float,
            'lon': float,
            'altitude': float,
            'speed': float,
            'bearing': float,
            'accuracy': float,
            'timestamp_ms': int,
            ...
        }
        """
        pass

    @abstractmethod
    def stop(self):
        """Clean up and tear down injector."""
        pass
