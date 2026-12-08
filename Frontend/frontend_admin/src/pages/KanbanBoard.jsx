import React, { useState, useEffect, useMemo, useCallback, useRef } from 'react';
import { enquiryService } from '../services/enquiryService';
import { useToast } from '../context/ToastContext';
import { useAuth } from '../context/AuthContext';
import EditEnggModal from '../components/enquiry/EditEnggModal';
import EditCostingModal from '../components/enquiry/EditCostingModal';
import EditSalesModal from '../components/enquiry/EditSalesModal';
import FilterPanel from '../components/common/FilterPanel';
import StatusBadge from '../components/common/StatusBadge';
import { hasPermission, PERMISSIONS } from '../config/permissions';
import { getCurrentFinancialYear } from '../utils/financialYear';

const PIPELINE_STAGES = [
    { id: 'Pending with Engg', label: 'Pending with Engg', color: '#3b82f6', bgLight: '#eff6ff' },
    { id: 'Pending with Costing', label: 'Pending with Costing', color: '#f59e0b', bgLight: '#fef3c7' },
    { id: 'Pending with Sales', label: 'Pending with Sales', color: '#8b5cf6', bgLight: '#f5f3ff' },
    { id: 'Sales to Quote', label: 'Sales to Quote', color: '#ec4899', bgLight: '#fdf2f8' },
    { id: 'Quote Submitted', label: 'Quote Submitted', color: '#10b981', bgLight: '#ecfdf5' }
];

const AVATAR_COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#f97316', '#06b6d4'];

const getAvatarBg = (username) => {
    const hash = [...(username || 'U')].reduce((acc, char) => acc + char.charCodeAt(0), 0);
    return AVATAR_COLORS[hash % AVATAR_COLORS.length];
};

const formatDate = (dateStr, options) => {
    if (!dateStr) return '';
    try {
        return new Date(dateStr).toLocaleDateString(undefined, options);
    } catch {
        return dateStr;
    }
};

