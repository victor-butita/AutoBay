<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const nav = [
  { name: 'Dashboard', to: '/', match: 'dashboard' },
  { name: 'Customers', to: '/customers', match: 'customers' },
  { name: 'Vehicles', to: '/vehicles', match: 'vehicles' },
]

const activeName = computed(() => String(route.name ?? ''))

async function onLogout() {
  await auth.logout()
  await router.push({ name: 'login' })
}
</script>

<template>
  <div class="min-h-screen lg:grid lg:grid-cols-[260px_1fr]">
    <aside class="border-b border-white/10 bg-navy-900 text-white lg:min-h-screen lg:border-b-0 lg:border-r lg:border-white/10">
      <div class="flex items-center justify-between px-5 py-5 lg:block">
        <div>
          <p class="text-xs uppercase tracking-[0.24em] text-white/50">AutoBay</p>
          <h1 class="mt-1 text-xl font-semibold">Operations</h1>
        </div>
        <p class="hidden text-sm text-white/60 lg:mt-2 lg:block">Garage control centre</p>
      </div>

      <nav class="flex gap-2 overflow-x-auto px-4 pb-4 lg:block lg:space-y-1 lg:overflow-visible lg:px-3">
        <RouterLink
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          class="whitespace-nowrap rounded-lg px-3 py-2 text-sm transition"
          :class="
            activeName === item.match || activeName.startsWith(item.match)
              ? 'bg-accent-500 text-white'
              : 'text-white/70 hover:bg-white/10 hover:text-white'
          "
        >
          {{ item.name }}
        </RouterLink>
      </nav>
    </aside>

    <div class="min-w-0">
      <header class="flex items-center justify-between gap-4 border-b border-slate-200/80 bg-white/80 px-5 py-4 backdrop-blur">
        <div>
          <p class="text-sm text-ink-700">Signed in as</p>
          <p class="font-semibold text-navy-900">{{ auth.user?.full_name }}</p>
        </div>
        <button
          class="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-ink-700 transition hover:border-navy-900 hover:text-navy-900"
          type="button"
          @click="onLogout"
        >
          Sign out
        </button>
      </header>

      <main class="px-5 py-6">
        <RouterView />
      </main>
    </div>
  </div>
</template>
