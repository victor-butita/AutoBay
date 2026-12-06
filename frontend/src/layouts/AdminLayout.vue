<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const nav = [
  { name: 'Dashboard', to: '/', match: ['dashboard'], icon: '◆' },
  { name: 'Reception', to: '/reception', match: ['reception'], icon: '▣' },
  { name: 'Workshop', to: '/workshop', match: ['workshop'], icon: '▥' },
  { name: 'Job cards', to: '/jobs', match: ['jobs', 'job-detail'], icon: '☰' },
  { name: 'Customers', to: '/customers', match: ['customers', 'customer-detail'], icon: '☺' },
  { name: 'Vehicles', to: '/vehicles', match: ['vehicles'], icon: '▣' },
]

const activeName = computed(() => String(route.name ?? ''))
const pageTitle = computed(() => {
  const current = nav.find((item) => item.match.includes(activeName.value))
  return current?.name || 'AutoBay'
})

function isActive(match: string[]) {
  return match.includes(activeName.value)
}

async function onLogout() {
  await auth.logout()
  await router.push({ name: 'login' })
}
</script>

<template>
  <div class="ab-shell min-h-screen lg:grid lg:grid-cols-[260px_1fr]">
    <aside class="border-r border-white/10 bg-black text-neutral-300 lg:min-h-screen">
      <div class="px-5 py-5">
        <div class="flex items-center gap-3">
          <div class="flex h-10 w-10 items-center justify-center rounded-2xl border border-[#d4af37]/40 bg-[#1a3a1f] font-display text-sm font-bold text-[#d4af37]">
            AB
          </div>
          <div>
            <p class="font-display text-lg font-semibold tracking-tight text-white">AutoBay</p>
            <p class="text-xs text-[#d4af37]/80">Smart garage platform</p>
          </div>
        </div>
      </div>

      <nav class="space-y-1 px-3 pb-4">
        <RouterLink
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          class="flex items-center gap-3 rounded-2xl px-3 py-2.5 text-sm font-semibold transition"
          :class="
            isActive(item.match)
              ? 'bg-[#d4af37] text-black shadow-[0_10px_24px_-16px_rgba(212,175,55,0.95)]'
              : 'text-neutral-300 hover:bg-white/5 hover:text-[#d4af37]'
          "
        >
          <span class="w-4 text-center text-xs opacity-80">{{ item.icon }}</span>
          <span>{{ item.name }}</span>
        </RouterLink>
      </nav>

      <div class="mt-auto hidden px-4 pb-5 lg:block">
        <div class="rounded-2xl border border-[#d4af37]/20 bg-[#1a3a1f]/40 p-3">
          <div class="flex items-center gap-2">
            <span class="ab-live-dot" />
            <p class="text-xs text-neutral-400">Online</p>
          </div>
          <p class="mt-2 text-sm font-semibold text-white">{{ auth.user?.full_name }}</p>
          <p class="text-xs capitalize text-[#d4af37]/80">{{ auth.user?.roles?.[0]?.replaceAll('_', ' ') }}</p>
          <button
            class="mt-3 w-full rounded-xl border border-white/10 px-3 py-2 text-sm text-neutral-200 transition hover:border-[#d4af37]/40 hover:text-[#d4af37]"
            type="button"
            @click="onLogout"
          >
            Sign out
          </button>
        </div>
      </div>
    </aside>

    <div class="min-w-0 bg-[#f7f8f6]">
      <header class="sticky top-0 z-20 flex items-center justify-between gap-4 border-b border-[#e7ebe6] bg-white/90 px-5 py-3.5 backdrop-blur">
        <div>
          <p class="text-xs font-semibold uppercase tracking-[0.14em] text-[#1a3a1f]/70">AutoBay</p>
          <p class="font-display text-base font-semibold text-black">{{ pageTitle }}</p>
        </div>
        <div class="flex items-center gap-3">
          <div class="hidden items-center gap-2 rounded-full border border-[#e7ebe6] bg-white px-3 py-1.5 md:flex">
            <span class="ab-live-dot" />
            <span class="text-sm text-neutral-600">{{ auth.user?.full_name }}</span>
          </div>
          <RouterLink class="ab-btn ab-btn-primary hidden sm:inline-flex" :to="{ name: 'reception' }">
            New job card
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