const KanbanCard = React.memo(({ enq, stageColor, onCardClick }) => {
    const days = enq.rfq_aging || 0;
    const ageColor = days > 60 ? '#ef4444' : days > 30 ? '#f59e0b' : '#10b981';

    const avatarBg = useMemo(() => getAvatarBg(enq.sales_rep?.username), [enq.sales_rep?.username]);

    const updatedFormatted = useMemo(() => {
        return formatDate(enq.updated_at, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
    }, [enq.updated_at]);

    const dueFormatted = useMemo(() => {
        return formatDate(enq.rfq_due_date, { month: 'short', day: 'numeric' });
    }, [enq.rfq_due_date]);

    return (
        <div 
            className="kanban-card card shadow-sm border-0 mb-3" 
            style={{ 
                borderLeft: `4px solid ${stageColor}`, 
            }}
            onClick={() => onCardClick(enq)}
        >
            <div className="card-body p-3">
                <div className="d-flex justify-content-between align-items-start mb-2">
                    <h6 className="font-weight-bold mb-0 text-dark" style={{ fontSize: '0.85rem' }}>{enq.project_number}{enq.project_name ? ` — ${enq.project_name}` : ''}</h6>
                    <span className="badge text-white" style={{ fontSize: '0.65rem', backgroundColor: ageColor, padding: '0.25em 0.5em', borderRadius: '4px' }}>
                        {days} Days Old
                    </span>
                </div>
                
                <div className="text-secondary small mb-2 font-weight-medium text-truncate" title={enq.customer?.name} style={{ fontSize: '0.75rem' }}>
                    🏢 {enq.customer?.name || 'Unknown Customer'}
                </div>

                <div className="d-flex flex-wrap align-items-center gap-1 mb-2">
                    <StatusBadge status={enq.status} />
                    <span className="badge text-white ms-1" style={{ fontSize: '0.65rem', backgroundColor: '#6366f1', fontWeight: '500' }}>
                        {enq.sbu?.name || 'SBU'}
                    </span>
                    <span className="badge bg-light text-dark border" style={{ fontSize: '0.65rem', fontWeight: '500' }}>
                        {enq.rfq_type?.name || 'RFQ'}
                    </span>
                </div>

                <div className="text-muted small mb-2" style={{ fontSize: '0.65rem' }}>
                    🕒 Updated: {updatedFormatted}
                </div>

                <div className="d-flex justify-content-between align-items-center pt-2 border-top">
                    <div className="d-flex align-items-center gap-1 text-muted" style={{ fontSize: '0.7rem' }}>
                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                            <circle cx="12" cy="12" r="10" />
                            <polyline points="12 6 12 12 16 14" />
                        </svg>
                        Due: {dueFormatted}
                    </div>
                    
                    <div className="avatar-circle shadow-sm" style={{
                        width: '24px',
                        height: '24px',
                        borderRadius: '50%',
                        backgroundColor: avatarBg,
                        color: '#ffffff',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        fontSize: '0.65rem',
                        fontWeight: 'bold',
                        letterSpacing: '0.5px'
                    }} title={`Assigned Rep: ${enq.sales_rep?.username}`}>
                        {enq.sales_rep?.username?.charAt(0).toUpperCase() || 'U'}
                    </div>
                </div>
            </div>
        </div>
    );
});

const KANBAN_CONTEXT_FILTERS = { is_pipeline: true };

const KanbanBoard = () => {
    const { showToast } = useToast();
    const { user } = useAuth();
    
    const [loading, setLoading] = useState(true);
    const [enquiries, setEnquiries] = useState([]);
    const [filters, setFilters] = useState(() => ({ financial_year: getCurrentFinancialYear() }));
    const [filterRefreshKey, setFilterRefreshKey] = useState(0);
    const [visibleLimits, setVisibleLimits] = useState({});

    const [selectedEnq, setSelectedEnq] = useState(null);
    const [showModalType, setShowModalType] = useState(null);
    const [viewOnly, setViewOnly] = useState(true);

    const detailCacheRef = useRef(new Map());

    const userRole = user?.role;
    const isViewOnlyUser = user?.access_level === 'VIEW';
    const isAdminUser = ['SUPERADMIN', 'ADMIN'].includes(userRole) && !isViewOnlyUser;
    const canEditEngg = !isViewOnlyUser && (isAdminUser || hasPermission(userRole, PERMISSIONS.CAN_EDIT_ENGG));
    const canEditCosting = !isViewOnlyUser && (isAdminUser || hasPermission(userRole, PERMISSIONS.CAN_EDIT_COSTING));
    const canEditSales = !isViewOnlyUser && (isAdminUser || hasPermission(userRole, PERMISSIONS.CAN_EDIT_SALES));

    const fetchEnquiries = useCallback(async (signal = undefined) => {
        setLoading(true);
        try {
            detailCacheRef.current.clear();
            const res = await enquiryService.getAll(
                { all: 'true', is_pipeline: true, ...filters },
                signal ? { signal } : {}
            );
            if (!signal?.aborted) {
                setEnquiries(Array.isArray(res) ? res : (res?.results || []));
            }
        } catch (err) {
            if (err?.name === 'CanceledError' || err?.name === 'AbortError' || err?.code === 'ERR_CANCELED') {
                return;
            }
            showToast('Failed to load enquiries for Kanban Board.', 'error');
        } finally {
            if (!signal?.aborted) {
                setLoading(false);
            }
        }
    }, [filters, showToast]);

    useEffect(() => {
        const controller = new AbortController();
        const timer = setTimeout(() => {
            fetchEnquiries(controller.signal);
        }, 300);
        return () => {
            clearTimeout(timer);
            controller.abort();
        };
    }, [fetchEnquiries]);

    const stageEnquiriesMap = useMemo(() => {
        const map = {
            'Pending with Engg': [],
            'Pending with Costing': [],
            'Pending with Sales': [],
            'Sales to Quote': [],
            'Quote Submitted': []
        };
        for (let i = 0; i < enquiries.length; i++) {
            const enq = enquiries[i];
            if (map[enq.status]) {
                map[enq.status].push(enq);
            }
        }
        return map;
    }, [enquiries]);

    const handleCardClick = useCallback(async (enq) => {
        setSelectedEnq(enq);
        
        if (enq.status === 'Pending with Engg') {
            setShowModalType('ENGG');
            setViewOnly(!canEditEngg);
        } else if (enq.status === 'Pending with Costing') {
            setShowModalType('COSTING');
            setViewOnly(!canEditCosting);
        } else if (['Sales to Quote', 'Pending with Sales', 'Quote Submitted'].includes(enq.status)) {
            setShowModalType('SALES');
            setViewOnly(!canEditSales);
        } else {
            setShowModalType('ENGG');
            setViewOnly(true);
        }

        if (detailCacheRef.current.has(enq.id)) {
            setSelectedEnq(detailCacheRef.current.get(enq.id));
            return;
        }

        try {
            const detail = await enquiryService.getById(enq.id);
            detailCacheRef.current.set(enq.id, detail);
            setSelectedEnq(detail);
        } catch (err) {
            console.error('Failed to fetch detailed enquiry info.', err);
        }
    }, [canEditEngg, canEditCosting, canEditSales]);

    const handleModalClose = useCallback(() => {
        setShowModalType(null);
        setSelectedEnq(null);
    }, []);

    const handleModalSuccess = useCallback(() => {
        detailCacheRef.current.clear();
        setFilterRefreshKey(prev => prev + 1);
        handleModalClose();
        fetchEnquiries();
    }, [handleModalClose, fetchEnquiries]);

    const handleModalRefresh = useCallback(async () => {
        try {
            const res = await enquiryService.getAll({ all: 'true', is_pipeline: true, ...filters });
            const latestEnquiries = Array.isArray(res) ? res : (res?.results || []);
            setEnquiries(latestEnquiries);
            
            if (selectedEnq) {
                const updatedEnq = await enquiryService.getById(selectedEnq.id);
                if (updatedEnq) {
                    detailCacheRef.current.set(selectedEnq.id, updatedEnq);
                    setSelectedEnq(updatedEnq);
                }
            }
        } catch {
            showToast('Failed to refresh enquiry data.', 'error');
        }
    }, [filters, selectedEnq, showToast]);

    return (
        <div className="page container-fluid px-4 py-4 h-100 d-flex flex-column bg-light" style={{ overflow: 'hidden', height: 'calc(100vh - 70px)' }}>
            <div className="page-header mb-4 flex-shrink-0 border-bottom pb-3 d-flex justify-content-between align-items-center">
                <div>
                    <h2 className="font-weight-bold mb-1 text-dark" style={{ letterSpacing: '-0.5px' }}>Interactive CRM Pipeline</h2>
                    <p className="text-muted mb-0 small">Drag-free visual CRM board. Click any card to inspect or perform status transition updates.</p>
                </div>
                <button className="btn btn-white border shadow-sm btn-sm rounded-pill px-3 d-flex align-items-center gap-1 bg-white" onClick={() => fetchEnquiries()}>
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"></path></svg>
                    Refresh Board
                </button>
            </div>

            <div className="row mb-3 flex-shrink-0">
                <div className="col-12">
                    <FilterPanel
                        filters={filters}
                        onFilterChange={setFilters}
                        showStatusFilter={false}
                        showFinancialYearFilter={true}
                        contextFilters={KANBAN_CONTEXT_FILTERS}
                        refreshTrigger={filterRefreshKey}
                    />
                </div>
            </div>

            {loading ? (
                <div className="d-flex flex-column align-items-center justify-content-center flex-grow-1">
                    <div className="spinner-border text-primary" role="status" style={{ width: '3rem', height: '3rem' }}></div>
                    <div className="text-muted font-weight-bold mt-3" style={{ letterSpacing: '1px' }}>LOADING PIPELINE...</div>
                </div>
            ) : (
                <div className="kanban-board-container flex-grow-1" style={{ display: 'flex', gap: '1.25rem', overflowX: 'auto', paddingBottom: '1rem', alignItems: 'stretch' }}>
                    {PIPELINE_STAGES.map(stage => {
                        const stageEnquiries = stageEnquiriesMap[stage.id] || [];
                        const limit = visibleLimits[stage.id] || 30;
                        const displayedEnquiries = stageEnquiries.slice(0, limit);
                        const hasMore = stageEnquiries.length > limit;

                        return (
                            <div key={stage.id} className="kanban-column d-flex flex-column" style={{ 
                                minWidth: '310px', 
                                maxWidth: '310px', 
                                background: '#f8fafc', 
                                borderRadius: '16px', 
                                padding: '1rem',
                                border: '1px solid #e2e8f0',
                                boxShadow: '0 4px 6px -1px rgba(0,0,0,0.03)'
                            }}>
                                <div className="kanban-column-header mb-3 pb-2 border-bottom d-flex align-items-center justify-content-between">
                                    <h6 className="font-weight-bold mb-0 d-flex align-items-center gap-2" style={{ color: stage.color, fontSize: '0.9rem', letterSpacing: '0.3px' }}>
                                        <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: stage.color, display: 'inline-block' }}></span>
                                        {stage.label}
                                    </h6>
                                    <span className="badge bg-white text-dark border shadow-sm rounded-pill" style={{ padding: '0.35em 0.7em', fontSize: '0.75rem' }}>
                                        {stageEnquiries.length}
                                    </span>
                                </div>
                                
                                <div className="kanban-column-body flex-grow-1" style={{ 
                                    maxHeight: stageEnquiries.length > 5 ? '680px' : 'none', 
                                    overflowY: stageEnquiries.length > 5 ? 'auto' : 'visible', 
                                    paddingRight: '4px' 
                                }}>
                                    {stageEnquiries.length === 0 ? (
                                        <div className="text-center p-5 text-muted small border-dashed rounded bg-white" style={{ opacity: 0.75, border: '2px dashed #cbd5e1' }}>
                                            No Enquiries
                                        </div>
                                    ) : (
                                        <>
                                            {displayedEnquiries.map(enq => (
                                                <KanbanCard 
                                                    key={enq.id} 
                                                    enq={enq} 
                                                    stageColor={stage.color} 
                                                    onCardClick={handleCardClick} 
                                                />
                                            ))}
                                            {hasMore && (
                                                <button
                                                    type="button"
                                                    className="btn btn-sm btn-outline-primary w-100 mt-1 mb-3 rounded-pill shadow-xs"
                                                    onClick={() => setVisibleLimits(prev => ({ ...prev, [stage.id]: limit + 30 }))}
                                                    style={{ fontSize: '0.75rem', fontWeight: '600' }}
                                                >
                                                    Load More (+{Math.min(30, stageEnquiries.length - limit)} of {stageEnquiries.length - limit} remaining)
                                                </button>
                                            )}
                                        </>
                                    )}
                                </div>
                            </div>
                        );
                    })}
                </div>
            )}

            <EditEnggModal 
                enq={selectedEnq} 
                show={showModalType === 'ENGG'} 
                onClose={handleModalClose} 
                onSuccess={handleModalSuccess} 
                onRefresh={handleModalRefresh}
                canEdit={canEditEngg} 
                viewOnly={viewOnly} 
            />
            
            <EditCostingModal 
                enq={selectedEnq} 
                show={showModalType === 'COSTING'} 
                onClose={handleModalClose} 
                onSuccess={handleModalSuccess} 
                onRefresh={handleModalRefresh}
                canEdit={canEditCosting} 
                viewOnly={viewOnly} 
            />

            <EditSalesModal 
                enq={selectedEnq} 
                show={showModalType === 'SALES'} 
                onClose={handleModalClose} 
                onSuccess={handleModalSuccess} 
                onRefresh={handleModalRefresh}
                canEdit={canEditSales} 
                viewOnly={viewOnly} 
            />

        </div>
    );
};

export default KanbanBoard;

