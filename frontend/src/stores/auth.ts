import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import { getErrorMessage, http, tokenStorage } from '@/api/http'
import type { TokenResponse, UserMe } from '@/types/api'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<UserMe | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  const isAuthenticated = computed(() => Boolean(user.value || tokenStorage.getAccess()))
  const isStaff = computed(() => Boolean(user.value?.is_staff))

  async function fetchMe() {
    if (!tokenStorage.getAccess()) {
      user.value = null
      return null
    }
    const { data } = await http.get<UserMe>('/auth/me')
    user.value = data
    return data
  }

  async function login(email: string, password: string) {
    loading.value = true
    error.value = null
    try {
      const { data } = await http.post<TokenResponse>('/auth/login', { email, password })
      tokenStorage.setTokens(data)
      await fetchMe()
    } catch (err) {
      error.value = getErrorMessage(err, 'Login failed')
      throw err
    } finally {
      loading.value = false
    }
  }

  async function logout() {
    const refresh = tokenStorage.getRefresh()
    try {
      if (refresh) {
        await http.post('/auth/logout', { refresh_token: refresh })
      }
    } catch {
      // Ignore logout API failures; clear local session anyway.
    } finally {
      tokenStorage.clear()
      user.value = null
    }
  }

  function hasPermission(code: string) {
    const permissions = user.value?.permissions ?? []
    return permissions.includes('system.admin') || permissions.includes(code)
  }

  return {
    user,
    loading,
    error,
    isAuthenticated,
    isStaff,
    fetchMe,
    login,
    logout,
    hasPermission,
  }
})
