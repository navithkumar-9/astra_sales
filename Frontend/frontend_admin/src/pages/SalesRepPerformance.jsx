import React, { useState, useEffect } from 'react';
import API from '../api/axios';
import { useToast } from '../context/ToastContext';
import { getCurrentFinancialYear } from '../utils/financialYear';

const SalesRepPerformance = () => {
    const { showToast } = useToast();
    const [loading, setLoading] = useState(true);
    const [searchQuery, setSearchQuery] = useState('');
    const [performanceData, setPerformanceData] = useState({
        summary: {
            totalEnquiries: 0,
            wonCount: 0,
            regrettedCount: 0,
            lostCount: 0,
            openL1Count: 0,
            holdCount: 0,
            quoteSubmittedCount: 0,
            pendingCount: 0,
        },
        results: []
    });
    
    const [expandedReps, setExpandedReps] = useState({});
    const [financialYears, setFinancialYears] = useState([]);
    const [selectedFy, setSelectedFy] = useState(() => getCurrentFinancialYear());

    const fetchPerformanceData = async () => {
        try {
            setLoading(true);
            const params = selectedFy ? { financial_year: selectedFy } : {};
            const res = await API.get('/dashboard/sales-rep-performance/', { params });
            if (res.data.success) {
                setPerformanceData(res.data.data);
            } else {
                showToast(res.data.error || 'Failed to fetch performance data.', 'error');
            }
        } catch (err) {
            console.error('Error fetching sales rep performance:', err);
            showToast('An error occurred while loading performance stats.', 'error');
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        const fetchFinancialYears = async () => {
            try {
                const res = await API.get('/financial-years/');
                if (res.data?.success && res.data?.data?.financial_years) {
                    setFinancialYears(res.data.data.financial_years);
                }
            } catch (err) {
                console.error('Failed to load financial years', err);
            }
        };
        fetchFinancialYears();
    }, []);

    useEffect(() => {
        fetchPerformanceData();
    }, [selectedFy]);

    const toggleRow = (repId) => {
        setExpandedReps(prev => ({
            ...prev,
            [repId]: !prev[repId]
        }));
    };

    const formatCurrency = (value) => {
        return new Intl.NumberFormat('en-IN', {
            style: 'currency',
            currency: 'INR',
            minimumFractionDigits: 0,
            maximumFractionDigits: 0
        }).format(value);
    };

    const filteredResults = performanceData.results.filter(rep => {
        const query = searchQuery.toLowerCase();
        return (
            rep.name.toLowerCase().includes(query) ||
            rep.username.toLowerCase().includes(query)
        );
    });

    const getWinRateColor = (rate) => {
        if (rate >= 70) return '#10b981';
        if (rate >= 40) return '#3b82f6';
        if (rate >= 20) return '#f59e0b';
        return '#ef4444';
    };

    return (
        <div className="page-container p-4 fade-in" style={{ backgroundColor: '#f8fafc', minHeight: '100vh' }}>
            <div className="d-flex justify-content-between align-items-center mb-4 pb-2 border-bottom flex-wrap gap-3">
                <div>
                    <h2 className="font-weight-bold text-dark mb-1" style={{ letterSpacing: '-0.5px' }}>Sales Rep Performance</h2>
                    <p className="text-muted mb-0 small">
                        Track and analyze enquiry workflow, outcome metrics, and pipeline valuations for sales representatives.
                    </p>
                </div>
                <div className="d-flex gap-2 align-items-center flex-wrap">
                    <select
                        className="form-select form-select-sm border shadow-sm rounded-pill px-3 py-1 bg-white text-dark font-weight-bold"
                        style={{ width: 'auto', minWidth: '180px', cursor: 'pointer', fontSize: '0.85rem' }}
                        value={selectedFy}
                        onChange={(e) => setSelectedFy(e.target.value)}
                        title="Filter Sales Rep Performance by Financial Year"
                    >
                        <option value="all">All Financial Years</option>
                        {financialYears.map((fy) => (
                            <option key={fy.code} value={fy.code}>
                                {fy.label}
                            </option>
                        ))}
                    </select>

                    <button 
                        className="btn text-white border-0 shadow-sm rounded-pill px-3 py-2 d-inline-flex align-items-center gap-2"
                        onClick={fetchPerformanceData}
                        disabled={loading}
                        style={{
                            background: 'linear-gradient(to right, #da8cff, #9a55ff)',
                            fontWeight: '600',
                            fontSize: '0.85rem'
                        }}
                    >
                        {loading ? (
                            <span className="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>
                        ) : (
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                <path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/>
                            </svg>
                        )}
                        Sync Stats
                    </button>
                </div>
            </div>

            {loading && performanceData.results.length === 0 ? (
                <div className="d-flex flex-column align-items-center justify-content-center" style={{ minHeight: '50vh' }}>
                    <div className="spinner-border text-primary mb-3" style={{ width: '3rem', height: '3rem' }} role="status">
                        <span className="visually-hidden">Loading...</span>
                    </div>
                    <div className="text-muted font-weight-bold" style={{ letterSpacing: '1px' }}>LOADING SALES REP ANALYTICS...</div>
                </div>
            ) : (
                <>
                    <div className="row g-3 mb-4">
                        <div className="col-xl-3 col-md-4 col-sm-6">
                            <div className="card border-0 h-100 text-white shadow-sm" style={{ 
                                background: 'linear-gradient(to right, #ffbf96, #fe7096)', 
                                borderRadius: '12px',
                                boxShadow: '0 6px 20px rgba(254, 112, 150, 0.25)',
                                position: 'relative',
                                overflow: 'hidden'
                            }}>
                                <div style={{ position: 'absolute', top: '-30px', right: '-30px', width: '130px', height: '130px', borderRadius: '50%', background: 'rgba(255, 255, 255, 0.13)' }} />
                                <div style={{ position: 'absolute', top: '30px', right: '-60px', width: '130px', height: '130px', borderRadius: '50%', background: 'rgba(255, 255, 255, 0.13)' }} />
                                <div className="card-body p-4 position-relative" style={{ zIndex: 2 }}>
                                    <div className="d-flex justify-content-between align-items-start">
                                        <div>
                                            <div className="small font-weight-bold text-uppercase tracking-wider mb-2" style={{ fontSize: '0.8rem', opacity: 0.85 }}>Total Enquiries</div>
                                            <h2 className="mb-2 font-weight-bold" style={{ fontSize: '1.8rem', textShadow: '0 2px 4px rgba(0,0,0,0.1)' }}>{performanceData.summary.totalEnquiries}</h2>
                                            <div className="small mt-2" style={{ opacity: 0.8, fontSize: '0.75rem' }}>Assigned to all active reps</div>
                                        </div>
                                        <div style={{ opacity: 0.85 }}>
                                            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><path d="M18 20V10M12 20V4M6 20v-6"/></svg>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div className="col-xl-3 col-md-4 col-sm-6">
                            <div className="card border-0 h-100 text-white shadow-sm" style={{ 
                                background: 'linear-gradient(to right, #84d9d2, #07cdae)', 
                                borderRadius: '12px',
                                boxShadow: '0 6px 20px rgba(7, 205, 174, 0.25)',
                                position: 'relative',
                                overflow: 'hidden'
                            }}>
                                <div style={{ position: 'absolute', top: '-30px', right: '-30px', width: '130px', height: '130px', borderRadius: '50%', background: 'rgba(255, 255, 255, 0.13)' }} />
                                <div style={{ position: 'absolute', top: '30px', right: '-60px', width: '130px', height: '130px', borderRadius: '50%', background: 'rgba(255, 255, 255, 0.13)' }} />
                                <div className="card-body p-4 position-relative" style={{ zIndex: 2 }}>
                                    <div className="d-flex justify-content-between align-items-start">
                                        <div>
                                            <div className="small font-weight-bold text-uppercase tracking-wider mb-2" style={{ fontSize: '0.8rem', opacity: 0.85 }}>Total Won</div>
                                            <h2 className="mb-2 font-weight-bold" style={{ fontSize: '1.8rem', textShadow: '0 2px 4px rgba(0,0,0,0.1)' }}>{performanceData.summary.wonCount}</h2>
                                            <div className="small mt-2" style={{ opacity: 0.8, fontSize: '0.75rem' }}>
                                                Successful conversions ({performanceData.summary.totalEnquiries ? roundPercent(performanceData.summary.wonCount, performanceData.summary.totalEnquiries) : 0}%)
                                            </div>
                                        </div>
                                        <div style={{ opacity: 0.85 }}>
                                            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><path d="M6 3h12l4 6-10 13L2 9z"/></svg>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div className="col-xl-3 col-md-4 col-sm-6">
                            <div className="card border-0 h-100 text-white shadow-sm" style={{ 
                                background: 'linear-gradient(to right, #c3a1ff, #7f39fb)', 
                                borderRadius: '12px',
                                boxShadow: '0 6px 20px rgba(127, 57, 251, 0.25)',
                                position: 'relative',
                                overflow: 'hidden'
                            }}>
                                <div style={{ position: 'absolute', top: '-30px', right: '-30px', width: '130px', height: '130px', borderRadius: '50%', background: 'rgba(255, 255, 255, 0.13)' }} />
                                <div style={{ position: 'absolute', top: '30px', right: '-60px', width: '130px', height: '130px', borderRadius: '50%', background: 'rgba(255, 255, 255, 0.13)' }} />
                                <div className="card-body p-4 position-relative" style={{ zIndex: 2 }}>
                                    <div className="d-flex justify-content-between align-items-start">
                                        <div>
                                            <div className="small font-weight-bold text-uppercase tracking-wider mb-2" style={{ fontSize: '0.8rem', opacity: 0.85 }}>Total Regretted</div>
                                            <h2 className="mb-2 font-weight-bold" style={{ fontSize: '1.8rem', textShadow: '0 2px 4px rgba(0,0,0,0.1)' }}>{performanceData.summary.regrettedCount}</h2>
                                            <div className="small mt-2" style={{ opacity: 0.8, fontSize: '0.75rem' }}>
                                                Regretted + Quote Regretted ({performanceData.summary.totalEnquiries ? roundPercent(performanceData.summary.regrettedCount, performanceData.summary.totalEnquiries) : 0}%)
                                            </div>
                                        </div>
                                        <div style={{ opacity: 0.85 }}>
                                            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div className="col-xl-3 col-md-4 col-sm-6">
                            <div className="card border-0 h-100 text-white shadow-sm" style={{ 
                                background: 'linear-gradient(to right, #64748b, #475569)', 
                                borderRadius: '12px',
                                boxShadow: '0 6px 20px rgba(100, 116, 139, 0.25)',
                                position: 'relative',
                                overflow: 'hidden'
                            }}>
                                <div style={{ position: 'absolute', top: '-30px', right: '-30px', width: '130px', height: '130px', borderRadius: '50%', background: 'rgba(255, 255, 255, 0.13)' }} />
                                <div style={{ position: 'absolute', top: '30px', right: '-60px', width: '130px', height: '130px', borderRadius: '50%', background: 'rgba(255, 255, 255, 0.13)' }} />
                                <div className="card-body p-4 position-relative" style={{ zIndex: 2 }}>
                                    <div className="d-flex justify-content-between align-items-start">
                                        <div>
                                            <div className="small font-weight-bold text-uppercase tracking-wider mb-2" style={{ fontSize: '0.8rem', opacity: 0.85 }}>Total Lost</div>
                                            <h2 className="mb-2 font-weight-bold" style={{ fontSize: '1.8rem', textShadow: '0 2px 4px rgba(0,0,0,0.1)' }}>{performanceData.summary.lostCount}</h2>
                                            <div className="small mt-2" style={{ opacity: 0.8, fontSize: '0.75rem' }}>
                                                Lost outcomes ({performanceData.summary.totalEnquiries ? roundPercent(performanceData.summary.lostCount, performanceData.summary.totalEnquiries) : 0}%)
                                            </div>
                                        </div>
                                        <div style={{ opacity: 0.85 }}>
                                            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <div className="row mb-4">
                        <div className="col-md-5">
                            <div className="input-group shadow-sm" style={{ borderRadius: '10px', overflow: 'hidden' }}>
                                <span className="input-group-text bg-white border-0 text-muted ps-3">
                                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                        <circle cx="11" cy="11" r="8" />
                                        <line x1="21" y1="21" x2="16.65" y2="16.65" />
                                    </svg>
                                </span>
                                <input 
                                    type="text" 
                                    className="form-control border-0 py-2.5" 
                                    placeholder="Search sales representatives by name or username..." 
                                    value={searchQuery}
                                    onChange={(e) => setSearchQuery(e.target.value)}
                                    style={{ fontSize: '0.92rem' }}
                                />
                                {searchQuery && (
                                    <button 
                                        className="btn btn-white border-0 text-muted pe-3" 
                                        type="button"
                                        onClick={() => setSearchQuery('')}
                                    >
                                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                            <line x1="18" y1="6" x2="6" y2="18" />
                                            <line x1="6" y1="6" x2="18" y2="18" />
                                        </svg>
                                    </button>
                                )}
                            </div>
                        </div>
                    </div>

                    <div className="card border-0 shadow-sm overflow-hidden" style={{ borderRadius: '16px' }}>
                        <div className="table-responsive">
                            <table className="table align-middle mb-0" style={{ minWidth: '900px' }}>
                                <thead style={{ backgroundColor: '#f1f5f9', borderBottom: '1px solid #e2e8f0' }}>
                                    <tr>
                                        <th className="ps-4 py-3 text-secondary font-weight-semibold" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>S.No</th>
                                        <th className="py-3 text-secondary font-weight-semibold" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>Sales Representative</th>
                                        <th className="py-3 text-secondary font-weight-semibold" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>Status</th>
                                        <th className="py-3 text-secondary font-weight-semibold text-center" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>Total Enquiries</th>
                                        <th className="py-3 text-success font-weight-semibold text-center" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>Won</th>
                                        <th className="py-3 text-danger font-weight-semibold text-center" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>Lost</th>
                                        <th className="py-3 text-warning font-weight-semibold text-center" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>Regretted</th>
                                        <th className="py-3 text-info font-weight-semibold text-center" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>Quoted</th>
                                        <th className="py-3 text-secondary font-weight-semibold text-center" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>Pending</th>
                                        <th className="py-3 text-secondary font-weight-semibold" style={{ fontSize: '0.8rem', textTransform: 'uppercase', width: '180px' }}>Win Rate</th>
                                        <th className="pe-4 py-3 text-secondary font-weight-semibold text-end" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>Details</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {filteredResults.length === 0 ? (
                                        <tr>
                                            <td colSpan="11" className="text-center py-5 text-muted">
                                                No sales representatives found matching your search.
                                            </td>
                                        </tr>
                                    ) : (
                                        filteredResults.map((rep, index) => {
                                            const isExpanded = !!expandedReps[rep.id];
                                            return (
                                                <React.Fragment key={rep.id}>
                                                    <tr style={{ 
                                                        borderBottom: isExpanded ? 'none' : '1px solid #f1f5f9',
                                                        backgroundColor: isExpanded ? '#f8fafc' : 'transparent',
                                                        transition: 'background-color 0.2s ease'
                                                    }}>
                                                        <td className="ps-4 py-3.5 text-secondary font-weight-medium">
                                                            {index + 1}
                                                        </td>
                                                        <td className="py-3.5">
                                                            <div className="d-flex flex-column">
                                                                <span className="font-weight-bold text-dark" style={{ fontSize: '0.95rem' }}>{rep.name}</span>
                                                                <span className="text-muted small" style={{ fontSize: '0.75rem' }}>@{rep.username}</span>
                                                            </div>
                                                        </td>
                                                        <td className="py-3.5">
                                                            <span className={`badge px-2 py-1.5 rounded-pill ${rep.isActive ? 'bg-success-subtle text-success' : 'bg-secondary-subtle text-secondary'}`} style={{ fontSize: '0.72rem', fontWeight: '600' }}>
                                                                {rep.isActive ? 'Active' : 'Inactive'}
                                                            </span>
                                                        </td>
                                                        <td className="py-3.5 text-center font-weight-bold text-dark">
                                                            {rep.totalEnquiries}
                                                        </td>
                                                        <td className="py-3.5 text-center font-weight-bold text-success">
                                                            {rep.wonCount}
                                                        </td>
                                                        <td className="py-3.5 text-center font-weight-bold text-danger">
                                                            {rep.lostCount}
                                                        </td>
                                                        <td className="py-3.5 text-center font-weight-bold text-warning">
                                                            {rep.regrettedCount}
                                                        </td>
                                                        <td className="py-3.5 text-center font-weight-semibold text-info">
                                                            {rep.quoteSubmittedCount}
                                                        </td>
                                                        <td className="py-3.5 text-center font-weight-semibold text-muted">
                                                            {rep.pendingCount}
                                                        </td>
                                                        <td className="py-3.5">
                                                            <div className="d-flex align-items-center gap-2">
                                                                <span className="font-weight-bold text-dark" style={{ minWidth: '40px', fontSize: '0.85rem' }}>
                                                                    {rep.winRate}%
                                                                </span>
                                                                <div className="progress flex-grow-1" style={{ height: '6px', borderRadius: '10px', backgroundColor: '#e2e8f0' }}>
                                                                    <div 
                                                                        className="progress-bar" 
                                                                        role="progressbar" 
                                                                        style={{ 
                                                                            width: `${rep.winRate}%`, 
                                                                            backgroundColor: getWinRateColor(rep.winRate),
                                                                            borderRadius: '10px' 
                                                                        }} 
                                                                        aria-valuenow={rep.winRate} 
                                                                        aria-valuemin="0" 
                                                                        aria-valuemax="100"
                                                                    />
                                                                </div>
                                                            </div>
                                                        </td>
                                                        <td className="pe-4 py-3.5 text-end">
                                                            <button 
                                                                className={`btn btn-sm rounded-circle p-2 d-inline-flex align-items-center justify-content-center border-0 shadow-none ${isExpanded ? 'bg-primary text-white' : 'bg-light text-secondary'}`}
                                                                onClick={() => toggleRow(rep.id)}
                                                                style={{ width: '32px', height: '32px', transition: 'all 0.2s ease' }}
                                                                title={isExpanded ? 'Hide Details' : 'View Details'}
                                                            >
                                                                <svg 
                                                                    width="16" 
                                                                    height="16" 
                                                                    viewBox="0 0 24 24" 
                                                                    fill="none" 
                                                                    stroke="currentColor" 
                                                                    strokeWidth="2.5"
                                                                    style={{ transform: isExpanded ? 'rotate(180deg)' : 'none', transition: 'transform 0.2s ease' }}
                                                                >
                                                                    <polyline points="6 9 12 15 18 9" />
                                                                </svg>
                                                            </button>
                                                        </td>
                                                    </tr>

                                                                                                        {isExpanded && (
                                                        <tr style={{ backgroundColor: '#f8fafc', borderBottom: '1px solid #e2e8f0' }}>
                                                            <td colSpan="11" className="px-4 pb-4 pt-1">
                                                                <div className="bg-white p-4 border shadow-sm" style={{ borderRadius: '12px' }}>
                                                                    <div className="d-flex flex-column gap-4">
                                                                        <div>
                                                                            <div className="d-flex justify-content-between align-items-center mb-3 flex-wrap gap-2">
                                                                                <h6 className="font-weight-bold text-dark mb-0 d-flex align-items-center gap-2" style={{ fontSize: '0.88rem' }}>
                                                                                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" className="text-primary">
                                                                                        <line x1="12" y1="1" x2="12" y2="23" />
                                                                                        <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
                                                                                    </svg>
                                                                                    Enquiry Valuation Summary ({rep.name})
                                                                                </h6>
                                                                                <span className="badge bg-light text-secondary border px-2.5 py-1" style={{ fontSize: '0.72rem' }}>
                                                                                    Total Enquiries: {rep.totalEnquiries}
                                                                                </span>
                                                                            </div>

                                                                            <div className="row g-2.5">
                                                                                <div className="col">
                                                                                    <div className="p-3 rounded-3 border" style={{ backgroundColor: '#eff6ff', borderColor: '#dbeafe' }}>
                                                                                        <div className="text-secondary small font-weight-medium mb-1" style={{ fontSize: '0.72rem' }}>
                                                                                            Total Quoted Value
                                                                                        </div>
                                                                                        <div className="font-weight-bold text-primary" style={{ fontSize: '1.05rem' }}>
                                                                                            {formatCurrency(rep.values?.quoted || 0)}
                                                                                        </div>
                                                                                    </div>
                                                                                </div>

                                                                                <div className="col">
                                                                                    <div className="p-3 rounded-3 border" style={{ backgroundColor: '#f5f3ff', borderColor: '#ede9fe' }}>
                                                                                        <div className="text-secondary small font-weight-medium mb-1" style={{ fontSize: '0.72rem' }}>
                                                                                            Budgetary Value
                                                                                        </div>
                                                                                        <div className="font-weight-bold" style={{ fontSize: '1.05rem', color: '#7c3aed' }}>
                                                                                            {formatCurrency(rep.values?.budgetary || 0)}
                                                                                        </div>
                                                                                    </div>
                                                                                </div>

                                                                                <div className="col">
                                                                                    <div className="p-3 rounded-3 border" style={{ backgroundColor: '#ecfdf5', borderColor: '#d1fae5' }}>
                                                                                        <div className="text-secondary small font-weight-medium mb-1" style={{ fontSize: '0.72rem' }}>
                                                                                            PO Value (Won)
                                                                                        </div>
                                                                                        <div className="font-weight-bold text-success" style={{ fontSize: '1.05rem' }}>
                                                                                            {formatCurrency(rep.values?.po || 0)}
                                                                                        </div>
                                                                                    </div>
                                                                                </div>

                                                                                <div className="col">
                                                                                    <div className="p-3 rounded-3 border" style={{ backgroundColor: '#fff1f2', borderColor: '#ffe4e6' }}>
                                                                                        <div className="text-secondary small font-weight-medium mb-1" style={{ fontSize: '0.72rem' }}>
                                                                                            Lost Value
                                                                                        </div>
                                                                                        <div className="font-weight-bold text-danger" style={{ fontSize: '1.05rem' }}>
                                                                                            {formatCurrency(rep.values?.lost || 0)}
                                                                                        </div>
                                                                                    </div>
                                                                                </div>

                                                                                <div className="col">
                                                                                    <div className="p-3 rounded-3 border" style={{ backgroundColor: '#fffbeb', borderColor: '#fef3c7' }}>
                                                                                        <div className="text-secondary small font-weight-medium mb-1" style={{ fontSize: '0.72rem' }}>
                                                                                            Open - L1 Value
                                                                                        </div>
                                                                                        <div className="font-weight-bold text-warning" style={{ fontSize: '1.05rem' }}>
                                                                                            {formatCurrency(rep.values?.openL1 || 0)}
                                                                                        </div>
                                                                                    </div>
                                                                                </div>
                                                                            </div>
                                                                        </div>

                                                                        <div>
                                                                            <div className="mb-2 d-flex align-items-center justify-content-between">
                                                                                <h6 className="font-weight-bold text-dark mb-0 d-flex align-items-center gap-2" style={{ fontSize: '0.85rem' }}>
                                                                                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" className="text-secondary">
                                                                                        <rect x="3" y="3" width="7" height="9" />
                                                                                        <rect x="14" y="3" width="7" height="5" />
                                                                                        <rect x="14" y="12" width="7" height="9" />
                                                                                        <rect x="3" y="16" width="7" height="5" />
                                                                                    </svg>
                                                                                    Overall Pipeline Status Overview
                                                                                </h6>
                                                                            </div>
                                                                            <div className="d-flex flex-wrap gap-2 p-2.5 bg-light rounded-3 border">
                                                                                {Object.entries(rep.statuses || {}).map(([statusName, statusCount]) => {
                                                                                    const percentage = rep.totalEnquiries ? Math.round((statusCount / rep.totalEnquiries) * 100) : 0;
                                                                                    return (
                                                                                        <div
                                                                                            key={statusName}
                                                                                            className="d-inline-flex align-items-center gap-1.5 px-2.5 py-1.5 rounded border bg-white shadow-xs"
                                                                                            style={{ fontSize: '0.72rem' }}
                                                                                        >
                                                                                            <span className="font-weight-medium text-secondary">{statusName}:</span>
                                                                                            <span className="font-weight-bold text-dark">{statusCount}</span>
                                                                                            <span className="text-muted" style={{ fontSize: '0.65rem' }}>({percentage}%)</span>
                                                                                        </div>
                                                                                    );
                                                                                })}
                                                                            </div>
                                                                        </div>

                                                                        <div className="pt-2 border-top">
                                                                            <div className="mb-3">
                                                                                <h6 className="font-weight-bold text-dark mb-1 d-flex align-items-center gap-2" style={{ fontSize: '0.88rem' }}>
                                                                                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" className="text-primary">
                                                                                        <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
                                                                                        <circle cx="9" cy="7" r="4" />
                                                                                        <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
                                                                                        <path d="M16 3.13a4 4 0 0 1 0 7.75" />
                                                                                    </svg>
                                                                                    RFQ Pipeline Status Distribution by Customer
                                                                                </h6>
                                                                                <p className="text-muted mb-0 small" style={{ fontSize: '0.74rem' }}>
                                                                                    Customer-level breakdown with status counts, quoted value, budgetary value, PO value, lost value, and open-L1 value.
                                                                                </p>
                                                                            </div>

                                                                            <SalesRepCustomerTable
                                                                                customers={rep.customers || []}
                                                                                formatCurrency={formatCurrency}
                                                                            />
                                                                        </div>
                                                                    </div>
                                                                </div>
                                                            </td>
                                                        </tr>
                                                    )}
                                                </React.Fragment>
                                            );
                                        })
                                    )}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </>
            )}
        </div>
    );
};

