from decimal import Decimal
from django.utils import timezone
from django.db.models import Count, Sum, F, Q, Avg, Exists, OuterRef
from django.db.models.functions import TruncMonth
from datetime import timedelta
from core.models.enquiry import Enquiry, EnquiryFGDetail
from core.models.user import RoleChoices, User
from core.services.financial_year_service import FinancialYearService
from django.db import connection

class DashboardService:
    SALES_REP_TRACKED_STATUSES = [
        'Pending with Engg',
        'Pending with Costing',
        'Sales to Quote',
        'Pending with Sales',
        'Quote Submitted',
        'Budgetary Quote',
        'On Hold',
        'Open - L1',
        'Won',
        'Lost',
        'Regretted',
        'Quote Regretted',
    ]

    @staticmethod
    def _compute_win_rate(won_count, lost_count, regretted_count):
        won = won_count or 0
        lost = lost_count or 0
        regretted = regretted_count or 0
        denominator = won + lost + regretted
        return round((won / denominator) * 100, 1) if denominator > 0 else 0.0

    @staticmethod
    def calculate_sales_rep_performance(financial_year=None, user=None, filters=None):
        if financial_year is None or financial_year == '' or financial_year.lower() == 'all':
            financial_year = 'all'
        elif financial_year == 'current':
            financial_year = FinancialYearService.get_current_fy_code()

        filters = filters or {}
        reps = User.objects.filter(role=RoleChoices.SALES_REP).order_by('name', 'username')

        if user and getattr(user, 'is_authenticated', False) and getattr(user, 'role', '') == RoleChoices.SALES_REP:
            reps = reps.filter(id=user.id)

        sales_rep_filter = filters.get('sales_rep') or filters.get('sales_rep_id')
        if sales_rep_filter and str(sales_rep_filter).isdigit():
            reps = reps.filter(id=int(sales_rep_filter))

        rep_ids = list(reps.values_list('id', flat=True))
        base_enquiries = Enquiry.objects.filter(sales_rep_id__in=rep_ids)

        if financial_year and financial_year.lower() != 'all':
            base_enquiries = FinancialYearService.apply_fy_filter(base_enquiries, financial_year)

        start_date = filters.get('start_date') or filters.get('rfq_date_from')
        if start_date:
            base_enquiries = base_enquiries.filter(rfq_date__gte=start_date)

        end_date = filters.get('end_date') or filters.get('rfq_date_to')
        if end_date:
            base_enquiries = base_enquiries.filter(rfq_date__lte=end_date)

        customer_filter = filters.get('customer') or filters.get('customer_id')
        if customer_filter and str(customer_filter).isdigit():
            base_enquiries = base_enquiries.filter(customer_id=int(customer_filter))

        sbu_filter = filters.get('sbu') or filters.get('sbu_id')
        if sbu_filter and str(sbu_filter).isdigit():
            base_enquiries = base_enquiries.filter(sbu_id=int(sbu_filter))

        division_filter = filters.get('division') or filters.get('division_id')
        if division_filter and str(division_filter).isdigit():
            base_enquiries = base_enquiries.filter(division_id=int(division_filter))

        search_query = filters.get('search', '').strip()
        if search_query:
            base_enquiries = base_enquiries.filter(
                Q(sales_rep__name__icontains=search_query) |
                Q(sales_rep__username__icontains=search_query) |
                Q(customer__name__icontains=search_query) |
                Q(project_number__icontains=search_query) |
                Q(project_name__icontains=search_query) |
                Q(rfq_no__icontains=search_query)
            )

        fg_part_no = filters.get('fg_part_no', '').strip()
        if fg_part_no:
            base_enquiries = base_enquiries.filter(
                Exists(
                    EnquiryFGDetail.objects.filter(
                        enquiry_id=OuterRef('pk'),
                        fg_part_no__icontains=fg_part_no,
                    )
                )
            )

        aging_type = filters.get('aging_type', 'enquiry_aging').strip()
        aging_min = filters.get('aging_min', '').strip()
        aging_max = filters.get('aging_max', '').strip()
        if aging_type in ('enquiry_aging', 'quote_submission_aging'):
            if aging_min and aging_min.isdigit():
                base_enquiries = base_enquiries.filter(**{f'{aging_type}__gte': int(aging_min)})
            if aging_max and aging_max.isdigit():
                base_enquiries = base_enquiries.filter(**{f'{aging_type}__lte': int(aging_max)})

        has_specific_filters = bool(
            customer_filter or sbu_filter or division_filter or search_query
            or start_date or end_date or fg_part_no or aging_min or aging_max
        )
        if has_specific_filters and not sales_rep_filter:
            active_rep_ids = set(base_enquiries.values_list('sales_rep_id', flat=True))
            reps = reps.filter(id__in=active_rep_ids)

        budgetary_statuses = ['Quote Submitted', 'Open - L1', 'Won', 'Lost', 'Regretted', 'Quote Regretted', 'Budgetary Quote']
        budgetary_q = Q(rfq_type__name__icontains='Budget', status__in=budgetary_statuses) | Q(status='Budgetary Quote')

        status_rows = (
            base_enquiries
            .values('sales_rep_id', 'status')
            .annotate(count=Count('id'))
        )
        status_by_rep = {}
        for row in status_rows:
            status_by_rep.setdefault(row['sales_rep_id'], {})[row['status']] = row['count']

        value_rows = {
            row['sales_rep_id']: row
            for row in (
                base_enquiries
                .values('sales_rep_id')
                .annotate(
                    total_quote_value=Sum('quote_value'),
                    total_budgetary_value=Sum('quote_value', filter=budgetary_q),
                    total_po_value=Sum('po_value', filter=Q(status='Won')),
                    total_open_l1_value=Sum('open_l1_value', filter=Q(status='Open - L1')),
                    total_lost_value=Sum('lost_value', filter=Q(status='Lost')),
                )
            )
        }

        cust_status_rows = (
            base_enquiries
            .values('sales_rep_id', 'customer_id', 'status')
            .annotate(count=Count('id'))
        )
        cust_status_by_rep_cust = {}
        for row in cust_status_rows:
            key = (row['sales_rep_id'], row['customer_id'])
            cust_status_by_rep_cust.setdefault(key, {})[row['status']] = row['count']

        cust_value_rows = (
            base_enquiries
            .values('sales_rep_id', 'customer_id', 'customer__name')
            .annotate(
                total_enquiries=Count('id'),
                total_quote_value=Sum('quote_value'),
                total_budgetary_value=Sum('quote_value', filter=budgetary_q),
                total_po_value=Sum('po_value', filter=Q(status='Won')),
                total_lost_value=Sum('lost_value', filter=Q(status='Lost')),
                total_open_l1_value=Sum('open_l1_value', filter=Q(status='Open - L1')),
            )
            .order_by('customer__name')
        )
        cust_enq_rows = (
            base_enquiries
            .values('id', 'sales_rep_id', 'customer_id', 'project_number', 'project_name', 'status', 'quote_value', 'rfq_date')
            .order_by('-created_at')
        )
        enquiries_by_rep_cust = {}
        for row in cust_enq_rows:
            key = (row['sales_rep_id'], row['customer_id'])
            enquiries_by_rep_cust.setdefault(key, []).append({
                'id': row['id'],
                'projectNumber': row['project_number'] or '',
                'projectName': row['project_name'] or '',
                'status': row['status'] or '',
                'quoteValue': float(row['quote_value']) if row['quote_value'] is not None else 0.0,
                'rfqDate': row['rfq_date'].strftime('%Y-%m-%d') if row['rfq_date'] else None,
            })

        customers_by_rep = {}
        for row in cust_value_rows:
            rep_id = row['sales_rep_id']
            cust_id = row['customer_id']
            key = (rep_id, cust_id)
            c_statuses = {
                status: cust_status_by_rep_cust.get(key, {}).get(status, 0)
                for status in DashboardService.SALES_REP_TRACKED_STATUSES
            }
            c_won = c_statuses.get('Won', 0)
            c_lost = c_statuses.get('Lost', 0)
            c_regretted = c_statuses.get('Regretted', 0) + c_statuses.get('Quote Regretted', 0)
            c_win_rate = DashboardService._compute_win_rate(c_won, c_lost, c_regretted)
            c_data = {
                'customerId': cust_id,
                'customerName': row['customer__name'] or f"Customer #{cust_id}",
                'totalEnquiries': row['total_enquiries'],
                'wonCount': c_won,
                'lostCount': c_lost,
                'regrettedCount': c_regretted,
                'winRate': c_win_rate,
                'statuses': c_statuses,
                'values': {
                    'quoted': row['total_quote_value'] or 0,
                    'budgetary': row['total_budgetary_value'] or 0,
                    'po': row['total_po_value'] or 0,
                    'lost': row['total_lost_value'] or 0,
                    'openL1': row['total_open_l1_value'] or 0,
                },
                'enquiries': enquiries_by_rep_cust.get(key, []),
            }
            customers_by_rep.setdefault(rep_id, []).append(c_data)

        rows = []
        totals = {
            'totalEnquiries': 0,
            'wonCount': 0,
            'regrettedCount': 0,
            'lostCount': 0,
            'openL1Count': 0,
            'holdCount': 0,
            'quoteSubmittedCount': 0,
            'pendingCount': 0,
            'totalQuotedValue': 0,
            'totalBudgetaryValue': 0,
            'totalPoValue': 0,
            'totalLostValue': 0,
            'totalOpenL1Value': 0,
            'winRate': 0.0,
        }

        for rep in reps:
            statuses = {
                status: status_by_rep.get(rep.id, {}).get(status, 0)
                for status in DashboardService.SALES_REP_TRACKED_STATUSES
            }
            total = sum(statuses.values())
            won_count = statuses.get('Won', 0)
            lost_count = statuses.get('Lost', 0)
            regretted_count = statuses.get('Regretted', 0) + statuses.get('Quote Regretted', 0)
            open_l1_count = statuses.get('Open - L1', 0)
            hold_count = statuses.get('On Hold', 0)
            quote_submitted_count = statuses.get('Quote Submitted', 0)
            pending_count = (
                statuses.get('Pending with Engg', 0) +
                statuses.get('Pending with Costing', 0) +
                statuses.get('Pending with Sales', 0) +
                statuses.get('Sales to Quote', 0)
            )
            win_rate = DashboardService._compute_win_rate(won_count, lost_count, regretted_count)
            values = value_rows.get(rep.id, {})

            totals['totalEnquiries'] += total
            totals['wonCount'] += won_count
            totals['regrettedCount'] += regretted_count
            totals['lostCount'] += lost_count
            totals['openL1Count'] += open_l1_count
            totals['holdCount'] += hold_count
            totals['quoteSubmittedCount'] += quote_submitted_count
            totals['pendingCount'] += pending_count
            totals['totalQuotedValue'] += float(values.get('total_quote_value') or 0)
            totals['totalBudgetaryValue'] += float(values.get('total_budgetary_value') or 0)
            totals['totalPoValue'] += float(values.get('total_po_value') or 0)
            totals['totalLostValue'] += float(values.get('total_lost_value') or 0)
            totals['totalOpenL1Value'] += float(values.get('total_open_l1_value') or 0)

            rows.append({
                'id': rep.id,
                'username': rep.username,
                'name': rep.name or rep.username,
                'isActive': rep.is_active,
                'totalEnquiries': total,
                'wonCount': won_count,
                'regrettedCount': regretted_count,
                'lostCount': lost_count,
                'openL1Count': open_l1_count,
                'holdCount': hold_count,
                'quoteSubmittedCount': quote_submitted_count,
                'pendingCount': pending_count,
                'winRate': win_rate,
                'statuses': statuses,
                'values': {
                    'quoted': values.get('total_quote_value') or 0,
                    'budgetary': values.get('total_budgetary_value') or 0,
                    'po': values.get('total_po_value') or 0,
                    'openL1': values.get('total_open_l1_value') or 0,
                    'lost': values.get('total_lost_value') or 0,
                },
                'customers': customers_by_rep.get(rep.id, []),
            })

        totals['totalQuotedValue'] = round(totals['totalQuotedValue'], 2)
        totals['totalBudgetaryValue'] = round(totals['totalBudgetaryValue'], 2)
        totals['totalPoValue'] = round(totals['totalPoValue'], 2)
        totals['totalLostValue'] = round(totals['totalLostValue'], 2)
        totals['totalOpenL1Value'] = round(totals['totalOpenL1Value'], 2)
        totals['winRate'] = DashboardService._compute_win_rate(
            totals['wonCount'], totals['lostCount'], totals['regrettedCount']
        )

        return {
            'summary': totals,
            'results': rows,
        }

    @staticmethod
    def calculate_stats(financial_year=None, user=None):
        if financial_year is None or financial_year == '' or financial_year.lower() == 'all':
            financial_year = 'all'
        elif financial_year == 'current':
            financial_year = FinancialYearService.get_current_fy_code()

        now_date = timezone.now().date()
        tomorrow_date = now_date + timedelta(days=1)

        qs = Enquiry.objects.all()
        if user and getattr(user, 'is_authenticated', False) and getattr(user, 'role', '') == RoleChoices.SALES_REP:
            qs = qs.filter(sales_rep=user)

        if financial_year and financial_year.lower() != 'all':
            qs = FinancialYearService.apply_fy_filter(qs, financial_year)
        terminal_statuses = ['Won', 'Lost', 'Regretted', 'Quote Regretted']
        pending_statuses = ['Pending with Engg', 'Pending with Costing', 'Pending with Sales', 'Sales to Quote']
        pipeline_stages = [
            'Pending with Engg',
            'Pending with Costing',
            'Pending with Sales',
            'Sales to Quote',
            'Quote Submitted',
            'Budgetary Quote',
            'Open - L1',
            'Won',
        ]

        date_90_days_ago = now_date - timedelta(days=90)
        date_60_days_ago = now_date - timedelta(days=60)
        date_30_days_ago = now_date - timedelta(days=30)

        budgetary_statuses = [
            'Quote Submitted',
            'Open - L1',
            'Won',
            'Lost',
            'Quote Regretted',
            'Regretted',
            'On Hold',
            'Budgetary Quote',
        ]
        budgetary_filter = Q(rfq_type__name__icontains='Budget', status__in=budgetary_statuses) | Q(status='Budgetary Quote')
        quoted_statuses = ['Quote Submitted', 'Won', 'Open - L1', 'Lost', 'On Hold', 'Regretted', 'Quote Regretted']

        aggregates = qs.aggregate(
            total_enquiry_count=Count('id'),
            overall_pending_count=Count('id', filter=Q(status__in=pending_statuses)),
            quoted_90_days=Count('id', filter=Q(status='Quote Submitted', quote_date__lte=date_90_days_ago)),
            quoted_total=Count('id', filter=Q(status__in=['Quote Submitted', 'Open - L1', 'Won', 'Lost', 'Quote Regretted'])),
            quoted_active=Count('id', filter=Q(status='Quote Submitted')),
            budgetary_count=Count('id', filter=budgetary_filter),
            budgetary_quote_count=Count('id', filter=budgetary_filter),
            budgetary_value=Sum('quote_value', filter=budgetary_filter),
            open_l1_count=Count('id', filter=Q(status='Open - L1')),
            won_count=Count('id', filter=Q(status='Won')),
            regretted_count=Count('id', filter=Q(status__in=['Regretted', 'Quote Regretted'])),
            lost_count=Count('id', filter=Q(status='Lost')),
            hold_count=Count('id', filter=Q(status='On Hold')),
            quoted_value=Sum('quote_value', filter=Q(status__in=quoted_statuses)),
            po_value=Sum('po_value', filter=Q(status='Won')),
            open_l1_value=Sum('open_l1_value', filter=Q(status='Open - L1')),
            lost_value=Sum('lost_value', filter=Q(status='Lost')),
            hold_value=Sum('quote_value', filter=Q(status='On Hold')),
            todays_due=Count('id', filter=Q(rfq_due_date=now_date)),
            tomorrow_due=Count('id', filter=Q(rfq_due_date=tomorrow_date)),
            recent_created_count=Count('id', filter=Q(created_at__gte=timezone.now() - timedelta(days=30))),
            overdue_count=Count('id', filter=~Q(status__in=terminal_statuses) & Q(rfq_due_date__lt=now_date)),
            ageing_0_30=Count('id', filter=Q(rfq_date__gte=date_30_days_ago) & ~Q(status__in=terminal_statuses)),
            ageing_31_60=Count('id', filter=Q(rfq_date__lt=date_30_days_ago, rfq_date__gte=date_60_days_ago) & ~Q(status__in=terminal_statuses)),
            ageing_61_90=Count('id', filter=Q(rfq_date__lt=date_60_days_ago, rfq_date__gte=date_90_days_ago) & ~Q(status__in=terminal_statuses)),
            ageing_over_90=Count('id', filter=Q(rfq_date__lt=date_90_days_ago) & ~Q(status__in=terminal_statuses)),
            total_quoted_records=Count('id', filter=Q(status='Quote Submitted')),
            quoted_over_90=Count('id', filter=Q(status='Quote Submitted', quote_date__lte=date_90_days_ago)),
            quoted_awaiting_reply=Count('id', filter=Q(status='Quote Submitted')),
            quoted_client_response=Count('id', filter=Q(quote_date__isnull=False, status__in=['Open - L1', 'Won', 'Lost', 'Regretted', 'Quote Regretted'])),
        )
        status_counts = {
            item['status']: item['value']
            for item in qs.values('status').annotate(value=Count('id'))
        }

        won_cnt = aggregates['won_count'] or 0
        lost_cnt = aggregates['lost_count'] or 0
        regretted_cnt = aggregates['regretted_count'] or 0
        win_rate = DashboardService._compute_win_rate(won_cnt, lost_cnt, regretted_cnt)

        quoted_90_display = f"{aggregates['quoted_total']}/{aggregates['quoted_active']}/{aggregates['quoted_90_days']}"
        budgetary_val = aggregates['budgetary_value'] or Decimal('0.00')

        kpis = {
            "totalEnquiryCount": aggregates['total_enquiry_count'],
            "overallPendingCount": aggregates['overall_pending_count'],
            "quoted90Days": quoted_90_display,
            "quoted90Count": aggregates['quoted_90_days'],
            "quotedTotal": aggregates['quoted_total'],
            "quotedActive": aggregates['quoted_active'],
            "budgetaryCount": aggregates['budgetary_count'],
            "budgetaryQuoteCount": aggregates['budgetary_quote_count'],
            "openL1Count": aggregates['open_l1_count'],
            "wonCount": aggregates['won_count'],
            "regrettedCount": aggregates['regretted_count'],
            "lostCount": aggregates['lost_count'],
            "holdCount": aggregates['hold_count'],
            "quotedValue": aggregates['quoted_value'] or 0,
            "budgetaryValue": budgetary_val,
            "budgetaryQuoteValue": budgetary_val,
            "poValue": aggregates['po_value'] or 0,
            "openL1Value": aggregates['open_l1_value'] or 0,
            "lostValue": aggregates['lost_value'] or 0,
            "holdValue": aggregates['hold_value'] or 0,
            "todaysDue": aggregates['todays_due'],
            "tomorrowDue": aggregates['tomorrow_due'],
            "recentCreatedCount": aggregates['recent_created_count'],
            "overdueCount": aggregates['overdue_count'],
            "winRate": win_rate,
            "totalQuotedRecords": aggregates['total_quoted_records'],
            "quotedOver90": aggregates['quoted_90_days'],
            "quotedAwaitingReply": aggregates['quoted_awaiting_reply'],
            "quotedClientResponse": aggregates['quoted_client_response'],
            "salesToQuoteCount": status_counts.get('Sales to Quote', 0),
            "pendingWithSalesCount": status_counts.get('Pending with Sales', 0),
            "pendingWithEnggCount": status_counts.get('Pending with Engg', 0),
            "pendingWithCostingCount": status_counts.get('Pending with Costing', 0),
        }

        status_distribution = [
            {"status": status, "value": value}
            for status, value in status_counts.items()
        ]

        monthly_trend_qs = qs.annotate(month=TruncMonth('rfq_date')).values('month').annotate(count=Count('id')).order_by('month')
        monthly_trend = [{"name": item['month'].strftime('%b %Y') if item['month'] else 'Unknown', "value": item['count']} for item in monthly_trend_qs]

        pipeline_data = [
            {"name": stage, "value": status_counts.get(stage, 0)}
            for stage in pipeline_stages
        ]

        win_loss_trend_qs = qs.filter(status__in=['Won', 'Lost']).annotate(month=TruncMonth('rfq_date')).values('month', 'status').annotate(count=Count('id'))
        win_loss_trend_dict = {}
        for item in win_loss_trend_qs:
            month_str = item['month'].strftime('%b %Y') if item['month'] else 'Unknown'
            if month_str not in win_loss_trend_dict:
                win_loss_trend_dict[month_str] = {"month": month_str, "Won": 0, "Lost": 0}
            win_loss_trend_dict[month_str][item['status']] = item['count']
        win_loss_trend = list(win_loss_trend_dict.values())

        sales_performance = list(qs.exclude(sales_rep__isnull=True).values(name=F('sales_rep__username')).annotate(count=Count('id')).order_by('-count'))

        ageing_data = [
            {"name": "0-30 Days", "value": aggregates['ageing_0_30']},
            {"name": "31-60 Days", "value": aggregates['ageing_31_60']},
            {"name": "61-90 Days", "value": aggregates['ageing_61_90']},
            {"name": ">90 Days", "value": aggregates['ageing_over_90']},
        ]

        open_opps = [
            {"status": status, "value": value}
            for status, value in status_counts.items()
            if status not in terminal_statuses
        ]

        monthly_quote_qs = qs.annotate(month=TruncMonth('quote_date')).values('month').annotate(total=Sum('quote_value')).order_by('month')
        monthly_quote_value = [{"name": item['month'].strftime('%b %Y') if item['month'] else 'Unknown', "value": item['total'] or 0} for item in monthly_quote_qs if item['month']]

        revenue_forecast = [{"name": "Open-L1 Forecast", "value": aggregates['open_l1_value'] or 0}]

        top_customers = list(qs.exclude(customer__isnull=True).values(name=F('customer__name')).annotate(value=Sum('quote_value')).order_by('-value')[:10])
        for tc in top_customers:
            tc['value'] = tc['value'] or 0

        next_7_days = [now_date + timedelta(days=i) for i in range(7)]
        due_counts = {
            item['rfq_due_date']: item['value']
            for item in qs.filter(
                rfq_due_date__gte=now_date,
                rfq_due_date__lte=next_7_days[-1],
            ).values('rfq_due_date').annotate(value=Count('id'))
        }
        followup_timeline = [
            {"name": d.strftime('%a %d'), "value": due_counts.get(d, 0)}
            for d in next_7_days
        ]

        tat_qs = qs.filter(quote_date__isnull=False, rfq_date__isnull=False)
        avg_tat = 0.0
        if connection.vendor == 'mysql':
            try:
                tat_agg = tat_qs.extra(
                    select={'diff_days': 'GREATEST(DATEDIFF(quote_date, rfq_date), 0)'}
                ).aggregate(avg_tat=Avg('diff_days'))
                raw_avg = tat_agg.get('avg_tat')
                avg_tat = float(raw_avg) if raw_avg is not None else 0.0
            except Exception:
                quote_enqs = tat_qs.values('quote_date', 'rfq_date')
                total_days = 0
                valid_count = 0
                for enq in quote_enqs:
                    delta = enq['quote_date'] - enq['rfq_date']
                    total_days += max(delta.days, 0)
                    valid_count += 1
                avg_tat = (total_days / valid_count) if valid_count > 0 else 0.0
        else:
            quote_enqs = tat_qs.values('quote_date', 'rfq_date')
            total_days = 0
            valid_count = 0
            for enq in quote_enqs:
                delta = enq['quote_date'] - enq['rfq_date']
                total_days += max(delta.days, 0)
                valid_count += 1
            avg_tat = (total_days / valid_count) if valid_count > 0 else 0.0

        tat_data = [{"name": "Avg Turnaround (Days)", "value": round(avg_tat, 1)}]

        pending_dept = [
            {"name": "Engineering", "value": status_counts.get('Pending with Engg', 0)},
            {"name": "Costing", "value": status_counts.get('Pending with Costing', 0)},
            {
                "name": "Sales",
                "value": status_counts.get('Pending with Sales', 0) + status_counts.get('Sales to Quote', 0),
            },
        ]

        quote_submitted_qs = qs.filter(status='Quote Submitted').order_by('-created_at')[:10]
        recent_quotes = []
        for enq in quote_submitted_qs.select_related('customer', 'sbu', 'division', 'sales_rep'):
            recent_quotes.append({
                "id": enq.id,
                "project_number": enq.project_number,
                "project_name": enq.project_name,
                "customer": enq.customer.name if enq.customer else "",
                "sbu": enq.sbu.name if enq.sbu else "",
                "quote_value": float(enq.quote_value) if enq.quote_value is not None else 0.0,
                "created_at": enq.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                "sales_rep": enq.sales_rep.username if enq.sales_rep else ""
            })

        charts = {
            "statusDistribution": status_distribution,
            "monthlyTrend": monthly_trend,
            "pipeline": pipeline_data,
            "winLossTrend": win_loss_trend,
            "salesPerformance": sales_performance,
            "ageing": ageing_data,
            "openOpportunities": open_opps,
            "monthlyQuoteValue": monthly_quote_value,
            "revenueForecast": revenue_forecast,
            "topCustomers": top_customers,
            "followupTimeline": followup_timeline,
            "tatData": tat_data,
            "pendingByDept": pending_dept
        }

        return {
            "kpis": kpis,
            "charts": charts,
            "recentQuotes": recent_quotes
        }
