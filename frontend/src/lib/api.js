const rawBackendUrl = (process.env.REACT_APP_BACKEND_URL || '').trim().replace(/\/+$/, '');

export const BACKEND_URL = rawBackendUrl;
export const API_URL = rawBackendUrl ? `${rawBackendUrl}/api` : '/api';
