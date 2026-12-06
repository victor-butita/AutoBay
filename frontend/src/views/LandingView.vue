<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import { garage } from '@/content/garage'

const intents = [
  {
    title: 'Book a service',
    copy: 'Request a drop-off slot. Sign in to finish booking in your portal.',
    to: { name: 'login', query: { intent: 'book', redirect: '/portal/appointments' } },
    cta: 'Start booking',
  },
  {
    title: 'Track my vehicle',
    copy: 'See live job status from reception through ready for collection.',
    to: { name: 'login', query: { intent: 'track', redirect: '/portal' } },
    cta: 'Open portal',
  },
  {
    title: 'Approve a quotation',
    copy: 'Review labour and parts, then approve or reject digitally.',
    to: { name: 'login', query: { intent: 'quote', redirect: '/portal' } },
    cta: 'Review quotes',
  },
  {
    title: 'Pay an invoice',
    copy: 'Settle balances with M-Pesa STK or see what you still owe.',
    to: { name: 'login', query: { intent: 'pay', redirect: '/portal/invoices' } },
    cta: 'View invoices',
  },
] as const

const slideIndex = ref(0)
const paused = ref(false)
let timer: ReturnType<typeof setInterval> | null = null

const slides = garage.slides
const current = computed(() => slides[slideIndex.value] ?? slides[0])

function goTo(index: number) {
  const total = slides.length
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
    if (!paused.value) next()
  }, 5500)
}

function stopTimer() {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
}

onMounted(() => startTimer())
onBeforeUnmount(() => stopTimer())
</script>

