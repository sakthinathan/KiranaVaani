import axios from 'axios';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/+$/, '');
const TOKEN_STORAGE_KEY = 'kv_demo_token';

export function getAuthToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY) || '';
}

export function setAuthToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

export function resolveApiUrl(path) {
  if (!path) return '';
  if (path.startsWith('http://') || path.startsWith('https://')) return path;
  const full = `${API_BASE_URL}${path.startsWith('/') ? '' : '/'}${path}`;
  const token = getAuthToken();
  if (!token) return full;
  const sep = full.includes('?') ? '&' : '?';
  return `${full}${sep}token=${encodeURIComponent(token)}`;
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 95000,
});

api.interceptors.request.use((config) => {
  const token = getAuthToken();
  if (token) {
    config.headers = config.headers || {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err?.response?.status === 401 && !err?.config?.url?.includes('/api/auth/login')) {
      setAuthToken('');
      window.dispatchEvent(new Event('kv-auth-expired'));
    }
    return Promise.reject(err);
  }
);

export async function ensureDemoAuth(accountId = 'kirana_1') {
  if (getAuthToken()) return getAuthToken();
  try {
    const { data } = await api.post('/api/auth/demo-login', { account_id: accountId });
    if (data?.access_token) {
      setAuthToken(data.access_token);
      return data.access_token;
    }
  } catch {
    // Non-fatal if demo login is disabled in production
  }
  return '';
}

export async function loginWithCredentials(username, password) {
  const { data } = await api.post('/api/auth/login', { username, password });
  if (data?.access_token) setAuthToken(data.access_token);
  return data;
}

export async function demoLoginAccount(accountId) {
  const { data } = await api.post('/api/auth/demo-login', { account_id: accountId });
  if (data?.access_token) setAuthToken(data.access_token);
  return data;
}

export async function logoutSession() {
  try {
    await api.post('/api/auth/logout');
  } finally {
    setAuthToken('');
  }
}

export async function fetchCurrentUser() {
  const { data } = await api.get('/api/auth/me');
  return data.user;
}

export async function fetchLanguageMatrix() {
  const { data } = await api.get('/api/catalog/languages');
  return data.languages;
}

export async function fetchHealth() {
  const { data } = await api.get('/health');
  return data;
}

export async function fetchProVoices() {
  const { data } = await api.get('/api/tts/voices');
  return data;
}

export async function previewTTSChunks(payload) {
  const { data } = await api.post('/api/tts/preview-chunks', payload);
  return data;
}

export async function generateTTS(payload) {
  const { data } = await api.post('/api/tts', payload);
  return data;
}

export async function generateMultiTakeTTS(payload) {
  const { data } = await api.post('/api/tts/multi-take', payload);
  return data;
}

export async function fetchStores() {
  const { data } = await api.get('/api/catalog/stores');
  return data.stores;
}

export async function fetchProducts() {
  const { data } = await api.get('/api/catalog/products');
  return data;
}

export async function fetchDemoSamples() {
  const { data } = await api.get('/api/catalog/samples');
  return data;
}

export async function extractDocument(file, sourceLanguage = 'hi-IN') {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('source_language', sourceLanguage);
  formData.append('source_type', 'handwritten');
  const { data } = await api.post('/api/documents/extract', formData);
  return data;
}

export async function transcribeAudio(file, languageCode = 'unknown', mode = 'codemix') {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('language_code', languageCode);
  formData.append('mode', mode);
  const { data } = await api.post('/api/audio/transcribe', formData);
  return data;
}

export async function resolveOrder(payload) {
  const { data } = await api.post('/api/orders/resolve', payload);
  return data;
}

export async function createOrder(payload) {
  const { data } = await api.post('/api/orders', payload);
  return data;
}

export async function fetchOrders() {
  const { data } = await api.get('/api/orders');
  return data.orders;
}

export async function assessOrderWithPrism(payload) {
  const { data } = await api.post('/api/prism/assess', payload);
  return data;
}

export async function translateText(payload) {
  const { data } = await api.post('/api/translate', payload);
  return data;
}

export async function createWarehouseTicket(payload) {
  const { data } = await api.post('/api/warehouse/tickets', payload);
  return data;
}

export async function fetchWarehouseTickets(params = {}) {
  const { data } = await api.get('/api/warehouse/tickets', { params });
  return data.tickets;
}

export async function fetchWarehouseTicketDetail(ticketId) {
  const { data } = await api.get(`/api/warehouse/tickets/${ticketId}`);
  return data;
}

export async function updateWarehouseTicketStatus(ticketId, status, distributorId = 1) {
  const { data } = await api.put(`/api/warehouse/tickets/${ticketId}/status`, {
    status,
    distributor_id: distributorId,
  });
  return data;
}

export async function postDistributorResponse(ticketId, payload) {
  const { data } = await api.post(`/api/warehouse/tickets/${ticketId}/response`, payload);
  return data;
}

export async function createBroadcastCampaign(payload) {
  const { data } = await api.post('/api/broadcasts', payload);
  return data;
}

export async function fetchBroadcastCampaigns() {
  const { data } = await api.get('/api/broadcasts');
  return data.broadcasts;
}

export async function createLabSession(payload) {
  const { data } = await api.post('/api/lab/sessions', payload);
  return data;
}

export async function fetchLabSessions() {
  const { data } = await api.get('/api/lab/sessions');
  return data.sessions;
}

export async function fetchLabSessionDetail(sessionId) {
  const { data } = await api.get(`/api/lab/sessions/${sessionId}`);
  return data;
}

export async function rateLabTake(sessionId, payload) {
  const { data } = await api.post(`/api/lab/sessions/${sessionId}/rate`, payload);
  return data;
}

export async function commentLabSession(sessionId, payload) {
  const { data } = await api.post(`/api/lab/sessions/${sessionId}/comments`, payload);
  return data;
}

export async function deleteLabSession(sessionId) {
  const { data } = await api.delete(`/api/lab/sessions/${sessionId}`);
  return data;
}

export async function fetchPronunciationCases(payload = {}) {
  const { data } = await api.post('/api/lab/pronunciation-tests', payload);
  return data;
}

export async function runChunkingStressTests(customText = null) {
  const { data } = await api.post('/api/lab/chunking-tests', { custom_text: customText });
  return data;
}

export async function fetchSarvamIntegrations() {
  const { data } = await api.get('/api/integrations');
  return data.products;
}
