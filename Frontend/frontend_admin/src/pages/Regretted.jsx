/* eslint-disable no-unused-vars, react-hooks/exhaustive-deps, react-hooks/rules-of-hooks */
import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import EnquiryTable from '../components/common/EnquiryTable';
import FilterPanel from '../components/common/FilterPanel';
import Pagination from '../components/common/Pagination';
import StatusBadge from '../components/common/StatusBadge';
import { enquiryService } from '../services/enquiryService';
import ViewEnquiryModal from '../components/enquiry/ViewEnquiryModal';
import EditSalesModal from '../components/enquiry/EditSalesModal';
import { getCurrentFinancialYear } from '../utils/financialYear';

const Regretted = () => {
    const { user } = useAuth();
    const { showToast } = useToast();

    // Check roles
    const isSuperAdmin = user?.role === 'SUPERADMIN';
    const isAdmin = user?.role === 'ADMIN';
    const isRfqTracker = user?.role === 'RFQ_TRACKER';
    const isSalesRep = user?.role === 'SALES_REP';
    const isViewOnly = user?.access_level === 'VIEW';
    const canEditEnquiry = (enq) => {
        if (isViewOnly) return false;
        if (isRfqTracker || isSuperAdmin || isAdmin) return true;
        if (isSalesRep && enq?.sales_rep?.id === user?.id) return true;
        return false;
    };

    const [enquiries, setEnquiries] = useState([]);
    const [loading, setLoading] = useState(true);
    const [page, setPage] = useState(1);
    const [pageSize, setPageSize] = useState(10);
    const [totalCount, setTotalCount] = useState(0);
    const [filters, setFilters] = useState(() => ({ financial_year: getCurrentFinancialYear() }));
    const [sortField, setSortField] = useState('created_at');
    const [sortDirection, setSortDirection] = useState('desc');

    // Modal and expandable state
    const [showViewModal, setShowViewModal] = useState(false);
    const [showEditModal, setShowEditModal] = useState(false);
    const [selectedEnq, setSelectedEnq] = useState(null);
    const [expandedEnquiryIds, setExpandedEnquiryIds] = useState(new Set());

    const toggleExpandFg = (enqId) => {
        setExpandedEnquiryIds(prev => {
            const next = new Set(prev);
            if (next.has(enqId)) next.delete(enqId);
            else next.add(enqId);
            return next;
        });
    };

    const handleViewEnquiry = async (enq) => {
        setSelectedEnq(enq);
        setShowViewModal(true);
        try {
            const detail = await enquiryService.getById(enq.id);
            setSelectedEnq(detail);
        } catch (err) {
            showToast('Failed to load full enquiry details.', 'error');
        }
    };

    const handleEditEnquiry = async (enq) => {
        setSelectedEnq(enq);
        setShowEditModal(true);
        try {
            const detail = await enquiryService.getById(enq.id);
            setSelectedEnq(detail);
        } catch (err) {
            console.error('Failed to load full enquiry details for edit.', err);
        }
    };

    // Fetch Regretted enquiries
    const fetchEnquiries = async () => {
        try {
            const params = {
                page,
                page_size: pageSize,
                ordering: sortField ? `${sortDirection === 'desc' ? '-' : ''}${sortField}` : undefined,
                is_pipeline: true,
                ...filters
            };
            if (!params.status) params.status = 'Regretted';
            const list = await enquiryService.getAll(params);
            if (list && list.results) {
                setEnquiries(list.results);
                setTotalCount(list.count || 0);
            } else {
                setEnquiries(Array.isArray(list) ? list : []);
                setTotalCount(Array.isArray(list) ? list.length : 0);
            }
        } catch (err) {
            showToast('Failed to fetch Regretted enquiries.', 'error');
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

    return (
        <div className="page container-fluid px-4 py-4">
            <div className="page-header d-flex justify-content-between align-items-center mb-4">
                <div>
                    <h1 className="page-title h3 font-weight-bold mb-1">Regretted</h1>
                    <p className="page-subtitle text-muted mb-0">Manage project enquiries in Regretted stage</p>
                </div>
            </div>

            <div className="row mb-4">
                <div className="col-12">
                    <FilterPanel filters={filters} onFilterChange={setFilters} showStatusFilter={false} showFinancialYearFilter={true} />
                </div>
            </div>

            {/* Table Listing */}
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
                emptyMessage="No enquiries in Regretted stage."
                renderRow={(enq, idx) => (
                    <React.Fragment key={enq.id}>
                        <tr className="modern-table-row">
                            <td className="ps-4 py-3 align-middle text-secondary font-weight-medium">
                                <span className="badge bg-light text-secondary rounded-circle p-2" style={{ width: '26px', height: '26px', display: 'inline-flex', alignItems: 'center', justifyContent: 'center' }}>
                                    {(page - 1) * pageSize + idx + 1}
                                </span>
                            </td>
                            <td className="py-3 align-middle">
                                <div className="font-weight-bold text-dark">{enq.project_number}</div>
                                <button
                                    type="button"
                                    className="btn btn-xs py-0 px-2 mt-1 rounded-pill border d-inline-flex align-items-center gap-1 bg-white shadow-none"
                                    style={{
                                        fontSize: '0.72rem',
                                        borderColor: expandedEnquiryIds.has(enq.id) ? '#9a55ff' : '#da8cff',
                                        color: expandedEnquiryIds.has(enq.id) ? '#9a55ff' : '#64748b'
                                    }}
                                    onClick={() => toggleExpandFg(enq.id)}
                                    title="Toggle Finished Goods (FG) Details"
                                >
                                    <span>📦 {enq.fg_details?.length || 0} FG Items</span>
                                    <span style={{ fontSize: '0.62rem' }}>{expandedEnquiryIds.has(enq.id) ? '▲' : '▼'}</span>
                                </button>
                            </td>
                            <td className="py-3 align-middle">{enq.rfq_date}</td>
                            <td className="py-3 align-middle font-weight-medium text-dark">{enq.rfq_no}</td>
                            <td className="py-3 align-middle font-weight-semibold text-dark">{enq.customer?.name || 'N/A'}</td>
                            <td className="py-3 align-middle text-secondary font-weight-medium">{enq.division?.name || 'N/A'}</td>
                            <td className="py-3 align-middle text-dark font-weight-medium">{enq.sales_rep?.name || enq.sales_rep?.username || 'N/A'}</td>
                            <td className="py-3 align-middle">
                                <StatusBadge status={enq.status || 'Regretted'} />
                            </td>
                            <td className="py-3 align-middle text-center pe-4">
                                <div className="d-flex gap-2 justify-content-center">
                                    <button
                                        className="btn btn-action-view rounded-circle shadow-sm"
                                        onClick={() => handleViewEnquiry(enq)}
                                        title="View Details"
                                    >
                                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                            <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                                            <circle cx="12" cy="12" r="3" />
                                        </svg>
                                    </button>
                                    {canEditEnquiry(enq) && (
                                        <button
                                            className="btn btn-action-view rounded-circle shadow-sm"
                                            style={{ background: 'rgba(154, 85, 255, 0.08)', color: '#9a55ff' }}
                                            onClick={() => handleEditEnquiry(enq)}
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
                        {expandedEnquiryIds.has(enq.id) && (
                            <tr className="bg-light border-bottom">
                                <td colSpan={9} className="p-3 bg-light">
                                    <div className="card border-0 shadow-sm rounded-3 p-3 bg-white">
                                        <div className="d-flex justify-content-between align-items-center mb-2">
                                            <div className="d-flex align-items-center gap-2">
                                                <span className="badge rounded-pill" style={{ background: 'rgba(154, 85, 255, 0.12)', color: '#9a55ff', fontSize: '0.78rem', fontWeight: 600 }}>
                                                    Finished Goods (FG) Details
                                                </span>
                                                <span className="text-muted small">Project: <strong className="text-dark">{enq.project_number}</strong></span>
                                                {enq.project_name && <span className="text-muted small">| {enq.project_name}</span>}
                                            </div>
                                            <div className="d-flex align-items-center gap-2">
                                                {canEditEnquiry(enq) && (
                                                    <button
                                                        type="button"
                                                        className="btn btn-sm btn-outline-primary py-1 px-3 d-inline-flex align-items-center gap-1 rounded-pill"
                                                        style={{ fontSize: '0.75rem', borderColor: '#9a55ff', color: '#9a55ff' }}
                                                        onClick={() => handleEditEnquiry(enq)}
                                                    >
                                                        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                                            <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
                                                            <path d="M18.5 2.5a2.121 2.121 0 1 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
                                                        </svg>
                                                        Edit FG & Sales Details
                                                    </button>
                                                )}
                                                <button
                                                    type="button"
                                                    className="btn btn-sm btn-light py-1 px-2 text-muted"
                                                    style={{ fontSize: '0.75rem' }}
                                                    onClick={() => toggleExpandFg(enq.id)}
                                                    title="Close"
                                                >
                                                    ✕
                                                </button>
                                            </div>
                                        </div>

                                        {(!enq.fg_details || enq.fg_details.length === 0) ? (
                                            <div className="text-center py-3 text-muted small">
                                                No Finished Goods items recorded for this enquiry.
                                            </div>
                                        ) : (
                                            <div className="table-responsive">
                                                <table className="table table-sm table-bordered align-middle mb-0">
                                                    <thead style={{ backgroundColor: 'rgba(154, 85, 255, 0.05)', borderColor: '#eee' }}>
                                                        <tr>
                                                            <th className="py-2 px-3 text-secondary" style={{ fontSize: '0.72rem', fontWeight: 600 }}>#</th>
                                                            <th className="py-2 px-3 text-secondary" style={{ fontSize: '0.72rem', fontWeight: 600 }}>FG Part No</th>
                                                            <th className="py-2 px-3 text-secondary" style={{ fontSize: '0.72rem', fontWeight: 600 }}>Description</th>
                                                            <th className="py-2 px-3 text-secondary text-end" style={{ fontSize: '0.72rem', fontWeight: 600 }}>Qty</th>
                                                            <th className="py-2 px-3 text-secondary text-end" style={{ fontSize: '0.72rem', fontWeight: 600 }}>Transcon Value (₹)</th>
                                                            <th className="py-2 px-3 text-secondary text-end" style={{ fontSize: '0.72rem', fontWeight: 600 }}>L1 Value (₹)</th>
                                                        </tr>
                                                    </thead>
                                                    <tbody>
                                                        {enq.fg_details.map((fg, fIdx) => {
                                                            const transconVal = (fg.transcon_value !== null && fg.transcon_value !== undefined && fg.transcon_value !== '' && Number(fg.transcon_value) > 0)
                                                                ? fg.transcon_value
                                                                : (enq.fg_details.length === 1 && enq.quote_value ? enq.quote_value : null);
                                                            const l1Val = (fg.l1_value !== null && fg.l1_value !== undefined && fg.l1_value !== '' && Number(fg.l1_value) > 0)
                                                                ? fg.l1_value
                                                                : (enq.fg_details.length === 1 && enq.open_l1_value ? enq.open_l1_value : null);

                                                            return (
                                                                <tr key={fg.id || fIdx}>
                                                                    <td className="py-2 px-3 text-muted" style={{ fontSize: '0.8rem', width: '40px' }}>{fIdx + 1}</td>
                                                                    <td className="py-2 px-3 font-weight-bold text-dark" style={{ fontSize: '0.82rem' }}>{fg.fg_part_no}</td>
                                                                    <td className="py-2 px-3 text-muted" style={{ fontSize: '0.82rem' }}>{fg.description || '-'}</td>
                                                                    <td className="py-2 px-3 text-end font-weight-bold" style={{ fontSize: '0.82rem' }}>{fg.qty}</td>
                                                                    <td className="py-2 px-3 text-end font-weight-semibold text-dark" style={{ fontSize: '0.82rem' }}>
                                                                        {transconVal ? `₹${Number(transconVal).toLocaleString('en-IN')}` : '-'}
                                                                    </td>
                                                                    <td className="py-2 px-3 text-end font-weight-semibold text-dark" style={{ fontSize: '0.82rem' }}>
                                                                        {l1Val ? `₹${Number(l1Val).toLocaleString('en-IN')}` : '-'}
                                                                    </td>
                                                                </tr>
                                                            );
                                                        })}
                                                    </tbody>
                                                    <tfoot style={{ backgroundColor: '#fcfaff', borderColor: '#eee' }}>
                                                        <tr>
                                                            <td colSpan={3} className="py-2 px-3 font-weight-bold text-dark" style={{ fontSize: '0.78rem' }}>Total</td>
                                                            <td className="py-2 px-3 text-end font-weight-bold text-dark" style={{ fontSize: '0.78rem' }}>
                                                                {enq.fg_details.reduce((sum, item) => sum + (Number(item.qty) || 0), 0)}
                                                            </td>
                                                            <td className="py-2 px-3 text-end font-weight-bold text-dark" style={{ fontSize: '0.78rem' }}>
                                                                {(() => {
                                                                    const total = enq.fg_details.reduce((sum, item) => sum + (Number(item.transcon_value) || 0), 0);
                                                                    return total > 0 ? `₹${Number(total).toLocaleString('en-IN')}` : (enq.quote_value ? `₹${Number(enq.quote_value).toLocaleString('en-IN')}` : '-');
                                                                })()}
                                                            </td>
                                                            <td className="py-2 px-3 text-end font-weight-bold text-dark" style={{ fontSize: '0.78rem' }}>
                                                                {(() => {
                                                                    const total = enq.fg_details.reduce((sum, item) => sum + (Number(item.l1_value) || 0), 0);
                                                                    return total > 0 ? `₹${Number(total).toLocaleString('en-IN')}` : (enq.open_l1_value ? `₹${Number(enq.open_l1_value).toLocaleString('en-IN')}` : '-');
                                                                })()}
                                                            </td>
                                                        </tr>
                                                    </tfoot>
                                                </table>
                                            </div>
                                        )}
                                    </div>
                                </td>
                            </tr>
                        )}
                    </React.Fragment>
                )}
            />

            <Pagination
                count={totalCount}
                page={page}
                pageSize={pageSize}
                onPageChange={setPage}
                onPageSizeChange={(size) => { setPageSize(size); setPage(1); }}
            />

            <ViewEnquiryModal 
                show={showViewModal} 
                onClose={() => {
                    setShowViewModal(false);
                    setSelectedEnq(null);
                }} 
                selectedEnquiry={selectedEnq} 
                onRefresh={fetchEnquiries}
                canEdit={selectedEnq ? canEditEnquiry(selectedEnq) : false}
                onEdit={() => {
                    const enqToEdit = selectedEnq;
                    setShowViewModal(false);
                    handleEditEnquiry(enqToEdit);
                }}
            />

            {showEditModal && selectedEnq && (
                <EditSalesModal 
                    enq={selectedEnq} 
                    show={showEditModal} 
                    onClose={() => {
                        setShowEditModal(false);
                        setSelectedEnq(null);
                    }}
                    onSuccess={() => {
                        setShowEditModal(false);
                        setSelectedEnq(null);
                        fetchEnquiries();
                    }}
                    onRefresh={fetchEnquiries} 
                    canEdit={true} 
                    viewOnly={false}
                    title="Edit FG & Sales Details"
                />
            )}
        </div>
    );
};

export default Regretted;
