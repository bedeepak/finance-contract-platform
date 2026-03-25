import axios from 'axios';
import Cookies from 'js-cookie';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export const api = axios.create({
  baseURL: API_URL,
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.request.use((config) => {
  const token = Cookies.get('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (error) => {
    if (error.response?.status === 401) {
      Cookies.remove('token');
      if (typeof window !== 'undefined') window.location.href = '/auth';
    }
    return Promise.reject(error);
  }
);

// ─── Auth ─────────────────────────────────────────────────────────────────────

export const authApi = {
  register: (data: { email: string; password: string; full_name?: string }) =>
    api.post('/api/auth/register', data),
  sendOtp: (email: string) => api.post('/api/auth/send-otp', { email }),
  verifyOtp: (email: string, otp: string) =>
    api.post('/api/auth/verify-otp', { email, otp }),
  login: (email: string, password: string) =>
    api.post('/api/auth/login', { email, password }),
  me: () => api.get('/api/auth/me'),
};

// ─── Contracts ────────────────────────────────────────────────────────────────

export const contractsApi = {
  upload: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return api.post('/api/contracts/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  list: () => api.get('/api/contracts/'),
  get: (id: number) => api.get(`/api/contracts/${id}`),
  delete: (id: number) => api.delete(`/api/contracts/${id}`),
};

// ─── Analysis ─────────────────────────────────────────────────────────────────

export const analysisApi = {
  run: (contractId: number, generateAi = true) =>
    api.post('/api/analysis/run', {
      contract_id: contractId,
      generate_ai_explanations: generateAi,
    }),
  getGap: (contractId: number) => api.get(`/api/analysis/gap/${contractId}`),
};

// ─── Clauses ──────────────────────────────────────────────────────────────────

export const clausesApi = {
  getByContract: (contractId: number, filters?: { risk_level?: string; clause_type?: string }) =>
    api.get(`/api/clauses/${contractId}`, { params: filters }),
  getById: (clauseId: number) => api.get(`/api/clauses/detail/${clauseId}`),
};

// ─── Review ───────────────────────────────────────────────────────────────────

export const reviewApi = {
  update: (clauseId: number, data: { review_status?: string; reviewer_comment?: string }) =>
    api.patch(`/api/review/${clauseId}`, data),
  getQueue: (contractId: number) => api.get(`/api/review/contract/${contractId}`),
};

// ─── Export ───────────────────────────────────────────────────────────────────

export const exportApi = {
  downloadReport: async (contractId: number, filename: string) => {
    const response = await api.get(`/api/export/report/${contractId}`, {
      responseType: 'blob',
    });
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};
