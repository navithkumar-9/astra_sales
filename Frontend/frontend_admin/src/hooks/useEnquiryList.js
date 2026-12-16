import { useState, useEffect, useCallback, useRef } from 'react';
import { enquiryService } from '../services/enquiryService';
import { useToast } from '../context/ToastContext';
import { getCurrentFinancialYear } from '../utils/financialYear';

/**
 * Shared paginated, sortable, debounced & abort-safe enquiry fetching hook.
 */
export const useEnquiryList = ({
    initialFilters = null,
    buildParams = (params) => params,
    errorMessage = 'Failed to fetch enquiries.',
    debounceMs = 300,
} = {}) => {
    const { showToast } = useToast();
    const [enquiries, setEnquiries] = useState([]);
    const [loading, setLoading] = useState(true);
    const [page, setPage] = useState(1);
    const [pageSize, setPageSize] = useState(10);
    const [totalCount, setTotalCount] = useState(0);
    const [filters, setFilters] = useState(() => initialFilters || { financial_year: getCurrentFinancialYear() });
    const [sortField, setSortField] = useState('created_at');
    const [sortDirection, setSortDirection] = useState('desc');
    const [reloadTick, setReloadTick] = useState(0);
    const [filterRefreshKey, setFilterRefreshKey] = useState(0);

    const buildParamsRef = useRef(buildParams);
    useEffect(() => {
        buildParamsRef.current = buildParams;
    });

    const executeFetch = useCallback(async (signal) => {
        setLoading(true);
        try {
            const baseParams = {
                page,
                page_size: pageSize,
                ordering: sortField ? `${sortDirection === 'desc' ? '-' : ''}${sortField}` : undefined,
                ...filters,
            };
            const finalParams = buildParamsRef.current(baseParams);
            const data = await enquiryService.getAll(finalParams, signal ? { signal } : {});
            if (signal?.aborted) return;

            if (data?.results) {
                setEnquiries(data.results);
                setTotalCount(data.count || 0);
            } else {
                const list = Array.isArray(data) ? data : [];
                setEnquiries(list);
                setTotalCount(list.length);
            }
        } catch (err) {
            if (err?.name === 'CanceledError' || err?.name === 'AbortError' || err?.code === 'ERR_CANCELED') {
                return;
            }
            showToast(errorMessage, 'error');
        } finally {
            if (!signal?.aborted) {
                setLoading(false);
            }
        }
    }, [page, pageSize, filters, sortField, sortDirection, errorMessage, showToast]);

    useEffect(() => {
        const controller = new AbortController();

        const timer = setTimeout(() => {
            executeFetch(controller.signal);
        }, debounceMs);

        return () => {
            clearTimeout(timer);
            controller.abort();
        };
    }, [executeFetch, reloadTick, debounceMs]);

    const handleFilterChange = useCallback((nextFilters) => {
        setFilters(nextFilters);
        setPage(1);
    }, []);

    const handleSort = useCallback((field, direction) => {
        setSortField(field);
        setSortDirection(direction);
        setPage(1);
    }, []);

    const handlePageSizeChange = useCallback((size) => {
        setPageSize(size);
        setPage(1);
    }, []);

    const refresh = useCallback((alsoRefreshFilters = false) => {
        setReloadTick((n) => n + 1);
        if (alsoRefreshFilters) {
            setFilterRefreshKey((n) => n + 1);
        }
    }, []);

    return {
        enquiries,
        loading,
        page,
        setPage,
        pageSize,
        totalCount,
        filters,
        setFilters,
        handleFilterChange,
        sortField,
        sortDirection,
        handleSort,
        handlePageSizeChange,
        filterRefreshKey,
        setFilterRefreshKey,
        refresh,
    };
};
