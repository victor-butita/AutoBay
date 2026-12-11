<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import BrandMark from '@/components/BrandMark.vue'
import { useAuthStore } from '@/stores/auth'
import { useSiteStore } from '@/stores/site'

const auth = useAuthStore()
const site = useSiteStore()
const route = useRoute()
const router = useRouter()

const menuOpen = ref(false)

type NavItem = {
  name: string
  to: string
  match: string[]
  icon: string
  anyOf?: string[]
}

const allNav: NavItem[] = [
  { name: 'Dashboard', to: '/app', match: ['dashboard'], icon: '⌂' },
  { name: 'Reception', to: '/app/reception', match: ['reception'], icon: '⇢', anyOf: ['work_orders.create'] },
  { name: 'Appointments', to: '/app/appointments', match: ['appointments'], icon: '◷', anyOf: ['appointments.read'] },
  { name: 'Queues', to: '/app/queues', match: ['queues'], icon: '▦', anyOf: ['appointments.read', 'appointments.update'] },
  { name: 'Workshop', to: '/app/workshop', match: ['workshop'], icon: '⚙', anyOf: ['work_orders.read'] },
  { name: 'Job cards', to: '/app/jobs', match: ['jobs', 'job-detail'], icon: '☰', anyOf: ['work_orders.read'] },
  { name: 'Inventory', to: '/app/inventory', match: ['inventory'], icon: '▣', anyOf: ['inventory.read'] },
  { name: 'Procurement', to: '/app/procurement', match: ['procurement'], icon: '⇄', anyOf: ['procurement.read'] },
  { name: 'POS', to: '/app/billing', match: ['billing'], icon: '₭', anyOf: ['invoices.read', 'payments.create'] },
  { name: 'Analytics', to: '/app/analytics', match: ['analytics'], icon: '◫', anyOf: ['analytics.read'] },
  { name: 'Users & roles', to: '/app/users', match: ['users-admin'], icon: '☺', anyOf: ['staff.read', 'roles.manage'] },
  { name: 'Site', to: '/app/site', match: ['site-control'], icon: '◎', anyOf: ['site.manage'] },
  { name: 'Customers', to: '/app/customers', match: ['customers', 'customer-detail'], icon: '◉', anyOf: ['customers.read'] },
  { name: 'Vehicles', to: '/app/vehicles', match: ['vehicles'], icon: '▣', anyOf: ['vehicles.read'] },
]

const mobileTabs = computed(() => {
  const preferred = [
    { name: 'Home', to: '/app', match: ['dashboard'], icon: '⌂' },
    { name: 'Workshop', to: '/app/workshop', match: ['workshop'], icon: '⚙', anyOf: ['work_orders.read'] },
    { name: 'Jobs', to: '/app/jobs', match: ['jobs', 'job-detail'], icon: '☰', anyOf: ['work_orders.read'] },
    { name: 'POS', to: '/app/billing', match: ['billing'], icon: '₭', anyOf: ['invoices.read', 'payments.create'] },
  ]
  return preferred.filter((item) => !item.anyOf || item.anyOf.some((code) => auth.hasPermission(code))).slice(0, 4)
})

const nav = computed(() =>
  allNav.filter((item) => !item.anyOf || item.anyOf.some((code) => auth.hasPermission(code))),
)

onMounted(() => {
  if (!site.publicConfig) void site.fetchPublic().catch(() => undefined)
  document.addEventListener('keydown', onKey)
})

onUnmounted(() => {
  document.removeEventListener('keydown', onKey)
  document.body.classList.remove('overflow-hidden')
})

watch(menuOpen, (open) => {
  document.body.classList.toggle('overflow-hidden', open)
})

watch(
  () => route.fullPath,
  () => {
    menuOpen.value = false
  },
)

const activeName = computed(() => String(route.name ?? ''))
const pageTitle = computed(() => {
  if (activeName.value === 'staff-profile') return 'Profile'
  const current = allNav.find((item) => item.match.includes(activeName.value))
  return current?.name || 'AutoBay'
})

function isActive(match: string[]) {
  return match.includes(activeName.value)
}

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') menuOpen.value = false
}

async function onLogout() {
  menuOpen.value = false
  await auth.logout()
  await router.push({ name: 'landing' })
}
</script>

