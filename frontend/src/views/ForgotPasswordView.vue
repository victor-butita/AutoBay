<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import { useToast } from '@/composables/useToast'

const router = useRouter()
const toast = useToast()
const loading = ref(false)
const error = ref<string | null>(null)
const message = ref<string | null>(null)
const resetUrl = ref<string | null>(null)
const form = reactive({ email: '' })

async function onSubmit() {
  loading.value = true
  error.value = null
  message.value = null
  resetUrl.value = null
  try {
    const { data } = await http.post<{
      message: string
      reset_token?: string | null
      reset_url?: string | null
    }>('/auth/forgot-password', { email: form.email.trim() })
    message.value = data.message
    resetUrl.value = data.reset_url || null
    toast.success(data.message || 'Check your email for reset instructions')
  } catch (err) {
    error.value = getErrorMessage(err, 'Unable to start password reset')
    toast.error(error.value)
  } finally {
    loading.value = false
  }
}

function openReset() {
  if (!resetUrl.value) return
  const url = new URL(resetUrl.value)
  void router.push({ path: url.pathname, query: Object.fromEntries(url.searchParams.entries()) })
}
</script>

<template>
  <div class="relative flex min-h-[100dvh] items-center justify-center px-4 py-8 sm:py-10">
    <div class="absolute inset-0 bg-[radial-gradient(circle_at_20%_15%,rgba(212,175,55,0.1),transparent_42%),#fcfbf8]" />
    <div class="relative z-10 w-full max-w-md overflow-hidden rounded-[1.5rem] border border-[#e8dfc4] bg-white shadow-[0_30px_60px_-36px_rgba(26,26,26,0.2)]">
      <div class="border-b border-[#e8dfc4] bg-[#faf7f0] px-5 py-6 sm:px-6 sm:py-7">
        <RouterLink to="/login" class="text-xs font-semibold uppercase tracking-[0.16em] text-[#b8962d]">
          ← Back to sign in
        </RouterLink>
        <h1 class="font-display mt-4 text-[1.7rem] font-semibold text-black sm:text-3xl">Forgot password</h1>
        <p class="mt-2 text-sm text-black/55">Enter your account email and we’ll prepare a reset link.</p>
      </div>

      <form class="space-y-4 px-5 py-6 sm:px-6" @submit.prevent="onSubmit">
        <div>
          <label class="ab-label" for="email">Email</label>
          <input id="email" v-model="form.email" class="ab-input" type="email" required autocomplete="email" />
        </div>
        <p v-if="error" class="rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">{{ error }}</p>
        <p v-if="message" class="rounded-xl bg-emerald-50 px-3 py-2 text-sm text-emerald-800">{{ message }}</p>
        <div v-if="resetUrl" class="rounded-xl border border-[#e8dfc4] bg-[#faf7f0] px-3 py-3 text-sm">
          <p class="font-semibold text-black">Your reset link</p>
          <p class="mt-1 break-all text-xs text-black/55">{{ resetUrl }}</p>
          <button class="ab-btn ab-btn-primary mt-3 w-full" type="button" @click="openReset">
            Continue to reset
          </button>
        </div>
        <button class="ab-btn ab-btn-primary w-full" type="submit" :disabled="loading">
          {{ loading ? 'Sending…' : 'Send reset link' }}
        </button>
      </form>
    </div>
  </div>
</template>
