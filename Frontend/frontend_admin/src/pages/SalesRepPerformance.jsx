import React, { useState, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import API from '../api/axios';
import { useToast } from '../context/ToastContext';
import { getCurrentFinancialYear } from '../utils/financialYear';
import { masterDataService } from '../services/masterDataService';
import { userService } from '../services/userService';

const calcPercent = (part, total) => {
    if (!total || !part) return 0;
    return Math.round((part / total) * 100);
};

const roundPercent = (part, total) => {
    if (!total) return 0;
    return Math.round((part / total) * 100);
};

const SalesRepPerformance = () => {
    const navigate = useNavigate();
    const { showToast } = useToast();
    const [loading, setLoading] = useState(true);
    const [searchKeyword, setSearchKeyword] = useState('');
    const [tableSearch, setTableSearch] = useState('');
    const [showFormulas, setShowFormulas] = useState(false);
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
            totalQuotedValue: 0,
            totalBudgetaryValue: 0,
            totalPoValue: 0,
            totalLostValue: 0,
            totalOpenL1Value: 0,
        },
        results: []
    });
    
    const [expandedReps, setExpandedReps] = useState({});
    const [financialYears, setFinancialYears] = useState([]);
    const [selectedFy, setSelectedFy] = useState(() => getCurrentFinancialYear());
    const [startDate, setStartDate] = useState('');
    const [endDate, setEndDate] = useState('');
    const [selectedRep, setSelectedRep] = useState('');
    const [selectedCustomer, setSelectedCustomer] = useState('');
    const [selectedSbu, setSelectedSbu] = useState('');
    const [selectedDivision, setSelectedDivision] = useState('');

    const [salesReps, setSalesReps] = useState([]);
    const [customers, setCustomers] = useState([]);
    const [sbus, setSbus] = useState([]);
    const [divisions, setDivisions] = useState([]);

    const fetchPerformanceData = async (customParams = null) => {
        try {
            setLoading(true);
            const params = {};
            const fy = customParams?.financial_year !== undefined ? customParams.financial_year : selectedFy;
            if (fy && fy !== 'all') params.financial_year = fy;

            const sDate = customParams?.start_date !== undefined ? customParams.start_date : startDate;
            if (sDate) params.start_date = sDate;

            const eDate = customParams?.end_date !== undefined ? customParams.end_date : endDate;
            if (eDate) params.end_date = eDate;

            const rep = customParams?.sales_rep !== undefined ? customParams.sales_rep : selectedRep;
            if (rep) params.sales_rep = rep;

            const cust = customParams?.customer !== undefined ? customParams.customer : selectedCustomer;
            if (cust) params.customer = cust;

            const sbu = customParams?.sbu !== undefined ? customParams.sbu : selectedSbu;
            if (sbu) params.sbu = sbu;

            const div = customParams?.division !== undefined ? customParams.division : selectedDivision;
            if (div) params.division = div;

            const search = customParams?.search !== undefined ? customParams.search : searchKeyword;
            if (search && search.trim()) params.search = search.trim();

            if (customParams?.refresh) params.refresh = 'true';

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

    const handleResetFilters = () => {
        const defaultFy = getCurrentFinancialYear();
        setSelectedFy(defaultFy);
        setStartDate('');
        setEndDate('');
        setSelectedRep('');
        setSelectedCustomer('');
        setSelectedSbu('');
        setSelectedDivision('');
        setSearchKeyword('');
        setTableSearch('');
        fetchPerformanceData({
            financial_year: defaultFy,
            start_date: '',
            end_date: '',
            sales_rep: '',
            customer: '',
            sbu: '',
            division: '',
            search: '',
        });
    };

    const activeFilterCount = useMemo(() => {
        let count = 0;
        if (selectedFy && selectedFy !== 'all') count++;
        if (startDate) count++;
        if (endDate) count++;
        if (selectedRep) count++;
        if (selectedCustomer) count++;
        if (selectedSbu) count++;
        if (selectedDivision) count++;
        if (searchKeyword.trim()) count++;
        return count;
    }, [selectedFy, startDate, endDate, selectedRep, selectedCustomer, selectedSbu, selectedDivision, searchKeyword]);

    useEffect(() => {
        const fetchLookups = async () => {
            try {
                const [fyRes, repsRes, custRes, sbuRes, divRes] = await Promise.all([
                    API.get('/financial-years/'),
                    userService.getSalesReps(),
                    masterDataService.getCustomers({ all: 'true' }),
                    masterDataService.getSBUs({ all: 'true' }),
                    masterDataService.getDivisions({ all: 'true' }),
                ]);
                if (fyRes.data?.success && fyRes.data?.data?.financial_years) {
                    setFinancialYears(fyRes.data.data.financial_years);
                }
                setSalesReps(Array.isArray(repsRes) ? repsRes : (repsRes?.results || []));
                setCustomers(Array.isArray(custRes) ? custRes : (custRes?.results || []));
                setSbus(Array.isArray(sbuRes) ? sbuRes : (sbuRes?.results || []));
                setDivisions(Array.isArray(divRes) ? divRes : (divRes?.results || []));
            } catch (err) {
                console.error('Failed to load filter lookups', err);
            }
        };
        fetchLookups();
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
        const num = Number(value);
        return new Intl.NumberFormat('en-IN', {
            style: 'currency',
            currency: 'INR',
            minimumFractionDigits: 0,
            maximumFractionDigits: 0
        }).format(Number.isFinite(num) ? num : 0);
    };

    const filteredResults = useMemo(() => {
        const query = (tableSearch || '').toLowerCase();
        return (performanceData.results || []).filter(rep => {
            return (
                (rep.name || '').toLowerCase().includes(query) ||
                (rep.username || '').toLowerCase().includes(query)
            );
        });
    }, [performanceData.results, tableSearch]);

    const getWinRateColor = (rate) => {
        if (rate >= 70) return '#10b981';
        if (rate >= 40) return '#3b82f6';
        if (rate >= 20) return '#f59e0b';
        return '#ef4444';
    };

    const summary = performanceData.summary || {};

    return (
        <div className="page-container p-4 fade-in" style={{ backgroundColor: '#f8fafc', minHeight: '100vh' }}>
            <div className="d-flex justify-content-between align-items-center mb-3 pb-2 border-bottom flex-wrap gap-3">
                <div>
                    <h2 className="font-weight-bold text-dark mb-1" style={{ letterSpacing: '-0.5px' }}>Sales Rep Performance & Valuations</h2>
                    <p className="text-muted mb-0 small">
                        Track, analyze, and inspect enquiry workflow, conversion metrics, customer distributions, and valuations.
                    </p>
                </div>
                <div className="d-flex gap-2 align-items-center flex-wrap">
                    <button 
                        type="button"
                        className={`btn btn-sm ${showFormulas ? 'btn-primary text-white' : 'btn-outline-primary bg-white'} border shadow-sm rounded-pill px-3 py-1.5 d-inline-flex align-items-center gap-2`}
                        onClick={() => setShowFormulas(!showFormulas)}
                        style={{
                            fontWeight: '600',
                            fontSize: '0.82rem'
                        }}
                        title="Toggle Valuation Calculation Formulas"
                    >
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                            <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
                            <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
                        </svg>
                        {showFormulas ? 'Hide Formulas' : 'Valuation Formulas Guide'}
                    </button>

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

            {showFormulas && (
                <div className="card border shadow-xs mb-4 rounded-3 overflow-hidden" style={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0' }}>
                    <div className="card-header bg-white py-3 px-4 border-bottom d-flex justify-content-between align-items-center flex-wrap gap-2">
                        <div className="d-flex align-items-center gap-2.5">
                            <div className="p-2 rounded bg-primary-subtle text-primary d-flex align-items-center justify-content-center">
                                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                    <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
                                    <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
                                </svg>
                            </div>
                            <div>
                                <h5 className="font-weight-bold text-dark mb-0" style={{ fontSize: '0.96rem' }}>
                                    Representative Valuation Summary — Calculation Formulas & Rules
                                </h5>
                                <p className="text-muted small mb-0" style={{ fontSize: '0.74rem' }}>
                                    Standardized logic applied across all sales representatives to compute individual valuations and performance conversion rates.
                                </p>
                            </div>
                        </div>
                        <span className="badge bg-light text-secondary border px-3 py-1.5 rounded-pill" style={{ fontSize: '0.74rem', fontWeight: '600' }}>
                            Business Logic Guide
                        </span>
                    </div>

                    <div className="card-body p-4">
                        <div className="row row-cols-1 row-cols-md-2 row-cols-xl-5 g-3">
                            <div className="col">
                                <div className="p-3 rounded-3 border h-100 d-flex flex-column justify-content-between" style={{ backgroundColor: '#f8fafc', borderTop: '3px solid #3b82f6' }}>
                                    <div>
                                        <div className="d-flex align-items-center justify-content-between mb-2">
                                            <span className="font-weight-bold text-dark" style={{ fontSize: '0.82rem' }}>Total Quoted Value</span>
                                            <span className="badge bg-primary-subtle text-primary rounded-pill" style={{ fontSize: '0.67rem' }}>Primary</span>
                                        </div>
                                        <div className="p-2 rounded bg-white border font-monospace small mb-2 text-primary font-weight-bold" style={{ fontSize: '0.75rem' }}>
                                            ∑ quote_value
                                        </div>
                                        <p className="text-secondary small mb-2" style={{ fontSize: '0.72rem', lineHeight: '1.4' }}>
                                            Total cumulative quotation amount submitted across all active RFQ enquiries assigned to the representative.
                                        </p>
                                    </div>
                                    <div className="pt-2 border-top text-muted small" style={{ fontSize: '0.68rem' }}>
                                        <strong>Condition:</strong> All assigned enquiries with submitted quote
                                    </div>
                                </div>
                            </div>

                            <div className="col">
                                <div className="p-3 rounded-3 border h-100 d-flex flex-column justify-content-between" style={{ backgroundColor: '#f8fafc', borderTop: '3px solid #8b5cf6' }}>
                                    <div>
                                        <div className="d-flex align-items-center justify-content-between mb-2">
                                            <span className="font-weight-bold text-dark" style={{ fontSize: '0.82rem' }}>Budgetary Value</span>
                                            <span className="badge rounded-pill" style={{ backgroundColor: '#f3e8ff', color: '#7c3aed', fontSize: '0.67rem' }}>Estimates</span>
                                        </div>
                                        <div className="p-2 rounded bg-white border font-monospace small mb-2 font-weight-bold" style={{ color: '#7c3aed', fontSize: '0.75rem' }}>
                                            ∑ quote_value (Budgetary)
                                        </div>
                                        <p className="text-secondary small mb-2" style={{ fontSize: '0.72rem', lineHeight: '1.4' }}>
                                            Value of preliminary bids and non-binding budgetary estimates shared with clients for feasibility planning.
                                        </p>
                                    </div>
                                    <div className="pt-2 border-top text-muted small" style={{ fontSize: '0.68rem' }}>
                                        <strong>Condition:</strong> rfq_type is 'Budget' OR status = 'Budgetary Quote'
                                    </div>
                                </div>
                            </div>

                            <div className="col">
                                <div className="p-3 rounded-3 border h-100 d-flex flex-column justify-content-between" style={{ backgroundColor: '#f8fafc', borderTop: '3px solid #10b981' }}>
                                    <div>
                                        <div className="d-flex align-items-center justify-content-between mb-2">
                                            <span className="font-weight-bold text-dark" style={{ fontSize: '0.82rem' }}>PO Value (Won)</span>
                                            <span className="badge bg-success-subtle text-success rounded-pill" style={{ fontSize: '0.67rem' }}>Revenue</span>
                                        </div>
                                        <div className="p-2 rounded bg-white border font-monospace small mb-2 text-success font-weight-bold" style={{ fontSize: '0.75rem' }}>
                                            ∑ po_value (Won)
                                        </div>
                                        <p className="text-secondary small mb-2" style={{ fontSize: '0.72rem', lineHeight: '1.4' }}>
                                            Total confirmed purchase order value received from customers for successfully won orders.
                                        </p>
                                    </div>
                                    <div className="pt-2 border-top text-muted small" style={{ fontSize: '0.68rem' }}>
                                        <strong>Condition:</strong> status = 'Won' / 'PO Received'
                                    </div>
                                </div>
                            </div>

                            <div className="col">
                                <div className="p-3 rounded-3 border h-100 d-flex flex-column justify-content-between" style={{ backgroundColor: '#f8fafc', borderTop: '3px solid #ef4444' }}>
                                    <div>
                                        <div className="d-flex align-items-center justify-content-between mb-2">
                                            <span className="font-weight-bold text-dark" style={{ fontSize: '0.82rem' }}>Lost Value</span>
                                            <span className="badge bg-danger-subtle text-danger rounded-pill" style={{ fontSize: '0.67rem' }}>Lost Deals</span>
                                        </div>
                                        <div className="p-2 rounded bg-white border font-monospace small mb-2 text-danger font-weight-bold" style={{ fontSize: '0.75rem' }}>
                                            ∑ lost_value (Lost)
                                        </div>
                                        <p className="text-secondary small mb-2" style={{ fontSize: '0.72rem', lineHeight: '1.4' }}>
                                            Quoted value of RFQs that were lost to competitors, dropped, or cancelled during negotiation.
                                        </p>
                                    </div>
                                    <div className="pt-2 border-top text-muted small" style={{ fontSize: '0.68rem' }}>
                                        <strong>Condition:</strong> status = 'Lost'
                                    </div>
                                </div>
                            </div>

                            <div className="col">
                                <div className="p-3 rounded-3 border h-100 d-flex flex-column justify-content-between" style={{ backgroundColor: '#f8fafc', borderTop: '3px solid #f59e0b' }}>
                                    <div>
                                        <div className="d-flex align-items-center justify-content-between mb-2">
                                            <span className="font-weight-bold text-dark" style={{ fontSize: '0.82rem' }}>Open - L1 Value</span>
                                            <span className="badge bg-warning-subtle text-warning rounded-pill" style={{ fontSize: '0.67rem' }}>Pipeline</span>
                                        </div>
                                        <div className="p-2 rounded bg-white border font-monospace small mb-2 text-warning font-weight-bold" style={{ fontSize: '0.75rem' }}>
                                            ∑ open_l1_value
                                        </div>
                                        <p className="text-secondary small mb-2" style={{ fontSize: '0.72rem', lineHeight: '1.4' }}>
                                            Opportunities evaluated as Lowest Compliant Bidder (L1), currently awaiting final client PO.
                                        </p>
                                    </div>
                                    <div className="pt-2 border-top text-muted small" style={{ fontSize: '0.68rem' }}>
                                        <strong>Condition:</strong> status = 'Open - L1'
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div className="mt-3 pt-3 border-top d-flex justify-content-between align-items-center flex-wrap gap-2 text-muted small" style={{ fontSize: '0.74rem' }}>
                            <div className="d-flex align-items-center gap-2">
                                <span className="badge bg-dark text-white rounded-pill px-2.5 py-1">Win Rate Formula</span>
                                <span>Win Rate (%) = [Won Count / (Won Count + Lost Count + Regretted Count)] × 100</span>
                            </div>
                            <div className="text-secondary">
                                Note: Customer-level breakdown below uses the exact same formula rules grouped per customer account.
                            </div>
                        </div>
                    </div>
                </div>
            )}

            <div className="card border-0 mb-4 shadow-sm" style={{ borderRadius: '14px', backgroundColor: '#ffffff' }}>
                <div className="p-3 px-4 border-bottom d-flex justify-content-between align-items-center flex-wrap gap-2" style={{ backgroundColor: '#ffffff' }}>
                    <div className="d-flex align-items-center gap-2">
                        <div className="p-1.5 rounded bg-primary-subtle text-primary d-flex align-items-center justify-content-center">
                            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3" />
                            </svg>
                        </div>
                        <span className="font-weight-bold text-dark" style={{ fontSize: '0.92rem' }}>
                            Global Performance & Valuation Filters
                        </span>
                        {activeFilterCount > 0 && (
                            <span className="badge rounded-pill bg-primary-subtle text-primary" style={{ fontSize: '0.72rem', fontWeight: '600' }}>
                                {activeFilterCount} active filter{activeFilterCount > 1 ? 's' : ''}
                            </span>
                        )}
                    </div>
                    <div className="d-flex align-items-center gap-2">
                        <button
                            type="button"
                            className="btn btn-sm btn-outline-secondary rounded-pill px-3 py-1 font-weight-semibold"
                            onClick={handleResetFilters}
                            disabled={loading}
                            style={{ fontSize: '0.8rem' }}
                        >
                            Reset Filters
                        </button>
                        <button
                            type="button"
                            className="btn btn-sm text-white rounded-pill px-3 py-1 font-weight-semibold d-inline-flex align-items-center gap-1.5"
                            onClick={() => fetchPerformanceData()}
                            disabled={loading}
                            style={{
                                background: 'linear-gradient(to right, #da8cff, #9a55ff)',
                                fontSize: '0.8rem',
                                border: 'none'
                            }}
                        >
                            {loading ? (
                                <span className="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>
                            ) : (
                                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                    <polyline points="20 6 9 17 4 12" />
                                </svg>
                            )}
                            Apply Filters
                        </button>
                    </div>
                </div>

                <div className="p-4" style={{ backgroundColor: '#fafbfc' }}>
                    <div className="row g-3">
                        <div className="col-xl-3 col-md-4 col-sm-6">
                            <label className="form-label mb-1" style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                                Financial Year
                            </label>
                            <select
                                className="form-select form-select-sm"
                                value={selectedFy}
                                onChange={(e) => setSelectedFy(e.target.value)}
                                style={{ borderRadius: '8px', border: '1.5px solid #e2e8f0', fontSize: '0.85rem' }}
                            >
                                <option value="all">All Financial Years</option>
                                {financialYears.map((fy) => (
                                    <option key={fy.code} value={fy.code}>
                                        {fy.label}
                                    </option>
                                ))}
                            </select>
                        </div>

                        <div className="col-xl-3 col-md-4 col-sm-6">
                            <label className="form-label mb-1" style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                                RFQ Date From
                            </label>
                            <input
                                type="date"
                                className="form-control form-control-sm"
                                value={startDate}
                                onChange={(e) => setStartDate(e.target.value)}
                                style={{ borderRadius: '8px', border: '1.5px solid #e2e8f0', fontSize: '0.85rem' }}
                            />
                        </div>

                        <div className="col-xl-3 col-md-4 col-sm-6">
                            <label className="form-label mb-1" style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                                RFQ Date To
                            </label>
                            <input
                                type="date"
                                className="form-control form-control-sm"
                                value={endDate}
                                onChange={(e) => setEndDate(e.target.value)}
                                style={{ borderRadius: '8px', border: '1.5px solid #e2e8f0', fontSize: '0.85rem' }}
                            />
                        </div>

                        <div className="col-xl-3 col-md-4 col-sm-6">
                            <label className="form-label mb-1" style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                                Sales Representative
                            </label>
                            <select
                                className="form-select form-select-sm"
                                value={selectedRep}
                                onChange={(e) => setSelectedRep(e.target.value)}
                                style={{ borderRadius: '8px', border: '1.5px solid #e2e8f0', fontSize: '0.85rem' }}
                            >
                                <option value="">All Sales Representatives</option>
                                {salesReps.map((r) => (
                                    <option key={r.id} value={r.id}>
                                        {r.name || r.username}
                                    </option>
                                ))}
                            </select>
                        </div>

                        <div className="col-xl-3 col-md-4 col-sm-6">
                            <label className="form-label mb-1" style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                                Customer
                            </label>
                            <select
                                className="form-select form-select-sm"
                                value={selectedCustomer}
                                onChange={(e) => setSelectedCustomer(e.target.value)}
                                style={{ borderRadius: '8px', border: '1.5px solid #e2e8f0', fontSize: '0.85rem' }}
                            >
                                <option value="">All Customers</option>
                                {customers.map((c) => (
                                    <option key={c.id} value={c.id}>
                                        {c.name}
                                    </option>
                                ))}
                            </select>
                        </div>

                        <div className="col-xl-3 col-md-4 col-sm-6">
                            <label className="form-label mb-1" style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                                SBU
                            </label>
                            <select
                                className="form-select form-select-sm"
                                value={selectedSbu}
                                onChange={(e) => setSelectedSbu(e.target.value)}
                                style={{ borderRadius: '8px', border: '1.5px solid #e2e8f0', fontSize: '0.85rem' }}
                            >
                                <option value="">All SBUs</option>
                                {sbus.map((s) => (
                                    <option key={s.id} value={s.id}>
                                        {s.name}
                                    </option>
                                ))}
                            </select>
                        </div>

                        <div className="col-xl-3 col-md-4 col-sm-6">
                            <label className="form-label mb-1" style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                                Division
                            </label>
                            <select
                                className="form-select form-select-sm"
                                value={selectedDivision}
                                onChange={(e) => setSelectedDivision(e.target.value)}
                                style={{ borderRadius: '8px', border: '1.5px solid #e2e8f0', fontSize: '0.85rem' }}
                            >
                                <option value="">All Divisions</option>
                                {divisions.map((d) => (
                                    <option key={d.id} value={d.id}>
                                        {d.name}
                                    </option>
                                ))}
                            </select>
                        </div>

                        <div className="col-xl-3 col-md-4 col-sm-6">
                            <label className="form-label mb-1" style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                                Global Keyword Search
                            </label>
                            <div className="position-relative">
                                <input
                                    type="text"
                                    className="form-control form-control-sm"
                                    value={searchKeyword}
                                    onChange={(e) => setSearchKeyword(e.target.value)}
                                    onKeyDown={(e) => {
                                        if (e.key === 'Enter') {
                                            fetchPerformanceData();
                                        }
                                    }}
                                    placeholder="Search rep, customer, project..."
                                    style={{ borderRadius: '8px', border: '1.5px solid #e2e8f0', fontSize: '0.85rem', paddingRight: searchKeyword ? '30px' : '10px' }}
                                />
                                {searchKeyword && (
                                    <button
                                        type="button"
                                        className="btn btn-sm position-absolute top-50 translate-middle-y end-0 border-0 text-muted p-1 me-1"
                                        onClick={() => {
                                            setSearchKeyword('');
                                            fetchPerformanceData({ search: '' });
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
                </div>
            </div>

            <div className="card border shadow-sm mb-4 rounded-3 overflow-hidden" style={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0' }}>
                <div className="card-header bg-white py-3 px-4 border-bottom d-flex justify-content-between align-items-center flex-wrap gap-2">
                    <div className="d-flex align-items-center gap-2.5">
                        <div className="p-2 rounded bg-success-subtle text-success d-flex align-items-center justify-content-center">
                            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                <line x1="12" y1="1" x2="12" y2="23" />
                                <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
                            </svg>
                        </div>
                        <div>
                            <h5 className="font-weight-bold text-dark mb-0" style={{ fontSize: '1rem', letterSpacing: '-0.3px' }}>
                                Representative Valuation Summary (Portfolio Total)
                            </h5>
                            <p className="text-muted small mb-0" style={{ fontSize: '0.74rem' }}>
                                Cumulative financial pipeline and performance valuations across all {performanceData.results.length} active sales representatives.
                            </p>
                        </div>
                    </div>
                    <div className="d-flex align-items-center gap-2">
                        <span className="badge bg-light text-secondary border px-3 py-1.5 rounded-pill" style={{ fontSize: '0.74rem' }}>
                            Period: {selectedFy === 'all' ? 'All Financial Years' : selectedFy}
                        </span>
                    </div>
                </div>

                <div className="card-body p-4">
                    <div className="row row-cols-1 row-cols-sm-2 row-cols-lg-5 g-3 mb-3">
                        <div className="col">
                            <div className="p-3 rounded-3 border h-100 position-relative shadow-2xs" style={{ backgroundColor: '#f8fafc', borderLeft: '4px solid #3b82f6', borderColor: '#e2e8f0' }}>
                                <div className="d-flex align-items-center justify-content-between mb-1.5">
                                    <span className="text-secondary small font-weight-bold text-uppercase" style={{ fontSize: '0.7rem', letterSpacing: '0.5px' }}>
                                        Total Quoted Value
                                    </span>
                                    <span className="badge bg-primary-subtle text-primary rounded-pill" style={{ fontSize: '0.65rem' }}>
                                        100% Pipeline
                                    </span>
                                </div>
                                <div className="font-weight-bold text-primary mb-1" style={{ fontSize: '1.25rem', letterSpacing: '-0.5px' }}>
                                    {formatCurrency(summary.totalQuotedValue || 0)}
                                </div>
                                <div className="text-muted small" style={{ fontSize: '0.7rem' }}>
                                    ∑ quote_value across all RFQs
                                </div>
                            </div>
                        </div>

                        <div className="col">
                            <div className="p-3 rounded-3 border h-100 position-relative shadow-2xs" style={{ backgroundColor: '#f8fafc', borderLeft: '4px solid #8b5cf6', borderColor: '#e2e8f0' }}>
                                <div className="d-flex align-items-center justify-content-between mb-1.5">
                                    <span className="text-secondary small font-weight-bold text-uppercase" style={{ fontSize: '0.7rem', letterSpacing: '0.5px' }}>
                                        Budgetary Value
                                    </span>
                                    <span className="badge rounded-pill" style={{ backgroundColor: '#f3e8ff', color: '#7c3aed', fontSize: '0.65rem' }}>
                                        {calcPercent(summary.totalBudgetaryValue, summary.totalQuotedValue)}% of Quoted
                                    </span>
                                </div>
                                <div className="font-weight-bold mb-1" style={{ fontSize: '1.25rem', color: '#7c3aed', letterSpacing: '-0.5px' }}>
                                    {formatCurrency(summary.totalBudgetaryValue || 0)}
                                </div>
                                <div className="text-muted small" style={{ fontSize: '0.7rem' }}>
                                    Budgetary estimates & bids
                                </div>
                            </div>
                        </div>

                        <div className="col">
                            <div className="p-3 rounded-3 border h-100 position-relative shadow-2xs" style={{ backgroundColor: '#f8fafc', borderLeft: '4px solid #10b981', borderColor: '#e2e8f0' }}>
                                <div className="d-flex align-items-center justify-content-between mb-1.5">
                                    <span className="text-secondary small font-weight-bold text-uppercase" style={{ fontSize: '0.7rem', letterSpacing: '0.5px' }}>
                                        PO Value (Won)
                                    </span>
                                    <span className="badge bg-success-subtle text-success rounded-pill" style={{ fontSize: '0.65rem' }}>
                                        {calcPercent(summary.totalPoValue, summary.totalQuotedValue)}% Win Revenue
                                    </span>
                                </div>
                                <div className="font-weight-bold text-success mb-1" style={{ fontSize: '1.25rem', letterSpacing: '-0.5px' }}>
                                    {formatCurrency(summary.totalPoValue || 0)}
                                </div>
                                <div className="text-muted small" style={{ fontSize: '0.7rem' }}>
                                    Confirmed customer POs received
                                </div>
                            </div>
                        </div>

                        <div className="col">
                            <div className="p-3 rounded-3 border h-100 position-relative shadow-2xs" style={{ backgroundColor: '#f8fafc', borderLeft: '4px solid #ef4444', borderColor: '#e2e8f0' }}>
                                <div className="d-flex align-items-center justify-content-between mb-1.5">
                                    <span className="text-secondary small font-weight-bold text-uppercase" style={{ fontSize: '0.7rem', letterSpacing: '0.5px' }}>
                                        Lost Value
                                    </span>
                                    <span className="badge bg-danger-subtle text-danger rounded-pill" style={{ fontSize: '0.65rem' }}>
                                        {calcPercent(summary.totalLostValue, summary.totalQuotedValue)}% Lost
                                    </span>
                                </div>
                                <div className="font-weight-bold text-danger mb-1" style={{ fontSize: '1.25rem', letterSpacing: '-0.5px' }}>
                                    {formatCurrency(summary.totalLostValue || 0)}
                                </div>
                                <div className="text-muted small" style={{ fontSize: '0.7rem' }}>
                                    Quotations lost to competitors
                                </div>
                            </div>
                        </div>

                        <div className="col">
                            <div className="p-3 rounded-3 border h-100 position-relative shadow-2xs" style={{ backgroundColor: '#f8fafc', borderLeft: '4px solid #f59e0b', borderColor: '#e2e8f0' }}>
                                <div className="d-flex align-items-center justify-content-between mb-1.5">
                                    <span className="text-secondary small font-weight-bold text-uppercase" style={{ fontSize: '0.7rem', letterSpacing: '0.5px' }}>
                                        Open - L1 Value
                                    </span>
                                    <span className="badge bg-warning-subtle text-warning rounded-pill" style={{ fontSize: '0.65rem' }}>
                                        {calcPercent(summary.totalOpenL1Value, summary.totalQuotedValue)}% Active L1
                                    </span>
                                </div>
                                <div className="font-weight-bold text-warning mb-1" style={{ fontSize: '1.25rem', letterSpacing: '-0.5px' }}>
                                    {formatCurrency(summary.totalOpenL1Value || 0)}
                                </div>
                                <div className="text-muted small" style={{ fontSize: '0.7rem' }}>
                                    Lowest bidder awaiting formal PO
                                </div>
                            </div>
                        </div>
                    </div>

                    <div className="pt-2">
                        <div className="d-flex justify-content-between align-items-center mb-1 text-muted small" style={{ fontSize: '0.72rem' }}>
                            <span>Portfolio Conversion Ratio: Won ({calcPercent(summary.totalPoValue, summary.totalQuotedValue)}%) vs Open L1 ({calcPercent(summary.totalOpenL1Value, summary.totalQuotedValue)}%) vs Lost ({calcPercent(summary.totalLostValue, summary.totalQuotedValue)}%)</span>
                            <span>Total Quoted Pipeline: <strong>{formatCurrency(summary.totalQuotedValue || 0)}</strong></span>
                        </div>
                        <div className="progress" style={{ height: '8px', borderRadius: '10px', backgroundColor: '#e2e8f0' }}>
                            <div
                                className="progress-bar bg-success"
                                role="progressbar"
                                style={{ width: `${calcPercent(summary.totalPoValue, summary.totalQuotedValue)}%` }}
                                title={`Won: ${formatCurrency(summary.totalPoValue || 0)}`}
                            />
                            <div
                                className="progress-bar bg-warning"
                                role="progressbar"
                                style={{ width: `${calcPercent(summary.totalOpenL1Value, summary.totalQuotedValue)}%` }}
                                title={`Open L1: ${formatCurrency(summary.totalOpenL1Value || 0)}`}
                            />
                            <div
                                className="progress-bar bg-danger"
                                role="progressbar"
                                style={{ width: `${calcPercent(summary.totalLostValue, summary.totalQuotedValue)}%` }}
                                title={`Lost: ${formatCurrency(summary.totalLostValue || 0)}`}
                            />
                        </div>
                    </div>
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
                                            <h2 className="mb-2 font-weight-bold" style={{ fontSize: '1.8rem', textShadow: '0 2px 4px rgba(0,0,0,0.1)' }}>{summary.totalEnquiries}</h2>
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
                                            <h2 className="mb-2 font-weight-bold" style={{ fontSize: '1.8rem', textShadow: '0 2px 4px rgba(0,0,0,0.1)' }}>{summary.wonCount}</h2>
                                            <div className="small mt-2" style={{ opacity: 0.8, fontSize: '0.75rem' }}>
                                                Successful conversions ({summary.totalEnquiries ? roundPercent(summary.wonCount, summary.totalEnquiries) : 0}%)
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
                                            <h2 className="mb-2 font-weight-bold" style={{ fontSize: '1.8rem', textShadow: '0 2px 4px rgba(0,0,0,0.1)' }}>{summary.regrettedCount}</h2>
                                            <div className="small mt-2" style={{ opacity: 0.8, fontSize: '0.75rem' }}>
                                                Regretted + Quote Regretted ({summary.totalEnquiries ? roundPercent(summary.regrettedCount, summary.totalEnquiries) : 0}%)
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
                                            <h2 className="mb-2 font-weight-bold" style={{ fontSize: '1.8rem', textShadow: '0 2px 4px rgba(0,0,0,0.1)' }}>{summary.lostCount}</h2>
                                            <div className="small mt-2" style={{ opacity: 0.8, fontSize: '0.75rem' }}>
                                                Lost outcomes ({summary.totalEnquiries ? roundPercent(summary.lostCount, summary.totalEnquiries) : 0}%)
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
                                    placeholder="Quick filter table rows by sales representative..." 
                                    value={tableSearch}
                                    onChange={(e) => setTableSearch(e.target.value)}
                                    style={{ fontSize: '0.92rem' }}
                                />
                                {tableSearch && (
                                    <button 
                                        className="btn btn-white border-0 text-muted pe-3" 
                                        type="button"
                                        onClick={() => setTableSearch('')}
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
                            <table className="table align-middle mb-0" style={{ minWidth: '1050px' }}>
                                <thead style={{ backgroundColor: '#f1f5f9', borderBottom: '1px solid #e2e8f0' }}>
                                    <tr>
                                        <th className="ps-4 py-3 text-secondary font-weight-semibold" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>S.No</th>
                                        <th className="py-3 text-secondary font-weight-semibold" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>Sales Representative</th>
                                        <th className="py-3 text-secondary font-weight-semibold text-center" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>Total RFQs</th>
                                        <th className="py-3 text-primary font-weight-semibold text-end" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>Quoted Value</th>
                                        <th className="py-3 text-success font-weight-semibold text-end" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>PO Won Value</th>
                                        <th className="py-3 text-warning font-weight-semibold text-end" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>Open L1 Value</th>
                                        <th className="py-3 text-secondary font-weight-semibold" style={{ fontSize: '0.8rem', textTransform: 'uppercase', width: '150px' }}>Win Rate</th>
                                        <th className="py-3 text-secondary font-weight-semibold text-center" style={{ fontSize: '0.8rem', textTransform: 'uppercase' }}>Outcomes</th>
                                        <th className="pe-4 py-3 text-secondary font-weight-semibold text-end" style={{ fontSize: '0.8rem', textTransform: 'uppercase', minWidth: '220px' }}>Customer & Valuation Actions</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {filteredResults.length === 0 ? (
                                        <tr>
                                            <td colSpan="9" className="text-center py-5 text-muted">
                                                No sales representatives found matching your search.
                                            </td>
                                        </tr>
                                    ) : (
                                        filteredResults.map((rep, index) => {
                                            const isExpanded = !!expandedReps[rep.id];
                                            const customerCount = rep.customers?.length || 0;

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
                                                            <div className="d-flex align-items-center gap-2.5">
                                                                <div
                                                                    className="d-flex align-items-center justify-content-center rounded-circle bg-primary-subtle text-primary font-weight-bold"
                                                                    style={{ width: '36px', height: '36px', fontSize: '0.9rem', flexShrink: 0 }}
                                                                >
                                                                    {rep.name ? rep.name.charAt(0).toUpperCase() : 'U'}
                                                                </div>
                                                                <div className="d-flex flex-column">
                                                                    <div className="d-flex align-items-center gap-1.5">
                                                                        <span className="font-weight-bold text-dark" style={{ fontSize: '0.93rem' }}>{rep.name}</span>
                                                                        <span className={`badge rounded-pill ${rep.isActive ? 'bg-success-subtle text-success' : 'bg-secondary-subtle text-secondary'}`} style={{ fontSize: '0.65rem' }}>
                                                                            {rep.isActive ? 'Active' : 'Inactive'}
                                                                        </span>
                                                                    </div>
                                                                    <span className="text-muted small" style={{ fontSize: '0.73rem' }}>@{rep.username}</span>
                                                                </div>
                                                            </div>
                                                        </td>
                                                        <td className="py-3.5 text-center font-weight-bold text-dark">
                                                            <span className="badge rounded-pill bg-light text-dark border px-2.5 py-1" style={{ fontSize: '0.78rem' }}>
                                                                {rep.totalEnquiries}
                                                            </span>
                                                        </td>
                                                        <td className="py-3.5 text-end font-weight-bold text-primary" style={{ fontSize: '0.92rem' }}>
                                                            {formatCurrency(rep.values?.quoted || 0)}
                                                        </td>
                                                        <td className="py-3.5 text-end font-weight-bold text-success" style={{ fontSize: '0.92rem' }}>
                                                            {formatCurrency(rep.values?.po || 0)}
                                                        </td>
                                                        <td className="py-3.5 text-end font-weight-bold text-warning" style={{ fontSize: '0.92rem' }}>
                                                            {formatCurrency(rep.values?.openL1 || 0)}
                                                        </td>
                                                        <td className="py-3.5">
                                                            <div className="d-flex align-items-center gap-2">
                                                                <span className="font-weight-bold text-dark" style={{ minWidth: '40px', fontSize: '0.84rem' }}>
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
                                                        <td className="py-3.5 text-center">
                                                            <div className="d-inline-flex align-items-center gap-1">
                                                                <span className="badge bg-success-subtle text-success px-2 py-1 rounded" title="Won Orders">
                                                                    W: {rep.wonCount}
                                                                </span>
                                                                <span className="badge bg-danger-subtle text-danger px-2 py-1 rounded" title="Lost Deals">
                                                                    L: {rep.lostCount}
                                                                </span>
                                                                <span className="badge bg-warning-subtle text-warning px-2 py-1 rounded" title="Regretted">
                                                                    R: {rep.regrettedCount}
                                                                </span>
                                                            </div>
                                                        </td>
                                                        <td className="pe-4 py-3.5 text-end">
                                                            <div className="d-flex align-items-center justify-content-end gap-2">
                                                                <button
                                                                    type="button"
                                                                    className={`btn btn-sm ${isExpanded ? 'btn-primary text-white shadow-xs' : 'btn-outline-primary'} rounded-pill px-3 py-1.5 d-inline-flex align-items-center gap-1.5`}
                                                                    onClick={() => toggleRow(rep.id)}
                                                                    title="View enquiries grouped by customer for this sales rep"
                                                                    style={{ fontSize: '0.78rem', fontWeight: '600', transition: 'all 0.2s ease', whiteSpace: 'nowrap' }}
                                                                >
                                                                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                                                        <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
                                                                        <circle cx="9" cy="7" r="4" />
                                                                        <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
                                                                        <path d="M16 3.13a4 4 0 0 1 0 7.75" />
                                                                    </svg>
                                                                    <span>Group by Customer</span>
                                                                    <span className={`badge rounded-pill ${isExpanded ? 'bg-white text-primary' : 'bg-primary text-white'}`} style={{ fontSize: '0.68rem', padding: '0.2rem 0.45rem' }}>
                                                                        {customerCount}
                                                                    </span>
                                                                </button>

                                                                <button 
                                                                    className={`btn btn-sm rounded-circle p-2 d-inline-flex align-items-center justify-content-center border-0 shadow-none ${isExpanded ? 'bg-primary text-white' : 'bg-light text-secondary'}`}
                                                                    onClick={() => toggleRow(rep.id)}
                                                                    style={{ width: '32px', height: '32px', transition: 'all 0.2s ease' }}
                                                                    title={isExpanded ? 'Hide Customer Details' : 'View Customer Breakdown'}
                                                                >
                                                                    <svg 
                                                                        width="15" 
                                                                        height="15" 
                                                                        viewBox="0 0 24 24" 
                                                                        fill="none" 
                                                                        stroke="currentColor" 
                                                                        strokeWidth="2.5"
                                                                        style={{ transform: isExpanded ? 'rotate(180deg)' : 'none', transition: 'transform 0.2s ease' }}
                                                                    >
                                                                        <polyline points="6 9 12 15 18 9" />
                                                                    </svg>
                                                                </button>
                                                            </div>
                                                        </td>
                                                    </tr>

                                                    {isExpanded && (
                                                        <tr style={{ backgroundColor: '#f8fafc', borderBottom: '1px solid #e2e8f0' }}>
                                                            <td colSpan="9" className="px-4 pb-4 pt-1">
                                                                <div className="bg-white p-4 border shadow-sm" style={{ borderRadius: '12px' }}>
                                                                    <div className="mb-4 p-3.5 rounded-3 border" style={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0' }}>
                                                                        <div className="d-flex justify-content-between align-items-center mb-3 flex-wrap gap-2">
                                                                            <div className="d-flex align-items-center gap-2">
                                                                                <div className="p-1.5 rounded bg-primary-subtle text-primary d-flex align-items-center justify-content-center">
                                                                                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                                                                        <line x1="12" y1="1" x2="12" y2="23" />
                                                                                        <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
                                                                                    </svg>
                                                                                </div>
                                                                                <div>
                                                                                    <h6 className="font-weight-bold text-dark mb-0" style={{ fontSize: '0.92rem' }}>
                                                                                        Representative Valuation Summary ({rep.name})
                                                                                    </h6>
                                                                                    <span className="text-muted small" style={{ fontSize: '0.73rem' }}>
                                                                                        Overall financial pipeline and outcome valuations for all enquiries managed by {rep.name}
                                                                                    </span>
                                                                                </div>
                                                                            </div>
                                                                            <div className="d-flex align-items-center gap-2">
                                                                                <span className="badge bg-light text-secondary border px-2.5 py-1" style={{ fontSize: '0.72rem' }}>
                                                                                    Total Enquiries: <strong className="text-dark">{rep.totalEnquiries}</strong>
                                                                                </span>
                                                                                <span className="badge bg-light text-secondary border px-2.5 py-1" style={{ fontSize: '0.72rem' }}>
                                                                                    Accounts: <strong className="text-dark">{customerCount} Customers</strong>
                                                                                </span>
                                                                            </div>
                                                                        </div>

                                                                        <div className="row row-cols-1 row-cols-sm-2 row-cols-lg-5 g-2.5 mb-3">
                                                                            <div className="col">
                                                                                <div className="p-3 rounded-3 border h-100 position-relative" style={{ backgroundColor: '#f8fafc', borderLeft: '4px solid #3b82f6', borderColor: '#e2e8f0' }}>
                                                                                    <div className="d-flex align-items-center justify-content-between mb-1.5">
                                                                                        <span className="text-secondary small font-weight-semibold text-uppercase" style={{ fontSize: '0.69rem', letterSpacing: '0.5px' }}>
                                                                                            Total Quoted Value
                                                                                        </span>
                                                                                        <span className="badge bg-primary-subtle text-primary rounded-pill" style={{ fontSize: '0.65rem' }}>
                                                                                            100% Pipeline
                                                                                        </span>
                                                                                    </div>
                                                                                    <div className="font-weight-bold text-primary mb-1" style={{ fontSize: '1.18rem', letterSpacing: '-0.3px' }}>
                                                                                        {formatCurrency(rep.values?.quoted || 0)}
                                                                                    </div>
                                                                                    <div className="text-muted small" style={{ fontSize: '0.7rem' }}>
                                                                                        ∑ quote_value across all RFQs
                                                                                    </div>
                                                                                </div>
                                                                            </div>

                                                                            <div className="col">
                                                                                <div className="p-3 rounded-3 border h-100 position-relative" style={{ backgroundColor: '#f8fafc', borderLeft: '4px solid #8b5cf6', borderColor: '#e2e8f0' }}>
                                                                                    <div className="d-flex align-items-center justify-content-between mb-1.5">
                                                                                        <span className="text-secondary small font-weight-semibold text-uppercase" style={{ fontSize: '0.69rem', letterSpacing: '0.5px' }}>
                                                                                            Budgetary Value
                                                                                        </span>
                                                                                        <span className="badge rounded-pill" style={{ backgroundColor: '#f3e8ff', color: '#7c3aed', fontSize: '0.65rem' }}>
                                                                                            {calcPercent(rep.values?.budgetary, rep.values?.quoted)}% of Quoted
                                                                                        </span>
                                                                                    </div>
                                                                                    <div className="font-weight-bold mb-1" style={{ fontSize: '1.18rem', color: '#7c3aed', letterSpacing: '-0.3px' }}>
                                                                                        {formatCurrency(rep.values?.budgetary || 0)}
                                                                                    </div>
                                                                                    <div className="text-muted small" style={{ fontSize: '0.7rem' }}>
                                                                                        Budgetary quotes & estimates
                                                                                    </div>
                                                                                </div>
                                                                            </div>

                                                                            <div className="col">
                                                                                <div className="p-3 rounded-3 border h-100 position-relative" style={{ backgroundColor: '#f8fafc', borderLeft: '4px solid #10b981', borderColor: '#e2e8f0' }}>
                                                                                    <div className="d-flex align-items-center justify-content-between mb-1.5">
                                                                                        <span className="text-secondary small font-weight-semibold text-uppercase" style={{ fontSize: '0.69rem', letterSpacing: '0.5px' }}>
                                                                                            PO Value (Won)
                                                                                        </span>
                                                                                        <span className="badge bg-success-subtle text-success rounded-pill" style={{ fontSize: '0.65rem' }}>
                                                                                            {calcPercent(rep.values?.po, rep.values?.quoted)}% Conversion
                                                                                        </span>
                                                                                    </div>
                                                                                    <div className="font-weight-bold text-success mb-1" style={{ fontSize: '1.18rem', letterSpacing: '-0.3px' }}>
                                                                                        {formatCurrency(rep.values?.po || 0)}
                                                                                    </div>
                                                                                    <div className="text-muted small" style={{ fontSize: '0.7rem' }}>
                                                                                        ∑ po_value of Won orders
                                                                                    </div>
                                                                                </div>
                                                                            </div>

                                                                            <div className="col">
                                                                                <div className="p-3 rounded-3 border h-100 position-relative" style={{ backgroundColor: '#f8fafc', borderLeft: '4px solid #ef4444', borderColor: '#e2e8f0' }}>
                                                                                    <div className="d-flex align-items-center justify-content-between mb-1.5">
                                                                                        <span className="text-secondary small font-weight-semibold text-uppercase" style={{ fontSize: '0.69rem', letterSpacing: '0.5px' }}>
                                                                                            Lost Value
                                                                                        </span>
                                                                                        <span className="badge bg-danger-subtle text-danger rounded-pill" style={{ fontSize: '0.65rem' }}>
                                                                                            {calcPercent(rep.values?.lost, rep.values?.quoted)}% of Quoted
                                                                                        </span>
                                                                                    </div>
                                                                                    <div className="font-weight-bold text-danger mb-1" style={{ fontSize: '1.18rem', letterSpacing: '-0.3px' }}>
                                                                                        {formatCurrency(rep.values?.lost || 0)}
                                                                                    </div>
                                                                                    <div className="text-muted small" style={{ fontSize: '0.7rem' }}>
                                                                                        ∑ lost_value of Lost RFQs
                                                                                    </div>
                                                                                </div>
                                                                            </div>

                                                                            <div className="col">
                                                                                <div className="p-3 rounded-3 border h-100 position-relative" style={{ backgroundColor: '#f8fafc', borderLeft: '4px solid #f59e0b', borderColor: '#e2e8f0' }}>
                                                                                    <div className="d-flex align-items-center justify-content-between mb-1.5">
                                                                                        <span className="text-secondary small font-weight-semibold text-uppercase" style={{ fontSize: '0.69rem', letterSpacing: '0.5px' }}>
                                                                                            Open - L1 Value
                                                                                        </span>
                                                                                        <span className="badge bg-warning-subtle text-warning rounded-pill" style={{ fontSize: '0.65rem' }}>
                                                                                            {calcPercent(rep.values?.openL1, rep.values?.quoted)}% In-Progress
                                                                                        </span>
                                                                                    </div>
                                                                                    <div className="font-weight-bold text-warning mb-1" style={{ fontSize: '1.18rem', letterSpacing: '-0.3px' }}>
                                                                                        {formatCurrency(rep.values?.openL1 || 0)}
                                                                                    </div>
                                                                                    <div className="text-muted small" style={{ fontSize: '0.7rem' }}>
                                                                                        ∑ open_l1_value awaiting PO
                                                                                    </div>
                                                                                </div>
                                                                            </div>
                                                                        </div>

                                                                        <div className="pt-2">
                                                                            <div className="d-flex justify-content-between align-items-center mb-1 text-muted small" style={{ fontSize: '0.71rem' }}>
                                                                                <span>Valuation Composition (Won vs Open L1 vs Lost against Total Quoted)</span>
                                                                                <span>Total Quoted: <strong>{formatCurrency(rep.values?.quoted || 0)}</strong></span>
                                                                            </div>
                                                                            <div className="progress" style={{ height: '7px', borderRadius: '10px', backgroundColor: '#e2e8f0' }}>
                                                                                <div
                                                                                    className="progress-bar bg-success"
                                                                                    role="progressbar"
                                                                                    style={{ width: `${calcPercent(rep.values?.po, rep.values?.quoted)}%` }}
                                                                                    title={`Won: ${formatCurrency(rep.values?.po || 0)} (${calcPercent(rep.values?.po, rep.values?.quoted)}%)`}
                                                                                />
                                                                                <div
                                                                                    className="progress-bar bg-warning"
                                                                                    role="progressbar"
                                                                                    style={{ width: `${calcPercent(rep.values?.openL1, rep.values?.quoted)}%` }}
                                                                                    title={`Open L1: ${formatCurrency(rep.values?.openL1 || 0)} (${calcPercent(rep.values?.openL1, rep.values?.quoted)}%)`}
                                                                                />
                                                                                <div
                                                                                    className="progress-bar bg-danger"
                                                                                    role="progressbar"
                                                                                    style={{ width: `${calcPercent(rep.values?.lost, rep.values?.quoted)}%` }}
                                                                                    title={`Lost: ${formatCurrency(rep.values?.lost || 0)} (${calcPercent(rep.values?.lost, rep.values?.quoted)}%)`}
                                                                                />
                                                                            </div>
                                                                        </div>
                                                                    </div>

                                                                    <div className="mb-4">
                                                                        <div className="mb-2 d-flex align-items-center justify-content-between">
                                                                            <h6 className="font-weight-bold text-dark mb-0 d-flex align-items-center gap-2" style={{ fontSize: '0.86rem' }}>
                                                                                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" className="text-secondary">
                                                                                    <rect x="3" y="3" width="7" height="9" />
                                                                                    <rect x="14" y="3" width="7" height="5" />
                                                                                    <rect x="14" y="12" width="7" height="9" />
                                                                                    <rect x="3" y="16" width="7" height="5" />
                                                                                </svg>
                                                                                RFQ Pipeline Status Distribution (Tracked Statuses)
                                                                            </h6>
                                                                        </div>
                                                                        <div className="row row-cols-2 row-cols-md-3 row-cols-lg-6 g-2">
                                                                            {Object.entries(rep.statuses || {}).map(([statusName, statusCount]) => {
                                                                                const percentage = rep.totalEnquiries ? Math.round((statusCount / rep.totalEnquiries) * 100) : 0;
                                                                                const badgeStyle = getStatusBadgeStyle(statusName);
                                                                                return (
                                                                                    <div key={statusName} className="col">
                                                                                        <div
                                                                                            className="p-2 rounded border h-100 d-flex flex-column justify-content-between"
                                                                                            style={{ backgroundColor: statusCount > 0 ? '#ffffff' : '#f8fafc', borderColor: statusCount > 0 ? badgeStyle.border : '#e2e8f0' }}
                                                                                        >
                                                                                            <span className="text-secondary small font-weight-medium truncate mb-1" style={{ fontSize: '0.69rem' }} title={statusName}>
                                                                                                {statusName}
                                                                                            </span>
                                                                                            <div className="d-flex align-items-baseline gap-1.5">
                                                                                                <span className="font-weight-bold text-dark" style={{ fontSize: '1.05rem' }}>
                                                                                                    {statusCount}
                                                                                                </span>
                                                                                                <span className="text-muted" style={{ fontSize: '0.64rem' }}>
                                                                                                    ({percentage}%)
                                                                                                </span>
                                                                                            </div>
                                                                                        </div>
                                                                                    </div>
                                                                                );
                                                                            })}
                                                                        </div>
                                                                    </div>

                                                                    <SalesRepCustomerTable
                                                                        customers={rep.customers || []}
                                                                        formatCurrency={formatCurrency}
                                                                        navigate={navigate}
                                                                    />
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

const SalesRepCustomerTable = ({ customers = [], formatCurrency, navigate }) => {
    const [searchTerm, setSearchTerm] = useState('');
    const [currentPage, setCurrentPage] = useState(1);
    const [expandedCustomer, setExpandedCustomer] = useState(null);
    const pageSize = 8;

    const filteredCustomers = useMemo(() => {
        const query = searchTerm.toLowerCase();
        return customers.filter(c =>
            (c.customerName || '').toLowerCase().includes(query)
        );
    }, [customers, searchTerm]);

    const totalPages = Math.max(1, Math.ceil(filteredCustomers.length / pageSize));
    const activePage = Math.min(currentPage, totalPages);
    const startIndex = (activePage - 1) * pageSize;
    const paginatedCustomers = useMemo(() => {
        return filteredCustomers.slice(startIndex, startIndex + pageSize);
    }, [filteredCustomers, startIndex, pageSize]);

    const totals = useMemo(() => {
        return filteredCustomers.reduce((acc, c) => {
            acc.enquiries += (c.totalEnquiries || 0);
            acc.quoted += (c.values?.quoted || 0);
            acc.budgetary += (c.values?.budgetary || 0);
            acc.po += (c.values?.po || 0);
            acc.lost += (c.values?.lost || 0);
            acc.openL1 += (c.values?.openL1 || 0);
            return acc;
        }, { enquiries: 0, quoted: 0, budgetary: 0, po: 0, lost: 0, openL1: 0 });
    }, [filteredCustomers]);

    const toggleCustomerEnquiries = (custId) => {
        setExpandedCustomer(prev => prev === custId ? null : custId);
    };

    return (
        <div className="d-flex flex-column gap-3">
            <div className="d-flex justify-content-between align-items-center flex-wrap gap-2">
                <div>
                    <h6 className="font-weight-bold text-dark mb-1 d-flex align-items-center gap-2" style={{ fontSize: '0.9rem' }}>
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" className="text-primary">
                            <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
                            <circle cx="9" cy="7" r="4" />
                            <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
                            <path d="M16 3.13a4 4 0 0 1 0 7.75" />
                        </svg>
                        RFQ Pipeline Status Distribution Grouped by Customer
                    </h6>
                    <p className="text-muted mb-0 small" style={{ fontSize: '0.75rem' }}>
                        Values shown in the table below are computed specifically for each customer account. Click "Enquiries" to expand specific RFQs.
                    </p>
                </div>
                <div className="d-flex align-items-center gap-2">
                    <span className="badge bg-secondary-subtle text-secondary rounded-pill px-2.5 py-1" style={{ fontSize: '0.72rem' }}>
                        {filteredCustomers.length} {filteredCustomers.length === 1 ? 'Customer' : 'Customers'}
                    </span>
                    <div className="input-group input-group-sm" style={{ width: '250px' }}>
                        <span className="input-group-text bg-light border-end-0">
                            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                <circle cx="11" cy="11" r="8" />
                                <line x1="21" y1="21" x2="16.65" y2="16.65" />
                            </svg>
                        </span>
                        <input
                            type="text"
                            className="form-control bg-light border-start-0"
                            placeholder="Filter by customer name..."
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
                <table className="table table-sm align-middle mb-0" style={{ minWidth: '1050px', fontSize: '0.78rem' }}>
                    <thead style={{ backgroundColor: '#f8fafc', borderBottom: '1px solid #e2e8f0' }}>
                        <tr>
                            <th className="ps-3 py-2.5 text-secondary font-weight-semibold" style={{ width: '40px' }}>#</th>
                            <th className="py-2.5 text-secondary font-weight-semibold" style={{ minWidth: '170px' }}>Customer Name</th>
                            <th className="py-2.5 text-secondary font-weight-semibold text-center" style={{ width: '85px' }}>Total RFQs</th>
                            <th className="py-2.5 text-secondary font-weight-semibold" style={{ minWidth: '220px' }}>Status Breakdown</th>
                            <th className="py-2.5 text-primary font-weight-semibold text-end" style={{ minWidth: '110px' }}>Quoted Value</th>
                            <th className="py-2.5 font-weight-semibold text-end" style={{ minWidth: '110px', color: '#7c3aed' }}>Budgetary Value</th>
                            <th className="py-2.5 text-success font-weight-semibold text-end" style={{ minWidth: '100px' }}>PO Value</th>
                            <th className="py-2.5 text-danger font-weight-semibold text-end" style={{ minWidth: '100px' }}>Lost Value</th>
                            <th className="py-2.5 text-warning font-weight-semibold text-end" style={{ minWidth: '110px' }}>Open - L1 Value</th>
                            <th className="pe-3 py-2.5 text-secondary font-weight-semibold text-end" style={{ width: '130px' }}>Customer RFQs</th>
                        </tr>
                    </thead>
                    <tbody>
                        {paginatedCustomers.length === 0 ? (
                            <tr>
                                <td colSpan="10" className="text-center py-4 text-muted">
                                    No customer data available matching your filter.
                                </td>
                            </tr>
                        ) : (
                            paginatedCustomers.map((c, idx) => {
                                const activeStatuses = Object.entries(c.statuses || {}).filter(([, count]) => count > 0);
                                const isCustExpanded = expandedCustomer === c.customerId;

                                return (
                                    <React.Fragment key={c.customerId || c.customerName || idx}>
                                        <tr style={{ borderBottom: '1px solid #f1f5f9', backgroundColor: isCustExpanded ? '#f8fafc' : 'transparent' }}>
                                            <td className="ps-3 py-2.5 text-muted">{startIndex + idx + 1}</td>
                                            <td className="py-2.5">
                                                <div className="d-flex align-items-center gap-2">
                                                    <div
                                                        className="d-flex align-items-center justify-content-center rounded-circle bg-light text-secondary font-weight-bold"
                                                        style={{ width: '26px', height: '26px', flexShrink: 0, fontSize: '0.72rem' }}
                                                    >
                                                        {c.customerName ? c.customerName.charAt(0).toUpperCase() : 'C'}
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
                                                                        fontSize: '0.67rem',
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
                                            <td className="py-2.5 text-end font-weight-semibold text-warning">
                                                {formatCurrency(c.values?.openL1 || 0)}
                                            </td>
                                            <td className="pe-3 py-2.5 text-end">
                                                <button
                                                    type="button"
                                                    className={`btn btn-sm ${isCustExpanded ? 'btn-primary text-white shadow-xs' : 'btn-outline-secondary'} rounded-pill px-2.5 py-1 d-inline-flex align-items-center gap-1`}
                                                    style={{ fontSize: '0.72rem', fontWeight: '600', whiteSpace: 'nowrap' }}
                                                    onClick={() => toggleCustomerEnquiries(c.customerId)}
                                                    title={isCustExpanded ? 'Hide Customer Details' : 'View customer valuation details and RFQs'}
                                                >
                                                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                                        <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                                                        <circle cx="12" cy="12" r="3" />
                                                    </svg>
                                                    <span>{isCustExpanded ? 'Hide' : 'Enquiries'}</span>
                                                    <span className={`badge rounded-pill ms-0.5 ${isCustExpanded ? 'bg-white text-primary' : 'bg-light text-dark border'}`} style={{ fontSize: '0.64rem' }}>
                                                        {c.totalEnquiries}
                                                    </span>
                                                </button>
                                            </td>
                                        </tr>

                                        {isCustExpanded && (
                                            <tr style={{ backgroundColor: '#f8fafc' }}>
                                                <td colSpan="10" className="p-3">
                                                    <div className="bg-white p-3 rounded-3 border shadow-xs">
                                                        <div className="d-flex justify-content-between align-items-center mb-3 flex-wrap gap-2">
                                                            <div className="d-flex align-items-center gap-2">
                                                                <span className="badge bg-primary-subtle text-primary font-weight-bold px-2.5 py-1" style={{ fontSize: '0.76rem' }}>
                                                                    {c.customerName}
                                                                </span>
                                                                <span className="text-secondary small font-weight-medium" style={{ fontSize: '0.76rem' }}>
                                                                    Specific Valuations & Enquiries for this Customer
                                                                </span>
                                                            </div>
                                                            {navigate && (
                                                                <button
                                                                    type="button"
                                                                    className="btn btn-sm btn-link text-primary p-0 d-inline-flex align-items-center gap-1 text-decoration-none"
                                                                    style={{ fontSize: '0.74rem', fontWeight: '600' }}
                                                                    onClick={() => navigate('/enquiries')}
                                                                >
                                                                    Open Full Enquiries View
                                                                    <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                                                                        <line x1="7" y1="17" x2="17" y2="7" />
                                                                        <polyline points="7 7 17 7 17 17" />
                                                                    </svg>
                                                                </button>
                                                            )}
                                                        </div>

                                                        <div className="row row-cols-2 row-cols-sm-3 row-cols-md-5 g-2 mb-3">
                                                            <div className="col">
                                                                <div className="p-2.5 rounded border" style={{ backgroundColor: '#eff6ff', borderColor: '#dbeafe' }}>
                                                                    <div className="text-secondary small" style={{ fontSize: '0.68rem' }}>Quoted Value</div>
                                                                    <div className="font-weight-bold text-primary" style={{ fontSize: '0.92rem' }}>
                                                                        {formatCurrency(c.values?.quoted)}
                                                                    </div>
                                                                </div>
                                                            </div>
                                                            <div className="col">
                                                                <div className="p-2.5 rounded border" style={{ backgroundColor: '#f5f3ff', borderColor: '#ede9fe' }}>
                                                                    <div className="text-secondary small" style={{ fontSize: '0.68rem' }}>Budgetary Value</div>
                                                                    <div className="font-weight-bold" style={{ fontSize: '0.92rem', color: '#7c3aed' }}>
                                                                        {formatCurrency(c.values?.budgetary)}
                                                                    </div>
                                                                </div>
                                                            </div>
                                                            <div className="col">
                                                                <div className="p-2.5 rounded border" style={{ backgroundColor: '#ecfdf5', borderColor: '#d1fae5' }}>
                                                                    <div className="text-secondary small" style={{ fontSize: '0.68rem' }}>PO Value (Won)</div>
                                                                    <div className="font-weight-bold text-success" style={{ fontSize: '0.92rem' }}>
                                                                        {formatCurrency(c.values?.po)}
                                                                    </div>
                                                                </div>
                                                            </div>
                                                            <div className="col">
                                                                <div className="p-2.5 rounded border" style={{ backgroundColor: '#fff1f2', borderColor: '#ffe4e6' }}>
                                                                    <div className="text-secondary small" style={{ fontSize: '0.68rem' }}>Lost Value</div>
                                                                    <div className="font-weight-bold text-danger" style={{ fontSize: '0.92rem' }}>
                                                                        {formatCurrency(c.values?.lost)}
                                                                    </div>
                                                                </div>
                                                            </div>
                                                            <div className="col">
                                                                <div className="p-2.5 rounded border" style={{ backgroundColor: '#fffbeb', borderColor: '#fef3c7' }}>
                                                                    <div className="text-secondary small" style={{ fontSize: '0.68rem' }}>Open - L1 Value</div>
                                                                    <div className="font-weight-bold text-warning" style={{ fontSize: '0.92rem' }}>
                                                                        {formatCurrency(c.values?.openL1)}
                                                                    </div>
                                                                </div>
                                                            </div>
                                                        </div>

                                                        {!c.enquiries || c.enquiries.length === 0 ? (
                                                            <div className="text-muted text-center py-3 small">
                                                                No individual enquiries recorded for this customer in this period.
                                                            </div>
                                                        ) : (
                                                            <div className="table-responsive rounded border" style={{ maxHeight: '250px', overflowY: 'auto' }}>
                                                                <table className="table table-sm table-hover align-middle mb-0" style={{ fontSize: '0.74rem' }}>
                                                                    <thead style={{ backgroundColor: '#f8fafc', position: 'sticky', top: 0, zIndex: 1 }}>
                                                                        <tr>
                                                                            <th className="ps-3 py-1.5 text-secondary font-weight-semibold" style={{ width: '40px' }}>#</th>
                                                                            <th className="py-1.5 text-secondary font-weight-semibold" style={{ minWidth: '130px' }}>Project Number</th>
                                                                            <th className="py-1.5 text-secondary font-weight-semibold">Project Name</th>
                                                                            <th className="py-1.5 text-secondary font-weight-semibold">Status</th>
                                                                            <th className="py-1.5 text-secondary font-weight-semibold text-end">Quoted Value</th>
                                                                            <th className="pe-3 py-1.5 text-secondary font-weight-semibold text-center" style={{ width: '100px' }}>RFQ Date</th>
                                                                        </tr>
                                                                    </thead>
                                                                    <tbody>
                                                                        {c.enquiries.map((enq, eIdx) => {
                                                                            const bStyle = getStatusBadgeStyle(enq.status);
                                                                            return (
                                                                                <tr key={enq.id || eIdx}>
                                                                                    <td className="ps-3 py-1.5 text-muted">{eIdx + 1}</td>
                                                                                    <td className="py-1.5 font-weight-bold text-dark">{enq.projectNumber}</td>
                                                                                    <td className="py-1.5 text-muted text-truncate" style={{ maxWidth: '260px' }} title={enq.projectName}>
                                                                                        {enq.projectName || '-'}
                                                                                    </td>
                                                                                    <td className="py-1.5">
                                                                                        <span
                                                                                            className="badge rounded-pill px-2 py-0.5"
                                                                                            style={{
                                                                                                backgroundColor: bStyle.bg,
                                                                                                color: bStyle.text,
                                                                                                border: `1px solid ${bStyle.border}`,
                                                                                                fontSize: '0.67rem'
                                                                                            }}
                                                                                        >
                                                                                            {enq.status}
                                                                                        </span>
                                                                                    </td>
                                                                                    <td className="py-1.5 text-end font-weight-semibold text-primary">
                                                                                        {formatCurrency(enq.quoteValue || 0)}
                                                                                    </td>
                                                                                    <td className="pe-3 py-1.5 text-center text-muted">
                                                                                        {enq.rfqDate || '-'}
                                                                                    </td>
                                                                                </tr>
                                                                            );
                                                                        })}
                                                                    </tbody>
                                                                </table>
                                                            </div>
                                                        )}
                                                    </div>
                                                </td>
                                            </tr>
                                        )}
                                    </React.Fragment>
                                );
                            })
                        )}
                    </tbody>
                    <tfoot style={{ backgroundColor: '#f1f5f9', borderTop: '2px solid #cbd5e1' }}>
                        <tr className="font-weight-bold text-dark">
                            <td colSpan="2" className="ps-3 py-2.5 text-uppercase" style={{ fontSize: '0.75rem', letterSpacing: '0.5px' }}>
                                Total ({filteredCustomers.length} Accounts)
                            </td>
                            <td className="py-2.5 text-center font-weight-bold">
                                <span className="badge rounded-pill bg-dark text-white px-2 py-1">
                                    {totals.enquiries}
                                </span>
                            </td>
                            <td className="py-2.5 text-muted small">
                                Aggregated valuation across accounts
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
                            <td className="py-2.5 text-end font-weight-bold text-warning">
                                {formatCurrency(totals.openL1)}
                            </td>
                            <td className="pe-3 py-2.5 text-end text-muted small">
                                -
                            </td>
                        </tr>
                    </tfoot>
                </table>
            </div>

            {totalPages > 1 && (
                <div className="d-flex justify-content-between align-items-center pt-1 px-1">
                    <span className="text-muted small" style={{ fontSize: '0.74rem' }}>
                        Showing {startIndex + 1} to {Math.min(startIndex + pageSize, filteredCustomers.length)} of {filteredCustomers.length} accounts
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


export default SalesRepPerformance;
