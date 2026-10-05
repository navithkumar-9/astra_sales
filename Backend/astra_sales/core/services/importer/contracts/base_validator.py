from abc import ABC, abstractmethod
from typing import Tuple, Dict, Any, Optional


class BaseValidator(ABC):
    """
    Abstract interface for row-level entity validation.
    Follows Single Responsibility Principle (SRP).
    """

    @abstractmethod
    def validate_row(self, row_data: Dict[str, Any], row_num: int) -> Tuple[bool, Dict[str, Any], Optional[str]]:
        """
        Validates and cleans a row dictionary.
        Returns:
            (is_valid: bool, cleaned_data: dict, error_message: str | None)
        """
        pass
