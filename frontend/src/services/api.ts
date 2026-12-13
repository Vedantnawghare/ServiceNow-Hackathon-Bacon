import type {
  AggregateInsights,
  ConsentRecord,
  CounsellorCaseDetail,
  CounsellorCaseSummary,
  CounsellorDashboard,
  CounsellorFollowUpRow,
  CounsellorNote,
  Department,
  MirrorNotification,
  MyPatternData,
  NotificationItem,
  StudentDashboard,
  SupportRequest,
  TokenResponse,
  UserProfile,
} from '../types';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';

const ACCESS_TOKEN_KEY = 'beacon_access_token';
const REFRESH_TOKEN_KEY = 'beacon_refresh_token';

export function getStoredAccessToken(): string | null {
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function setStoredTokens(access: string, refresh: string) {
  localStorage.setItem(ACCESS_TOKEN_KEY, access);
  localStorage.setItem(REFRESH_TOKEN_KEY, refresh);
}

export function clearStoredTokens() {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, options: RequestInit = {}, retry = true): Promise<T> {
  const token = getStoredAccessToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401 && retry && !path.startsWith('/auth/login') && !path.startsWith('/auth/refresh')) {
    const refreshToken = localStorage.getItem(REFRESH_TOKEN_KEY);
    if (refreshToken) {
      try {
        const refreshRes = await fetch(`${API_BASE}/auth/refresh`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: refreshToken }),
        });
        if (refreshRes.ok) {
          const data: TokenResponse = await refreshRes.json();
          setStoredTokens(data.access_token, data.refresh_token);
          return request<T>(path, options, false);
        }
      } catch {
        // Fall through to clear tokens
      }
    }
    clearStoredTokens();
    window.dispatchEvent(new CustomEvent('beacon:session-expired'));
  }

  if (!res.ok) {
    let detail = 'Request failed';
    try {
      const errBody = await res.json();
      detail = typeof errBody.detail === 'string' ? errBody.detail : JSON.stringify(errBody.detail);
    } catch {
      detail = res.statusText || detail;
    }
    throw new ApiError(detail, res.status);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export const api = {
  // System & Auth
  getSsoStatus: () =>
    request<{ sso_enabled: boolean; provider: string; demo_mode: boolean; oidc_issuer_url?: string }>(
      '/auth/sso-status'
    ),
  getHealth: () =>
    request<{ status: string; demo_mode: boolean; database_dialect: string; servicenow_mode: string }>(
      '/system/health'
    ),
  getDepartments: () => request<Department[]>('/system/departments'),
  resetDemo: () => request<{ status: string }>('/system/demo/reset', { method: 'POST' }),

  login: (identifier: string, password: string, remember_me: boolean) =>
    request<TokenResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ identifier, password, remember_me }),
    }),
  logout: () => request<{ status: string }>('/auth/logout', { method: 'POST' }),
  getMe: () => request<UserProfile>('/auth/me'),
  updatePreferences: (data: {
    preferred_language?: 'en' | 'hi';
    voice_input_enabled?: boolean;
    department_id?: number;
  }) =>
    request<UserProfile>('/auth/me/preferences', {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  // Student endpoints
  getStudentDashboard: () => request<StudentDashboard>('/student/dashboard'),
  getMyPattern: () => request<MyPatternData>('/student/my-pattern'),
  getMirror: () => request<MirrorNotification | null>('/student/mirror'),
  respondToMirror: (id: number, choice: 'talk_to_someone' | 'just_for_me' | 'not_now', note?: string) =>
    request<MirrorNotification>(`/student/mirror/${id}/respond`, {
      method: 'POST',
      body: JSON.stringify({ choice, note, snooze_days: 7 }),
    }),
  getConsent: () => request<ConsentRecord>('/student/consent'),
  updateConsent: (data: Partial<ConsentRecord>) =>
    request<ConsentRecord>('/student/consent', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  createSupportRequest: (payload: Record<string, unknown>) =>
    request<SupportRequest>('/student/support-requests', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  listMySupportRequests: () => request<SupportRequest[]>('/student/support-requests'),
  getMySupportRequest: (id: number) => request<SupportRequest>(`/student/support-requests/${id}`),
  reportWorsening: (id: number, reason: string) =>
    request<SupportRequest>(`/student/support-requests/${id}/worsening`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
    }),
  getStudentNotifications: () => request<NotificationItem[]>('/student/notifications'),
  markStudentNotificationRead: (id: number) =>
    request<{ status: string }>(`/student/notifications/${id}/read`, { method: 'POST' }),

  // Counsellor endpoints
  getCounsellorDashboard: () => request<CounsellorDashboard>('/counsellor/dashboard'),
  listCounsellorCases: (params?: { status?: string; priority?: string; department_id?: string; search?: string }) => {
    const qs = new URLSearchParams();
    if (params?.status && params.status !== 'all') qs.set('status', params.status);
    if (params?.priority && params.priority !== 'all') qs.set('priority', params.priority);
    if (params?.department_id && params.department_id !== 'all') qs.set('department_id', params.department_id);
    if (params?.search) qs.set('search', params.search);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<CounsellorCaseSummary[]>(`/counsellor/cases${suffix}`);
  },
  getCounsellorCaseDetail: (id: number) => request<CounsellorCaseDetail>(`/counsellor/cases/${id}`),
  performCaseAction: (id: number, payload: Record<string, unknown>) =>
    request<CounsellorCaseDetail>(`/counsellor/cases/${id}/action`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  addCounsellorNote: (id: number, note_text: string) =>
    request<CounsellorNote>(`/counsellor/cases/${id}/notes`, {
      method: 'POST',
      body: JSON.stringify({ note_text }),
    }),
  listCounsellorFollowups: () => request<CounsellorFollowUpRow[]>('/counsellor/followups'),
  updateCounsellorFollowup: (id: number, status: string, note?: string) =>
    request('/counsellor/followups/' + id, {
      method: 'PATCH',
      body: JSON.stringify({ status, note }),
    }),
  getAggregateInsights: () => request<AggregateInsights>('/counsellor/insights'),
  getCounsellorNotifications: () => request<NotificationItem[]>('/counsellor/notifications'),
  markCounsellorNotificationRead: (id: number) =>
    request<{ status: string }>(`/counsellor/notifications/${id}/read`, { method: 'POST' }),
  updateCounsellorProfile: (payload: {
    is_available?: boolean;
    max_active_cases?: number;
    preferred_language?: 'en' | 'hi';
    voice_input_enabled?: boolean;
  }) =>
    request('/counsellor/profile', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
};
