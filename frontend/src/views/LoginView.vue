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
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/'
    await router.push(redirect)
  } catch {
    localError.value = auth.error || 'Unable to sign in'
  }
}
</script>

<template>
  <div class="relative flex min-h-screen items-center justify-center px-4 py-10">
    <div class="absolute inset-0 bg-[radial-gradient(circle_at_20%_20%,rgba(31,111,235,0.18),transparent_35%),linear-gradient(135deg,#0b1f3a_0%,#122a4a_45%,#071525_100%)]" />
    <div class="relative w-full max-w-md overflow-hidden rounded-2xl border border-white/10 bg-white shadow-2xl shadow-navy-950/30">
      <div class="bg-navy-900 px-6 py-8 text-white">
        <p class="text-xs uppercase tracking-[0.28em] text-white/50">AutoBay</p>
        <h1 class="mt-2 text-3xl font-semibold">Staff sign in</h1>
        <p class="mt-2 text-sm text-white/70">Manage customers, vehicles and workshop operations.</p>
      </div>

      <form class="space-y-4 px-6 py-6" @submit.prevent="onSubmit">
        <div>
          <label class="mb-1 block text-sm font-medium text-ink-700" for="email">Email</label>
          <input
            id="email"
            v-model="email"
            class="w-full rounded-lg border border-slate-300 px-3 py-2 outline-none ring-accent-500 focus:ring-2"
            type="email"
            required
            autocomplete="username"
          />
        </div>
        <div>
          <label class="mb-1 block text-sm font-medium text-ink-700" for="password">Password</label>
          <input
            id="password"
            v-model="password"
            class="w-full rounded-lg border border-slate-300 px-3 py-2 outline-none ring-accent-500 focus:ring-2"
            type="password"
            required
            autocomplete="current-password"
          />
        </div>

        <p v-if="localError" class="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
          {{ localError }}
        </p>

        <button
          class="w-full rounded-lg bg-accent-500 px-4 py-2.5 font-semibold text-white transition hover:bg-accent-600 disabled:opacity-60"
          type="submit"
          :disabled="auth.loading"
        >
          {{ auth.loading ? 'Signing in…' : 'Sign in' }}
        </button>

        <p class="text-xs leading-5 text-slate-500">
          Seeded owner account is prefilled for local development. Change the password before any Host Africa production deploy.
        </p>
      </form>
    </div>
  </div>
</template>
