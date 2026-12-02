import { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import EnquiryTable from '../components/common/EnquiryTable';
import FilterPanel from '../components/common/FilterPanel';
import Pagination from '../components/common/Pagination';
import StatusBadge from '../components/common/StatusBadge';
import { enquiryService } from '../services/enquiryService';
import EditSalesModal from '../components/enquiry/EditSalesModal';
import { hasPermission, PERMISSIONS } from '../config/permissions';
import { getCurrentFinancialYear } from '../utils/financialYear';

const BUDGETARY_CONTEXT = { is_pipeline: true, is_budgetary: 'true' };

const BudgetaryQuote = () => {
    const { user } = useAuth();
    const { showToast } = useToast();

    const userRole = user?.role || '';
    const canEdit = (hasPermission(userRole, PERMISSIONS.CAN_EDIT_SALES) || ['SUPERADMIN', 'ADMIN', 'RFQ_TRACKER'].includes(userRole)) && user?.access_level !== 'VIEW';

    const [enquiries, setEnquiries] = useState([]);
    const [loading, setLoading] = useState(true);
    const [page, setPage] = useState(1);
    const [pageSize, setPageSize] = useState(10);
    const [totalCount, setTotalCount] = useState(0);
    const [filters, setFilters] = useState(() => ({ financial_year: getCurrentFinancialYear() }));
    const [filterRefreshKey, setFilterRefreshKey] = useState(0);
    const [sortField, setSortField] = useState('created_at');
    const [sortDirection, setSortDirection] = useState('desc');

    const [showModal, setShowModal] = useState(false);
    const [viewOnly, setViewOnly] = useState(false);
    const [selectedEnq, setSelectedEnq] = useState(null);

    const fetchEnquiries = async () => {
        try {
            const params = {
                page,
                page_size: pageSize,
                ordering: sortField ? `${sortDirection === 'desc' ? '-' : ''}${sortField}` : undefined,
                is_pipeline: true,
                is_budgetary: 'true',
                ...filters
            };
            const list = await enquiryService.getAll(params);
            if (list && list.results) {
                setEnquiries(list.results);
                setTotalCount(list.count || 0);
            } else {
                setEnquiries(Array.isArray(list) ? list : []);
                setTotalCount(Array.isArray(list) ? list.length : 0);
            }
        } catch (err) {
            showToast('Failed to fetch Budgetary Quote enquiries.', 'error');
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        setPage(1);
    }, [filters, sortField, sortDirection, pageSize]);

    useEffect(() => {
        setLoading(true);
        const delayDebounce = setTimeout(() => {
            fetchEnquiries();
        }, 300);
        return () => clearTimeout(delayDebounce);
    }, [page, pageSize, filters, sortField, sortDirection]);

    const handleActionClick = async (enq, viewOnlyMode = false) => {
        setSelectedEnq(enq);
        setViewOnly(viewOnlyMode);
        setShowModal(true);
        try {
            const detail = await enquiryService.getById(enq.id);
            setSelectedEnq(detail);
        } catch (err) {
            console.error('Failed to load full enquiry details.', err);
        }
    };

    const handleRefreshEnquiry = async () => {
        fetchEnquiries();
        if (selectedEnq) {
            try {
                const detail = await enquiryService.getById(selectedEnq.id);
                setSelectedEnq(detail);
            } catch (err) {
                console.error('Failed to refresh enquiry details.', err);
            }
        }
    };

    return (
        <div className="page container-fluid px-4 py-4">
            <div className="page-header d-flex justify-content-between align-items-center mb-4" style={{ background: 'linear-gradient(135deg, #ffffff 0%, #f8f5ff 100%)', padding: '1.5rem', borderRadius: '16px', boxShadow: '0 4px 20px rgba(154, 85, 255, 0.08)' }}>
                <div>
                    <h1 className="page-title h3 font-weight-bold mb-1" style={{ color: '#2a1b4e', letterSpacing: '-0.5px' }}>Budgetary Quote</h1>
                    <p className="page-subtitle text-muted mb-0" style={{ fontSize: '0.9rem' }}>Manage project enquiries in Budgetary Quote stage</p>
                </div>
                <div className="d-flex align-items-center gap-2">
                    <span className="badge rounded-pill" style={{ backgroundColor: 'rgba(154, 85, 255, 0.12)', color: '#9a55ff', padding: '8px 16px', fontSize: '0.85rem', fontWeight: 600 }}>
                        Total: {totalCount} Records
                    </span>
                </div>
            </div>

            <div className="row mb-4">
                <div className="col-12">
                    <FilterPanel
                        filters={filters}
                        onFilterChange={setFilters}
                        showStatusFilter={false}
                        showFinancialYearFilter={true}
                        contextFilters={BUDGETARY_CONTEXT}
                        refreshTrigger={filterRefreshKey}
                    />
                </div>
            </div>

            <EnquiryTable 
                sortField={sortField}
                sortDirection={sortDirection}
                onSort={(field, dir) => {
                    setSortField(field);
                    setSortDirection(dir);
                }} 
                columns={[
                    { label: 'S.No', className: 'ps-4' },
                    { label: 'Project No', sortField: 'project_number' },
                    { label: 'RFQ Date', sortField: 'rfq_date' },
                    { label: 'RFQ No', sortField: 'rfq_no' },
                    { label: 'Customer Name', sortField: 'customer__name' },
                    { label: 'Division' },
                    { label: 'Sales Rep' },
                    { label: 'Status', sortField: 'status' },
                    { label: 'Action', className: 'text-center pe-4' }
                ]}
                data={enquiries}
                loading={loading}
                emptyMessage="No enquiries in Budgetary Quote stage."
                renderRow={(enq, idx) => (
                    <tr key={enq.id} className="modern-table-row">
                        <td className="ps-4 py-3 align-middle text-secondary font-weight-medium">
                            <span className="badge bg-light text-secondary rounded-circle p-2" style={{ width: '26px', height: '26px', display: 'inline-flex', alignItems: 'center', justifyContent: 'center' }}>
                                {(page - 1) * pageSize + idx + 1}
                            </span>
                        </td>
                        <td className="py-3 align-middle font-weight-bold text-dark">
                            {enq.project_number}
                            {enq.project_name ? <div className="small text-muted font-weight-normal">{enq.project_name}</div> : null}
                        </td>
                        <td className="py-3 align-middle">{enq.rfq_date}</td>
                        <td className="py-3 align-middle font-weight-medium text-dark">{enq.rfq_no}</td>
                        <td className="py-3 align-middle font-weight-semibold text-dark">{enq.customer?.name || 'N/A'}</td>
                        <td className="py-3 align-middle text-secondary font-weight-medium">{enq.division?.name || 'N/A'}</td>
                        <td className="py-3 align-middle text-dark font-weight-medium">{enq.sales_rep?.name || enq.sales_rep?.username || 'N/A'}</td>
                        <td className="py-3 align-middle">
                            <StatusBadge status={enq.status || 'Budgetary Quote'} />
                        </td>
                        <td className="py-3 align-middle text-center pe-4">
                            <div className="d-flex gap-2 justify-content-center">
                                <button
                                    className="btn btn-action-view rounded-circle shadow-sm"
                                    onClick={() => handleActionClick(enq, true)}
                                    title="View Details"
                                >
                                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                        <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                                        <circle cx="12" cy="12" r="3" />
                                    </svg>
                                </button>
                                {canEdit && (
                                    <button
                                        className="btn btn-action-view rounded-circle shadow-sm"
                                        style={{ background: 'rgba(154, 85, 255, 0.08)', color: '#9a55ff' }}
                                        onClick={() => handleActionClick(enq, false)}
                                        title="Edit Details"
                                    >
                                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                            <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
                                            <path d="M18.5 2.5a2.121 2.121 0 1 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
                                        </svg>
                                    </button>
                                )}
                            </div>
                        </td>
                    </tr>
                )}
            />

            <Pagination
                count={totalCount}
                page={page}
                pageSize={pageSize}
                onPageChange={setPage}
                onPageSizeChange={(size) => { setPageSize(size); setPage(1); }}
            />

            {showModal && selectedEnq && (
                <EditSalesModal 
                    enq={selectedEnq} 
                    show={showModal} 
                    onClose={() => {
                        setShowModal(false);
                        setSelectedEnq(null);
                    }}
                    onSuccess={() => {
                        setShowModal(false);
                        setSelectedEnq(null);
                        setFilterRefreshKey(prev => prev + 1);
                        fetchEnquiries();
                    }}
                    onRefresh={handleRefreshEnquiry} 
                    canEdit={canEdit} 
                    viewOnly={viewOnly} 
                />
            )}
        </div>
    );
};

export default BudgetaryQuote;
