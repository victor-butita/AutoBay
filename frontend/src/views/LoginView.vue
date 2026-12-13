<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import BrandMark from '@/components/BrandMark.vue'
import {
  countdownParts,
  findOfferByQuery,
  formatCountdown,
  offerLifecycle,
  offerSecondsRemaining,
  pad2,
} from '@/lib/offers'
import { garage as fallbackGarage } from '@/content/garage'
import { useAuthStore } from '@/stores/auth'
import { useSiteStore } from '@/stores/site'
import type { OfferRow } from '@/types/site'

const auth = useAuthStore()
const site = useSiteStore()
const router = useRouter()
const route = useRoute()

const intent = computed(() => String(route.query.intent || 'portal'))
const isStaffIntent = computed(() => intent.value === 'staff')

const localError = ref<string | null>(null)
const showPassword = ref(false)
const nowTick = ref(Date.now())

const loginForm = reactive({
  email: '',
  password: '',
})

const redirectPath = computed(() =>
  typeof route.query.redirect === 'string' ? route.query.redirect : '',
)

const redirectOfferId = computed(() => {
  const path = redirectPath.value
  if (!path) return null
  try {
    const q = new URL(path, 'http://local.invalid').searchParams
    return q.get('offer') || q.get('code')
  } catch {
    const m = path.match(/[?&](?:offer|code)=([^&]+)/)
    return m ? decodeURIComponent(m[1]) : null
  }
})

const bookingDeal = computed(() => intent.value === 'book' && Boolean(redirectOfferId.value))

const activeDeal = computed<OfferRow | null>(() => {
  if (!redirectOfferId.value) return null
  const offers = site.publicConfig?.offers || []
  const asOffer = findOfferByQuery(offers, { offer: redirectOfferId.value, code: redirectOfferId.value })
  return asOffer
})

const dealLive = computed(
  () => activeDeal.value != null && offerLifecycle(activeDeal.value, new Date(nowTick.value)) === 'live',
)

const dealCountdown = computed(() => {
  if (!activeDeal.value || !dealLive.value) return ''
  return formatCountdown(offerSecondsRemaining(activeDeal.value, new Date(nowTick.value)))
})

const dealParts = computed(() => {
  if (!activeDeal.value || !dealLive.value) return null
  return countdownParts(offerSecondsRemaining(activeDeal.value, new Date(nowTick.value)))
})

const fallbackSlides = fallbackGarage.slides.map((s) => ({ src: s.src, alt: s.alt, caption: s.caption }))
const slides = computed(() =>
  site.publicConfig?.slides?.length ? site.publicConfig.slides : fallbackSlides,
)
const slideIndex = ref(0)
const currentSlide = computed(() => slides.value[slideIndex.value] ?? slides.value[0] ?? null)
let slideTimer: ReturnType<typeof setInterval> | null = null

function goSlide(index: number) {
  const total = slides.value.length || 1
  slideIndex.value = ((index % total) + total) % total
}

function nextSlide() {
  goSlide(slideIndex.value + 1)
}

function prevSlide() {
  goSlide(slideIndex.value - 1)
}

function startSlideTimer() {
  stopSlideTimer()
  if (slides.value.length <= 1) return
  slideTimer = setInterval(nextSlide, 4000)
}

function stopSlideTimer() {
  if (slideTimer) {
    clearInterval(slideTimer)
    slideTimer = null
  }
}

watch(
  () => slides.value.length,
  () => {
    startSlideTimer()
  },
)

const intentEyebrow = computed(() => {
  if (bookingDeal.value) return 'Limited offer'
  switch (intent.value) {
    case 'book':
      return 'Book a service'
    case 'track':
      return 'Track your vehicle'
    case 'quote':
      return 'Quotations'
    case 'pay':
      return 'Payments'
    case 'staff':
      return 'Staff workspace'
    default:
      return 'Customer portal'
  }
})

const headline = computed(() => {
  if (isStaffIntent.value) return 'Staff sign in'
  return 'Staff / cashier access'
})

const subtitle = computed(() => {
  if (isStaffIntent.value) return 'Garage team access to reception, workshop, POS and analytics.'
  return 'Customers book without an account. Job updates go to your email and SMS.'
})

const submitLabel = computed(() => {
  if (auth.loading) return 'Please wait…'
  return 'Sign in'
})

const panelCopy = computed(() => {
  if (bookingDeal.value && activeDeal.value) {
    return `${activeDeal.value.discount_label} on ${activeDeal.value.title}. Sign in, pick a slot, and the workshop sees your promo.`
  }
  if (isStaffIntent.value) {
    return 'Run the floor — reception, jobs, POS and reporting in one workspace.'
  }
  return site.publicConfig?.tagline || 'Drop off. Track online. Collect with confidence.'
})

async function goAfterAuth() {
  const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : null
  if (redirect) {
    await router.push(redirect)
    return
  }
  await router.push(auth.isStaff ? { name: 'dashboard' } : { name: 'portal-home' })
}

