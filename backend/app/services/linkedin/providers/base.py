from abc import ABC, abstractmethod
from typing import Any


class BrowserProvider(ABC):
    @abstractmethod
    async def start(self, state_file_path: str = None) -> Any:
        """Starts the browser and optionally loads state from a file."""
        pass

    @abstractmethod
    async def stop(self, state_file_path: str = None):
        """Stops the browser and optionally saves state to a file."""
        pass

    @abstractmethod
    async def get_page(self) -> Any:
        """Returns the active page object."""
        pass
