<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import BrandMark from '@/components/BrandMark.vue'
import { useAuthStore } from '@/stores/auth'
import { useSiteStore } from '@/stores/site'

const auth = useAuthStore()
const site = useSiteStore()
const route = useRoute()
const router = useRouter()

const nav = [
  { name: 'portal-home', label: 'My jobs', match: ['portal-home', 'portal-job', 'portal-quotation'] },
  { name: 'portal-appointments', label: 'Appointments', match: ['portal-appointments'] },
  { name: 'portal-invoices', label: 'Invoices', match: ['portal-invoices', 'portal-invoice'] },
  { name: 'portal-profile', label: 'Profile', match: ['portal-profile'] },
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
  <div class="portal-shell min-h-screen bg-[#fcfbf8]">
    <div class="pointer-events-none fixed inset-0 bg-[radial-gradient(900px_420px_at_100%_-10%,rgba(212,175,55,0.12),transparent_55%)]" />

    <header class="sticky top-0 z-30 border-b border-[#e8dfc4]/90 bg-white/90 backdrop-blur-md">
      <div class="mx-auto flex max-w-5xl items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
        <RouterLink :to="{ name: 'portal-home' }">
          <BrandMark :subtitle="garage?.name || null" />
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

        <div class="flex items-center gap-2 sm:gap-3">
          <div class="hidden text-right sm:block">
            <p class="text-sm font-semibold text-black">{{ auth.user?.full_name }}</p>
            <p class="text-xs text-black/45">Customer</p>
          </div>
          <button class="ab-btn ab-btn-ghost !py-2" type="button" @click="onLogout">Sign out</button>
        </div>
      </div>

      <nav class="flex gap-1 overflow-x-auto border-t border-[#efe6cf] px-4 py-2 md:hidden">
        <RouterLink
          v-for="item in nav"
          :key="item.name"
          :to="{ name: item.name }"
          class="shrink-0 rounded-full px-4 py-2 text-sm font-semibold"
          :class="
            isActive(item.match)
              ? 'bg-[#d4af37] text-black'
              : 'bg-[#f7f3e8] text-black/60'
          "
        >
          {{ item.label }}
        </RouterLink>
      </nav>
    </header>

    <main class="relative mx-auto max-w-5xl px-4 py-8 sm:px-6">
      <RouterView />
    </main>

    <footer class="relative border-t border-[#e8dfc4] bg-white">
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
