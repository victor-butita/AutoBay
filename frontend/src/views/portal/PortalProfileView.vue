<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import { useToast } from '@/composables/useToast'
import { useAuthStore } from '@/stores/auth'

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
  first_name: '',
  last_name: '',
  alternate_phone: '',
  address_line: '',
  city: '',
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
    const { data } = await http.get<typeof profile & { email: string }>('/portal/profile')
    Object.assign(profile, {
      email: data.email,
      full_name: data.full_name,
      phone: data.phone || '',
      first_name: data.first_name,
      last_name: data.last_name,
      alternate_phone: data.alternate_phone || '',
      address_line: data.address_line || '',
      city: data.city || '',
    })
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
    const { data } = await http.patch('/portal/profile', {
      full_name: profile.full_name,
      phone: profile.phone || null,
      first_name: profile.first_name,
      last_name: profile.last_name,
      alternate_phone: profile.alternate_phone || null,
      address_line: profile.address_line || null,
      city: profile.city || null,
    })
    Object.assign(profile, {
      full_name: data.full_name,
      phone: data.phone || '',
      first_name: data.first_name,
      last_name: data.last_name,
      alternate_phone: data.alternate_phone || '',
      address_line: data.address_line || '',
      city: data.city || '',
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
  <div class="space-y-8">
    <section>
      <p class="text-xs font-bold uppercase tracking-[0.16em] text-[#b8962d]">Account</p>
      <h1 class="font-display mt-1 text-3xl font-semibold text-black">Your profile</h1>
      <p class="mt-2 text-sm text-black/55">Keep your contact details current so the bay can reach you.</p>
    </section>

    <p v-if="error" class="rounded-2xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{{ error }}</p>
    <p v-if="notice" class="rounded-2xl bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{{ notice }}</p>
    <p v-if="loading" class="text-sm text-black/50">Loading profile…</p>

    <template v-else>
      <form class="grid gap-4 rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 sm:grid-cols-2" @submit.prevent="saveProfile">
        <div>
          <label class="ab-label">Email</label>
          <input class="ab-input bg-[#faf7f0]" :value="profile.email" disabled />
        </div>
        <div>
          <label class="ab-label">Phone</label>
          <input v-model="profile.phone" class="ab-input" required />
        </div>
        <div>
          <label class="ab-label">First name</label>
          <input v-model="profile.first_name" class="ab-input" required />
        </div>
        <div>
          <label class="ab-label">Last name</label>
          <input v-model="profile.last_name" class="ab-input" required />
        </div>
        <div class="sm:col-span-2">
          <label class="ab-label">Display name</label>
          <input v-model="profile.full_name" class="ab-input" required />
        </div>
        <div>
          <label class="ab-label">Alternate phone</label>
          <input v-model="profile.alternate_phone" class="ab-input" />
        </div>
        <div>
          <label class="ab-label">City</label>
          <input v-model="profile.city" class="ab-input" />
        </div>
        <div class="sm:col-span-2">
          <label class="ab-label">Address</label>
          <input v-model="profile.address_line" class="ab-input" />
        </div>
        <button class="ab-btn ab-btn-primary !rounded-2xl sm:col-span-2" type="submit" :disabled="saving">
          {{ saving ? 'Saving…' : 'Save profile' }}
        </button>
      </form>

      <form class="grid gap-4 rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 sm:grid-cols-2" @submit.prevent="changePassword">
        <h2 class="font-display text-xl font-semibold sm:col-span-2">Change password</h2>
        <div class="sm:col-span-2">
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
        <button class="ab-btn ab-btn-primary !rounded-2xl sm:col-span-2" type="submit" :disabled="pwdSaving">
          {{ pwdSaving ? 'Updating…' : 'Update password' }}
        </button>
      </form>
    </template>
  </div>
</template>
