import API from '../api/axios';

let salesRepsCache = null;
let salesRepsCacheTime = 0;
const CACHE_DURATION = 60 * 1000;

export const userService = {
    getAll: async (params = {}) => {
        const queryParams = new URLSearchParams(params).toString();
        const url = queryParams ? `/users/?${queryParams}` : '/users/';
        const res = await API.get(url);
        return res.data.success ? res.data.data : res.data;
    },
    
    getSalesReps: async () => {
        const now = Date.now();
        if (salesRepsCache && (now - salesRepsCacheTime < CACHE_DURATION)) {
            return salesRepsCache;
        }
        const res = await API.get('/users/?role=SALES_REP&all=true');
        const data = res.data.success ? res.data.data : res.data;
        salesRepsCache = data;
        salesRepsCacheTime = now;
        return data;
    },

    invalidateSalesReps: () => {
        salesRepsCache = null;
        salesRepsCacheTime = 0;
    }
};
