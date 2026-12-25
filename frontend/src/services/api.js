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
