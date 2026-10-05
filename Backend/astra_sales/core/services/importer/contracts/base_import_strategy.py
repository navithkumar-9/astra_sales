from abc import ABC, abstractmethod
from typing import Dict, Any, List, Callable, Optional
from core.models.import_job import ImportJob


class BaseImportStrategy(ABC):
    """
    Abstract Strategy for entity-specific batch importing.
    Handles lookups pre-fetching, memory buffering, batch insertion, and error isolation.
    Follows Open/Closed Principle (OCP) and Template Method / Strategy Pattern.
    """

    @abstractmethod
    def prepare(self, job: ImportJob) -> None:
        """Initializes in-memory caches, lookup tables, and atomic counters."""
        pass

    @abstractmethod
    def process_batch(self, batch: List[Dict[str, Any]], job: ImportJob) -> Dict[str, Any]:
        """
        Processes a chunk of validated rows.
        Returns:
            {
                "success_count": int,
                "error_count": int,
                "errors": [{"row": int, "error": str, "data": dict}]
            }
        """
        pass

    @abstractmethod
    def finalize(self, job: ImportJob) -> None:
        """Post-import cleanup, cache invalidation, and metrics recording."""
        pass
