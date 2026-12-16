import API from '../api/axios';

const CACHE_DURATION = 60 * 1000;
const cache = {};
const inflightRequests = {};

const fetchEndpoint = async (endpoint, params = {}) => {
    const queryParams = new URLSearchParams();
    Object.entries(params || {}).forEach(([paramKey, value]) => {
        if (value !== undefined && value !== null && value !== '') {
            queryParams.append(paramKey, value);
        }
    });
    const qs = queryParams.toString();
    const url = qs ? `${endpoint}?${qs}` : endpoint;
    const res = await API.get(url);
    return res.data.success ? res.data.data : res.data;
};

const makeCacheKey = (key, params = {}) => {
    const queryParams = new URLSearchParams();
    Object.entries(params || {}).forEach(([paramKey, value]) => {
        if (value !== undefined && value !== null && value !== '') {
            queryParams.append(paramKey, value);
        }
    });
    const queryString = queryParams.toString();
    return queryString ? `${key}?${queryString}` : key;
};

const fetchWithCache = async (key, endpoint, params = { all: 'true' }) => {
    const cacheKey = makeCacheKey(key, params);
    const now = Date.now();
    if (cache[cacheKey] && now - cache[cacheKey].timestamp < CACHE_DURATION) {
        return cache[cacheKey].data;
    }
    if (inflightRequests[cacheKey]) {
        return inflightRequests[cacheKey];
    }

    inflightRequests[cacheKey] = fetchEndpoint(endpoint, params)
        .then((data) => {
            cache[cacheKey] = {
                data,
                timestamp: Date.now(),
            };
            return data;
        })
        .finally(() => {
            delete inflightRequests[cacheKey];
        });

    return inflightRequests[cacheKey];
};

export const masterDataService = {
    getCustomers: (params = { all: 'true' }) => fetchWithCache('customers', '/customers/', params),
    getSBUs: (params = { all: 'true' }) => fetchWithCache('sbus', '/sbus/', params),
    getDivisions: (params = { all: 'true' }) => fetchWithCache('divisions', '/divisions/', params),
    getRFQs: (params = { all: 'true' }) => fetchWithCache('rfqs', '/rfqs/', params),
    getFGs: (params = { all: 'true' }) => fetchWithCache('fgs', '/fgs/', params),
    getFinancialYears: () => fetchWithCache('financial-years', '/financial-years/', {}),
    invalidate: (key) => {
        if (key) {
            Object.keys(cache)
                .filter((cacheKey) => cacheKey === key || cacheKey.startsWith(`${key}?`))
                .forEach((cacheKey) => delete cache[cacheKey]);
            return;
        }
        Object.keys(cache).forEach((cacheKey) => delete cache[cacheKey]);
    },
};
