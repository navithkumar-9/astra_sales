from django.db.models import QuerySet
from core.services.export.strategies.base_strategy import BaseExportStrategy
from core.services.export.storage.base_storage import BaseStorageProvider
from core.services.export.writers.csv_writer import ChunkedCSVWriter


class CSVExportStrategy(BaseExportStrategy):
    """
    CSV implementation of the export strategy for RFQ Pipeline records.
    Implements memory-efficient database cursor chunking and buffered I/O.
    Follows Strategy Pattern, OCP, and SRP.
    """

    HEADERS = [
        "Project Number",
        "RFQ No",
        "Project Name",
        "Customer Name",
        "SBU",
        "Division",
        "RFQ Type",
        "FG Type",
        "Sales Rep",
        "Status",
        "RFQ Date",
        "RFQ Due Date",
        "RFQ Aging (Days)",
        "Clarification To CS",
        "Clarification From CS",
        "Remarks / Description",
        "Expected Date of Engineering",
        "Actual Date of Engineering",
        "Engineering Remarks",
        "Expected Date of Costing",
        "Actual Date of Costing",
        "Costing Remarks",
        "FG Part No",
        "FG Description",
        "Quantity",
        "Transcon Value (₹)",
        "L1 Value (₹)",
        "Quote Date",
        "Quote Value (₹)",
        "Open-L1 Value (₹)",
        "Open-L1 Date",
        "Lost Value (₹)",
        "PO No",
        "PO Receipt Date",
        "PO Value (₹)",
        "Created Date",
    ]

    def export(
        self,
        queryset: QuerySet,
        storage_provider: BaseStorageProvider,
        file_key: str,
        progress_callback=None,
    ) -> str:
        header_bytes = ChunkedCSVWriter.write_header(self.HEADERS)
        storage_provider.save_chunk(file_key, header_bytes, append=False)

        chunk_size = 500
        buffer = []
        exported_count = 0

        optimized_qs = queryset.select_related(
            "customer", "sbu", "division", "sales_rep", "rfq_type", "fg_type"
        ).prefetch_related("fg_details")

        last_id = 0
        while True:
            chunk = list(optimized_qs.filter(id__gt=last_id).order_by('id')[:chunk_size])
            if not chunk:
                break
            last_id = chunk[-1].id
            for enquiry in chunk:
                parts = enquiry.fg_details.all()
                fg_part_nos = " | ".join([p.fg_part_no for p in parts if p.fg_part_no])
                descriptions = " | ".join([p.description for p in parts if p.description])
                quantities = " | ".join([str(p.qty) for p in parts if p.qty is not None])
                transcon_vals = " | ".join(
                    [str(p.transcon_value) for p in parts if p.transcon_value is not None]
                )
                l1_vals = " | ".join([str(p.l1_value) for p in parts if p.l1_value is not None])

                row = [
                    enquiry.project_number or "",
                    enquiry.rfq_no or "",
                    enquiry.project_name or "",
                    enquiry.customer.name if enquiry.customer else "",
                    enquiry.sbu.name if enquiry.sbu else "",
                    enquiry.division.name if enquiry.division else "",
                    enquiry.rfq_type.name if enquiry.rfq_type else "",
                    enquiry.fg_type.fg_type if enquiry.fg_type else "",
                    (enquiry.sales_rep.name or enquiry.sales_rep.username) if enquiry.sales_rep else "",
                    enquiry.status or "",
                    str(enquiry.rfq_date) if enquiry.rfq_date else "",
                    str(enquiry.rfq_due_date) if enquiry.rfq_due_date else "",
                    str(enquiry.rfq_aging),
                    enquiry.clarification_to_cs or "",
                    enquiry.clarification_from_cs or "",
                    enquiry.remarks or "",
                    str(enquiry.ed_of_engg) if enquiry.ed_of_engg else "",
                    str(enquiry.actual_date_of_engg) if enquiry.actual_date_of_engg else "",
                    enquiry.engg_remarks or "",
                    str(enquiry.ed_of_costing) if enquiry.ed_of_costing else "",
                    str(enquiry.actual_date_of_costing) if enquiry.actual_date_of_costing else "",
                    enquiry.costing_remarks or "",
                    fg_part_nos,
                    descriptions,
                    quantities,
                    transcon_vals,
                    l1_vals,
                    str(enquiry.quote_date) if enquiry.quote_date else "",
                    str(enquiry.quote_value) if enquiry.quote_value is not None else "",
                    str(enquiry.open_l1_value) if enquiry.open_l1_value is not None else "",
                    str(enquiry.open_l1_date) if enquiry.open_l1_date else "",
                    str(enquiry.lost_value) if enquiry.lost_value is not None else "",
                    enquiry.po_no or "",
                    str(enquiry.po_receipt_date) if enquiry.po_receipt_date else "",
                    str(enquiry.po_value) if enquiry.po_value is not None else "",
                    enquiry.created_at.strftime("%Y-%m-%d %H:%M:%S") if enquiry.created_at else "",
                ]
                buffer.append(row)
                exported_count += 1

            if buffer:
                row_bytes = ChunkedCSVWriter.write_rows(buffer)
                storage_provider.save_chunk(file_key, row_bytes, append=True)
                buffer.clear()
                if progress_callback:
                    progress_callback(exported_count)

        if buffer:
            row_bytes = ChunkedCSVWriter.write_rows(buffer)
            storage_provider.save_chunk(file_key, row_bytes, append=True)
            buffer.clear()
            if progress_callback:
                progress_callback(exported_count)

        return storage_provider.finalize(file_key)
