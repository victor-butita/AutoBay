import axios, { type AxiosError, type InternalAxiosRequestConfig } from 'axios'

import type { ApiError, TokenResponse } from '@/types/api'

const ACCESS_KEY = 'autobay_access_token'
const REFRESH_KEY = 'autobay_refresh_token'

export const tokenStorage = {
  getAccess: () => localStorage.getItem(ACCESS_KEY),
  getRefresh: () => localStorage.getItem(REFRESH_KEY),
  setTokens: (tokens: TokenResponse) => {
    localStorage.setItem(ACCESS_KEY, tokens.access_token)
    localStorage.setItem(REFRESH_KEY, tokens.refresh_token)
  },
  clear: () => {
    localStorage.removeItem(ACCESS_KEY)
    localStorage.removeItem(REFRESH_KEY)
  },
}

export const http = axios.create({
  baseURL: '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
})

http.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = tokenStorage.getAccess()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  if (typeof FormData !== 'undefined' && config.data instanceof FormData) {
    // Let the browser set multipart boundary.
    delete config.headers['Content-Type']
  }
  return config
})

let refreshPromise: Promise<string | null> | null = null

async function refreshAccessToken(): Promise<string | null> {
  const refresh = tokenStorage.getRefresh()
  if (!refresh) return null
  try {
    const { data } = await axios.post<TokenResponse>('/api/v1/auth/refresh', {
      refresh_token: refresh,
    })
    tokenStorage.setTokens(data)
    return data.access_token
  } catch {
    tokenStorage.clear()
    return null
  }
}

http.interceptors.response.use(
  (response) => response,
  async (error: AxiosError<ApiError>) => {
    const original = error.config
    if (!original || error.response?.status !== 401 || (original as { _retry?: boolean })._retry) {
      return Promise.reject(error)
    }
    ;(original as { _retry?: boolean })._retry = true
    refreshPromise ??= refreshAccessToken().finally(() => {
      refreshPromise = null
    })
    const access = await refreshPromise
    if (!access) {
      return Promise.reject(error)
    }
    original.headers.Authorization = `Bearer ${access}`
    return http(original)
  },
)

export function getErrorMessage(error: unknown, fallback = 'Something went wrong'): string {
  if (axios.isAxiosError<ApiError>(error)) {
    const data = error.response?.data
    if (data?.message) return data.message
    if (typeof data?.detail === 'string') return data.detail
    if (Array.isArray(data?.detail) && data.detail[0]?.msg) return data.detail[0].msg
  }
  if (error instanceof Error) return error.message
  return fallback
}
