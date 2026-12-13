<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import BrandMark from '@/components/BrandMark.vue'
import {
  countdownParts,
  formatCountdown,
  lifecycleLabel,
  offerLifecycle,
  offerSecondsRemaining,
  pad2,
} from '@/lib/offers'
import { garage as fallbackGarage } from '@/content/garage'
import { useSiteStore } from '@/stores/site'
import type { OfferRow } from '@/types/site'

const site = useSiteStore()
const slideIndex = ref(0)
const paused = ref(false)
const nowTick = ref(Date.now())
let timer: ReturnType<typeof setInterval> | null = null
let countdownTimer: ReturnType<typeof setInterval> | null = null

/** Prefer live site config; fall back so Services / Start here stay filled when API is down. */
const garage = computed(() => {
  const remote = site.publicConfig
  if (!remote) return fallbackGarage
  return {
    ...fallbackGarage,
    ...remote,
    services: remote.services?.length ? remote.services : fallbackGarage.services,
    intents: remote.intents?.length ? remote.intents : fallbackGarage.intents,
    proof: remote.proof?.length ? remote.proof : fallbackGarage.proof,
    hours: remote.hours?.length ? remote.hours : fallbackGarage.hours,
    slides: remote.slides?.length ? remote.slides : fallbackGarage.slides,
  }
})
const slides = computed(() => garage.value.slides)
const current = computed(() => slides.value[slideIndex.value] ?? slides.value[0])
const intents = computed(() => garage.value.intents)
const offers = computed(() => site.activeOffers)
const promoDismissed = ref(false)

/** Featured promo: prefer live, else upcoming */
const featuredOffer = computed(() => {
  const now = new Date(nowTick.value)
  const live = offers.value.find((o) => offerLifecycle(o, now) === 'live')
  if (live) return live
  return offers.value.find((o) => offerLifecycle(o, now) === 'upcoming') || null
})

const showPromoBar = computed(() => Boolean(featuredOffer.value) && !promoDismissed.value)

const featuredSeconds = computed(() => {
  const offer = featuredOffer.value
  if (!offer) return null
  const state = offerLifecycle(offer, new Date(nowTick.value))
  if (state === 'live') return offerSecondsRemaining(offer, new Date(nowTick.value))
  if (state === 'upcoming' && offer.starts_at) {
    const start = new Date(offer.starts_at.includes('T') ? offer.starts_at : `${offer.starts_at}T00:00:00`)
    return Math.max(0, Math.floor((start.getTime() - nowTick.value) / 1000))
  }
  return null
})

const featuredParts = computed(() => countdownParts(featuredSeconds.value))
const featuredIsUpcoming = computed(
  () => featuredOffer.value != null && offerLifecycle(featuredOffer.value, new Date(nowTick.value)) === 'upcoming',
)

function offerState(offer: OfferRow) {
  return offerLifecycle(offer, new Date(nowTick.value))
}

function offerCountdown(offer: OfferRow) {
  const state = offerState(offer)
  if (state === 'live') return formatCountdown(offerSecondsRemaining(offer, new Date(nowTick.value)))
  if (state === 'upcoming') {
    const start = offer.starts_at
      ? new Date(offer.starts_at.includes('T') ? offer.starts_at : `${offer.starts_at}T00:00:00`)
      : null
    if (!start) return ''
    const secs = Math.max(0, Math.floor((start.getTime() - nowTick.value) / 1000))
    return formatCountdown(secs)
  }
  return ''
}

function dismissPromo() {
  promoDismissed.value = true
  try {
    sessionStorage.setItem('autobay_offer_promo_dismissed', '1')
  } catch {
    /* ignore */
  }
}

/** End-to-end: deal → sign in → book appointment with offer applied */
function bookDealTo(offer: OfferRow) {
  return {
    name: 'login' as const,
    query: {
      intent: 'book',
      redirect: `/portal/appointments?offer=${encodeURIComponent(offer.id)}`,
    },
  }
}

