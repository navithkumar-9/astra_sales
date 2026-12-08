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
let refreshPromise = null;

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

export const refreshAccessTokenSingleFlight = async () => {
    if (refreshPromise) {
        return refreshPromise;
    }

    const tokens = getStoredTokens();
    if (!tokens?.refresh) {
        throw new Error('No refresh token available.');
    }

    const refreshUrl = `${API.defaults.baseURL.replace(/\/$/, '')}/token/refresh/`;
    refreshPromise = axios
        .post(refreshUrl, { refresh: tokens.refresh })
        .then((res) => {
            if (!res.data?.access) {
                throw new Error('Token refresh response missing access token.');
            }
            const newTokens = {
                ...tokens,
                access: res.data.access,
                ...(res.data.refresh ? { refresh: res.data.refresh } : {}),
            };
            localStorage.setItem(TOKENS_KEY, JSON.stringify(newTokens));
            touchLastActivity();
            setCachedToken(res.data.access);
            if (typeof window !== 'undefined') {
                window.dispatchEvent(new CustomEvent('auth:tokens-refreshed', { detail: newTokens }));
            }
            return newTokens;
        })
        .finally(() => {
            refreshPromise = null;
        });

    return refreshPromise;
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

API.interceptors.response.use(
    (response) => response,
    async (error) => {
        const originalRequest = error.config;
        if (!originalRequest) {
            return Promise.reject(error);
        }

        const isLoginRequest =
            originalRequest.url &&
            (originalRequest.url.includes('/login/') || originalRequest.url.endsWith('/login'));

        if (
            error.response?.status === 401 &&
            !originalRequest._retry &&
            !isLoginRequest &&
            !isPublicAuthUrl(originalRequest.url)
        ) {
            if (isSessionExpired()) {
                forceSessionLogout('timeout');
                return Promise.reject(error);
            }

            originalRequest._retry = true;
            try {
                const newTokens = await refreshAccessTokenSingleFlight();
                originalRequest.headers.Authorization = `Bearer ${newTokens.access}`;
                return API(originalRequest);
            } catch (refreshError) {
                forceSessionLogout('timeout');
                return Promise.reject(refreshError);
            }
        }

        return Promise.reject(error);
    },
);

export default API;
