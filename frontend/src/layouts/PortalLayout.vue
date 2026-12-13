<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import BrandMark from '@/components/BrandMark.vue'
import PortalPushOptIn from '@/components/PortalPushOptIn.vue'
import { useAuthStore } from '@/stores/auth'
import { useSiteStore } from '@/stores/site'

const auth = useAuthStore()
const site = useSiteStore()
const route = useRoute()
const router = useRouter()

const nav = [
  { name: 'portal-home', label: 'My jobs', short: 'Jobs', match: ['portal-home', 'portal-job', 'portal-quotation'] },
  { name: 'portal-appointments', label: 'Appointments', short: 'Book', match: ['portal-appointments'] },
  { name: 'portal-invoices', label: 'Invoices', short: 'Pay', match: ['portal-invoices', 'portal-invoice'] },
  { name: 'portal-profile', label: 'Profile', short: 'Me', match: ['portal-profile'] },
] as const

const activeName = computed(() => String(route.name ?? ''))
const garage = computed(() => site.publicConfig)

function isActive(match: readonly string[]) {
  return match.includes(activeName.value)
}

async function onLogout() {
  await auth.logout()
  await router.push({ name: 'landing' })
}

onMounted(() => {
  if (!site.publicConfig) void site.fetchPublic().catch(() => undefined)
})
</script>

<template>
  <div class="portal-shell min-h-[100dvh] bg-[#fcfbf8]">
    <PortalPushOptIn />
    <div class="pointer-events-none fixed inset-0 bg-[radial-gradient(900px_420px_at_100%_-10%,rgba(212,175,55,0.12),transparent_55%)]" />

    <header
      class="sticky top-0 z-30 border-b border-[#e8dfc4]/90 bg-white/95 backdrop-blur-md"
      style="padding-top: env(safe-area-inset-top)"
    >
      <div class="mx-auto flex max-w-5xl items-center justify-between gap-3 px-4 py-3 sm:px-6 sm:py-3.5">
        <RouterLink :to="{ name: 'portal-home' }" class="min-w-0">
          <BrandMark size="sm" :subtitle="garage?.name || null" />
        </RouterLink>

        <nav class="hidden items-center gap-1 md:flex">
          <RouterLink
            v-for="item in nav"
            :key="item.name"
            :to="{ name: item.name }"
            class="rounded-full px-4 py-2 text-sm font-semibold transition"
            :class="
              isActive(item.match)
                ? 'bg-[#f7f3e8] text-black ring-1 ring-[#d4af37]/45'
                : 'text-black/55 hover:bg-[#faf7f0] hover:text-black'
            "
          >
            {{ item.label }}
          </RouterLink>
        </nav>

        <div class="flex shrink-0 items-center gap-2">
          <div class="hidden text-right sm:block">
            <p class="text-sm font-semibold text-black">{{ auth.user?.full_name }}</p>
            <p class="text-xs text-black/45">Customer</p>
          </div>
          <button class="ab-btn ab-btn-ghost !px-3 !py-2 text-xs sm:text-sm" type="button" @click="onLogout">
            Sign out
          </button>
        </div>
      </div>
    </header>

    <main
      class="relative mx-auto max-w-5xl px-4 py-6 sm:px-6 sm:py-8"
      style="padding-bottom: max(6rem, calc(5rem + env(safe-area-inset-bottom)))"
    >
      <RouterView />
    </main>

    <!-- Mobile bottom tabs -->
    <nav
      class="fixed inset-x-0 bottom-0 z-30 border-t border-[#e8dfc4] bg-white/95 backdrop-blur md:hidden"
      style="padding-bottom: env(safe-area-inset-bottom)"
    >
      <div class="mx-auto grid max-w-5xl grid-cols-4 gap-0.5 px-2 py-1.5">
        <RouterLink
          v-for="item in nav"
          :key="item.name"
          :to="{ name: item.name }"
          class="flex flex-col items-center rounded-xl px-1 py-2 text-[0.7rem] font-bold"
          :class="isActive(item.match) ? 'bg-[#f7f3e8] text-black' : 'text-black/45'"
        >
          {{ item.short }}
        </RouterLink>
      </div>
    </nav>

    <footer class="relative hidden border-t border-[#e8dfc4] bg-white md:block">
      <div class="mx-auto flex max-w-5xl flex-col gap-3 px-4 py-6 text-sm sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <div>
          <p class="font-semibold text-black">Need help?</p>
          <p class="text-black/50">{{ garage?.address }}</p>
        </div>
        <div class="flex flex-wrap gap-3">
          <a
            v-if="garage"
            class="font-semibold text-[#b8962d] hover:text-black"
            :href="`tel:${garage.phone_tel}`"
          >
            {{ garage.phone_display }}
          </a>
          <a
            v-if="garage"
            class="font-semibold text-black/60 hover:text-black"
            :href="garage.whatsapp_link"
            target="_blank"
            rel="noopener"
          >
            WhatsApp
          </a>
          <a
            v-if="garage"
            class="font-semibold text-black/60 hover:text-black"
            :href="`mailto:${garage.email}`"
          >
            Email
          </a>
        </div>
      </div>
    </footer>
  </div>
</template>
