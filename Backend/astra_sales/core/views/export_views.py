import os
import csv
from django.http import StreamingHttpResponse, FileResponse
from rest_framework import status, permissions
from rest_framework.views import APIView
from core.services.export_service import ExportService
from core.serializers.export import ExportRequestSerializer, ExportJobSerializer
from core.response import success_response, error_response
from core.models.enquiry import Enquiry

class Echo:
    """An object that implements just the write method of the file-like interface."""
    def write(self, value):
        return value

def streaming_export(queryset):
    """
    Generator that outputs database records line-by-line as CSV rows.
    Implements memory-efficient server-side cursor streaming.
    Time Complexity: O(N) where N is the number of rows.
    Memory Complexity: O(1) constant memory.
    """
    pseudo_buffer = Echo()
    writer = csv.writer(pseudo_buffer, quoting=csv.QUOTE_MINIMAL)
    
    # Prepend UTF-8 BOM for Excel compatibility
    yield b'\xef\xbb\xbf'
    
    headers = [
        "Project Number", "RFQ No", "Project Name", "Customer Name", "SBU", "Division", "RFQ Type", "Sales Rep", "Status", "RFQ Date", "RFQ Due Date", 
        "RFQ Aging", "Clarification To CS", "Clarification From CS", "Remarks / Description", 
        "Expected Date of Engineering", "Actual Date of Engineering", "Engineering Remarks", 
        "Expected Date of Costing", "Actual Date of Costing", "Costing Remarks", 
        "FG Part No Description Quantity", "Quote Date", "Quote Value ($)", "Open-L1 Value ($)", 
        "Open-L1 Date", "Lost Value ($)", "PO No", "PO Receipt Date", "PO Value ($)", "created date"
    ]
    yield writer.writerow(headers).encode('utf-8')
    
    optimized_qs = queryset.select_related('customer', 'sbu', 'division', 'rfq_type', 'sales_rep').prefetch_related('fg_details')
    
    # Keyset pagination (id > last_id) provides O(1) constant index seek time per chunk
    chunk_size = 500
    last_id = 0
    while True:
        chunk = list(optimized_qs.filter(id__gt=last_id).order_by('id')[:chunk_size])
        if not chunk:
            break
        last_id = chunk[-1].id
        for enquiry in chunk:
            fg_str = " | ".join([
                f"{fg.fg_part_no} - {fg.description} (Qty: {fg.qty})" 
                for fg in enquiry.fg_details.all()
            ])
            
            sales_rep_name = (enquiry.sales_rep.name or enquiry.sales_rep.username) if enquiry.sales_rep else ""
            row = [
                enquiry.project_number or "",
                enquiry.rfq_no or "",
                enquiry.project_name or "",
                enquiry.customer.name if enquiry.customer else "",
                enquiry.sbu.name if enquiry.sbu else "",
                enquiry.division.name if enquiry.division else "",
                enquiry.rfq_type.name if enquiry.rfq_type else "",
                sales_rep_name,
                enquiry.status,
                str(enquiry.rfq_date) if enquiry.rfq_date else "",
                str(enquiry.rfq_due_date) if enquiry.rfq_due_date else "",
                str(enquiry.rfq_aging),
                enquiry.clarification_to_cs,
                enquiry.clarification_from_cs,
                enquiry.remarks,
                str(enquiry.ed_of_engg) if enquiry.ed_of_engg else "",
                str(enquiry.actual_date_of_engg) if enquiry.actual_date_of_engg else "",
                enquiry.engg_remarks,
                str(enquiry.ed_of_costing) if enquiry.ed_of_costing else "",
                str(enquiry.actual_date_of_costing) if enquiry.actual_date_of_costing else "",
                enquiry.costing_remarks,
                fg_str,
                str(enquiry.quote_date) if enquiry.quote_date else "",
                str(enquiry.quote_value) if enquiry.quote_value is not None else "",
                str(enquiry.open_l1_value) if enquiry.open_l1_value is not None else "",
                str(enquiry.open_l1_date) if enquiry.open_l1_date else "",
                str(enquiry.lost_value) if enquiry.lost_value is not None else "",
                enquiry.po_no,
                str(enquiry.po_receipt_date) if enquiry.po_receipt_date else "",
                str(enquiry.po_value) if enquiry.po_value is not None else "",
                enquiry.created_at.strftime('%Y-%m-%d %H:%M:%S') if enquiry.created_at else ""
            ]
            yield writer.writerow(row).encode('utf-8')

class ExportJobAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ExportRequestSerializer(data=request.data)
        if serializer.is_valid():
            try:
                from core.models.user import RoleChoices
                filters = serializer.validated_data.get('filters', {})
                queryset = Enquiry.objects.all().order_by('-created_at')

                # Scope queryset: SALES_REP can only export their own assigned enquiries
                if request.user.role == RoleChoices.SALES_REP:
                    queryset = queryset.filter(sales_rep=request.user)

                from django.db.models import Q
                from core.services.financial_year_service import FinancialYearService

                rfq_date_from = filters.get('rfq_date_from') if filters else None
                rfq_date_to = filters.get('rfq_date_to') if filters else None
                fy = filters.get('financial_year') if filters else None
                if not fy:
                    fy = FinancialYearService.get_current_fy_code()

                # If no explicit date range, scope by financial year
                if not rfq_date_from and not rfq_date_to:
                    if fy and fy.lower() != 'all':
                        queryset = FinancialYearService.apply_fy_filter(queryset, fy)

                if filters:
                    status_filter = filters.get('status', '').strip() if filters.get('status') else ''
                    is_budgetary = str(filters.get('is_budgetary', '')).strip().lower()

                    if is_budgetary == "true" or status_filter == "Budgetary Quote":
                        budgetary_statuses = [
                            "Quote Submitted", "Open - L1", "Won", "Lost",
                            "Quote Regretted", "Regretted", "On Hold", "Budgetary Quote",
                        ]
                        if status_filter and status_filter != "Budgetary Quote":
                            queryset = queryset.filter(
                                Q(rfq_type__name__icontains="Budget") | Q(status="Budgetary Quote"),
                                status=status_filter,
                            )
                        else:
                            queryset = queryset.filter(
                                Q(rfq_type__name__icontains="Budget", status__in=budgetary_statuses) | Q(status="Budgetary Quote")
                            )
                    elif status_filter == "Regretted":
                        queryset = queryset.filter(status__in=["Regretted", "Quote Regretted"])
                    elif status_filter:
                        queryset = queryset.filter(status=status_filter)
                    
                    search_filter = filters.get('search')
                    if search_filter:
                        queryset = queryset.filter(
                            Q(project_number__icontains=search_filter) |
                            Q(project_name__icontains=search_filter) |
                            Q(rfq_no__icontains=search_filter)
                        )

                    # Lookup filters
                    if filters.get('customer'):
                        queryset = queryset.filter(customer_id=filters['customer'])
                    if filters.get('sales_rep') and request.user.role != RoleChoices.SALES_REP:
                        queryset = queryset.filter(sales_rep_id=filters['sales_rep'])
                    if filters.get('division'):
                        queryset = queryset.filter(division_id=filters['division'])
                    if filters.get('sbu'):
                        queryset = queryset.filter(sbu_id=filters['sbu'])
                    if filters.get('rfq_type'):
                        queryset = queryset.filter(rfq_type_id=filters['rfq_type'])

                    # Date Range filters
                    if rfq_date_from:
                        queryset = queryset.filter(rfq_date__gte=rfq_date_from)
                    if rfq_date_to:
                        queryset = queryset.filter(rfq_date__lte=rfq_date_to)

                    # Aging Range filters
                    aging_type = filters.get('aging_type', 'enquiry_aging')
                    if aging_type in ['enquiry_aging', 'quote_submission_aging']:
                        aging_min = filters.get('aging_min')
                        if aging_min is not None and str(aging_min).isdigit():
                            queryset = queryset.filter(**{f"{aging_type}__gte": int(aging_min)})
                        aging_max = filters.get('aging_max')
                        if aging_max is not None and str(aging_max).isdigit():
                            queryset = queryset.filter(**{f"{aging_type}__lte": int(aging_max)})

                    # Quoted > 90 days
                    quoted_over_90 = str(filters.get('quoted_over_90', '')).strip().lower()
                    if quoted_over_90 == "true":
                        from django.utils import timezone
                        from datetime import timedelta
                        date_90_days_ago = timezone.now().date() - timedelta(days=90)
                        queryset = queryset.filter(status="Quote Submitted", quote_date__lte=date_90_days_ago)

                    # FG Part No filter
                    fg_part_no = filters.get('fg_part_no')
                    if fg_part_no and str(fg_part_no).strip():
                        queryset = queryset.filter(fg_details__fg_part_no__icontains=str(fg_part_no).strip()).distinct()
                
                # Stream CSV directly in HTTP response
                response = StreamingHttpResponse(
                    streaming_export(queryset),
                    content_type="text/csv; charset=utf-8"
                )
                filename = f'enquiries_export_FY_{fy}.csv' if fy != 'all' else 'enquiries_export_all_years.csv'
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response
            except Exception as e:
                return error_response(message=str(e), status_code=status.HTTP_400_BAD_REQUEST)
        return error_response(
            message="Invalid export parameters.",
            errors=serializer.errors,
            status_code=status.HTTP_400_BAD_REQUEST
        )

class ExportJobDetailAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.export_service = ExportService()

    def get(self, request, pk):
        job = self.export_service.get_job_status(request.user, pk)
        serializer = ExportJobSerializer(job)
        return success_response(
            data=serializer.data,
            message="Export job status retrieved successfully."
        )

    def delete(self, request, pk):
        self.export_service.delete_job(request.user, pk)
        return success_response(message="Export job cancelled and deleted successfully.")

class ExportJobDownloadAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.export_service = ExportService()

    def get(self, request, pk):
        file_path = self.export_service.get_download_path(request.user, pk)
        response = FileResponse(open(file_path, 'rb'), as_attachment=True, content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{os.path.basename(file_path)}"'
        return response
