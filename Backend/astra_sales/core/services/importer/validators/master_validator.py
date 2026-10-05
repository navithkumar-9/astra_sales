from typing import Tuple, Dict, Any, Optional
from core.services.importer.contracts.base_validator import BaseValidator


class MasterDataValidator(BaseValidator):
    """
    Validates single-field master data (Customer, SBU, Division, FG, RFQ).
    """

    def __init__(self, entity_type: str):
        self.entity_type = entity_type

    def validate_row(self, row_data: Dict[str, Any], row_num: int) -> Tuple[bool, Dict[str, Any], Optional[str]]:
        # Check various possible header names
        possible_keys = [
            "name",
            f"{self.entity_type}_name",
            self.entity_type,
            "title",
            "fg_type",
            "rfq_type",
            "customer_name",
            "division_name",
            "sbu_name",
        ]
        val = None
        for k in possible_keys:
            if k in row_data and row_data[k]:
                val = str(row_data[k]).strip()
                break

        # Fallback to the first non-empty value in row_data
        if not val:
            for k, v in row_data.items():
                if v and str(v).strip():
                    val = str(v).strip()
                    break

        if not val:
            return False, {}, f"Row {row_num}: '{self.entity_type.capitalize()} Name' cannot be blank."

        return True, {"name": val}, None
