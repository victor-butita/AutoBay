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
  <div class="relative flex min-h-screen items-center justify-center bg-black px-4 py-10">
    <div class="absolute inset-0 bg-[radial-gradient(circle_at_top,rgba(198,163,56,0.18),transparent_40%),radial-gradient(circle_at_bottom_right,rgba(31,122,77,0.14),transparent_35%)]" />

    <div class="relative z-10 grid w-full max-w-5xl overflow-hidden rounded-2xl border border-white/10 bg-white shadow-2xl lg:grid-cols-[1.05fr_0.95fr]">
      <section class="hidden bg-black px-8 py-10 text-white lg:flex lg:flex-col lg:justify-between">
        <div>
          <p class="text-xs font-semibold uppercase tracking-[0.2em] text-[#c6a338]">AutoBay</p>
          <h1 class="font-display mt-4 max-w-md text-4xl font-semibold leading-tight tracking-tight">
            Garage operations, clearly organised.
          </h1>
          <p class="mt-4 max-w-sm text-sm leading-relaxed text-neutral-400">
            Reception, job cards and workshop flow in one place — built for day-to-day workshop work.
          </p>
        </div>
        <div class="flex gap-2 text-xs text-neutral-400">
          <span class="rounded-full border border-white/10 px-3 py-1">Job cards</span>
          <span class="rounded-full border border-[#1f7a4d]/40 px-3 py-1 text-[#8fd0ad]">Workshop</span>
          <span class="rounded-full border border-[#c6a338]/30 px-3 py-1 text-[#e2cc7a]">CRM</span>
        </div>
      </section>

      <section class="bg-[#fbf8f0] px-6 py-8 sm:px-8">
        <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#a88620]">Staff sign in</p>
        <h2 class="font-display mt-2 text-3xl font-semibold text-black">Welcome back</h2>
        <p class="mt-2 text-sm text-neutral-500">Sign in to continue to the operations console.</p>

        <form class="mt-8 space-y-4" @submit.prevent="onSubmit">
          <div>
            <label class="ab-label" for="email">Email</label>
            <input id="email" v-model="email" class="ab-input" type="email" required autocomplete="username" />
          </div>
          <div>
            <label class="ab-label" for="password">Password</label>
            <input id="password" v-model="password" class="ab-input" type="password" required autocomplete="current-password" />
          </div>

          <p v-if="localError" class="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
            {{ localError }}
          </p>

          <button class="ab-btn ab-btn-primary w-full" type="submit" :disabled="auth.loading">
            {{ auth.loading ? 'Signing in…' : 'Sign in' }}
          </button>

          <p class="text-xs leading-5 text-neutral-500">
            Local seed: <span class="font-medium text-neutral-700">owner@autobay.co.ke</span> / ChangeMe123!
          </p>
        </form>
      </section>
    </div>
  </div>
</template>
