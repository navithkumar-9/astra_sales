import axios from 'axios';
import {
    IDLE_LOGOUT_EVENT,
    TOKENS_KEY,
    clearStoredSession,
    getStoredTokens,
    isSessionExpired,
    touchLastActivity,
} from '../utils/sessionTimeout';

const API = axios.create({
    baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
});

let cachedToken = null;

export const setCachedToken = (token) => {
    cachedToken = token;
    if (token) {
        API.defaults.headers.common['Authorization'] = `Bearer ${token}`;
    } else {
        delete API.defaults.headers.common['Authorization'];
    }
};

export const forceSessionLogout = (reason = 'timeout') => {
    clearStoredSession(reason);
    setCachedToken(null);
    if (typeof window !== 'undefined') {
        window.dispatchEvent(new CustomEvent(IDLE_LOGOUT_EVENT, { detail: { reason } }));
        if (!window.location.pathname.startsWith('/login')) {
            const target = reason === 'timeout' ? '/login?reason=timeout' : '/login';
            window.location.replace(target);
        }
    }
};

const getAccessToken = () => {
    if (cachedToken) return cachedToken;
    const tokens = getStoredTokens();
    cachedToken = tokens?.access || null;
    return cachedToken;
};

if (typeof window !== 'undefined') {
    window.addEventListener('storage', (e) => {
        if (e.key === TOKENS_KEY) {
            if (!e.newValue) {
                setCachedToken(null);
            } else {
                try {
                    const parsed = JSON.parse(e.newValue);
                    setCachedToken(parsed?.access || null);
                } catch {
                    setCachedToken(null);
                }
            }
        }
    });
}

const isPublicAuthUrl = (url = '') =>
    url.includes('/login/') ||
    url.endsWith('/login') ||
    url.includes('/logout/') ||
    url.includes('/token/refresh/');

API.interceptors.request.use((config) => {
    if (!isPublicAuthUrl(config.url) && isSessionExpired()) {
        forceSessionLogout('timeout');
        return Promise.reject(new axios.Cancel('Session expired after 30 minutes of inactivity.'));
    }
    const token = getAccessToken();
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

let isRefreshing = false;
let failedQueue = [];

const processQueue = (error, token = null) => {
    failedQueue.forEach((prom) => {
        if (error) {
            prom.reject(error);
        } else {
            prom.resolve(token);
        }
    });
    failedQueue = [];
};

API.interceptors.response.use(
    (response) => response,
    async (error) => {
        const originalRequest = error.config;
        const isLoginRequest = originalRequest.url && (originalRequest.url.includes('/login/') || originalRequest.url.endsWith('/login'));

        if (error.response?.status === 401 && !originalRequest._retry && !isLoginRequest && !isPublicAuthUrl(originalRequest.url)) {
            if (isSessionExpired()) {
                processQueue(error, null);
                forceSessionLogout('timeout');
                return Promise.reject(error);
            }
            if (isRefreshing) {
                return new Promise((resolve, reject) => {
                    failedQueue.push({ resolve, reject });
                })
                    .then((token) => {
                        originalRequest.headers.Authorization = `Bearer ${token}`;
                        return API(originalRequest);
                    })
                    .catch((err) => Promise.reject(err));
            }

            originalRequest._retry = true;
            isRefreshing = true;

            try {
                const tokens = getStoredTokens();
                if (tokens?.refresh) {
                    const refreshUrl = `${API.defaults.baseURL.replace(/\/$/, '')}/token/refresh/`;
                    const res = await axios.post(refreshUrl, {
                        refresh: tokens.refresh,
                    });
                    if (res.data?.access) {
                        const newTokens = {
                            ...tokens,
                            access: res.data.access,
                            ...(res.data.refresh ? { refresh: res.data.refresh } : {}),
                        };
                        localStorage.setItem(
                            TOKENS_KEY,
                            JSON.stringify(newTokens),
                        );
                        touchLastActivity();
                        setCachedToken(res.data.access);
                        if (typeof window !== 'undefined') {
                            window.dispatchEvent(new CustomEvent('auth:tokens-refreshed', { detail: newTokens }));
                        }

                        originalRequest.headers.Authorization = `Bearer ${res.data.access}`;

                        processQueue(null, res.data.access);
                        return API(originalRequest);
                    }
                }
            } catch (refreshError) {
                processQueue(refreshError, null);
                forceSessionLogout('timeout');
                return Promise.reject(refreshError);
            } finally {
                isRefreshing = false;
            }

            forceSessionLogout('timeout');
        }
        return Promise.reject(error);
    },
);

export default API;
