from typing import Dict, Any, List
from django.db import transaction
from core.models.customer import Customer
from core.models.sbu import SBU
from core.models.division import Division
from core.models.fg import FG
from core.models.rfq import RFQ
from core.models.import_job import ImportJob
from core.services.importer.contracts.base_import_strategy import BaseImportStrategy
from core.services.enquiry_service import refresh_enquiry_caches_after_commit
from core.services.customer_normalization import normalize_customer_name, normalize_whitespace


ENTITY_MODEL_MAP = {
    "customers": Customer,
    "sbus": SBU,
    "divisions": Division,
    "fgs": FG,
    "rfqs": RFQ,
}


class MasterDataImportStrategy(BaseImportStrategy):

    def __init__(self, entity_type: str):
        self.entity_type = entity_type
        self.model_class = ENTITY_MODEL_MAP.get(entity_type)
        if not self.model_class:
            raise ValueError(f"Unsupported master entity type: {entity_type}")
        self.field_name = "fg_type" if entity_type == "fgs" else "name"
        self.existing_names = set()

    def prepare(self, job: ImportJob) -> None:
        self.existing_names = set(
            n.strip().lower() for n in self.model_class.objects.values_list(self.field_name, flat=True)
        )

    @transaction.atomic
    def process_batch(self, batch: List[Dict[str, Any]], job: ImportJob) -> Dict[str, Any]:
        success_count = 0
        error_count = 0
        errors = []
        objects_to_create = []

        for item in batch:
            row_num = item["row_number"]
            row = item["data"]
            raw_name = row["name"]
            name = (
                normalize_customer_name(raw_name)
                if self.entity_type == "customers"
                else normalize_whitespace(raw_name)
            )
            if not name:
                continue
            name_lower = name.lower()

            if name_lower in self.existing_names:
                continue

            self.existing_names.add(name_lower)
            objects_to_create.append(self.model_class(**{self.field_name: name}))

        if objects_to_create:
            created = self.model_class.objects.bulk_create(objects_to_create)
            success_count += len(created)

        return {
            "success_count": success_count,
            "error_count": error_count,
            "errors": errors,
        }

    def finalize(self, job: ImportJob) -> None:
        refresh_enquiry_caches_after_commit()
