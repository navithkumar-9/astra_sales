import API from '../api/axios';

let salesRepsCache = null;
let salesRepsCacheTime = 0;
let salesRepsPromise = null;
const CACHE_DURATION = 60 * 1000;

export const userService = {
    getSalesReps: async () => {
        const now = Date.now();
        if (salesRepsCache && now - salesRepsCacheTime < CACHE_DURATION) {
            return salesRepsCache;
        }
        if (salesRepsPromise) {
            return salesRepsPromise;
        }

        salesRepsPromise = API.get('/users/?role=SALES_REP&all=true')
            .then((res) => {
                const data = res.data.success ? res.data.data : res.data;
                salesRepsCache = data;
                salesRepsCacheTime = Date.now();
                return data;
            })
            .finally(() => {
                salesRepsPromise = null;
            });

        return salesRepsPromise;
    },

    invalidateSalesReps: () => {
        salesRepsCache = null;
        salesRepsCacheTime = 0;
    },
};
