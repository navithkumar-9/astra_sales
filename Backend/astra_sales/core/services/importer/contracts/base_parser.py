from abc import ABC, abstractmethod
from typing import Generator, Dict, Any, List


class BaseParser(ABC):
    """
    Abstract interface for streaming tabular file parsers (CSV, Excel).
    Adheres to Interface Segregation Principle (ISP) and Strategy Pattern (GoF).
    """

    @abstractmethod
    def parse(self, file_path: str) -> Generator[Dict[str, Any], None, None]:
        """
        Yields normalized row dictionaries:
        {
            "row_number": 2,
            "data": { "project_name": "Project A", "customer_name": "Acme", ... },
            "raw": { ... }
        }
        Uses lazy streaming generators to maintain O(1) constant memory usage.
        """
        pass

    @abstractmethod
    def count_rows(self, file_path: str) -> int:
        """
        Calculates the total number of data rows in the file for progress tracking.
        """
        pass
