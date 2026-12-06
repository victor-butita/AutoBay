<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const nav = [
  { name: 'Overview', to: '/', match: ['dashboard'], hint: 'Pulse' },
  { name: 'Reception', to: '/reception', match: ['reception'], hint: 'Intake' },
  { name: 'Workshop', to: '/workshop', match: ['workshop'], hint: 'Board' },
  { name: 'Job cards', to: '/jobs', match: ['jobs', 'job-detail'], hint: 'Work' },
  { name: 'Customers', to: '/customers', match: ['customers', 'customer-detail'], hint: 'CRM' },
  { name: 'Vehicles', to: '/vehicles', match: ['vehicles'], hint: 'Fleet' },
]

const activeName = computed(() => String(route.name ?? ''))

function isActive(match: string[]) {
  return match.includes(activeName.value)
}

async function onLogout() {
  await auth.logout()
  await router.push({ name: 'login' })
}
</script>

<template>
  <div class="ab-shell min-h-screen lg:grid lg:grid-cols-[280px_1fr]">
    <aside class="relative overflow-hidden bg-ink-950 text-white lg:min-h-screen">
      <div class="pointer-events-none absolute inset-0 opacity-70">
        <div class="absolute -left-16 top-10 h-56 w-56 rounded-full bg-signal/20 blur-3xl" />
        <div class="absolute bottom-10 right-0 h-64 w-64 rounded-full bg-aqua/10 blur-3xl" />
        <div
          class="absolute inset-0 opacity-30"
          style="background-image: linear-gradient(rgba(255,255,255,0.04) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.04) 1px, transparent 1px); background-size: 36px 36px;"
        />
      </div>

      <div class="relative px-5 py-6">
        <div class="flex items-center gap-3">
          <div class="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-signal to-signal-dark font-display text-lg font-extrabold shadow-lg shadow-signal/30">
            A
          </div>
          <div>
            <p class="font-display text-xl font-extrabold tracking-tight">AutoBay</p>
            <p class="text-xs text-white/45">Garage operations</p>
          </div>
        </div>

        <div class="mt-6 flex items-center gap-2 rounded-2xl border border-white/10 bg-white/5 px-3 py-2.5">
          <span class="ab-live-dot" />
          <div>
            <p class="text-xs font-bold uppercase tracking-[0.16em] text-white/40">Floor status</p>
            <p class="text-sm text-white/80">Systems online</p>
          </div>
        </div>
      </div>

      <nav class="relative space-y-1 px-3 pb-6">
        <RouterLink
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          class="group flex items-center justify-between rounded-2xl px-3 py-3 transition"
          :class="
            isActive(item.match)
              ? 'bg-white text-ink-950 shadow-lg shadow-black/20'
              : 'text-white/65 hover:bg-white/8 hover:text-white'
          "
        >
          <span class="font-semibold">{{ item.name }}</span>
          <span
            class="text-[0.65rem] font-extrabold uppercase tracking-[0.14em]"
            :class="isActive(item.match) ? 'text-signal' : 'text-white/30 group-hover:text-white/50'"
          >
            {{ item.hint }}
          </span>
        </RouterLink>
      </nav>

      <div class="relative mt-auto hidden px-5 pb-6 lg:block">
        <div class="rounded-2xl border border-white/10 bg-white/5 p-4">
          <p class="text-xs font-extrabold uppercase tracking-[0.16em] text-white/35">Signed in</p>
          <p class="mt-1 font-semibold">{{ auth.user?.full_name }}</p>
          <p class="mt-1 text-sm text-white/45">{{ auth.user?.roles?.[0]?.replaceAll('_', ' ') }}</p>
          <button class="ab-btn ab-btn-ghost mt-4 w-full !bg-white/10 !text-white !border-white/10" type="button" @click="onLogout">
            Sign out
          </button>
        </div>
      </div>
    </aside>

    <div class="min-w-0">
      <header class="sticky top-0 z-20 flex items-center justify-between gap-4 border-b border-ink-900/8 bg-white/70 px-5 py-4 backdrop-blur-xl">
        <div>
          <p class="text-xs font-extrabold uppercase tracking-[0.18em] text-ink-500">Nairobi workshop</p>
          <p class="font-display text-lg font-bold text-ink-950">Command floor</p>
        </div>
        <div class="flex items-center gap-3">
          <RouterLink class="ab-btn ab-btn-primary hidden sm:inline-flex" :to="{ name: 'reception' }">
            New reception
          </RouterLink>
          <button class="ab-btn ab-btn-ghost lg:hidden" type="button" @click="onLogout">Sign out</button>
        </div>
      </header>

      <main class="px-4 py-6 sm:px-6 lg:px-8">
        <RouterView />
      </main>
    </div>
  </div>
</template>
