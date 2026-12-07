import { createContext, useContext, useState, useEffect, useMemo, useCallback, useRef } from 'react';
import axios from 'axios';
import API, { setCachedToken } from '../api/axios';
import { masterDataService } from '../services/masterDataService';
import { userService } from '../services/userService';
import {
    ACTIVITY_THROTTLE_MS,
    IDLE_LOGOUT_EVENT,
    LAST_ACTIVITY_KEY,
    LOGOUT_REASON_KEY,
    PROACTIVE_REFRESH_BUFFER_MS,
    TOKENS_KEY,
    USER_KEY,
    clearStoredSession,
    getJwtExpMs,
    getRemainingTimeoutMs,
    getStoredLastActivity,
    getStoredTokens,
    isSessionExpired,
    touchLastActivity,
} from '../utils/sessionTimeout';

const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
    const [user, setUser] = useState(() => {
        if (isSessionExpired()) {
            clearStoredSession('timeout');
            return null;
        }
        const stored = localStorage.getItem(USER_KEY);
        return stored ? JSON.parse(stored) : null;
    });
    const [tokens, setTokens] = useState(() => {
        if (isSessionExpired()) {
            clearStoredSession('timeout');
            return null;
        }
        const stored = localStorage.getItem(TOKENS_KEY);
        return stored ? JSON.parse(stored) : null;
    });

    const isLoggingOutRef = useRef(false);
    const lastTouchRef = useRef(0);
    const tokensRef = useRef(tokens);

    useEffect(() => {
        tokensRef.current = tokens;
    }, [tokens]);

    const fetchProfile = useCallback(() => {
        const tokensStored = localStorage.getItem(TOKENS_KEY);
        if (!tokensStored || isSessionExpired()) return;
        API.get('/profile/')
            .then((res) => {
                if (res.data.success) {
                    const profileData = res.data.data;
                    setUser((prev) => {
                        const updated = {
                            ...(prev || {}),
                            ...profileData,
                            role: profileData.role || prev?.role,
                            username: profileData.username || prev?.username,
                            access_level: profileData.access_level || prev?.access_level || (profileData.role === 'SALES_REP' ? 'VIEW' : 'EDIT'),
                        };
                        localStorage.setItem(USER_KEY, JSON.stringify(updated));
                        return updated;
                    });
                }
            })
            .catch(console.error);
    }, []);

    const login = useCallback((userData, tokenData) => {
        isLoggingOutRef.current = false;
        masterDataService.invalidate();
        userService.invalidateSalesReps();
        const enrichedUser = {
            ...userData,
            access_level: userData?.access_level || (userData?.role === 'SALES_REP' ? 'VIEW' : 'EDIT'),
        };
        try {
            sessionStorage.removeItem(LOGOUT_REASON_KEY);
        } catch {
            // Ignore storage errors
        }
        const now = Date.now();
        lastTouchRef.current = now;
        touchLastActivity(now);
        setCachedToken(tokenData?.access || null);
        setUser(enrichedUser);
        setTokens(tokenData);
        localStorage.setItem(USER_KEY, JSON.stringify(enrichedUser));
        localStorage.setItem(TOKENS_KEY, JSON.stringify(tokenData));
    }, []);

    const logout = useCallback(async (options = {}) => {
        if (isLoggingOutRef.current) return;
        isLoggingOutRef.current = true;
        const reason = options?.reason || null;
        const currentTokens = tokensRef.current || getStoredTokens();
        try {
            if (currentTokens?.refresh) {
                await API.post('/logout/', { refresh: currentTokens.refresh });
            }
        } catch {
            // Best-effort token revocation on logout
        } finally {
            masterDataService.invalidate();
            userService.invalidateSalesReps();
            clearStoredSession(reason);
            setCachedToken(null);
            setUser(null);
            setTokens(null);
            isLoggingOutRef.current = false;
        }
    }, []);

    useEffect(() => {
        if (tokens?.access) {
            if (isSessionExpired()) {
                logout({ reason: 'timeout' });
                return;
            }
            if (getStoredLastActivity() === null) {
                const now = Date.now();
                lastTouchRef.current = now;
                touchLastActivity(now);
            }
            setCachedToken(tokens.access);
            fetchProfile();
        } else {
            setCachedToken(null);
        }
    }, [tokens, fetchProfile, logout]);

    useEffect(() => {
        const handleProfileUpdate = () => {
            fetchProfile();
        };
        const handleTokensRefreshed = (e) => {
            if (e?.detail?.access) {
                setTokens(e.detail);
            }
        };
        const handleForcedIdleLogout = () => {
            masterDataService.invalidate();
            userService.invalidateSalesReps();
            setCachedToken(null);
            setUser(null);
            setTokens(null);
        };
        window.addEventListener('profileUpdate', handleProfileUpdate);
        window.addEventListener('auth:tokens-refreshed', handleTokensRefreshed);
        window.addEventListener(IDLE_LOGOUT_EVENT, handleForcedIdleLogout);
        return () => {
            window.removeEventListener('profileUpdate', handleProfileUpdate);
            window.removeEventListener('auth:tokens-refreshed', handleTokensRefreshed);
            window.removeEventListener(IDLE_LOGOUT_EVENT, handleForcedIdleLogout);
        };
    }, [fetchProfile]);

    useEffect(() => {
        if (!tokens?.access) return undefined;

        let timeoutId = null;
        let proactiveRefreshInFlight = false;

        const scheduleTimer = () => {
            if (timeoutId) clearTimeout(timeoutId);
            const remaining = getRemainingTimeoutMs();
            if (remaining <= 0 || isSessionExpired()) {
                logout({ reason: 'timeout' });
                return;
            }
            timeoutId = setTimeout(() => {
                if (isSessionExpired()) {
                    logout({ reason: 'timeout' });
                } else {
                    scheduleTimer();
                }
            }, remaining + 250);
        };

        const maybeRefreshWhileActive = async () => {
            if (proactiveRefreshInFlight || isSessionExpired()) return;
            const currentTokens = tokensRef.current || getStoredTokens();
            if (!currentTokens?.access || !currentTokens?.refresh) return;
            const accessExpMs = getJwtExpMs(currentTokens.access);
            if (accessExpMs === null || accessExpMs - Date.now() > PROACTIVE_REFRESH_BUFFER_MS) {
                return;
            }
            const refreshExpMs = getJwtExpMs(currentTokens.refresh);
            if (refreshExpMs !== null && refreshExpMs <= Date.now()) {
                logout({ reason: 'timeout' });
                return;
            }
            proactiveRefreshInFlight = true;
            try {
                const refreshUrl = `${API.defaults.baseURL.replace(/\/$/, '')}/token/refresh/`;
                const res = await axios.post(refreshUrl, { refresh: currentTokens.refresh });
                if (res.data?.access) {
                    const updatedTokens = {
                        ...currentTokens,
                        access: res.data.access,
                        ...(res.data.refresh ? { refresh: res.data.refresh } : {}),
                    };
                    localStorage.setItem(TOKENS_KEY, JSON.stringify(updatedTokens));
                    setCachedToken(res.data.access);
                    setTokens(updatedTokens);
                }
            } catch {
                // If refresh fails due to expiry/blacklist, let next check or 401 handler log out cleanly
            } finally {
                proactiveRefreshInFlight = false;
            }
        };

        const recordActivity = () => {
            if (isSessionExpired()) {
                logout({ reason: 'timeout' });
                return;
            }
            const now = Date.now();
            if (now - lastTouchRef.current >= ACTIVITY_THROTTLE_MS) {
                lastTouchRef.current = now;
                touchLastActivity(now);
                scheduleTimer();
                maybeRefreshWhileActive();
            }
        };

        const verifyActiveOrLogout = () => {
            if (isSessionExpired()) {
                logout({ reason: 'timeout' });
                return;
            }
            scheduleTimer();
        };

        const handleStorageSync = (e) => {
            if (e.key === TOKENS_KEY && !e.newValue) {
                masterDataService.invalidate();
                userService.invalidateSalesReps();
                setCachedToken(null);
                setUser(null);
                setTokens(null);
            } else if (e.key === LAST_ACTIVITY_KEY && e.newValue) {
                scheduleTimer();
            }
        };

        const handleVisibilityChange = () => {
            if (!document.hidden) {
                verifyActiveOrLogout();
            }
        };

        scheduleTimer();
        const intervalId = setInterval(verifyActiveOrLogout, 15000);
        const activityEvents = ['mousemove', 'mousedown', 'keydown', 'scroll', 'touchstart', 'click'];
        activityEvents.forEach((evt) => window.addEventListener(evt, recordActivity, { passive: true }));
        window.addEventListener('focus', verifyActiveOrLogout);
        window.addEventListener('storage', handleStorageSync);
        document.addEventListener('visibilitychange', handleVisibilityChange);

        return () => {
            if (timeoutId) clearTimeout(timeoutId);
            clearInterval(intervalId);
            activityEvents.forEach((evt) => window.removeEventListener(evt, recordActivity));
            window.removeEventListener('focus', verifyActiveOrLogout);
            window.removeEventListener('storage', handleStorageSync);
            document.removeEventListener('visibilitychange', handleVisibilityChange);
        };
    }, [tokens?.access, logout]);

    const canEdit = user?.access_level === 'EDIT';
    const isViewOnly = user?.access_level === 'VIEW';

    const authValue = useMemo(() => ({
        user,
        tokens,
        login,
        logout,
        canEdit,
        isViewOnly,
    }), [user, tokens, login, logout, canEdit, isViewOnly]);

    return (
        <AuthContext.Provider value={authValue}>
            {children}
        </AuthContext.Provider>
    );

};

export const useAuth = () => useContext(AuthContext);
