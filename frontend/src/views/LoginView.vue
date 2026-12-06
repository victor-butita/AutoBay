<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const email = ref('owner@autobay.co.ke')
const password = ref('ChangeMe123!')
const localError = ref<string | null>(null)

async function onSubmit() {
  localError.value = null
  try {
    await auth.login(email.value.trim(), password.value)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : null
    if (redirect) {
      await router.push(redirect)
      return
    }
    await router.push(auth.isStaff ? { name: 'dashboard' } : { name: 'portal-home' })
  } catch {
    localError.value = auth.error || 'Unable to sign in'
  }
}
</script>

<template>
  <div class="relative flex min-h-screen items-center justify-center px-4 py-10">
    <div class="absolute inset-0 bg-[radial-gradient(circle_at_20%_15%,rgba(212,175,55,0.1),transparent_42%),#fcfbf8]" />

    <div class="relative z-10 w-full max-w-md overflow-hidden rounded-[1.5rem] border border-[#e8dfc4] bg-white shadow-[0_30px_60px_-36px_rgba(26,26,26,0.2)]">
      <div class="border-b border-[#e8dfc4] bg-[#faf7f0] px-6 py-7">
        <div class="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#d4af37] font-display font-bold text-black">
          AB
        </div>
        <p class="mt-4 text-xs font-semibold uppercase tracking-[0.16em] text-[#b8962d]">AutoBay</p>
        <h1 class="font-display mt-2 text-3xl font-semibold text-black">Welcome back</h1>
        <p class="mt-2 text-sm text-black/55">Sign in to your bright garage operations workspace.</p>
      </div>

      <form class="space-y-4 px-6 py-6" @submit.prevent="onSubmit">
        <div>
          <label class="ab-label" for="email">Email</label>
          <input id="email" v-model="email" class="ab-input" type="email" required autocomplete="username" />
        </div>
        <div>
          <label class="ab-label" for="password">Password</label>
          <input id="password" v-model="password" class="ab-input" type="password" required autocomplete="current-password" />
        </div>

        <p v-if="localError" class="rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">
          {{ localError }}
        </p>

        <button class="ab-btn ab-btn-primary w-full" type="submit" :disabled="auth.loading">
          {{ auth.loading ? 'Signing in…' : 'Sign in' }}
        </button>
      </form>
    </div>
  </div>
</template>
