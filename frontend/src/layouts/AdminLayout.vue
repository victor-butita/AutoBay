<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const nav = [
  { name: 'Dashboard', to: '/app', match: ['dashboard'] },
  { name: 'Reception', to: '/app/reception', match: ['reception'] },
  { name: 'Queues', to: '/app/queues', match: ['queues'] },
  { name: 'Workshop', to: '/app/workshop', match: ['workshop'] },
  { name: 'Job cards', to: '/app/jobs', match: ['jobs', 'job-detail'] },
  { name: 'Inventory', to: '/app/inventory', match: ['inventory'] },
  { name: 'Procurement', to: '/app/procurement', match: ['procurement'] },
  { name: 'POS', to: '/app/billing', match: ['billing'] },
  { name: 'Analytics', to: '/app/analytics', match: ['analytics'] },
  { name: 'Users & roles', to: '/app/users', match: ['users-admin'] },
  { name: 'Customers', to: '/app/customers', match: ['customers', 'customer-detail'] },
  { name: 'Vehicles', to: '/app/vehicles', match: ['vehicles'] },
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
  await router.push({ name: 'landing' })
}
</script>

<template>
  <div class="ab-shell min-h-screen lg:grid lg:grid-cols-[250px_1fr]">
    <aside class="border-r border-[#e8dfc4] bg-white lg:min-h-screen">
      <div class="px-5 py-5">
        <div class="flex items-center gap-3">
          <div class="flex h-10 w-10 items-center justify-center rounded-2xl bg-[#d4af37] font-display text-sm font-bold text-black">
            AB
          </div>
          <div>
            <p class="font-display text-lg font-semibold tracking-tight text-black">AutoBay</p>
            <p class="text-xs font-medium text-[#b8962d]">Premium garage OS</p>
          </div>
        </div>
      </div>

      <nav class="space-y-1 px-3 pb-4">
        <RouterLink
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          class="block rounded-2xl px-3 py-2.5 text-sm font-semibold transition"
          :class="
            isActive(item.match)
              ? 'bg-[#f7f3e8] text-black ring-1 ring-[#d4af37]/45'
              : 'text-black/65 hover:bg-[#faf7f0] hover:text-black'
          "
        >
          {{ item.name }}
        </RouterLink>
      </nav>

      <div class="mt-auto hidden px-4 pb-5 lg:block">
        <div class="rounded-2xl border border-[#e8dfc4] bg-[#faf7f0] p-3">
          <div class="flex items-center gap-2">
            <span class="ab-live-dot" />
            <p class="text-xs font-semibold text-[#1a3a1f]">Online</p>
          </div>
          <p class="mt-2 text-sm font-semibold text-black">{{ auth.user?.full_name }}</p>
          <p class="text-xs capitalize text-black/55">{{ auth.user?.roles?.[0]?.replaceAll('_', ' ') }}</p>
          <button
            class="ab-btn ab-btn-ghost mt-3 w-full !rounded-xl"
            type="button"
            @click="onLogout"
          >
            Sign out
          </button>
        </div>
      </div>
    </aside>

    <div class="min-w-0">
      <header class="sticky top-0 z-20 flex items-center justify-between gap-4 border-b border-[#e8dfc4] bg-white/90 px-5 py-3.5 backdrop-blur">
        <div>
          <p class="text-xs font-semibold uppercase tracking-[0.14em] text-[#b8962d]">AutoBay</p>
          <p class="font-display text-base font-semibold text-black">{{ pageTitle }}</p>
        </div>
        <div class="flex items-center gap-3">
          <div class="hidden rounded-full border border-[#e8dfc4] bg-[#faf7f0] px-3 py-1.5 text-sm font-medium text-black md:block">
            {{ auth.user?.full_name }}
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