async function onLogin() {
  localError.value = null
  try {
    await auth.login(loginForm.email.trim(), loginForm.password)
    await goAfterAuth()
  } catch {
    localError.value = auth.error || 'Unable to sign in'
  }
}

function onSubmit() {
  void onLogin()
}

let dealTick: ReturnType<typeof setInterval> | null = null

onMounted(async () => {
  if (!isStaffIntent.value && (intent.value === 'book' || bookingDeal.value)) {
    await router.replace({ name: 'book' })
    return
  }
  if (!site.publicConfig) {
    try {
      await site.fetchPublic()
    } catch {
      /* form still usable */
    }
  }
  startSlideTimer()
  dealTick = setInterval(() => {
    nowTick.value = Date.now()
  }, 1000)
})

onBeforeUnmount(() => {
  stopSlideTimer()
  if (dealTick) clearInterval(dealTick)
})
</script>

<template>
  <div class="relative min-h-screen overflow-hidden bg-[#fcfbf8] text-black">
    <div class="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_85%_20%,rgba(232,197,71,0.18),transparent_38%)]" />

    <div class="relative z-10 mx-auto grid min-h-screen max-w-6xl lg:grid-cols-[1.1fr_0.9fr]">
      <!-- Brand + workshop carousel -->
      <aside class="flex min-w-0 flex-col gap-5 px-4 pt-6 pb-4 sm:px-10 lg:py-12">
        <RouterLink to="/" class="inline-flex min-w-0 items-center gap-3 no-underline">
          <BrandMark
            size="lg"
            tone="dark"
            :subtitle="site.publicConfig ? `${site.publicConfig.city} · ${site.publicConfig.area}` : 'Customer access'"
          />
        </RouterLink>

        <div
          class="relative mt-1 h-52 w-full shrink-0 overflow-hidden rounded-[1.5rem] border border-[#e8dfc4] bg-[#e8dfc4] shadow-[0_24px_48px_-28px_rgba(26,26,26,0.35)] sm:h-64 lg:h-auto lg:min-h-0 lg:flex-1 lg:rounded-[1.75rem]"
          @mouseenter="stopSlideTimer"
          @mouseleave="startSlideTimer"
        >
          <img
            v-if="currentSlide"
            :key="currentSlide.src"
            :src="currentSlide.src"
            :alt="currentSlide.alt || site.brand"
            class="absolute inset-0 h-full w-full object-cover transition-opacity duration-500"
          />
          <div v-else class="absolute inset-0 bg-gradient-to-br from-[#e8dfc4] to-[#d4af37]/40" />
          <div class="absolute inset-0 bg-gradient-to-t from-black/75 via-black/20 to-transparent" />

          <div class="absolute inset-x-0 bottom-0 p-4 text-white sm:p-5 lg:p-6">
            <p class="text-[0.65rem] font-bold uppercase tracking-[0.18em] text-[#e8c547]">
              {{ intentEyebrow }}
            </p>
            <p class="font-display mt-1.5 text-lg font-semibold leading-tight sm:text-xl lg:mt-2 lg:text-2xl">
              {{ currentSlide?.caption || panelCopy }}
            </p>
            <div v-if="slides.length > 1" class="mt-3 flex items-center justify-between gap-3 lg:mt-4">
              <div class="flex items-center gap-2">
                <button
                  type="button"
                  class="flex h-8 w-8 items-center justify-center rounded-full border border-white/25 bg-white/10 text-lg backdrop-blur hover:bg-white/20 lg:h-9 lg:w-9"
                  aria-label="Previous slide"
                  @click="prevSlide"
                >
                  ‹
                </button>
                <button
                  type="button"
                  class="flex h-8 w-8 items-center justify-center rounded-full border border-white/25 bg-white/10 text-lg backdrop-blur hover:bg-white/20 lg:h-9 lg:w-9"
                  aria-label="Next slide"
                  @click="nextSlide"
                >
                  ›
                </button>
              </div>
              <div class="flex items-center gap-1.5" role="tablist" aria-label="Workshop slides">
                <button
                  v-for="(slide, idx) in slides"
                  :key="slide.src + idx"
                  type="button"
                  class="h-2 rounded-full transition-all"
                  :class="idx === slideIndex ? 'w-7 bg-[#d4af37]' : 'w-2 bg-white/35 hover:bg-white/55'"
                  :aria-label="`Show slide ${idx + 1}`"
                  :aria-selected="idx === slideIndex"
                  role="tab"
                  @click="goSlide(idx)"
                />
              </div>
            </div>
          </div>
        </div>

        <div
          v-if="activeDeal"
          class="overflow-hidden rounded-2xl border border-[#d4af37]/50 bg-white p-4 shadow-sm"
        >
          <p class="text-[0.65rem] font-extrabold uppercase tracking-[0.16em] text-[#b8962d]">
            {{ dealLive ? 'Deal on this visit' : 'Offer' }}
          </p>
          <p class="mt-1 font-display text-lg font-semibold text-black">
            <span class="text-[#b8962d]">{{ activeDeal.discount_label }}</span>
            <span class="text-black/25"> · </span>
            {{ activeDeal.title }}
          </p>
          <p v-if="activeDeal.code" class="mt-1 text-xs font-semibold uppercase tracking-wide text-black/45">
            Code {{ activeDeal.code }}
          </p>
          <div v-if="dealParts" class="mt-3 flex items-center gap-1.5" aria-label="Offer ends in">
            <span class="mr-1 text-[0.6rem] font-semibold uppercase tracking-[0.14em] text-black/40">Ends</span>
            <template
              v-for="(unit, idx) in [
                { short: 'd', value: dealParts.days },
                { short: 'h', value: dealParts.hours },
                { short: 'm', value: dealParts.mins },
                { short: 's', value: dealParts.secs },
              ]"
              :key="unit.short"
            >
              <div
                class="flex h-8 min-w-[1.7rem] flex-col items-center justify-center rounded-md bg-[#d4af37] px-1 text-black"
              >
                <span class="font-display text-[0.75rem] font-bold leading-none tabular-nums">{{ pad2(unit.value) }}</span>
                <span class="text-[0.45rem] font-bold uppercase text-black/55">{{ unit.short }}</span>
              </div>
              <span v-if="idx < 3" class="font-display text-sm font-bold text-[#b8962d]/50" aria-hidden="true">:</span>
            </template>
          </div>
          <p v-else-if="dealCountdown" class="mt-2 text-xs text-black/45">Ends in {{ dealCountdown }}</p>
        </div>

        <p class="mt-auto hidden text-sm text-black/35 lg:block">
          Secure customer access · {{ site.publicConfig?.city || 'Nairobi' }}
        </p>
      </aside>

      <!-- Auth card -->
      <section class="flex min-w-0 items-stretch px-4 pb-8 sm:px-8 sm:pb-10 lg:items-center lg:pr-10 lg:pb-12">
        <div class="w-full min-w-0 overflow-hidden rounded-[1.75rem] border border-[#e8dfc4] bg-white shadow-[0_30px_60px_-36px_rgba(26,26,26,0.28)]">
          <div class="px-5 pt-6 sm:px-8 sm:pt-7">
            <div class="flex items-center justify-between gap-3">
              <p class="text-[0.65rem] font-bold uppercase tracking-[0.18em] text-[#b8962d]">
                {{ isStaffIntent ? 'Staff' : 'Sign in' }}
              </p>
              <RouterLink
                to="/"
                class="text-xs font-semibold text-black/45 no-underline transition hover:text-black"
              >
                ← Home
              </RouterLink>
            </div>
            <h1 class="font-display mt-2 text-[1.55rem] font-semibold tracking-tight text-black sm:mt-3 sm:text-[2rem]">
              {{ headline }}
            </h1>
            <p class="mt-1.5 text-sm leading-relaxed text-black/55 sm:mt-2">{{ subtitle }}</p>
          </div>

          <div v-if="!isStaffIntent" class="mx-5 mt-5 rounded-2xl border border-[#e8dfc4] bg-[#faf7f0] px-4 py-3 text-sm text-black/60 sm:mx-8">
            Customers book without an account.
            <RouterLink class="font-semibold text-[#b8962d]" :to="{ name: 'book' }">See available slots</RouterLink>
            — updates arrive by email and SMS.
          </div>

          <form class="space-y-4 px-5 py-6 sm:px-8 sm:pb-8" @submit.prevent="onSubmit">
            <div>
              <label class="ab-label" for="email">Email</label>
              <input
                id="email"
                v-model="loginForm.email"
                class="ab-input"
                type="email"
                required
                autocomplete="username"
                placeholder="you@email.com"
              />
            </div>
            <div>
              <div class="mb-1.5 flex items-center justify-between gap-2">
                <label class="ab-label !mb-0" for="password">Password</label>
                <RouterLink
                  class="text-xs font-semibold text-[#b8962d] hover:text-black"
                  :to="{ name: 'forgot-password' }"
                >
                  Forgot password?
                </RouterLink>
              </div>
              <div class="relative">
                <input
                  id="password"
                  v-model="loginForm.password"
                  class="ab-input pr-16"
                  :type="showPassword ? 'text' : 'password'"
                  required
                  autocomplete="current-password"
                  placeholder="Your password"
                />
                <button
                  type="button"
                  class="absolute inset-y-0 right-3 text-xs font-semibold text-[#b8962d]"
                  @click="showPassword = !showPassword"
                >
                  {{ showPassword ? 'Hide' : 'Show' }}
                </button>
              </div>
            </div>

            <p v-if="localError" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">
              {{ localError }}
            </p>

            <button
              class="ab-btn ab-btn-primary w-full !rounded-2xl !py-3.5 text-base"
              type="submit"
              :disabled="auth.loading"
            >
              {{ submitLabel }}
            </button>
          </form>
        </div>
      </section>
    </div>
  </div>
</template>
