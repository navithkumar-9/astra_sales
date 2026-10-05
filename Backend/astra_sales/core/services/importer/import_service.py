import os
import logging
from datetime import datetime
from typing import Dict, Any
from django.utils import timezone
from django.core.exceptions import PermissionDenied
from core.models.user import User, RoleChoices
from core.models.import_job import ImportJob
from core.services.importer.contracts.base_parser import BaseParser
from core.services.importer.contracts.base_validator import BaseValidator
from core.services.importer.contracts.base_import_strategy import BaseImportStrategy
from core.services.importer.parsers.csv_parser import CSVParser
from core.services.importer.parsers.excel_parser import ExcelParser
from core.services.importer.validators.enquiry_validator import EnquiryValidator
from core.services.importer.validators.user_validator import UserValidator
from core.services.importer.validators.master_validator import MasterDataValidator
from core.services.importer.strategies.enquiry_import_strategy import EnquiryImportStrategy
from core.services.importer.strategies.user_import_strategy import UserImportStrategy
from core.services.importer.strategies.master_import_strategy import MasterDataImportStrategy
from core.services.importer.storage.local_storage import LocalStorageProvider

logger = logging.getLogger(__name__)

BATCH_SIZE = 500


class ImportService:
    """
    Orchestrates the asynchronous import pipeline.
    Adheres to SOLID principles:
    - Factory Pattern to instantiate appropriate Parsers, Validators, and Strategies.
    - O(1) Memory Streaming via chunked generator iteration.
    - Real-time progress updates.
    """

    ENTITY_MAPPING = {
        "enquiry": "enquiries",
        "enquiries": "enquiries",
        "user": "users",
        "users": "users",
        "customer": "customers",
        "customers": "customers",
        "sbu": "sbus",
        "sbus": "sbus",
        "division": "divisions",
        "divisions": "divisions",
        "fg": "fgs",
        "fgs": "fgs",
        "rfq": "rfqs",
        "rfqs": "rfqs",
    }

    @classmethod
    def normalize_entity_type(cls, entity_type: str) -> str:
        if not entity_type:
            return "enquiries"
        clean = str(entity_type).strip().lower()
        return cls.ENTITY_MAPPING.get(clean, clean)

    @classmethod
    def assert_user_permission(cls, user: User, entity_type: str) -> None:
        """Enforces role-based access control for import operations."""
        entity_type = cls.normalize_entity_type(entity_type)
        if not user or not user.is_authenticated:
            raise PermissionDenied("Authentication required to perform imports.")

        admin_roles = (RoleChoices.SUPERADMIN, RoleChoices.ADMIN)

        if entity_type == "enquiries":
            # Allowed for all operational roles
            allowed = (RoleChoices.SUPERADMIN, RoleChoices.ADMIN, RoleChoices.RFQ_TRACKER, RoleChoices.SALES_REP)
            if user.role not in allowed:
                raise PermissionDenied(f"Role '{user.role}' is not authorized to import enquiries.")
        else:
            # Users and Master Data Types are restricted strictly to Admins
            if user.role not in admin_roles:
                raise PermissionDenied(f"Only Administrators can import {entity_type}.")

    @classmethod
    def get_parser(cls, file_format: str) -> BaseParser:
        fmt = file_format.lower().lstrip(".")
        if fmt == "csv":
            return CSVParser()
        elif fmt in ("xlsx", "xls"):
            return ExcelParser()
        raise ValueError(f"Unsupported file format: {file_format}. Allowed: .csv, .xlsx, .xls")

    @classmethod
    def get_validator(cls, entity_type: str) -> BaseValidator:
        if entity_type == "enquiries":
            return EnquiryValidator()
        elif entity_type == "users":
            return UserValidator()
        elif entity_type in ("customers", "sbus", "divisions", "fgs", "rfqs"):
            return MasterDataValidator(entity_type)
        raise ValueError(f"Unsupported entity type: {entity_type}")

    @classmethod
    def get_strategy(cls, entity_type: str) -> BaseImportStrategy:
        if entity_type == "enquiries":
            return EnquiryImportStrategy()
        elif entity_type == "users":
            return UserImportStrategy()
        elif entity_type in ("customers", "sbus", "divisions", "fgs", "rfqs"):
            return MasterDataImportStrategy(entity_type)
        raise ValueError(f"Unsupported entity type: {entity_type}")

    @classmethod
    def create_import_job(cls, user: User, file_obj, entity_type: str) -> ImportJob:
        """
        Validates permissions, stores uploaded file, pre-counts rows, and creates an ImportJob.
        """
        entity_type = cls.normalize_entity_type(entity_type)
        cls.assert_user_permission(user, entity_type)

        raw_filename = getattr(file_obj, "name", "import_data.csv")
        ext = os.path.splitext(raw_filename)[1].lower().lstrip(".")
        if ext not in ("csv", "xlsx", "xls"):
            raise ValueError("Only CSV (.csv) and Excel (.xlsx, .xls) files are supported.")

        # File size check: 25MB max
        if hasattr(file_obj, "size") and file_obj.size > 25 * 1024 * 1024:
            raise ValueError("File size exceeds 25MB limit.")

        storage = LocalStorageProvider()
        timestamp = int(timezone.now().timestamp())
        secure_filename = f"import_{entity_type}_{user.id}_{timestamp}.{ext}"
        saved_path = storage.save(file_obj, secure_filename)

        parser = cls.get_parser(ext)
        total_rows = parser.count_rows(saved_path)

        job = ImportJob.objects.create(
            user=user,
            entity_type=entity_type,
            status="PENDING",
            file_name=raw_filename,
            file_path=saved_path,
            file_format=ext,
            total_rows=total_rows,
            processed_rows=0,
            success_count=0,
            error_count=0,
            error_log=[],
        )

        return job

    @classmethod
    def execute_import_job(cls, job_id: int) -> ImportJob:
        """
        Core worker execution loop:
        - Streams rows from file
        - Validates rows
        - Batches into chunks of BATCH_SIZE
        - Persists batches atomically
        - Reports incremental progress
        """
        job = ImportJob.objects.get(id=job_id)
        job.status = "PROCESSING"
        job.started_at = timezone.now()
        job.save(update_fields=["status", "started_at"])

        parser = cls.get_parser(job.file_format)
        validator = cls.get_validator(job.entity_type)
        strategy = cls.get_strategy(job.entity_type)

        total_success = 0
        total_errors = 0
        error_records = []

        try:
            strategy.prepare(job)

            current_batch = []
            for item in parser.parse(job.file_path):
                row_num = item["row_number"]
                raw_data = item["data"]

                # Validate row
                is_valid, cleaned_data, err_msg = validator.validate_row(raw_data, row_num)
                if not is_valid:
                    total_errors += 1
                    error_records.append({
                        "row": row_num,
                        "error": err_msg or "Validation failed",
                        "data": raw_data,
                    })
                else:
                    current_batch.append({
                        "row_number": row_num,
                        "data": cleaned_data,
                    })

                # Process batch when threshold reached
                if len(current_batch) >= BATCH_SIZE:
                    batch_res = strategy.process_batch(current_batch, job)
                    total_success += batch_res["success_count"]
                    total_errors += batch_res["error_count"]
                    error_records.extend(batch_res["errors"])
                    current_batch = []

                    # Periodic progress update
                    processed = total_success + total_errors
                    job.processed_rows = processed
                    job.success_count = total_success
                    job.error_count = total_errors
                    job.save(update_fields=["processed_rows", "success_count", "error_count"])

            # Flush remaining batch
            if current_batch:
                batch_res = strategy.process_batch(current_batch, job)
                total_success += batch_res["success_count"]
                total_errors += batch_res["error_count"]
                error_records.extend(batch_res["errors"])

            strategy.finalize(job)

            # Update final state
            job.processed_rows = total_success + total_errors
            job.success_count = total_success
            job.error_count = total_errors
            job.error_log = error_records[:500]  # Cap stored errors to avoid huge JSON payloads
            job.completed_at = timezone.now()

            if total_errors == 0:
                job.status = "COMPLETED"
            elif total_success > 0:
                job.status = "PARTIAL"
            else:
                job.status = "FAILED"

            job.save(update_fields=[
                "status", "processed_rows", "success_count", "error_count", "error_log", "completed_at"
            ])

        except Exception as exc:
            logger.exception("Fatal error during import job #%s: %s", job.id, exc)
            job.status = "FAILED"
            job.completed_at = timezone.now()
            job.error_log.append({
                "row": 0,
                "error": f"Fatal processing error: {str(exc)}",
                "data": {},
            })
            job.save(update_fields=["status", "completed_at", "error_log"])
            raise

        return job
