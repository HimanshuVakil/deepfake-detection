import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const apiClient = {
  // Upload endpoints
  uploadImage: (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/upload/image', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  uploadVideo: (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/upload/video', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  // Detection endpoints
  detectImage: (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/detect/image', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  detectVideo: (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/detect/video', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  // Results endpoints
  getResults: (uploadId: number) => api.get(`/results/${uploadId}`),
  getUploads: () => api.get('/uploads'),

  // Social Media endpoints (Reddit, TikTok, YouTube)
  initializePlatforms: () =>
    api.post('/social-media/initialize'),

  searchSocialMedia: (params: {
    platform: string;
    search_query: string;
    search_type: string;
    limit: number;
  }) => api.post('/social-media/search', params),

  analyzeSearchResults: (searchId: number) =>
    api.post(`/social-media/analyze/${searchId}`),

  getPlatforms: () => api.get('/social-media/supported-platforms'),

  getPlatformInfo: (platform: string) =>
    api.get(`/social-media/platform-info/${platform}`),

  getAlerts: (platform?: string, onlyUnread?: boolean) =>
    api.get('/social-media/alerts', {
      params: { ...(platform && { platform }), ...(onlyUnread && { unread_only: onlyUnread }) },
    }),

  markAlertAsRead: (alertId: number) =>
    api.patch(`/social-media/alerts/${alertId}/read`),

  getSearchHistory: (limit?: number) =>
    api.get('/social-media/searches', {
      params: { ...(limit && { limit }) },
    }),

  getStats: () => api.get('/social-media/stats'),

  getMediaGallery: (params?: { platform?: string; deepfakes_only?: boolean; limit?: number }) =>
    api.get('/social-media/media', { params }),
};

export default apiClient;
