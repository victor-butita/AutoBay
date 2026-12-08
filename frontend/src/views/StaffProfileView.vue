<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import { useToast } from '@/composables/useToast'
import { useAuthStore } from '@/stores/auth'
import type { UserMe } from '@/types/api'

const auth = useAuthStore()
const toast = useToast()
const loading = ref(true)
const saving = ref(false)
const pwdSaving = ref(false)
const error = ref<string | null>(null)
const notice = ref<string | null>(null)

const profile = reactive({
  email: '',
  full_name: '',
  phone: '',
  roles: '' as string,
})

const password = reactive({
  current_password: '',
  new_password: '',
  confirm: '',
})

async function load() {
  loading.value = true
  error.value = null
  try {
    const { data } = await http.get<UserMe>('/auth/me')
    profile.email = data.email
    profile.full_name = data.full_name
    profile.phone = data.phone || ''
    profile.roles = data.roles.map((r) => r.replaceAll('_', ' ')).join(', ')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load profile')
  } finally {
    loading.value = false
  }
}

async function saveProfile() {
  saving.value = true
  error.value = null
  notice.value = null
  try {
    await http.patch<UserMe>('/auth/me', {
      full_name: profile.full_name,
      phone: profile.phone || null,
    })
    await auth.fetchMe()
    notice.value = 'Profile saved'
    toast.success('Profile saved')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to save profile')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

async function changePassword() {
  if (password.new_password !== password.confirm) {
    error.value = 'New passwords do not match'
    return
  }
  pwdSaving.value = true
  error.value = null
  notice.value = null
  try {
    await http.post('/auth/change-password', {
      current_password: password.current_password,
      new_password: password.new_password,
    })
    password.current_password = ''
    password.new_password = ''
    password.confirm = ''
    notice.value = 'Password updated'
    toast.success('Password updated')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to change password')
    toast.error(error.value)
  } finally {
    pwdSaving.value = false
  }
}

onMounted(() => void load())
</script>

<template>
  <div class="mx-auto max-w-2xl space-y-6">
    <section>
      <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#b8962d]">Account</p>
      <h1 class="font-display mt-1 text-3xl font-semibold text-black">Profile settings</h1>
      <p class="mt-2 text-sm text-black/55">Update your details and password. Every staff member can manage their own account.</p>
    </section>

    <p v-if="error" class="rounded-2xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{{ error }}</p>
    <p v-if="notice" class="rounded-2xl bg-[#eef5ef] px-4 py-3 text-sm text-[#1a3a1f]">{{ notice }}</p>
    <p v-if="loading" class="text-sm text-black/50">Loading…</p>

    <template v-else>
      <form class="ab-panel space-y-4 p-5" @submit.prevent="saveProfile">
        <div>
          <label class="ab-label">Email</label>
          <input class="ab-input bg-[#faf7f0]" :value="profile.email" disabled />
        </div>
        <div>
          <label class="ab-label">Role</label>
          <input class="ab-input bg-[#faf7f0] capitalize" :value="profile.roles || 'Staff'" disabled />
        </div>
        <div>
          <label class="ab-label">Full name</label>
          <input v-model="profile.full_name" class="ab-input" required minlength="2" />
        </div>
        <div>
          <label class="ab-label">Phone</label>
          <input v-model="profile.phone" class="ab-input" placeholder="+254…" />
        </div>
        <button class="ab-btn ab-btn-primary" type="submit" :disabled="saving">
          {{ saving ? 'Saving…' : 'Save profile' }}
        </button>
      </form>

      <form class="ab-panel space-y-4 p-5" @submit.prevent="changePassword">
        <h2 class="font-display text-xl font-semibold">Change password</h2>
        <div>
          <label class="ab-label">Current password</label>
          <input v-model="password.current_password" class="ab-input" type="password" required minlength="8" />
        </div>
        <div>
          <label class="ab-label">New password</label>
          <input v-model="password.new_password" class="ab-input" type="password" required minlength="8" />
        </div>
        <div>
          <label class="ab-label">Confirm new password</label>
          <input v-model="password.confirm" class="ab-input" type="password" required minlength="8" />
        </div>
        <button class="ab-btn ab-btn-primary" type="submit" :disabled="pwdSaving">
          {{ pwdSaving ? 'Updating…' : 'Update password' }}
        </button>
      </form>
    </template>
  </div>
</template>
