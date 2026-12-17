import axios from 'axios'
const api = axios.create({ baseURL: import.meta.env.VITE_API_URL ?? '' })
export const errMsg = (e) => { const d = e?.response?.data?.detail; if (typeof d === 'string') return d; if (d) return 'Invalid request: ' + JSON.stringify(d).slice(0, 200); if (e?.response) return `Server error (${e.response.status}). Check the backend terminal for details.`; return 'Cannot reach the backend. Make sure it is running and VITE_API_URL points to it.' }
export const upload = (file, sheet) => { const f = new FormData(); f.append('file', file); return api.post('/upload', f, { params: sheet ? { sheet } : {} }).then(r => r.data) }
export const preview = (id) => api.get(`/preview/${id}`).then(r => r.data)
export const clean = (id) => api.post(`/clean/${id}`).then(r => r.data)
export const analyze = (id, params) => api.get(`/analyze/${id}`, { params }).then(r => r.data)
export const reportUrl = (id, kind, p = {}) => `${api.defaults.baseURL}/download-${kind}/${id}?${new URLSearchParams(Object.entries(p).filter(([, v]) => v))}`