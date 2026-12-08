import API from '../api/axios';

const buildEnquiryUrl = (basePath, params = {}) => {
    const queryParams = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null && value !== '') {
            queryParams.append(key, value);
        }
    });
    const qs = queryParams.toString();
    return qs ? `${basePath}?${qs}` : basePath;
};

export const enquiryService = {
    getAll: async (params = {}, config = {}) => {
        const res = await API.get(buildEnquiryUrl('/enquiries/', params), config);
        return res.data.success ? res.data.data : res.data;
    },

    getById: async (id, config = {}) => {
        const res = await API.get(`/enquiries/${id}/`, config);
        return res.data.success ? res.data.data : res.data;
    },

    getFilterOptions: async (params = {}, config = {}) => {
        const res = await API.get(buildEnquiryUrl('/enquiries/filter-options/', params), config);
        return res.data.success ? res.data.data : res.data;
    },

    create: async (payload) => {
        const config = payload instanceof FormData ? { headers: { 'Content-Type': 'multipart/form-data' } } : {};
        const res = await API.post('/enquiries/', payload, config);
        return res.data;
    },

    update: async (id, payload) => {
        const config = payload instanceof FormData ? { headers: { 'Content-Type': 'multipart/form-data' } } : {};
        const res = await API.put(`/enquiries/${id}/`, payload, config);
        return res.data;
    },

    patch: async (id, payload) => {
        const config = payload instanceof FormData ? { headers: { 'Content-Type': 'multipart/form-data' } } : {};
        const res = await API.patch(`/enquiries/${id}/`, payload, config);
        return res.data;
    },

    uploadDocuments: async (id, rfqFile, poFile) => {
        if (!rfqFile && !poFile) return null;
        const formData = new FormData();
        if (rfqFile) formData.append('rfq_document', rfqFile);
        if (poFile) formData.append('po_document', poFile);
        return enquiryService.patch(id, formData);
    },

    delete: async (id) => {
        const res = await API.delete(`/enquiries/${id}/`);
        return res.data;
    },
};
