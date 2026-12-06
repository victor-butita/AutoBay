<script setup lang="ts">
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()

async function onLogout() {
  await auth.logout()
  await router.push({ name: 'landing' })
}
</script>

<template>
  <div class="ab-shell min-h-screen">
    <header class="border-b border-[#e8dfc4] bg-white/90 backdrop-blur">
      <div class="mx-auto flex max-w-5xl items-center justify-between gap-4 px-4 py-4 sm:px-6">
        <RouterLink class="flex items-center gap-3" :to="{ name: 'portal-home' }">
          <div class="flex h-10 w-10 items-center justify-center rounded-2xl bg-[#d4af37] font-display text-sm font-bold text-black">
            AB
          </div>
          <div>
            <p class="font-display text-lg font-semibold text-black">AutoBay</p>
            <p class="text-xs text-[#b8962d]">Customer portal</p>
          </div>
        </RouterLink>
        <div class="flex items-center gap-3">
          <p class="hidden text-sm font-medium text-black sm:block">{{ auth.user?.full_name }}</p>
          <button class="ab-btn ab-btn-ghost" type="button" @click="onLogout">Sign out</button>
        </div>
      </div>
    </header>
    <main class="mx-auto max-w-5xl px-4 py-6 sm:px-6">
      <nav class="mb-6 flex flex-wrap gap-2">
        <RouterLink
          class="rounded-full px-4 py-2 text-sm font-semibold"
          :class="$route.name === 'portal-home' ? 'bg-[#f7f3e8] text-black ring-1 ring-[#d4af37]/40' : 'text-black/60 hover:bg-[#faf7f0]'"
          :to="{ name: 'portal-home' }"
        >
          My jobs
        </RouterLink>
        <RouterLink
          class="rounded-full px-4 py-2 text-sm font-semibold"
          :class="$route.name === 'portal-appointments' ? 'bg-[#f7f3e8] text-black ring-1 ring-[#d4af37]/40' : 'text-black/60 hover:bg-[#faf7f0]'"
          :to="{ name: 'portal-appointments' }"
        >
          Appointments
        </RouterLink>
        <RouterLink
          class="rounded-full px-4 py-2 text-sm font-semibold"
          :class="$route.name === 'portal-invoices' || $route.name === 'portal-invoice' ? 'bg-[#f7f3e8] text-black ring-1 ring-[#d4af37]/40' : 'text-black/60 hover:bg-[#faf7f0]'"
          :to="{ name: 'portal-invoices' }"
        >
          Invoices
        </RouterLink>
      </nav>
      <RouterView />
    </main>
  </div>
</template>
