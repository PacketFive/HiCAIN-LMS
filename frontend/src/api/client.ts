import axios from 'axios'
import { useAuthStore } from '../store/authStore'

export const api = axios.create({
  baseURL: '/api/v1',
  headers: { 'Content-Type': 'application/json' },
})

// Attach Bearer token
api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Auto-refresh on 401
api.interceptors.response.use(
  (r) => r,
  async (error) => {
    const original = error.config
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true
      const { refreshToken, setTokens, logout } = useAuthStore.getState()
      if (refreshToken) {
        try {
          const { data } = await axios.post('/api/v1/auth/refresh', { refresh_token: refreshToken })
          setTokens(data.access_token, data.refresh_token)
          original.headers.Authorization = `Bearer ${data.access_token}`
          return api(original)
        } catch {
          logout()
        }
      } else {
        logout()
      }
    }
    return Promise.reject(error)
  },
)

// ── Auth ────────────────────────────────────────────────────────────────────

export const authApi = {
  register: (data: { username: string; email: string; password: string; full_name?: string }) =>
    api.post('/auth/register', data),
  verifyEmail: (email: string, code: string) =>
    api.post('/auth/verify-email', { email, code }),
  login: (username: string, password: string) =>
    api.post('/auth/login', { username, password }),
  me: () => api.get('/auth/me'),
  updateMe: (data: Partial<{ full_name: string; bio: string; avatar_url: string }>) =>
    api.patch('/auth/me', data),
  googleLoginUrl: () => api.get<{ redirect_url: string; state: string }>('/auth/google'),
  googleCallback: (code: string, state: string) =>
    api.get<{ access_token: string; refresh_token: string; expires_in: number; is_new_user: boolean }>(
      `/auth/google/callback?code=${encodeURIComponent(code)}&state=${encodeURIComponent(state)}`
    ),
}

// ── Courses ─────────────────────────────────────────────────────────────────

export const coursesApi = {
  list: (params?: { page?: number; tag?: string; level?: string; search?: string }) =>
    api.get('/courses', { params }),
  get: (slug: string) => api.get(`/courses/${slug}`),
  create: (data: object) => api.post('/courses', data),
  update: (slug: string, data: object) => api.patch(`/courses/${slug}`, data),
  delete: (slug: string) => api.delete(`/courses/${slug}`),
  enroll: (slug: string) => api.post(`/courses/${slug}/enroll`),
  getLesson: (slug: string, lessonId: string) => api.get(`/courses/${slug}/lessons/${lessonId}`),
  updateProgress: (slug: string, lessonId: string, completed: boolean, watchSeconds = 0) =>
    api.post(`/courses/${slug}/lessons/${lessonId}/progress?completed=${completed}&watch_seconds=${watchSeconds}`),
  getCourseProgress: (slug: string) => api.get(`/courses/${slug}/progress`),
}

// ── Quizzes ──────────────────────────────────────────────────────────────────

export const quizApi = {
  get: (slug: string, lessonId: string) => api.get(`/courses/${slug}/lessons/${lessonId}/quiz`),
  submit: (slug: string, lessonId: string, answers: Record<string, string[]>) =>
    api.post(`/courses/${slug}/lessons/${lessonId}/quiz/submit`, { answers }),
}

// ── Certificates ─────────────────────────────────────────────────────────────

export const certificatesApi = {
  myCertificates: () => api.get('/users/me/certificates'),
  verify: (token: string) => api.get(`/certificates/${token}/verify`),
  downloadPdf: (token: string) => api.get(`/certificates/${token}/pdf`, { responseType: 'blob' }),
}

// ── Admin ────────────────────────────────────────────────────────────────────

export const adminApi = {
  getStats: () => api.get('/admin/stats'),
  listUsers: (skip = 0, limit = 100) => api.get('/admin/users', { params: { skip, limit } }),
  updateUser: (userId: string, data: { role?: string; is_active?: boolean; email_verified?: boolean }) =>
    api.patch(`/admin/users/${userId}`, data),
  deleteUser: (userId: string) => api.delete(`/admin/users/${userId}`),
  listCourses: (skip = 0, limit = 100) => api.get('/admin/courses', { params: { skip, limit } }),
  updateCourse: (courseId: string, data: { is_published?: boolean }) =>
    api.patch(`/admin/courses/${courseId}`, data),
  deleteCourse: (courseId: string) => api.delete(`/admin/courses/${courseId}`),
}