<template>
  <div class="landing min-h-screen bg-[#fcfbf8] text-black">
    <header class="absolute inset-x-0 top-0 z-30">
      <div class="mx-auto flex max-w-6xl items-center justify-between px-4 py-5 sm:px-6">
        <div class="flex items-center gap-3">
          <div class="flex h-10 w-10 items-center justify-center rounded-2xl bg-[#d4af37] font-display text-sm font-bold text-black shadow-sm">
            AB
          </div>
          <div>
            <p class="font-display text-lg font-semibold tracking-tight text-black">{{ garage.brand }}</p>
            <p class="text-xs font-medium text-[#b8962d]">{{ garage.city }} · {{ garage.area }}</p>
          </div>
        </div>
        <div class="flex items-center gap-2">
          <a class="hidden rounded-full px-3 py-2 text-sm font-semibold text-black/70 hover:text-black sm:inline" :href="`tel:${garage.phoneTel}`">
            {{ garage.phoneDisplay }}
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

    <!-- Bright hero carousel -->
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
            :key="current.src"
            :src="current.src"
            :alt="current.alt"
            class="absolute inset-0 h-full w-full object-cover"
          />
        </Transition>
      </div>

      <!-- Light wash — keep the bay visible, text readable -->
      <div class="absolute inset-0 bg-gradient-to-r from-[#fcfbf8] via-[#fcfbf8]/88 to-[#fcfbf8]/25" />
      <div class="absolute inset-0 bg-gradient-to-t from-[#fcfbf8] via-transparent to-[#fcfbf8]/55" />
      <div class="absolute inset-0 bg-[radial-gradient(circle_at_85%_30%,rgba(232,197,71,0.28),transparent_40%)]" />

      <div class="relative mx-auto flex min-h-[100svh] max-w-6xl flex-col justify-end px-4 pb-24 pt-28 sm:px-6 sm:pb-28">
        <p class="font-display text-5xl font-semibold tracking-tight text-black sm:text-6xl lg:text-7xl">
          {{ garage.brand }}
        </p>
        <h1 class="mt-4 max-w-xl font-display text-2xl font-semibold leading-tight text-black sm:text-3xl">
          Service your car without chasing the workshop by phone.
        </h1>
        <p class="mt-3 max-w-lg text-base text-black/60 sm:text-lg">
          {{ current.caption }}
        </p>
        <div class="mt-8 flex flex-wrap gap-3">
          <RouterLink
            class="ab-btn ab-btn-primary !rounded-2xl !px-6 !py-3.5 text-base"
            :to="{ name: 'login', query: { intent: 'book', redirect: '/portal/appointments' } }"
          >
            Book a service
          </RouterLink>
          <RouterLink
            class="ab-btn ab-btn-ghost !rounded-2xl !bg-white/70 !px-6 !py-3.5 text-base !backdrop-blur"
            :to="{ name: 'login', query: { intent: 'track', redirect: '/portal' } }"
          >
            Track my vehicle
          </RouterLink>
        </div>

        <!-- Carousel controls -->
        <div class="mt-10 flex flex-wrap items-center gap-4">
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
              :key="slide.src"
              type="button"
              class="h-2.5 rounded-full transition-all"
              :class="idx === slideIndex ? 'w-8 bg-[#d4af37]' : 'w-2.5 bg-black/20 hover:bg-black/35'"
              :aria-label="`Show slide ${idx + 1}`"
              :aria-selected="idx === slideIndex"
              role="tab"
              @click="goTo(idx)"
            />
          </div>
          <p class="text-xs font-semibold uppercase tracking-[0.14em] text-black/40">
            {{ slideIndex + 1 }} / {{ slides.length }}
          </p>
        </div>
      </div>
    </section>

    <!-- Start a process -->
    <section id="start" class="mx-auto max-w-6xl px-4 py-16 sm:px-6">
      <p class="text-xs font-bold uppercase tracking-[0.18em] text-[#b8962d]">Start here</p>
      <h2 class="font-display mt-2 text-3xl font-semibold tracking-tight">Choose what you need to do</h2>
      <p class="mt-2 max-w-2xl text-black/55">
        Every path continues after a quick sign-in so your bookings, jobs and payments stay private.
      </p>
      <div class="mt-8 grid gap-4 sm:grid-cols-2">
        <RouterLink
          v-for="item in intents"
          :key="item.title"
          :to="item.to"
          class="group border-b border-[#e8dfc4] pb-5 transition hover:border-[#d4af37]"
        >
          <p class="font-display text-xl font-semibold group-hover:text-[#b8962d]">{{ item.title }}</p>
          <p class="mt-2 text-sm text-black/55">{{ item.copy }}</p>
          <p class="mt-4 text-sm font-bold text-black">{{ item.cta }} →</p>
        </RouterLink>
      </div>
    </section>

    <!-- Services -->
    <section class="border-y border-[#e8dfc4] bg-white">
      <div class="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <p class="text-xs font-bold uppercase tracking-[0.18em] text-[#b8962d]">Services</p>
        <h2 class="font-display mt-2 text-3xl font-semibold">What we handle in the bay</h2>
        <div class="mt-8 grid gap-8 md:grid-cols-2">
          <article v-for="service in garage.services" :key="service.title">
            <h3 class="font-display text-xl font-semibold">{{ service.title }}</h3>
            <p class="mt-2 text-sm leading-relaxed text-black/55">{{ service.copy }}</p>
          </article>
        </div>
        <div class="mt-10 flex flex-wrap gap-8">
          <div v-for="item in garage.proof" :key="item.label">
            <p class="text-xs uppercase tracking-wide text-black/40">{{ item.label }}</p>
            <p class="font-display mt-1 text-2xl font-semibold">{{ item.value }}</p>
          </div>
        </div>
        <p class="mt-4 text-xs text-black/40">*Same-day when parts are in stock and the bay schedule allows.</p>
      </div>
    </section>

    <!-- Contact / visit -->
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
                <a class="font-semibold hover:text-[#b8962d]" :href="`tel:${garage.phoneTel}`">{{ garage.phoneDisplay }}</a>
              </dd>
            </div>
            <div class="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#e8dfc4] pb-3">
              <dt class="text-black/45">WhatsApp</dt>
              <dd>
                <a class="font-semibold hover:text-[#b8962d]" :href="garage.whatsappLink" target="_blank" rel="noopener">
                  {{ garage.whatsappDisplay }}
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
            <a class="ab-btn ab-btn-primary !rounded-2xl" :href="`tel:${garage.phoneTel}`">Call now</a>
            <a class="ab-btn ab-btn-ghost !rounded-2xl" :href="garage.whatsappLink" target="_blank" rel="noopener">WhatsApp</a>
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
          <p class="mt-6 text-sm text-black/50">
            After-hours drop-off: call the workshop line. Keys go in the secure box at reception.
          </p>
        </div>
      </div>
    </section>

    <footer class="border-t border-[#e8dfc4] bg-white">
      <div class="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-8 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <div>
          <p class="font-display text-lg font-semibold">{{ garage.brand }}</p>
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
