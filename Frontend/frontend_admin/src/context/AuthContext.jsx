import { createContext, useContext, useState, useEffect, useMemo } from 'react';
import API, { setCachedToken } from '../api/axios';
import { masterDataService } from '../services/masterDataService';
import { userService } from '../services/userService';

const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
    const [user, setUser] = useState(() => {
        const stored = localStorage.getItem('admin_user');
        return stored ? JSON.parse(stored) : null;
    });
    const [tokens, setTokens] = useState(() => {
        const stored = localStorage.getItem('admin_tokens');
        return stored ? JSON.parse(stored) : null;
    });

    const fetchProfile = () => {
        const tokensStored = localStorage.getItem('admin_tokens');
        if (!tokensStored) return;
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
                        localStorage.setItem('admin_user', JSON.stringify(updated));
                        return updated;
                    });
                }
            })
            .catch(console.error);
    };

    useEffect(() => {
        if (tokens?.access) {
            setCachedToken(tokens.access);
            fetchProfile();
        } else {
            setCachedToken(null);
        }
    }, [tokens]);

    useEffect(() => {
        const handleProfileUpdate = () => {
            fetchProfile();
        };
        window.addEventListener('profileUpdate', handleProfileUpdate);
        return () => window.removeEventListener('profileUpdate', handleProfileUpdate);
    }, []);

    const login = (userData, tokenData) => {
        masterDataService.invalidate();
        userService.invalidateSalesReps();
        const enrichedUser = {
            ...userData,
            access_level: userData?.access_level || (userData?.role === 'SALES_REP' ? 'VIEW' : 'EDIT'),
        };
        setCachedToken(tokenData?.access || null);
        setUser(enrichedUser);
        setTokens(tokenData);
        localStorage.setItem('admin_user', JSON.stringify(enrichedUser));
        localStorage.setItem('admin_tokens', JSON.stringify(tokenData));
    };

    const logout = async () => {
        try {
            if (tokens?.refresh) {
                await API.post('/logout/', { refresh: tokens.refresh });
            }
        } catch (e) {
        } finally {
            masterDataService.invalidate();
            userService.invalidateSalesReps();
            setCachedToken(null);
            setUser(null);
            setTokens(null);
            localStorage.removeItem('admin_user');
            localStorage.removeItem('admin_tokens');
        }
    };

    const canEdit = user?.access_level === 'EDIT';
    const isViewOnly = user?.access_level === 'VIEW';

    const authValue = useMemo(() => ({
        user,
        tokens,
        login,
        logout,
        canEdit,
        isViewOnly,
    }), [user, tokens, canEdit, isViewOnly]);

    return (
        <AuthContext.Provider value={authValue}>
            {children}
        </AuthContext.Provider>
    );

};

export const useAuth = () => useContext(AuthContext);
