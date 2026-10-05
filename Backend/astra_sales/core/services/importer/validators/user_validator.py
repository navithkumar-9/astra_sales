import re
from typing import Tuple, Dict, Any, Optional
from core.models.user import RoleChoices
from core.services.importer.contracts.base_validator import BaseValidator

ROLE_SYNONYMS = {
    "superadmin": RoleChoices.SUPERADMIN,
    "super_admin": RoleChoices.SUPERADMIN,
    "super admin": RoleChoices.SUPERADMIN,
    "admin": RoleChoices.ADMIN,
    "administrator": RoleChoices.ADMIN,
    "rfqtracker": RoleChoices.RFQ_TRACKER,
    "rfq_tracker": RoleChoices.RFQ_TRACKER,
    "rfq tracker": RoleChoices.RFQ_TRACKER,
    "salesrep": RoleChoices.SALES_REP,
    "sales_rep": RoleChoices.SALES_REP,
    "sales rep": RoleChoices.SALES_REP,
    "sales representative": RoleChoices.SALES_REP,
}


class UserValidator(BaseValidator):
    """
    Validates Team Member (User) row data from import files.
    """

    VALID_ROLES = set(choice[0] for choice in RoleChoices.choices)

    def validate_row(self, row_data: Dict[str, Any], row_num: int) -> Tuple[bool, Dict[str, Any], Optional[str]]:
        try:
            # 1. Username (Required)
            username = str(row_data.get("username") or row_data.get("user_name") or "").strip()
            if not username:
                return False, {}, f"Row {row_num}: 'Username' is required."

            if not re.match(r"^[\w.@+-]+$", username):
                return False, {}, f"Row {row_num}: Username '{username}' contains invalid characters."

            # 2. Name (Required)
            name = str(row_data.get("full_name") or row_data.get("name") or row_data.get("display_name") or "").strip()
            if not name:
                name = username.replace("_", " ").title()

            # 3. Role (Required)
            raw_role = str(row_data.get("role") or "").strip().lower()
            role = ROLE_SYNONYMS.get(raw_role)
            if not role:
                # Check uppercase match
                upper_role = raw_role.upper()
                if upper_role in self.VALID_ROLES:
                    role = upper_role
                else:
                    return False, {}, f"Row {row_num}: Invalid Role '{raw_role}'. Must be one of: SUPERADMIN, ADMIN, RFQ_TRACKER, SALES_REP."

            # 4. Password (Optional)
            password = str(row_data.get("password") or "admin@123").strip()
            if len(password) < 6:
                return False, {}, f"Row {row_num}: Password must be at least 6 characters long."

            # 5. Is Active (Optional)
            raw_active = str(row_data.get("is_active") or "True").strip().lower()
            is_active = raw_active in ("true", "1", "yes", "active")

            cleaned = {
                "username": username,
                "name": name,
                "role": role,
                "password": password,
                "is_active": is_active,
            }
            return True, cleaned, None
        except Exception as e:
            return False, {}, f"Row {row_num}: {str(e)}"