const getStatusBadgeStyle = (status) => {
    const s = (status || '').toLowerCase();
    if (s.includes('po received') || s.includes('order expected') || s === 'won') {
        return { bg: '#ecfdf5', text: '#065f46', border: '#a7f3d0' };
    }
    if (s.includes('budgetary')) {
        return { bg: '#f5f3ff', text: '#5b21b6', border: '#ddd6fe' };
    }
    if (s.includes('quote submitted') || s.includes('price finalized') || s.includes('costing received')) {
        return { bg: '#eff6ff', text: '#1e40af', border: '#bfdbfe' };
    }
    if (s.includes('pending') || s === 'new') {
        return { bg: '#fffbeb', text: '#92400e', border: '#fde68a' };
    }
    if (s.includes('lost')) {
        return { bg: '#fef2f2', text: '#991b1b', border: '#fecaca' };
    }
    return { bg: '#f1f5f9', text: '#475569', border: '#e2e8f0' };
};

const SalesRepCustomerTable = ({ customers = [], formatCurrency }) => {
    const [searchTerm, setSearchTerm] = useState('');
    const [currentPage, setCurrentPage] = useState(1);
    const pageSize = 8;

    const filteredCustomers = customers.filter(c =>
        (c.customerName || '').toLowerCase().includes(searchTerm.toLowerCase())
    );

    const totalPages = Math.max(1, Math.ceil(filteredCustomers.length / pageSize));
    const activePage = Math.min(currentPage, totalPages);
    const startIndex = (activePage - 1) * pageSize;
    const paginatedCustomers = filteredCustomers.slice(startIndex, startIndex + pageSize);

    const totals = filteredCustomers.reduce((acc, c) => {
        acc.enquiries += (c.totalEnquiries || 0);
        acc.quoted += (c.values?.quoted || 0);
        acc.budgetary += (c.values?.budgetary || 0);
        acc.po += (c.values?.po || 0);
        acc.lost += (c.values?.lost || 0);
        acc.openL1 += (c.values?.openL1 || 0);
        return acc;
    }, { enquiries: 0, quoted: 0, budgetary: 0, po: 0, lost: 0, openL1: 0 });

    return (
        <div className="d-flex flex-column gap-3">
            <div className="d-flex justify-content-between align-items-center flex-wrap gap-2">
                <div className="d-flex align-items-center gap-2">
                    <span className="font-weight-bold text-dark" style={{ fontSize: '0.86rem' }}>
                        Customer Breakdown
                    </span>
                    <span className="badge bg-secondary-subtle text-secondary rounded-pill px-2.5 py-1" style={{ fontSize: '0.72rem' }}>
                        {filteredCustomers.length} {filteredCustomers.length === 1 ? 'Customer' : 'Customers'}
                    </span>
                </div>
                <div className="d-flex align-items-center gap-2">
                    <div className="input-group input-group-sm" style={{ width: '240px' }}>
                        <span className="input-group-text bg-light border-end-0">
                            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                <circle cx="11" cy="11" r="8" />
                                <line x1="21" y1="21" x2="16.65" y2="16.65" />
                            </svg>
                        </span>
                        <input
                            type="text"
                            className="form-control bg-light border-start-0"
                            placeholder="Filter by customer..."
                            value={searchTerm}
                            onChange={(e) => {
                                setSearchTerm(e.target.value);
                                setCurrentPage(1);
                            }}
                            style={{ fontSize: '0.78rem' }}
                        />
                        {searchTerm && (
                            <button
                                className="btn btn-sm btn-light border"
                                type="button"
                                onClick={() => {
                                    setSearchTerm('');
                                    setCurrentPage(1);
                                }}
                            >
                                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                    <line x1="18" y1="6" x2="6" y2="18" />
                                    <line x1="6" y1="6" x2="18" y2="18" />
                                </svg>
                            </button>
                        )}
                    </div>
                </div>
            </div>

            <div className="table-responsive rounded-3 border" style={{ backgroundColor: '#ffffff' }}>
                <table className="table table-sm align-middle mb-0" style={{ minWidth: '980px', fontSize: '0.78rem' }}>
                    <thead style={{ backgroundColor: '#f8fafc', borderBottom: '1px solid #e2e8f0' }}>
                        <tr>
                            <th className="ps-3 py-2 text-secondary font-weight-semibold" style={{ width: '45px' }}>#</th>
                            <th className="py-2 text-secondary font-weight-semibold" style={{ minWidth: '180px' }}>Customer Name</th>
                            <th className="py-2 text-secondary font-weight-semibold text-center" style={{ width: '85px' }}>Total RFQs</th>
                            <th className="py-2 text-secondary font-weight-semibold" style={{ minWidth: '260px' }}>Status Distribution</th>
                            <th className="py-2 text-primary font-weight-semibold text-end" style={{ minWidth: '110px' }}>Quoted Value</th>
                            <th className="py-2 font-weight-semibold text-end" style={{ minWidth: '110px', color: '#7c3aed' }}>Budgetary Value</th>
                            <th className="py-2 text-success font-weight-semibold text-end" style={{ minWidth: '110px' }}>PO Value</th>
                            <th className="py-2 text-danger font-weight-semibold text-end" style={{ minWidth: '110px' }}>Lost Value</th>
                            <th className="pe-3 py-2 text-warning font-weight-semibold text-end" style={{ minWidth: '110px' }}>Open - L1 Value</th>
                        </tr>
                    </thead>
                    <tbody>
                        {paginatedCustomers.length === 0 ? (
                            <tr>
                                <td colSpan="9" className="text-center py-4 text-muted">
                                    No customer data available matching your filter.
                                </td>
                            </tr>
                        ) : (
                            paginatedCustomers.map((c, idx) => {
                                const activeStatuses = Object.entries(c.statuses || {}).filter(([_, count]) => count > 0);
                                return (
                                    <tr key={c.customerId || c.customerName || idx} style={{ borderBottom: '1px solid #f1f5f9' }}>
                                        <td className="ps-3 py-2.5 text-muted">{startIndex + idx + 1}</td>
                                        <td className="py-2.5">
                                            <div className="d-flex align-items-center gap-2">
                                                <div
                                                    className="d-flex align-items-center justify-content-center rounded-circle bg-light text-secondary"
                                                    style={{ width: '24px', height: '24px', flexShrink: 0 }}
                                                >
                                                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                                        <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
                                                        <circle cx="12" cy="7" r="4" />
                                                    </svg>
                                                </div>
                                                <span className="font-weight-semibold text-dark text-truncate" style={{ maxWidth: '200px' }} title={c.customerName}>
                                                    {c.customerName}
                                                </span>
                                            </div>
                                        </td>
                                        <td className="py-2.5 text-center font-weight-bold text-dark">
                                            <span className="badge rounded-pill bg-light text-dark border px-2 py-1">
                                                {c.totalEnquiries}
                                            </span>
                                        </td>
                                        <td className="py-2.5">
                                            <div className="d-flex flex-wrap gap-1">
                                                {activeStatuses.length === 0 ? (
                                                    <span className="text-muted small">-</span>
                                                ) : (
                                                    activeStatuses.map(([stName, stCount]) => {
                                                        const badgeStyle = getStatusBadgeStyle(stName);
                                                        return (
                                                            <span
                                                                key={stName}
                                                                className="badge rounded-pill d-inline-flex align-items-center gap-1 px-2 py-1"
                                                                style={{
                                                                    backgroundColor: badgeStyle.bg,
                                                                    color: badgeStyle.text,
                                                                    border: `1px solid ${badgeStyle.border}`,
                                                                    fontSize: '0.68rem',
                                                                    fontWeight: '600'
                                                                }}
                                                                title={`${stName}: ${stCount}`}
                                                            >
                                                                <span>{stName}:</span>
                                                                <span className="fw-bold">{stCount}</span>
                                                            </span>
                                                        );
                                                    })
                                                )}
                                            </div>
                                        </td>
                                        <td className="py-2.5 text-end font-weight-semibold text-primary">
                                            {formatCurrency(c.values?.quoted || 0)}
                                        </td>
                                        <td className="py-2.5 text-end font-weight-semibold" style={{ color: '#7c3aed' }}>
                                            {formatCurrency(c.values?.budgetary || 0)}
                                        </td>
                                        <td className="py-2.5 text-end font-weight-semibold text-success">
                                            {formatCurrency(c.values?.po || 0)}
                                        </td>
                                        <td className="py-2.5 text-end font-weight-semibold text-danger">
                                            {formatCurrency(c.values?.lost || 0)}
                                        </td>
                                        <td className="pe-3 py-2.5 text-end font-weight-semibold text-warning">
                                            {formatCurrency(c.values?.openL1 || 0)}
                                        </td>
                                    </tr>
                                );
                            })
                        )}
                    </tbody>
                    <tfoot style={{ backgroundColor: '#f1f5f9', borderTop: '2px solid #cbd5e1' }}>
                        <tr className="font-weight-bold text-dark">
                            <td colSpan="2" className="ps-3 py-2.5 text-uppercase" style={{ fontSize: '0.75rem', letterSpacing: '0.5px' }}>
                                Total ({filteredCustomers.length} Customers)
                            </td>
                            <td className="py-2.5 text-center font-weight-bold">
                                <span className="badge rounded-pill bg-dark text-white px-2 py-1">
                                    {totals.enquiries}
                                </span>
                            </td>
                            <td className="py-2.5 text-muted small">
                                Aggregated valuation across filtered customers
                            </td>
                            <td className="py-2.5 text-end font-weight-bold text-primary">
                                {formatCurrency(totals.quoted)}
                            </td>
                            <td className="py-2.5 text-end font-weight-bold" style={{ color: '#7c3aed' }}>
                                {formatCurrency(totals.budgetary)}
                            </td>
                            <td className="py-2.5 text-end font-weight-bold text-success">
                                {formatCurrency(totals.po)}
                            </td>
                            <td className="py-2.5 text-end font-weight-bold text-danger">
                                {formatCurrency(totals.lost)}
                            </td>
                            <td className="pe-3 py-2.5 text-end font-weight-bold text-warning">
                                {formatCurrency(totals.openL1)}
                            </td>
                        </tr>
                    </tfoot>
                </table>
            </div>

            {totalPages > 1 && (
                <div className="d-flex justify-content-between align-items-center pt-1 px-1">
                    <span className="text-muted small" style={{ fontSize: '0.74rem' }}>
                        Showing {startIndex + 1} to {Math.min(startIndex + pageSize, filteredCustomers.length)} of {filteredCustomers.length} customers
                    </span>
                    <div className="d-flex align-items-center gap-1">
                        <button
                            className="btn btn-sm btn-light border py-1 px-2.5 d-inline-flex align-items-center gap-1"
                            style={{ fontSize: '0.74rem' }}
                            onClick={() => setCurrentPage(prev => Math.max(1, prev - 1))}
                            disabled={activePage === 1}
                        >
                            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                <polyline points="15 18 9 12 15 6" />
                            </svg>
                            Prev
                        </button>
                        <span className="px-2 small text-secondary font-weight-medium" style={{ fontSize: '0.74rem' }}>
                            {activePage} / {totalPages}
                        </span>
                        <button
                            className="btn btn-sm btn-light border py-1 px-2.5 d-inline-flex align-items-center gap-1"
                            style={{ fontSize: '0.74rem' }}
                            onClick={() => setCurrentPage(prev => Math.min(totalPages, prev + 1))}
                            disabled={activePage === totalPages}
                        >
                            Next
                            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                <polyline points="9 18 15 12 9 6" />
                            </svg>
                        </button>
                    </div>
                </div>
            )}
        </div>
    );
};

const roundPercent = (part, total) => {
    if (!total) return 0;
    return Math.round((part / total) * 100);
};

export default SalesRepPerformance;
