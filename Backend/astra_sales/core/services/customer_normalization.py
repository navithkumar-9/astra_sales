from django.db import transaction
from django.db.models import Count
from django.utils import timezone
from core.models.customer import Customer
from core.models.enquiry import Enquiry
from core.services.cache_service import CacheService

# Keys are matched case-insensitively after collapsing whitespace.
CUSTOMER_ALIAS_MAP = {
    # Explicit CSV cleanup mappings
    "anscer robotics pvt. ltd": "ANSCER ROBOTICS PRIVATE LIMITED",
    "arnir communication ltd": "ARNIR COMMUNICATION LIMITED",
    "armoured vehicles nigam limited": "Armoured Vehicles Nigam Limited-AVADI",
    "bharath dynamics limited": "Bharat Dynamics Limited",
    "bharath electronic limited - panchkula": "BHARAT ELECTRONICS LIMITED-PANCHKULA",
    "bharath electronics limited-bangalore": "BHARAT ELECTRONICS LIMITED-BANGALORE",
    "bharath electronics limited-chennai": "BHARAT ELECTRONICS LIMITED-CHENNAI",
    "bharath elecronics limited chennai": "BHARAT ELECTRONICS LIMITED-CHENNAI",
    "bharath electronics limited-ghaziabad": "BHARAT ELECTRONICS LIMITED-GHAZIABAD",
    "bharath electronics limited-kotdwar": "BHARAT ELECTRONICS LTD-KOTDWARA",
    "brahmos aerospace": "Brahmos Aerospace -Hyderabad",
    "centum electronics ltd": "CENTUM ELECTRONICS LIMITED",
    "infinit electronics inc": "INFINITE Electronics Inc",
    "india optel limited": "Indian Optel Limited-(IOL)",
    "next generation purchasing solutions": "Next Generation Purchasing solutions-(NGP)",
    "syrma sgs technology": "Syrma SGS Technology Limited",
    "schneider electric india pvt ltd": "SCHNEIDER ELECTRIC INDIA PRIVATE LIMITED",
    "beml limited": "BHARAT EARTH MOVERS LIMITED (BEML)",
    "ada-drdo": "Aeronautical Development Agency - DRDO",

    # L&T / Larsen & Toubro variants (canonical city format: "LARSEN & TOUBRO LIMITED - <City>")
    "l&t technology services ltd": "L&T TECHNOLOGY SERVICES PVT LTD",
    "l&t technology services ltd - bengaluru": "L&T TECHNOLOGY SERVICES PVT LTD",
    "l&t technology services- chennai": "L&T TECHNOLOGY SERVICES PVT LTD",
    "l&t technology services- mysore": "L&T TECHNOLOGY SERVICES PVT LTD",
    "larsen & toubro limited": "LARSEN & TOUBRO LIMITED - Bangalore",
    "larsen & toubro ltd": "LARSEN & TOUBRO LIMITED - Bangalore",
    "larsen toubro": "LARSEN & TOUBRO LIMITED - Bangalore",
    "larsen and toubro limited-mumbai": "LARSEN & TOUBRO LIMITED - Mumbai",
    "larsen & toubro limited-talegaon": "LARSEN & TOUBRO LIMITED - Talegaon",
    "l&t talegaon": "LARSEN & TOUBRO LIMITED - Talegaon",
    "larsen & toubro limited-pune": "LARSEN & TOUBRO LIMITED - Pune",

    # Clear spelling typos
    "alpha design technnologies": "ALPHA DESIGN TECHNOLOGIES",
    "electronics corportion of india limited-ecil": "ELECTRONICS CORPORATION OF INDIA LIMITED-ECIL",
    "printed circuits crop": "Printed Circuits Corp",
}


def normalize_whitespace(value: str) -> str:
    return " ".join(str(value or "").split())


def normalize_customer_name(name: str) -> str:
    cleaned = normalize_whitespace(name)
    if not cleaned:
        return ""
    return CUSTOMER_ALIAS_MAP.get(cleaned.lower(), cleaned)


def standardize_customers_in_db(dry_run: bool = False) -> dict:
    """
    Normalize all Customer names, safely merge duplicate records (reassigning Enquiry FKs),
    and invalidate downstream Redis caches. Runs atomically when dry_run=False.
    """
    summary = {
        "dry_run": dry_run,
        "total_scanned": 0,
        "renamed": [],
        "merged": [],
        "enquiries_reassigned": 0,
    }

    def _apply():
        customers = list(Customer.objects.all().order_by("id"))
        counts_by_customer = dict(
            Enquiry.objects.values("customer_id")
            .annotate(cnt=Count("id"))
            .values_list("customer_id", "cnt")
        )
        summary["total_scanned"] = len(customers)

        for cust in customers:
            # Refresh existence in case earlier merge removed this row
            if not dry_run and not Customer.objects.filter(pk=cust.pk).exists():
                continue

            canonical = normalize_customer_name(cust.name)
            if not canonical:
                continue

            # Check whether another Customer row already represents this canonical name
            existing_target = (
                Customer.objects.filter(name__iexact=canonical)
                .exclude(pk=cust.pk)
                .order_by("id")
                .first()
            )

            enq_count = counts_by_customer.get(cust.pk, 0)
            if existing_target:
                summary["merged"].append({
                    "from_id": cust.pk,
                    "from_name": cust.name,
                    "to_id": existing_target.pk,
                    "to_name": canonical,
                    "enquiries": enq_count,
                })
                summary["enquiries_reassigned"] += enq_count

                if not dry_run:
                    if existing_target.name != canonical:
                        existing_target.name = canonical
                        existing_target.updated_at = timezone.now()
                        existing_target.save(update_fields=["name", "updated_at"])
                    Enquiry.objects.filter(customer_id=cust.pk).update(customer_id=existing_target.pk)
                    counts_by_customer[existing_target.pk] = counts_by_customer.get(existing_target.pk, 0) + enq_count
                    cust.delete()
            elif cust.name != canonical:
                summary["renamed"].append({
                    "id": cust.pk,
                    "from_name": cust.name,
                    "to_name": canonical,
                    "enquiries": enq_count,
                })
                if not dry_run:
                    cust.name = canonical
                    cust.updated_at = timezone.now()
                    cust.save(update_fields=["name", "updated_at"])

    if dry_run:
        _apply()
    else:
        with transaction.atomic():
            _apply()
            transaction.on_commit(CacheService.invalidate_enquiry_dependencies)

    return summary
