import { useState, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import EnquiryTable from '../common/EnquiryTable';
import FilterPanel from '../common/FilterPanel';
import Pagination from '../common/Pagination';
import StatusBadge from '../common/StatusBadge';
import EditSalesModal from './EditSalesModal';
import { enquiryService } from '../../services/enquiryService';
import { useEnquiryList } from '../../hooks/useEnquiryList';

const STAGE_COLUMNS = [
    { label: 'S.No', className: 'ps-4' },
    { label: 'Project No', sortField: 'project_number' },
    { label: 'RFQ Date', sortField: 'rfq_date' },
    { label: 'RFQ No', sortField: 'rfq_no' },
    { label: 'Customer Name', sortField: 'customer__name' },
    { label: 'Division' },
    { label: 'Sales Rep' },
    { label: 'Status', sortField: 'status' },
    { label: 'Action', className: 'text-center pe-4' },
];

const StagePipelinePage = ({
    title,
    subtitle,
    defaultStatus = '',
    contextFilters,
    emptyMessage,
    fetchErrorMessage,
    showTotalBadge = false,
}) => {
    const { user } = useAuth();

    const isSuperAdmin = user?.role === 'SUPERADMIN';
    const isAdmin = user?.role === 'ADMIN';
    const isRfqTracker = user?.role === 'RFQ_TRACKER';
    const isSalesRep = user?.role === 'SALES_REP';
    const isViewOnly = user?.access_level === 'VIEW';

    const canEditEnquiry = useCallback((enq) => {
        if (isViewOnly) return false;
        if (isRfqTracker || isSuperAdmin || isAdmin) return true;
        return Boolean(isSalesRep && enq?.sales_rep?.id === user?.id);
    }, [isViewOnly, isRfqTracker, isSuperAdmin, isAdmin, isSalesRep, user?.id]);

    const {
        enquiries,
        loading,
        page,
        setPage,
        pageSize,
        totalCount,
        filters,
        handleFilterChange,
        sortField,
        sortDirection,
        handleSort,
        handlePageSizeChange,
        filterRefreshKey,
        refresh,
    } = useEnquiryList({
        buildParams: (params) => ({
            ...params,
            ...contextFilters,
            ...(defaultStatus && !params.status ? { status: defaultStatus } : {}),
        }),
        errorMessage: fetchErrorMessage,
    });

    const [showModal, setShowModal] = useState(false);
    const [viewOnly, setViewOnly] = useState(false);
    const [selectedEnq, setSelectedEnq] = useState(null);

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
        refresh(false);
        if (selectedEnq?.id) {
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
            <div
                className="page-header d-flex justify-content-between align-items-center mb-4"
                style={
                    showTotalBadge
                        ? {
                              background: 'linear-gradient(135deg, #ffffff 0%, #f8f5ff 100%)',
                              padding: '1.5rem',
                              borderRadius: '16px',
                              boxShadow: '0 4px 20px rgba(154, 85, 255, 0.08)',
                          }
                        : undefined
                }
            >
                <div>
                    <h1
                        className="page-title h3 font-weight-bold mb-1"
                        style={showTotalBadge ? { color: '#2a1b4e', letterSpacing: '-0.5px' } : undefined}
                    >
                        {title}
                    </h1>
                    <p
                        className="page-subtitle text-muted mb-0"
                        style={showTotalBadge ? { fontSize: '0.9rem' } : undefined}
                    >
                        {subtitle}
                    </p>
                </div>
                {showTotalBadge && (
                    <div className="d-flex align-items-center gap-2">
                        <span
                            className="badge rounded-pill"
                            style={{
                                backgroundColor: 'rgba(154, 85, 255, 0.12)',
                                color: '#9a55ff',
                                padding: '8px 16px',
                                fontSize: '0.85rem',
                                fontWeight: 600,
                            }}
                        >
                            Total: {totalCount} Records
                        </span>
                    </div>
                )}
            </div>

            <div className="row mb-4">
                <div className="col-12">
                    <FilterPanel
                        filters={filters}
                        onFilterChange={handleFilterChange}
                        showStatusFilter={false}
                        showFinancialYearFilter={true}
                        contextFilters={contextFilters}
                        refreshTrigger={filterRefreshKey}
                    />
                </div>
            </div>

            <EnquiryTable
                sortField={sortField}
                sortDirection={sortDirection}
                onSort={handleSort}
                columns={STAGE_COLUMNS}
                data={enquiries}
                loading={loading}
                emptyMessage={emptyMessage}
                renderRow={(enq, idx) => (
                    <tr key={enq.id} className="modern-table-row">
                        <td className="ps-4 py-3 align-middle text-secondary font-weight-medium">
                            <span
                                className="badge bg-light text-secondary rounded-circle p-2"
                                style={{
                                    width: '26px',
                                    height: '26px',
                                    display: 'inline-flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                }}
                            >
                                {(page - 1) * pageSize + idx + 1}
                            </span>
                        </td>
                        <td className="py-3 align-middle font-weight-bold text-dark">
                            {enq.project_number}
                            {enq.project_name ? (
                                <div className="small text-muted font-weight-normal">{enq.project_name}</div>
                            ) : null}
                        </td>
                        <td className="py-3 align-middle">{enq.rfq_date}</td>
                        <td className="py-3 align-middle font-weight-medium text-dark">{enq.rfq_no}</td>
                        <td className="py-3 align-middle font-weight-semibold text-dark">{enq.customer?.name || 'N/A'}</td>
                        <td className="py-3 align-middle text-secondary font-weight-medium">{enq.division?.name || 'N/A'}</td>
                        <td className="py-3 align-middle text-dark font-weight-medium">
                            {enq.sales_rep?.name || enq.sales_rep?.username || 'N/A'}
                        </td>
                        <td className="py-3 align-middle">
                            <StatusBadge status={enq.status || defaultStatus} />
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
                                {canEditEnquiry(enq) && (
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
                onPageSizeChange={handlePageSizeChange}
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
                        refresh(true);
                    }}
                    onRefresh={handleRefreshEnquiry}
                    canEdit={canEditEnquiry(selectedEnq)}
                    viewOnly={viewOnly}
                />
            )}
        </div>
    );
};

export default StagePipelinePage;
