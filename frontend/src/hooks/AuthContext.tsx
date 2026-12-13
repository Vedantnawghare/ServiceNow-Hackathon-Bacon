import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, clearStoredTokens, getStoredAccessToken, setStoredTokens } from '../services/api';
import { useI18n } from '../i18n/I18nContext';
import type { UserProfile } from '../types';

interface AuthContextValue {
  user: UserProfile | null;
  loading: boolean;
  login: (identifier: string, password: string, rememberMe: boolean) => Promise<UserProfile>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  updateLocalUser: (patch: Partial<UserProfile>) => void;
}

const AuthContext = createContext<AuthContextValue>({
  user: null,
  loading: true,
  login: async () => {
    throw new Error('AuthProvider missing');
  },
  logout: async () => {},
  refreshUser: async () => {},
  updateLocalUser: () => {},
});

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const { setLang } = useI18n();

  const refreshUser = useCallback(async () => {
    const token = getStoredAccessToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const profile = await api.getMe();
      setUser(profile);
      if (profile.preferred_language === 'hi' || profile.preferred_language === 'en') {
        setLang(profile.preferred_language);
      }
    } catch {
      clearStoredTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, [setLang]);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  useEffect(() => {
    const handleExpired = () => {
      clearStoredTokens();
      setUser(null);
    };
    window.addEventListener('beacon:session-expired', handleExpired);
    return () => window.removeEventListener('beacon:session-expired', handleExpired);
  }, []);

  const login = async (identifier: string, password: string, rememberMe: boolean) => {
    const res = await api.login(identifier, password, rememberMe);
    setStoredTokens(res.access_token, res.refresh_token);
    setUser(res.user);
    if (res.user.preferred_language === 'hi' || res.user.preferred_language === 'en') {
      setLang(res.user.preferred_language);
    }
    return res.user;
  };

  const logout = async () => {
    try {
      if (getStoredAccessToken()) {
        await api.logout();
      }
    } catch {
      // ignore network error during logout
    } finally {
      clearStoredTokens();
      setUser(null);
    }
  };

  const updateLocalUser = (patch: Partial<UserProfile>) => {
    setUser((prev) => (prev ? { ...prev, ...patch } : prev));
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, refreshUser, updateLocalUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
