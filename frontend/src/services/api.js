import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '';

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 95000,
});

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
