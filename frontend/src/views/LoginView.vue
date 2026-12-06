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
  <div class="relative min-h-screen overflow-hidden">
    <div class="absolute inset-0 bg-ink-950" />
    <div class="absolute inset-0">
      <div class="absolute -left-24 top-0 h-[42rem] w-[42rem] rounded-full bg-signal/25 blur-[120px]" />
      <div class="absolute bottom-0 right-0 h-[36rem] w-[36rem] rounded-full bg-aqua/20 blur-[110px]" />
      <div
        class="absolute inset-0 opacity-40"
        style="background-image: linear-gradient(rgba(255,255,255,0.05) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.05) 1px, transparent 1px); background-size: 56px 56px;"
      />
    </div>

    <div class="relative z-10 mx-auto grid min-h-screen max-w-6xl items-center gap-10 px-5 py-12 lg:grid-cols-[1.15fr_0.85fr]">
      <section class="ab-fade-up text-white">
        <p class="text-xs font-extrabold uppercase tracking-[0.28em] text-white/45">AutoBay</p>
        <h1 class="font-display mt-4 max-w-xl text-5xl font-extrabold leading-[1.02] tracking-tight sm:text-6xl">
          Run the bay with clarity from gate to handover.
        </h1>
        <p class="mt-5 max-w-lg text-lg leading-relaxed text-white/65">
          Reception, diagnostics, approvals and workshop flow in one precise operations surface — built for Kenyan garages.
        </p>
        <div class="mt-8 flex flex-wrap gap-3 text-sm text-white/55">
          <span class="rounded-full border border-white/10 bg-white/5 px-3 py-1">Job cards</span>
          <span class="rounded-full border border-white/10 bg-white/5 px-3 py-1">Workshop board</span>
          <span class="rounded-full border border-white/10 bg-white/5 px-3 py-1">Customer transparency</span>
        </div>
      </section>

      <section class="ab-fade-up ab-fade-up-delay-1 overflow-hidden rounded-[1.75rem] border border-white/10 bg-white shadow-[0_40px_80px_-40px_rgba(0,0,0,0.65)]">
        <div class="border-b border-ink-900/5 bg-gradient-to-br from-ink-950 to-ink-800 px-6 py-7 text-white">
          <p class="text-xs font-extrabold uppercase tracking-[0.22em] text-white/40">Staff access</p>
          <h2 class="font-display mt-2 text-3xl font-bold">Sign in</h2>
          <p class="mt-2 text-sm text-white/60">Use your garage credentials to open the floor.</p>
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

          <p v-if="localError" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">
            {{ localError }}
          </p>

          <button class="ab-btn ab-btn-primary w-full" type="submit" :disabled="auth.loading">
            {{ auth.loading ? 'Opening floor…' : 'Enter AutoBay' }}
          </button>

          <p class="text-xs leading-5 text-ink-500">
            Local seed: <span class="font-semibold text-ink-800">owner@autobay.co.ke</span> / ChangeMe123!
          </p>
        </form>
      </section>
    </div>
  </div>
</template>
