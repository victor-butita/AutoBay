<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import { useToast } from '@/composables/useToast'

const route = useRoute()
const toast = useToast()
const router = useRouter()
const loading = ref(false)
const error = ref<string | null>(null)
const done = ref(false)
const form = reactive({
  token: typeof route.query.token === 'string' ? route.query.token : '',
  new_password: '',
  confirm: '',
})

const canSubmit = computed(
  () => form.token.length >= 20 && form.new_password.length >= 8 && form.new_password === form.confirm,
)

async function onSubmit() {
  if (!canSubmit.value) {
    error.value = 'Passwords must match and be at least 8 characters'
    return
  }
  loading.value = true
  error.value = null
  try {
    await http.post('/auth/reset-password', {
      token: form.token,
      new_password: form.new_password,
    })
    done.value = true
    toast.success('Password updated')
  } catch (err) {
    error.value = getErrorMessage(err, 'Unable to reset password')
    toast.error(error.value)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="relative flex min-h-[100dvh] items-center justify-center px-4 py-8 sm:py-10">
    <div class="absolute inset-0 bg-[radial-gradient(circle_at_20%_15%,rgba(212,175,55,0.1),transparent_42%),#fcfbf8]" />
    <div class="relative z-10 w-full max-w-md overflow-hidden rounded-[1.5rem] border border-[#e8dfc4] bg-white shadow-[0_30px_60px_-36px_rgba(26,26,26,0.2)]">
      <div class="border-b border-[#e8dfc4] bg-[#faf7f0] px-5 py-6 sm:px-6 sm:py-7">
        <h1 class="font-display text-[1.7rem] font-semibold text-black sm:text-3xl">Set a new password</h1>
        <p class="mt-2 text-sm text-black/55">Choose a password you’ll use to sign back in.</p>
      </div>

      <div v-if="done" class="space-y-4 px-5 py-6 sm:px-6">
        <p class="rounded-xl bg-emerald-50 px-3 py-2 text-sm text-emerald-800">Password updated.</p>
        <button class="ab-btn ab-btn-primary w-full" type="button" @click="router.push({ name: 'login' })">
          Sign in
        </button>
      </div>

      <form v-else class="space-y-4 px-5 py-6 sm:px-6" @submit.prevent="onSubmit">
        <div v-if="!route.query.token">
          <label class="ab-label" for="token">Reset token</label>
          <input id="token" v-model="form.token" class="ab-input" required />
        </div>
        <div>
          <label class="ab-label" for="new_password">New password</label>
          <input
            id="new_password"
            v-model="form.new_password"
            class="ab-input"
            type="password"
            required
            minlength="8"
            autocomplete="new-password"
          />
        </div>
        <div>
          <label class="ab-label" for="confirm">Confirm password</label>
          <input
            id="confirm"
            v-model="form.confirm"
            class="ab-input"
            type="password"
            required
            minlength="8"
            autocomplete="new-password"
          />
        </div>
        <p v-if="error" class="rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">{{ error }}</p>
        <button class="ab-btn ab-btn-primary w-full" type="submit" :disabled="loading || !canSubmit">
          {{ loading ? 'Saving…' : 'Update password' }}
        </button>
      </form>
    </div>
  </div>
</template>
