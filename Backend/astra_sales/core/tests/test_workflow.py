from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.exceptions import ValidationError, PermissionDenied
from core.models.enquiry import Enquiry
from core.models.customer import Customer
from core.models.sbu import SBU
from core.models.division import Division
from core.models.rfq import RFQ
from core.models.fg import FG
from core.services.enquiry_service import EnquiryService
from core.models.enquiry import EnquiryFGDetail
from core.views.enquiry_views import EnquiryViewSet
from rest_framework.test import APIRequestFactory, force_authenticate

User = get_user_model()

class WorkflowEngineTestCase(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(name="Test Customer")
        self.sbu = SBU.objects.create(name="Test SBU")
        self.division = Division.objects.create(name="Test Division")
        self.rfq_type = RFQ.objects.create(name="Budgetary RFQ")
        self.fg_type = FG.objects.create(fg_type="FG Type A")
        
        self.superadmin = User.objects.create_user(username="superadmin", role="SUPERADMIN", password="password")
        self.admin = User.objects.create_user(username="admin", role="ADMIN", password="password")
        self.rfq_tracker = User.objects.create_user(username="tracker", role="RFQ_TRACKER", password="password")
        self.sales_rep = User.objects.create_user(username="rep", role="SALES_REP", password="password")
        
        self.enquiry = Enquiry.objects.create(
            project_number="PRJ-100",
            rfq_date="2026-07-01",
            rfq_no="RFQ-100",
            customer=self.customer,
            sbu=self.sbu,
            project_name="Test Project",
            division=self.division,
            rfq_due_date="2026-08-01",
            rfq_due_time="17:00:00",
            rfq_assign_date="2026-07-02",
            rfq_type=self.rfq_type,
            fg_type=self.fg_type,
            sales_rep=self.sales_rep
        )

    def test_auto_advance_flow(self):
        self.assertEqual(self.enquiry.status, 'Pending with Engg')
        
        self.enquiry = EnquiryService.update_enquiry(
            self.enquiry,
            {
                'ed_of_engg': '2026-07-10',
                'actual_date_of_engg': '2026-07-11',
                'engg_remarks': 'Engineering complete.'
            },
            self.rfq_tracker
        )
        self.assertEqual(self.enquiry.status, 'Pending with Costing')

        self.enquiry = EnquiryService.update_enquiry(
            self.enquiry,
            {
                'ed_of_costing': '2026-07-15',
                'actual_date_of_costing': '2026-07-16',
                'costing_remarks': 'Costing complete.'
            },
            self.rfq_tracker
        )
        self.assertEqual(self.enquiry.status, 'Pending with Sales')

        self.enquiry = EnquiryService.update_enquiry(
            self.enquiry,
            {
                'ed_of_sales': '2026-07-18',
                'actual_date_of_sales': '2026-07-19',
                'sales_remarks': 'Sales complete.'
            },
            self.sales_rep
        )
        self.assertEqual(self.enquiry.status, 'Sales to Quote')

        self.enquiry = EnquiryService.update_enquiry(
            self.enquiry,
            {
                'quote_date': '2026-07-20',
                'quote_value': 50000.00
            },
            self.sales_rep
        )
        self.assertEqual(self.enquiry.status, 'Quote Submitted')

    def test_prevent_skipping_stages(self):
        with self.assertRaises(ValidationError):
            EnquiryService.update_enquiry(
                self.enquiry,
                {'status': 'Pending with Sales'},
                self.sales_rep
            )

    def test_stage_field_permissions(self):
        with self.assertRaises(PermissionDenied):
            EnquiryService.update_enquiry(
                self.enquiry,
                {'actual_date_of_costing': '2026-07-15'},
                self.rfq_tracker
            )

        self.enquiry = EnquiryService.update_enquiry(
            self.enquiry,
            {'actual_date_of_costing': '2026-07-15'},
            self.admin
        )
        self.assertEqual(str(self.enquiry.actual_date_of_costing), '2026-07-15')

    def test_terminal_statuses_transition_to_any(self):
        self.enquiry.status = 'Won'
        self.enquiry.save()

        self.enquiry = EnquiryService.update_enquiry(
            self.enquiry,
            {'status': 'Pending with Engg'},
            self.sales_rep
        )
        self.assertEqual(self.enquiry.status, 'Pending with Engg')
        self.assertIsNone(self.enquiry.ed_of_engg)
        self.assertIsNone(self.enquiry.actual_date_of_engg)

        self.enquiry.status = 'On Hold'
        self.enquiry.actual_date_of_engg = '2026-07-11'
        self.enquiry.save()

        self.enquiry = EnquiryService.update_enquiry(
            self.enquiry,
            {'status': 'Pending with Costing'},
            self.rfq_tracker
        )
        self.assertEqual(self.enquiry.status, 'Pending with Costing')

    def test_backward_demotion_flow(self):
        self.enquiry.actual_date_of_engg = '2026-07-11'
        self.enquiry.actual_date_of_costing = '2026-07-16'
        self.enquiry.actual_date_of_sales = '2026-07-19'
        self.enquiry.quote_value = 50000.00
        self.enquiry.status = 'Quote Submitted'
        self.enquiry.save()

        self.enquiry = EnquiryService.update_enquiry(
            self.enquiry,
            {'quote_value': None},
            self.sales_rep
        )
        self.assertEqual(self.enquiry.status, 'Sales to Quote')

        self.enquiry = EnquiryService.update_enquiry(
            self.enquiry,
            {'actual_date_of_sales': None},
            self.sales_rep
        )
        self.assertEqual(self.enquiry.status, 'Pending with Sales')

        self.enquiry = EnquiryService.update_enquiry(
            self.enquiry,
            {'actual_date_of_costing': None},
            self.rfq_tracker
        )
        self.assertEqual(self.enquiry.status, 'Pending with Costing')

        self.enquiry = EnquiryService.update_enquiry(
            self.enquiry,
            {'actual_date_of_engg': None},
            self.admin
        )
        self.assertEqual(self.enquiry.status, 'Pending with Engg')

    def test_create_enquiry_derives_correct_status(self):
        enq1 = EnquiryService.create_enquiry({
            'project_name': 'Project Engg',
            'rfq_no': 'RFQ-E1',
            'customer': self.customer,
            'sbu': self.sbu,
            'division': self.division,
            'rfq_type': self.rfq_type,
            'fg_type': self.fg_type,
            'sales_rep': self.sales_rep,
            'rfq_date': '2026-07-01',
            'rfq_due_date': '2026-07-10',
            'rfq_due_time': '17:00:00',
            'rfq_assign_date': '2026-07-01',
        }, self.rfq_tracker)
        self.assertEqual(enq1.status, 'Pending with Engg')

        enq2 = EnquiryService.create_enquiry({
            'project_name': 'Project Costing',
            'rfq_no': 'RFQ-C1',
            'customer': self.customer,
            'sbu': self.sbu,
            'division': self.division,
            'rfq_type': self.rfq_type,
            'fg_type': self.fg_type,
            'sales_rep': self.sales_rep,
            'rfq_date': '2026-07-01',
            'rfq_due_date': '2026-07-10',
            'rfq_due_time': '17:00:00',
            'rfq_assign_date': '2026-07-01',
            'actual_date_of_engg': '2026-07-05',
        }, self.rfq_tracker)
        self.assertEqual(enq2.status, 'Pending with Costing')

    def test_fg_part_no_filter(self):

        EnquiryFGDetail.objects.create(enquiry=self.enquiry, fg_part_no="PART-XYZ-999", qty=5)

        factory = APIRequestFactory()
        view = EnquiryViewSet.as_view({'get': 'list'})

        req = factory.get('/api/enquiries/?fg_part_no=XYZ-999&all_years=true')
        force_authenticate(req, user=self.admin)
        res = view(req)
        self.assertEqual(res.status_code, 200)
        results = res.data.get('data', {}).get('results', res.data.get('results', []))
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['id'], self.enquiry.id)

        req_none = factory.get('/api/enquiries/?fg_part_no=NONEXISTENT&all_years=true')
        force_authenticate(req_none, user=self.admin)
        res_none = view(req_none)
        self.assertEqual(res_none.status_code, 200)
        results_none = res_none.data.get('data', {}).get('results', res_none.data.get('results', []))
        self.assertEqual(len(results_none), 0)