function goTo(index: number) {
  const total = slides.value.length || 1
  slideIndex.value = ((index % total) + total) % total
}

function next() {
  goTo(slideIndex.value + 1)
}

function prev() {
  goTo(slideIndex.value - 1)
}

function startTimer() {
  stopTimer()
  if (slides.value.length <= 1) return
  timer = setInterval(() => {
    if (!paused.value) next()
  }, 4500)
}

function stopTimer() {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
}

watch(
  () => slides.value.length,
  () => {
    startTimer()
  },
)

onMounted(async () => {
  try {
    promoDismissed.value = sessionStorage.getItem('autobay_offer_promo_dismissed') === '1'
  } catch {
    /* ignore */
  }
  countdownTimer = setInterval(() => {
    nowTick.value = Date.now()
  }, 1000)
  if (!site.publicConfig) {
    try {
      await site.fetchPublic()
    } catch {
      // Landing still renders with empty/fallback state.
    }
  }
  startTimer()
})
onBeforeUnmount(() => {
  stopTimer()
  if (countdownTimer) {
    clearInterval(countdownTimer)
    countdownTimer = null
  }
})
</script>

<template>
  <div class="landing min-h-screen bg-[#fcfbf8] text-black">
    <!-- Sticky flash-sale strip — countdown lives here so Sign in stays clear -->
    <div
      v-if="showPromoBar && featuredOffer"
      class="sticky top-0 z-50 border-b border-[#d4af37]/30 bg-[#111] text-[#f7f3e8]"
      style="padding-top: env(safe-area-inset-top)"
    >
      <div class="mx-auto flex max-w-6xl items-center justify-between gap-3 px-3 py-2 sm:gap-4 sm:px-6 sm:py-2.5">
        <RouterLink
          v-if="!featuredIsUpcoming"
          :to="bookDealTo(featuredOffer)"
          class="flex min-w-0 flex-1 items-center gap-2.5 no-underline sm:gap-3"
        >
          <span class="shrink-0 rounded bg-[#d4af37] px-2 py-0.5 text-[0.6rem] font-extrabold uppercase tracking-[0.12em] text-black">
            Deal
          </span>
          <p class="min-w-0 truncate text-xs font-semibold text-white sm:text-sm">
            <span class="text-[#e8c547]">{{ featuredOffer.discount_label }}</span>
            <span class="mx-1 text-white/25">·</span>
            <span class="text-white/90">{{ featuredOffer.title }}</span>
          </p>
        </RouterLink>
        <a
          v-else
          href="#offers"
          class="flex min-w-0 flex-1 items-center gap-2.5 no-underline sm:gap-3"
        >
          <span class="shrink-0 rounded bg-[#d4af37] px-2 py-0.5 text-[0.6rem] font-extrabold uppercase tracking-[0.12em] text-black">
            Soon
          </span>
          <p class="min-w-0 truncate text-xs font-semibold text-white sm:text-sm">
            <span class="text-[#e8c547]">{{ featuredOffer.discount_label }}</span>
            <span class="mx-1 text-white/25">·</span>
            <span class="text-white/90">{{ featuredOffer.title }}</span>
          </p>
        </a>

        <div class="flex shrink-0 items-center gap-2 sm:gap-3">
          <div class="flex items-center gap-1.5 sm:gap-2" aria-live="polite">
            <span class="hidden text-[0.6rem] font-semibold uppercase tracking-[0.16em] text-white/40 sm:inline">
              {{ featuredIsUpcoming ? 'Starts' : 'Ends' }}
            </span>
            <div class="flex items-center gap-0.5 sm:gap-1">
              <template
                v-for="(unit, idx) in [
                  { short: 'd', value: featuredParts.days },
                  { short: 'h', value: featuredParts.hours },
                  { short: 'm', value: featuredParts.mins },
                  { short: 's', value: featuredParts.secs },
                ]"
                :key="unit.short"
              >
                <div
                  class="flex h-8 min-w-[1.85rem] flex-col items-center justify-center rounded-md bg-[#d4af37] px-1 text-black shadow-[inset_0_-1px_0_rgba(0,0,0,0.18)] sm:h-9 sm:min-w-[2.1rem]"
                >
                  <span class="font-display text-[0.8rem] font-bold leading-none tabular-nums sm:text-[0.95rem]">
                    {{ pad2(unit.value) }}
                  </span>
                  <span class="text-[0.45rem] font-bold uppercase leading-none tracking-wide text-black/55">{{ unit.short }}</span>
                </div>
                <span
                  v-if="idx < 3"
                  class="font-display px-0.5 text-sm font-bold text-[#d4af37]/70"
                  aria-hidden="true"
                >:</span>
              </template>
            </div>
          </div>
          <RouterLink
            v-if="!featuredIsUpcoming"
            :to="bookDealTo(featuredOffer)"
            class="hidden rounded-full bg-[#d4af37] px-3 py-1.5 text-[0.7rem] font-bold text-black no-underline transition hover:brightness-110 md:inline"
          >
            Book deal
          </RouterLink>
          <a
            v-else
            href="#offers"
            class="hidden rounded-full border border-[#d4af37]/60 px-3 py-1.5 text-[0.7rem] font-bold text-[#e8c547] no-underline transition hover:bg-[#d4af37] hover:text-black md:inline"
          >
            Details
          </a>
          <button
            class="flex h-7 w-7 items-center justify-center rounded-full text-base leading-none text-white/35 transition hover:bg-white/10 hover:text-white"
            type="button"
            aria-label="Dismiss offer"
            @click="dismissPromo"
          >
            ×
          </button>
        </div>
      </div>
    </div>

    <section
      class="relative isolate min-h-[100svh] overflow-hidden"
      @mouseenter="paused = true"
      @mouseleave="paused = false"
      @focusin="paused = true"
      @focusout="paused = false"
    >
      <header class="absolute inset-x-0 top-0 z-30">
        <div class="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-4 sm:px-6 sm:py-5">
          <div class="min-w-0">
            <BrandMark :subtitle="`${garage.city} · ${garage.area}`" />
          </div>
          <div class="flex shrink-0 items-center gap-2">
            <a
              class="hidden rounded-full px-3 py-2 text-sm font-semibold text-black/70 hover:text-black lg:inline"
              :href="`tel:${garage.phone_tel}`"
            >
              {{ garage.phone_display }}
            </a>
            <RouterLink
              class="ab-btn ab-btn-ghost !rounded-full !bg-white/90 !backdrop-blur !px-4 !py-2 text-sm font-semibold shadow-sm"
              :to="{ name: 'login', query: { intent: 'portal', redirect: '/portal' } }"
            >
              Sign in
            </RouterLink>
          </div>
        </div>
      </header>
      <div
        class="absolute inset-0 bg-[#c4b48a]"
        @mouseenter="paused = true"
        @mouseleave="paused = false"
      >
        <img
          v-for="(slide, idx) in slides"
          :key="slide.src"
          :src="slide.src"
          :alt="slide.alt"
          class="absolute inset-0 h-full w-full object-cover transition-opacity duration-700 ease-out"
          :class="idx === slideIndex ? 'opacity-100' : 'opacity-0'"
          decoding="async"
          fetchpriority="high"
        />
        <div v-if="!slides.length" class="absolute inset-0 bg-[#e8dfc4]" />
      </div>

      <!-- Keep text readable on the left; leave the right side of the photo visible -->
      <div class="absolute inset-0 bg-gradient-to-r from-[#fcfbf8] via-[#fcfbf8]/80 to-transparent lg:via-[#fcfbf8]/55" />
      <div class="absolute inset-0 bg-gradient-to-t from-[#fcfbf8]/95 via-transparent to-[#fcfbf8]/35" />
      <div class="absolute inset-0 bg-[radial-gradient(circle_at_85%_30%,rgba(232,197,71,0.2),transparent_42%)]" />

      <div class="relative mx-auto flex min-h-[100svh] max-w-6xl flex-col justify-end px-4 pb-16 pt-28 sm:px-6 sm:pb-28">
        <p class="font-display text-[2.35rem] font-semibold leading-tight tracking-tight text-black sm:text-6xl lg:text-7xl">
          {{ site.brand }}
        </p>
        <h1 class="mt-4 max-w-xl font-display text-2xl font-semibold leading-tight text-black sm:text-3xl">
          {{ garage?.hero_headline || 'Book in. Track the bay. Drive out informed.' }}
        </h1>
        <p class="mt-3 max-w-lg text-base text-black/60 sm:text-lg">
          {{ current?.caption || garage?.tagline }}
        </p>
        <div class="mt-8 flex flex-col gap-3 sm:flex-row sm:flex-wrap">
          <RouterLink
            class="ab-btn ab-btn-primary w-full !rounded-2xl !px-6 !py-3.5 text-base sm:w-auto"
            :to="{ name: 'book' }"
          >
            {{ garage?.hero_primary_cta || 'Book a service' }}
          </RouterLink>
          <a
            class="ab-btn ab-btn-ghost w-full !rounded-2xl !bg-white/70 !px-6 !py-3.5 text-base !backdrop-blur sm:w-auto"
            href="#contact"
          >
            {{ garage?.hero_secondary_cta || 'Get job updates' }}
          </a>
        </div>

        <div v-if="slides.length" class="mt-10 flex flex-wrap items-center gap-4">
          <div class="flex items-center gap-2">
            <button
              type="button"
              class="flex h-11 w-11 items-center justify-center rounded-full border border-[#e8dfc4] bg-white/85 text-lg font-semibold shadow-sm backdrop-blur hover:border-[#d4af37]"
              aria-label="Previous slide"
              @click="prev"
            >
              ‹
            </button>
            <button
              type="button"
              class="flex h-11 w-11 items-center justify-center rounded-full border border-[#e8dfc4] bg-white/85 text-lg font-semibold shadow-sm backdrop-blur hover:border-[#d4af37]"
              aria-label="Next slide"
              @click="next"
            >
              ›
            </button>
          </div>
          <div class="flex items-center gap-2" role="tablist" aria-label="Hero slides">
            <button
              v-for="(slide, idx) in slides"
              :key="slide.src + idx"
              type="button"
              class="h-2.5 rounded-full transition-all"
              :class="idx === slideIndex ? 'w-8 bg-[#d4af37]' : 'w-2.5 bg-black/20 hover:bg-black/35'"
              :aria-label="`Show slide ${idx + 1}`"
              :aria-selected="idx === slideIndex"
              role="tab"
              @click="goTo(idx)"
            />
          </div>
        </div>
      </div>
    </section>

    <section v-if="offers.length" id="offers" class="border-b border-[#e8dfc4] bg-white">
      <div class="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <p class="text-xs font-bold uppercase tracking-[0.18em] text-[#b8962d]">Offers</p>
        <h2 class="font-display mt-2 text-3xl font-semibold">Current deals</h2>
        <div class="mt-6 grid gap-4 md:grid-cols-2">
          <article
            v-for="offer in offers"
            :key="offer.id"
            class="rounded-[1.25rem] border px-5 py-4"
            :class="
              offerState(offer) === 'closed'
                ? 'border-[#e8dfc4] bg-[#f3f1eb] opacity-90'
                : offer.highlight
                  ? 'border-[#d4af37] bg-[#f7f3e8]'
                  : 'border-[#e8dfc4] bg-[#fcfbf8]'
            "
          >
            <div class="flex items-start justify-between gap-3">
              <h3 class="font-display text-xl font-semibold" :class="offerState(offer) === 'closed' ? 'text-black/50' : ''">
                {{ offer.title }}
              </h3>
              <span
                class="rounded-full px-3 py-1 text-xs font-bold"
                :class="offerState(offer) === 'closed' ? 'bg-black/10 text-black/50' : 'bg-[#d4af37] text-black'"
              >
                {{ offer.discount_label }}
              </span>
            </div>
            <p class="mt-2 text-sm text-black/55">{{ offer.description }}</p>
            <div class="mt-3 flex flex-wrap items-center gap-2">
              <span
                class="rounded-full px-2.5 py-1 text-[0.65rem] font-bold uppercase tracking-wide"
                :class="{
                  'bg-[#1a3a1f] text-white': offerState(offer) === 'live',
                  'bg-[#f7f3e8] text-[#8a6d1d]': offerState(offer) === 'upcoming',
                  'bg-black/10 text-black/50': offerState(offer) === 'closed',
                }"
              >
                {{ lifecycleLabel(offerState(offer)) }}
              </span>
              <span
                v-if="offerCountdown(offer) && offerState(offer) !== 'closed'"
                class="font-display text-sm font-semibold tabular-nums text-black"
              >
                {{ offerState(offer) === 'upcoming' ? 'Starts in' : 'Ends in' }}
                {{ offerCountdown(offer) }}
              </span>
              <span v-else-if="offerState(offer) === 'closed'" class="text-sm font-semibold text-black/40">
                Offer closed
              </span>
            </div>
            <div
              v-if="offerState(offer) !== 'closed'"
              class="mt-4 flex flex-wrap items-center justify-between gap-3"
            >
              <p v-if="offer.code" class="text-xs font-semibold uppercase tracking-wide text-black/45">
                Code {{ offer.code }}
              </p>
              <RouterLink
                v-if="offerState(offer) === 'live'"
                :to="bookDealTo(offer)"
                class="ab-btn ab-btn-primary !rounded-full !px-4 !py-2 text-xs"
              >
                Book with this deal
              </RouterLink>
              <span
                v-else
                class="text-xs font-semibold uppercase tracking-wide text-[#8a6d1d]"
              >
                Opens when live
              </span>
            </div>
          </article>
        </div>
      </div>
    </section>

    <section id="start" class="mx-auto max-w-6xl px-4 py-16 sm:px-6">
      <p class="text-xs font-bold uppercase tracking-[0.18em] text-[#b8962d]">Start here</p>
      <h2 class="font-display mt-2 text-3xl font-semibold tracking-tight">
        {{ garage?.section_start_title || 'Choose what you need to do' }}
      </h2>
      <p class="mt-2 max-w-2xl text-black/55">
        {{ garage?.section_start_copy }}
      </p>
      <div class="mt-8 grid gap-4 sm:grid-cols-2">
        <RouterLink
          v-for="item in intents"
          :key="item.title"
          :to="item.intent === 'book' ? { name: 'book' } : item.redirect?.startsWith('/#') ? item.redirect : { name: 'login', query: { intent: 'staff' } }"
          class="group border-b border-[#e8dfc4] pb-5 transition hover:border-[#d4af37]"
        >
          <p class="font-display text-xl font-semibold group-hover:text-[#b8962d]">{{ item.title }}</p>
          <p class="mt-2 text-sm text-black/55">{{ item.summary }}</p>
          <p class="mt-4 text-sm font-bold text-black">{{ item.cta }} →</p>
        </RouterLink>
      </div>
    </section>

    <section class="border-y border-[#e8dfc4] bg-white">
      <div class="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <p class="text-xs font-bold uppercase tracking-[0.18em] text-[#b8962d]">Services</p>
        <h2 class="font-display mt-2 text-3xl font-semibold">{{ garage.section_services_title }}</h2>
        <div class="mt-8 grid gap-8 md:grid-cols-2">
          <article v-for="service in garage.services" :key="service.title">
            <h3 class="font-display text-xl font-semibold">{{ service.title }}</h3>
            <p class="mt-2 text-sm leading-relaxed text-black/55">{{ service.summary }}</p>
          </article>
        </div>
        <div class="mt-10 flex flex-wrap gap-8">
          <div v-for="item in garage.proof" :key="item.label">
            <p class="text-xs uppercase tracking-wide text-black/40">{{ item.label }}</p>
            <p class="font-display mt-1 text-2xl font-semibold">{{ item.value }}</p>
          </div>
        </div>
      </div>
    </section>

    <section id="contact" class="mx-auto max-w-6xl px-4 py-16 sm:px-6">
      <div class="grid gap-10 lg:grid-cols-[1.1fr_0.9fr]">
        <div>
          <p class="text-xs font-bold uppercase tracking-[0.18em] text-[#b8962d]">Visit & contact</p>
          <h2 class="font-display mt-2 text-3xl font-semibold">{{ garage.name }}</h2>
          <p class="mt-3 text-black/60">{{ garage.address }}</p>

          <dl class="mt-8 space-y-4 text-sm">
            <div class="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#e8dfc4] pb-3">
              <dt class="text-black/45">Phone</dt>
              <dd>
                <a class="font-semibold hover:text-[#b8962d]" :href="`tel:${garage.phone_tel}`">{{ garage.phone_display }}</a>
              </dd>
            </div>
            <div class="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#e8dfc4] pb-3">
              <dt class="text-black/45">WhatsApp</dt>
              <dd>
                <a class="font-semibold hover:text-[#b8962d]" :href="garage.whatsapp_link" target="_blank" rel="noopener">
                  {{ garage.whatsapp_display }}
                </a>
              </dd>
            </div>
            <div class="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#e8dfc4] pb-3">
              <dt class="text-black/45">Email</dt>
              <dd>
                <a class="font-semibold hover:text-[#b8962d]" :href="`mailto:${garage.email}`">{{ garage.email }}</a>
              </dd>
            </div>
          </dl>

          <div class="mt-8 flex flex-wrap gap-3">
            <a class="ab-btn ab-btn-primary !rounded-2xl" :href="`tel:${garage.phone_tel}`">Call now</a>
            <a class="ab-btn ab-btn-ghost !rounded-2xl" :href="garage.whatsapp_link" target="_blank" rel="noopener">WhatsApp</a>
            <RouterLink
              class="ab-btn ab-btn-dark !rounded-2xl"
              :to="{ name: 'book' }"
            >
              Book online
            </RouterLink>
          </div>
        </div>

        <div class="rounded-[1.5rem] border border-[#e8dfc4] bg-[#faf7f0] p-6">
          <p class="font-display text-xl font-semibold">Opening hours</p>
          <ul class="mt-5 space-y-3">
            <li
              v-for="row in garage.hours"
              :key="row.day"
              class="flex items-center justify-between gap-4 border-b border-[#e8dfc4] pb-3 text-sm last:border-0"
            >
              <span class="text-black/55">{{ row.day }}</span>
              <span class="font-semibold">{{ row.time }}</span>
            </li>
          </ul>
          <p class="mt-6 text-sm text-black/50">{{ garage.section_contact_note }}</p>
        </div>
      </div>
    </section>

    <footer class="border-t border-[#e8dfc4] bg-white">
      <div class="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-8 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <div>
          <p class="font-display text-lg font-semibold">{{ site.brand }}</p>
          <p class="text-sm text-black/45">{{ garage.address }}</p>
        </div>
        <div class="flex flex-wrap gap-3 text-sm">
          <RouterLink class="font-semibold text-black/70 hover:text-black" :to="{ name: 'login', query: { intent: 'portal', redirect: '/portal' } }">
            Customer portal
          </RouterLink>
          <RouterLink class="font-semibold text-black/40 hover:text-black" :to="{ name: 'login', query: { intent: 'staff' } }">
            Staff sign in
          </RouterLink>
        </div>
      </div>
    </footer>
  </div>
</template>

<style scoped>
</style>