<template>
  <div class="ab-shell flex min-h-[100dvh] bg-[#fcfbf8]">
    <aside class="fixed inset-y-0 left-0 z-40 hidden w-[250px] flex-col border-r border-[#e8dfc4] bg-white lg:flex">
      <div class="shrink-0 px-5 py-5">
        <BrandMark />
      </div>

      <nav class="min-h-0 flex-1 space-y-1 overflow-y-auto overscroll-contain px-3 pb-4">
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

      <div class="shrink-0 px-4 pb-5 pt-2">
        <div class="rounded-2xl border border-[#e8dfc4] bg-[#faf7f0] p-3">
          <div class="flex items-center gap-2">
            <span class="ab-live-dot" />
            <p class="text-xs font-semibold text-[#1a3a1f]">Online</p>
          </div>
          <p class="mt-2 text-sm font-semibold text-black">{{ auth.user?.full_name }}</p>
          <p class="text-xs capitalize text-black/55">{{ auth.user?.roles?.[0]?.replaceAll('_', ' ') }}</p>
          <RouterLink class="ab-btn ab-btn-ghost mt-3 w-full !rounded-xl" :to="{ name: 'staff-profile' }">
            Profile settings
          </RouterLink>
          <button class="ab-btn ab-btn-ghost mt-2 w-full !rounded-xl" type="button" @click="onLogout">
            Sign out
          </button>
        </div>
      </div>
    </aside>

    <Teleport to="body">
      <div v-if="menuOpen" class="fixed inset-0 z-50 lg:hidden">
        <button
          class="absolute inset-0 bg-black/40 backdrop-blur-[2px]"
          type="button"
          aria-label="Close menu"
          @click="menuOpen = false"
        />
        <aside class="absolute inset-y-0 left-0 flex w-[min(20rem,88vw)] flex-col bg-white shadow-2xl ab-drawer-in">
          <div class="flex items-center justify-between border-b border-[#e8dfc4] px-4 py-4">
            <BrandMark size="sm" />
            <button
              class="flex h-10 w-10 items-center justify-center rounded-full border border-[#e8dfc4] text-lg font-bold"
              type="button"
              aria-label="Close"
              @click="menuOpen = false"
            >
              ×
            </button>
          </div>
          <nav class="min-h-0 flex-1 space-y-1 overflow-y-auto px-3 py-4">
            <RouterLink
              v-for="item in nav"
              :key="item.to"
              :to="item.to"
              class="flex items-center gap-3 rounded-2xl px-3 py-3 text-sm font-semibold"
              :class="isActive(item.match) ? 'bg-[#f7f3e8] text-black ring-1 ring-[#d4af37]/45' : 'text-black/70'"
            >
              <span class="w-5 text-center text-black/40">{{ item.icon }}</span>
              {{ item.name }}
            </RouterLink>
            <RouterLink
              :to="{ name: 'staff-profile' }"
              class="flex items-center gap-3 rounded-2xl px-3 py-3 text-sm font-semibold"
              :class="activeName === 'staff-profile' ? 'bg-[#f7f3e8] text-black ring-1 ring-[#d4af37]/45' : 'text-black/70'"
            >
              <span class="w-5 text-center text-black/40">☺</span>
              Profile settings
            </RouterLink>
          </nav>
          <div class="border-t border-[#e8dfc4] px-4 py-4">
            <p class="text-sm font-semibold text-black">{{ auth.user?.full_name }}</p>
            <p class="text-xs capitalize text-black/50">{{ auth.user?.roles?.[0]?.replaceAll('_', ' ') }}</p>
            <button class="ab-btn ab-btn-ghost mt-3 w-full !rounded-xl" type="button" @click="onLogout">
              Sign out
            </button>
          </div>
        </aside>
      </div>
    </Teleport>

    <div class="flex min-w-0 flex-1 flex-col lg:pl-[250px]">
      <header
        class="sticky top-0 z-30 flex items-center justify-between gap-3 border-b border-[#e8dfc4] bg-white/95 px-3 py-3 backdrop-blur supports-[backdrop-filter]:bg-white/85 sm:px-5 sm:py-3.5"
        style="padding-top: max(0.75rem, env(safe-area-inset-top))"
      >
        <div class="flex min-w-0 items-center gap-2.5">
          <button
            class="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl border border-[#e8dfc4] bg-white text-black lg:hidden"
            type="button"
            aria-label="Open menu"
            @click="menuOpen = true"
          >
            <span class="flex flex-col gap-1">
              <span class="block h-0.5 w-4 rounded bg-black" />
              <span class="block h-0.5 w-4 rounded bg-black" />
              <span class="block h-0.5 w-3 rounded bg-black" />
            </span>
          </button>
          <div class="min-w-0">
            <p class="text-[0.65rem] font-semibold uppercase tracking-[0.14em] text-[#b8962d]">AutoBay</p>
            <p class="font-display truncate text-base font-semibold text-black">{{ pageTitle }}</p>
          </div>
        </div>
        <div class="flex shrink-0 items-center gap-2">
          <RouterLink
            class="flex items-center gap-2 rounded-full border border-[#e8dfc4] bg-[#faf7f0] px-3 py-1.5 text-sm font-medium text-black transition hover:border-[#d4af37]/50"
            :to="{ name: 'staff-profile' }"
          >
            <span class="hidden sm:inline">{{ auth.user?.full_name }}</span>
            <span class="sm:hidden">Profile</span>
            <span class="text-xs text-black/40">⚙</span>
          </RouterLink>
        </div>
      </header>

      <main class="min-w-0 flex-1 px-3 py-4 pb-[calc(5.25rem+env(safe-area-inset-bottom))] sm:px-6 sm:py-6 lg:px-8 lg:pb-8">
        <RouterView />
      </main>
    </div>

    <nav
      class="fixed inset-x-0 bottom-0 z-30 border-t border-[#e8dfc4] bg-white/95 backdrop-blur lg:hidden"
      style="padding-bottom: env(safe-area-inset-bottom)"
    >
      <div class="grid grid-cols-5 gap-0.5 px-1 py-1.5">
        <RouterLink
          v-for="tab in mobileTabs"
          :key="tab.to"
          :to="tab.to"
          class="flex flex-col items-center gap-0.5 rounded-xl px-1 py-2 text-[0.65rem] font-bold"
          :class="isActive(tab.match) ? 'bg-[#f7f3e8] text-black' : 'text-black/45'"
        >
          <span class="text-base leading-none">{{ tab.icon }}</span>
          {{ tab.name }}
        </RouterLink>
        <button
          class="flex flex-col items-center gap-0.5 rounded-xl px-1 py-2 text-[0.65rem] font-bold text-black/45"
          type="button"
          @click="menuOpen = true"
        >
          <span class="text-base leading-none">⋯</span>
          More
        </button>
      </div>
    </nav>
  </div>
</template>
