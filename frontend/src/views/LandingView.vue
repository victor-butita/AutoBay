<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import BrandMark from '@/components/BrandMark.vue'
import { useSiteStore } from '@/stores/site'

const site = useSiteStore()
const slideIndex = ref(0)
const paused = ref(false)
let timer: ReturnType<typeof setInterval> | null = null

const garage = computed(() => site.publicConfig)
const slides = computed(() => garage.value?.slides?.length ? garage.value.slides : [])
const current = computed(() => slides.value[slideIndex.value] ?? slides.value[0])
const intents = computed(() => garage.value?.intents || [])
const offers = computed(() => site.activeOffers)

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
  timer = setInterval(() => {
    if (!paused.value && slides.value.length > 1) next()
  }, 5500)
}

function stopTimer() {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
}

onMounted(async () => {
  if (!site.publicConfig) {
    try {
      await site.fetchPublic()
    } catch {
      // Landing still renders with empty/fallback state.
    }
  }
  startTimer()
})
onBeforeUnmount(() => stopTimer())
</script>

<template>
  <div class="landing min-h-screen bg-[#fcfbf8] text-black">
    <header class="absolute inset-x-0 top-0 z-30">
      <div class="mx-auto flex max-w-6xl items-center justify-between px-4 py-5 sm:px-6">
        <BrandMark :subtitle="garage ? `${garage.city} · ${garage.area}` : null" />
        <div class="flex items-center gap-2">
          <a
            v-if="garage"
            class="hidden rounded-full px-3 py-2 text-sm font-semibold text-black/70 hover:text-black sm:inline"
            :href="`tel:${garage.phone_tel}`"
          >
            {{ garage.phone_display }}
          </a>
          <RouterLink
            class="ab-btn ab-btn-ghost !rounded-full !bg-white/80 !backdrop-blur"
            :to="{ name: 'login', query: { intent: 'portal', redirect: '/portal' } }"
          >
            Customer sign in
          </RouterLink>
        </div>
      </div>
    </header>

    <section
      class="relative isolate min-h-[100svh] overflow-hidden"
      @mouseenter="paused = true"
      @mouseleave="paused = false"
      @focusin="paused = true"
      @focusout="paused = false"
    >
      <div class="absolute inset-0">
        <Transition name="slide-fade" mode="out-in">
          <img
            v-if="current"
            :key="current.src"
            :src="current.src"
            :alt="current.alt"
            class="absolute inset-0 h-full w-full object-cover"
          />
          <div v-else class="absolute inset-0 bg-[#e8dfc4]" />
        </Transition>
      </div>

      <div class="absolute inset-0 bg-gradient-to-r from-[#fcfbf8] via-[#fcfbf8]/88 to-[#fcfbf8]/25" />
      <div class="absolute inset-0 bg-gradient-to-t from-[#fcfbf8] via-transparent to-[#fcfbf8]/55" />
      <div class="absolute inset-0 bg-[radial-gradient(circle_at_85%_30%,rgba(232,197,71,0.28),transparent_40%)]" />

      <div class="relative mx-auto flex min-h-[100svh] max-w-6xl flex-col justify-end px-4 pb-24 pt-28 sm:px-6 sm:pb-28">
        <p class="font-display text-5xl font-semibold tracking-tight text-black sm:text-6xl lg:text-7xl">
          {{ site.brand }}
        </p>
        <h1 class="mt-4 max-w-xl font-display text-2xl font-semibold leading-tight text-black sm:text-3xl">
          {{ garage?.hero_headline || 'Book in. Track the bay. Drive out informed.' }}
        </h1>
        <p class="mt-3 max-w-lg text-base text-black/60 sm:text-lg">
          {{ current?.caption || garage?.tagline }}
        </p>
        <div class="mt-8 flex flex-wrap gap-3">
          <RouterLink
            class="ab-btn ab-btn-primary !rounded-2xl !px-6 !py-3.5 text-base"
            :to="{ name: 'login', query: { intent: 'book', redirect: '/portal/appointments' } }"
          >
            {{ garage?.hero_primary_cta || 'Book a service' }}
          </RouterLink>
          <RouterLink
            class="ab-btn ab-btn-ghost !rounded-2xl !bg-white/70 !px-6 !py-3.5 text-base !backdrop-blur"
            :to="{ name: 'login', query: { intent: 'track', redirect: '/portal' } }"
          >
            {{ garage?.hero_secondary_cta || 'Track my vehicle' }}
          </RouterLink>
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

    <section v-if="offers.length" class="border-b border-[#e8dfc4] bg-white">
      <div class="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <p class="text-xs font-bold uppercase tracking-[0.18em] text-[#b8962d]">Offers</p>
        <h2 class="font-display mt-2 text-3xl font-semibold">Current deals</h2>
        <div class="mt-6 grid gap-4 md:grid-cols-2">
          <article
            v-for="offer in offers"
            :key="offer.id"
            class="rounded-[1.25rem] border px-5 py-4"
            :class="offer.highlight ? 'border-[#d4af37] bg-[#f7f3e8]' : 'border-[#e8dfc4] bg-[#fcfbf8]'"
          >
            <div class="flex items-start justify-between gap-3">
              <h3 class="font-display text-xl font-semibold">{{ offer.title }}</h3>
              <span class="rounded-full bg-[#d4af37] px-3 py-1 text-xs font-bold text-black">{{ offer.discount_label }}</span>
            </div>
            <p class="mt-2 text-sm text-black/55">{{ offer.description }}</p>
            <p v-if="offer.code" class="mt-3 text-xs font-semibold uppercase tracking-wide text-black/45">
              Code {{ offer.code }}
            </p>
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
          :to="{ name: 'login', query: { intent: item.intent, redirect: item.redirect } }"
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
        <h2 class="font-display mt-2 text-3xl font-semibold">{{ garage?.section_services_title }}</h2>
        <div class="mt-8 grid gap-8 md:grid-cols-2">
          <article v-for="service in garage?.services || []" :key="service.title">
            <h3 class="font-display text-xl font-semibold">{{ service.title }}</h3>
            <p class="mt-2 text-sm leading-relaxed text-black/55">{{ service.summary }}</p>
          </article>
        </div>
        <div class="mt-10 flex flex-wrap gap-8">
          <div v-for="item in garage?.proof || []" :key="item.label">
            <p class="text-xs uppercase tracking-wide text-black/40">{{ item.label }}</p>
            <p class="font-display mt-1 text-2xl font-semibold">{{ item.value }}</p>
          </div>
        </div>
      </div>
    </section>

    <section id="contact" class="mx-auto max-w-6xl px-4 py-16 sm:px-6">
      <div v-if="garage" class="grid gap-10 lg:grid-cols-[1.1fr_0.9fr]">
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
              :to="{ name: 'login', query: { intent: 'book', redirect: '/portal/appointments' } }"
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
          <p class="text-sm text-black/45">{{ garage?.address }}</p>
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
.slide-fade-enter-active,
.slide-fade-leave-active {
  transition: opacity 520ms ease, transform 520ms ease;
}
.slide-fade-enter-from {
  opacity: 0;
  transform: scale(1.03);
}
.slide-fade-leave-to {
  opacity: 0;
  transform: scale(0.99);
}
</style>
