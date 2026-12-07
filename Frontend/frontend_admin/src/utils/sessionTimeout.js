export const INACTIVITY_TIMEOUT_MS = 30 * 60 * 1000;
export const ACTIVITY_THROTTLE_MS = 10 * 1000;
export const PROACTIVE_REFRESH_BUFFER_MS = 2 * 60 * 1000;

export const TOKENS_KEY = 'admin_tokens';
export const USER_KEY = 'admin_user';
export const LAST_ACTIVITY_KEY = 'admin_last_activity';
export const LOGOUT_REASON_KEY = 'auth_logout_reason';
export const IDLE_LOGOUT_EVENT = 'auth:idle-logout';

export const parseJwtPayload = (token) => {
    if (!token || typeof token !== 'string') return null;
    try {
        const parts = token.split('.');
        if (parts.length !== 3) return null;
        const base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/');
        const padded = base64 + '='.repeat((4 - (base64.length % 4)) % 4);
        return JSON.parse(atob(padded));
    } catch {
        return null;
    }
};

export const getJwtExpMs = (token) => {
    const payload = parseJwtPayload(token);
    return typeof payload?.exp === 'number' ? payload.exp * 1000 : null;
};

export const getStoredTokens = () => {
    try {
        const raw = localStorage.getItem(TOKENS_KEY);
        return raw ? JSON.parse(raw) : null;
    } catch {
        return null;
    }
};

export const getStoredLastActivity = () => {
    try {
        const raw = localStorage.getItem(LAST_ACTIVITY_KEY);
        if (!raw) return null;
        const num = Number(raw);
        return Number.isFinite(num) && num > 0 ? num : null;
    } catch {
        return null;
    }
};

export const touchLastActivity = (timestamp = Date.now()) => {
    try {
        localStorage.setItem(LAST_ACTIVITY_KEY, String(timestamp));
    } catch {
        // Ignore storage quota / private mode failures
    }
};

export const isSessionExpired = (now = Date.now()) => {
    const tokens = getStoredTokens();
    if (!tokens?.access) return false;

    const lastActivity = getStoredLastActivity();
    if (lastActivity !== null) {
        return now - lastActivity >= INACTIVITY_TIMEOUT_MS;
    }

    // Legacy / pre-existing browser session without activity timestamp:
    // expire immediately if the stored access token is already past its expiry,
    // or if the refresh token itself has expired.
    const refreshExpMs = getJwtExpMs(tokens.refresh);
    if (refreshExpMs !== null && refreshExpMs <= now) {
        return true;
    }
    const accessExpMs = getJwtExpMs(tokens.access);
    if (accessExpMs !== null && accessExpMs <= now) {
        return true;
    }
    return false;
};

export const getRemainingTimeoutMs = (now = Date.now()) => {
    const lastActivity = getStoredLastActivity();
    if (lastActivity === null) return INACTIVITY_TIMEOUT_MS;
    return Math.max(0, INACTIVITY_TIMEOUT_MS - (now - lastActivity));
};

export const clearStoredSession = (reason = null) => {
    try {
        localStorage.removeItem(TOKENS_KEY);
        localStorage.removeItem(USER_KEY);
        localStorage.removeItem(LAST_ACTIVITY_KEY);
        if (reason) {
            sessionStorage.setItem(LOGOUT_REASON_KEY, reason);
        }
    } catch {
        // Ignore storage errors
    }
};
