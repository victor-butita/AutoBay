<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

type Mode = 'login' | 'register'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const intent = computed(() => String(route.query.intent || 'portal'))
const isStaffIntent = computed(() => intent.value === 'staff')

const mode = ref<Mode>('login')
const localError = ref<string | null>(null)

const loginForm = reactive({
  email: isStaffIntent.value ? 'owner@autobay.co.ke' : 'jane@example.com',
  password: 'ChangeMe123!',
})

const registerForm = reactive({
  full_name: '',
  email: '',
  phone: '',
  password: '',
})

const headline = computed(() => {
  switch (intent.value) {
    case 'book':
      return 'Sign in to book your service'
    case 'track':
      return 'Sign in to track your vehicle'
    case 'quote':
      return 'Sign in to review quotations'
    case 'pay':
      return 'Sign in to pay invoices'
    case 'staff':
      return 'Staff workspace sign in'
    default:
      return 'Sign in to your AutoBay portal'
  }
})

const subtitle = computed(() => {
  if (isStaffIntent.value) return 'Garage team access to reception, workshop, POS and analytics.'
  if (mode.value === 'register') return 'Create a customer account, then continue where you left off.'
  return 'Use your customer account to continue. New here? Create an account first.'
})

async function goAfterAuth() {
  const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : null
  if (redirect) {
    await router.push(redirect)
    return
  }
  await router.push(auth.isStaff ? { name: 'dashboard' } : { name: 'portal-home' })
}

async function onLogin() {
  localError.value = null
  try {
    await auth.login(loginForm.email.trim(), loginForm.password)
    await goAfterAuth()
  } catch {
    localError.value = auth.error || 'Unable to sign in'
  }
}

async function onRegister() {
  localError.value = null
  try {
    await http.post('/auth/register', {
      email: registerForm.email.trim(),
      password: registerForm.password,
      full_name: registerForm.full_name.trim(),
      phone: registerForm.phone.trim(),
    })
    await auth.login(registerForm.email.trim(), registerForm.password)
    await goAfterAuth()
  } catch (err) {
    localError.value = getErrorMessage(err, 'Unable to create account')
  }
}

function onSubmit() {
  if (mode.value === 'register') void onRegister()
  else void onLogin()
}
</script>

<template>
  <div class="relative flex min-h-screen items-center justify-center px-4 py-10">
    <div class="absolute inset-0 bg-[radial-gradient(circle_at_20%_15%,rgba(212,175,55,0.1),transparent_42%),#fcfbf8]" />

    <div class="relative z-10 w-full max-w-md overflow-hidden rounded-[1.5rem] border border-[#e8dfc4] bg-white shadow-[0_30px_60px_-36px_rgba(26,26,26,0.2)]">
      <div class="border-b border-[#e8dfc4] bg-[#faf7f0] px-6 py-7">
        <RouterLink to="/" class="inline-flex items-center gap-3">
          <div class="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#d4af37] font-display font-bold text-black">
            AB
          </div>
          <div>
            <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#b8962d]">AutoBay</p>
            <p class="text-sm text-black/50">Back to home</p>
          </div>
        </RouterLink>
        <h1 class="font-display mt-5 text-3xl font-semibold text-black">{{ headline }}</h1>
        <p class="mt-2 text-sm text-black/55">{{ subtitle }}</p>
      </div>

      <div v-if="!isStaffIntent" class="flex gap-2 border-b border-[#e8dfc4] px-6 pt-4">
        <button
          type="button"
          class="rounded-full px-3 py-1.5 text-sm font-semibold"
          :class="mode === 'login' ? 'bg-[#d4af37] text-black' : 'text-black/50'"
          @click="mode = 'login'"
        >
          Sign in
        </button>
        <button
          type="button"
          class="rounded-full px-3 py-1.5 text-sm font-semibold"
          :class="mode === 'register' ? 'bg-[#d4af37] text-black' : 'text-black/50'"
          @click="mode = 'register'"
        >
          Create account
        </button>
      </div>

      <form class="space-y-4 px-6 py-6" @submit.prevent="onSubmit">
        <template v-if="mode === 'register' && !isStaffIntent">
          <div>
            <label class="ab-label" for="full_name">Full name</label>
            <input id="full_name" v-model="registerForm.full_name" class="ab-input" required autocomplete="name" />
          </div>
          <div>
            <label class="ab-label" for="reg_phone">Phone</label>
            <input id="reg_phone" v-model="registerForm.phone" class="ab-input" required autocomplete="tel" placeholder="+2547…" />
          </div>
          <div>
            <label class="ab-label" for="reg_email">Email</label>
            <input id="reg_email" v-model="registerForm.email" class="ab-input" type="email" required autocomplete="email" />
          </div>
          <div>
            <label class="ab-label" for="reg_password">Password</label>
            <input id="reg_password" v-model="registerForm.password" class="ab-input" type="password" required minlength="8" autocomplete="new-password" />
          </div>
        </template>

        <template v-else>
          <div>
            <label class="ab-label" for="email">Email</label>
            <input id="email" v-model="loginForm.email" class="ab-input" type="email" required autocomplete="username" />
          </div>
          <div>
            <div class="mb-1.5 flex items-center justify-between gap-2">
              <label class="ab-label !mb-0" for="password">Password</label>
              <RouterLink
                class="text-xs font-semibold text-[#b8962d] hover:text-black"
                :to="{ name: 'forgot-password' }"
              >
                Forgot password?
              </RouterLink>
            </div>
            <input id="password" v-model="loginForm.password" class="ab-input" type="password" required autocomplete="current-password" />
          </div>
        </template>

        <p v-if="localError" class="rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">
          {{ localError }}
        </p>

        <button class="ab-btn ab-btn-primary w-full" type="submit" :disabled="auth.loading">
          {{
            auth.loading
              ? 'Please wait…'
              : mode === 'register'
                ? 'Create account & continue'
                : 'Continue'
          }}
        </button>

        <p v-if="!isStaffIntent" class="text-center text-xs text-black/45">
          Demo customer: jane@example.com / ChangeMe123!
        </p>
        <p v-else class="text-center text-xs text-black/45">
          Demo staff: owner@autobay.co.ke / ChangeMe123!
        </p>
      </form>
    </div>
  </div>
</template>
