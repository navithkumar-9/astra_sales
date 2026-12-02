from typing import Dict, Any, List
from django.db import transaction
from django.contrib.auth.hashers import make_password
from core.models.user import User, RoleChoices
from core.models.import_job import ImportJob
from core.services.importer.contracts.base_import_strategy import BaseImportStrategy
from core.services.enquiry_service import refresh_enquiry_caches_after_commit


class UserImportStrategy(BaseImportStrategy):
    """
    Batch importer for Team Members (Users).
    - Checks duplicate usernames against database and in-file cache.
    - Pre-hashes passwords in memory for bulk creation.
    - Configures is_staff / is_superuser based on Role.
    - Performs atomic bulk_create.
    """

    def __init__(self):
        self.existing_usernames = set()

    def prepare(self, job: ImportJob) -> None:
        self.existing_usernames = set(
            u.strip().lower() for u in User.objects.values_list("username", flat=True)
        )

    @transaction.atomic
    def process_batch(self, batch: List[Dict[str, Any]], job: ImportJob) -> Dict[str, Any]:
        success_count = 0
        error_count = 0
        errors = []
        users_to_create = []

        for item in batch:
            row_num = item["row_number"]
            row = item["data"]
            uname = row["username"].strip()
            uname_lower = uname.lower()

            if uname_lower in self.existing_usernames:
                error_count += 1
                errors.append({
                    "row": row_num,
                    "error": f"Username '{uname}' already exists.",
                    "data": row,
                })
                continue

            self.existing_usernames.add(uname_lower)

            role = row["role"]
            is_staff = role in (RoleChoices.ADMIN, RoleChoices.SUPERADMIN)
            is_superuser = role == RoleChoices.SUPERADMIN

            hashed_password = make_password(row.get("password") or "admin@123")

            user_obj = User(
                username=uname,
                name=row["name"],
                role=role,
                password=hashed_password,
                is_active=row["is_active"],
                is_staff=is_staff,
                is_superuser=is_superuser,
            )
            users_to_create.append(user_obj)

        if users_to_create:
            created = User.objects.bulk_create(users_to_create)
            success_count += len(created)

        return {
            "success_count": success_count,
            "error_count": error_count,
            "errors": errors,
        }

    def finalize(self, job: ImportJob) -> None:
        refresh_enquiry_caches_after_commit()
