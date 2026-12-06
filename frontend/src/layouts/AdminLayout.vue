<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const nav = [
  { name: 'Overview', to: '/', match: ['dashboard'] },
  { name: 'Reception', to: '/reception', match: ['reception'] },
  { name: 'Workshop', to: '/workshop', match: ['workshop'] },
  { name: 'Job cards', to: '/jobs', match: ['jobs', 'job-detail'] },
  { name: 'Customers', to: '/customers', match: ['customers', 'customer-detail'] },
  { name: 'Vehicles', to: '/vehicles', match: ['vehicles'] },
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
  <div class="ab-shell min-h-screen lg:grid lg:grid-cols-[248px_1fr]">
    <aside class="border-r border-white/10 bg-black text-neutral-300 lg:min-h-screen">
      <div class="px-5 py-5">
        <div class="flex items-center gap-3">
          <div class="flex h-9 w-9 items-center justify-center rounded-xl bg-[#c6a338] font-display text-sm font-bold text-black">
            AB
          </div>
          <div>
            <p class="font-display text-lg font-semibold tracking-tight text-white">AutoBay</p>
            <p class="text-xs text-neutral-500">Garage operations</p>
          </div>
        </div>
      </div>

      <nav class="space-y-1 px-3 pb-4">
        <RouterLink
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          class="block rounded-xl px-3 py-2.5 text-sm font-medium transition"
          :class="
            isActive(item.match)
              ? 'bg-[#c6a338] text-black'
              : 'text-neutral-300 hover:bg-white/5 hover:text-white'
          "
        >
          {{ item.name }}
        </RouterLink>
      </nav>

      <div class="mt-auto hidden px-4 pb-5 lg:block">
        <div class="rounded-xl border border-white/10 bg-white/5 p-3">
          <div class="flex items-center gap-2">
            <span class="ab-live-dot" />
            <p class="text-xs text-neutral-400">Online</p>
          </div>
          <p class="mt-2 text-sm font-medium text-white">{{ auth.user?.full_name }}</p>
          <p class="text-xs capitalize text-neutral-500">{{ auth.user?.roles?.[0]?.replaceAll('_', ' ') }}</p>
          <button
            class="mt-3 w-full rounded-lg border border-white/10 px-3 py-2 text-sm text-neutral-200 transition hover:bg-white/5"
            type="button"
            @click="onLogout"
          >
            Sign out
          </button>
        </div>
      </div>
    </aside>

    <div class="min-w-0 bg-[#f6f4ef]">
      <header class="sticky top-0 z-20 flex items-center justify-between gap-4 border-b border-[#e5e1d6] bg-[#fbf8f0]/90 px-5 py-3.5 backdrop-blur">
        <div>
          <p class="text-xs font-medium uppercase tracking-[0.14em] text-neutral-500">AutoBay</p>
          <p class="font-display text-base font-semibold text-black">{{ pageTitle }}</p>
        </div>
        <div class="flex items-center gap-2">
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
