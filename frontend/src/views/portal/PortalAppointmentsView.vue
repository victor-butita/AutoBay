<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import { useToast } from '@/composables/useToast'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import {
  findOfferByQuery,
  formatCountdown,
  offerBookingNote,
  offerLifecycle,
  offerSecondsRemaining,
} from '@/lib/offers'
import { useSiteStore } from '@/stores/site'
import type { Appointment, AvailabilitySlot } from '@/types/api'
import type { OfferRow } from '@/types/site'

const route = useRoute()
const router = useRouter()
const site = useSiteStore()
const toast = useToast()

const items = ref<Appointment[]>([])
const slots = ref<AvailabilitySlot[]>([])
const loading = ref(true)
const saving = ref(false)
const error = ref<string | null>(null)
const showForm = ref(false)
const nowTick = ref(Date.now())
const form = reactive({
  availability_slot_id: null as number | null,
  service_category: '',
  customer_notes: '',
})

const selectedSlot = computed(() => slots.value.find((s) => s.id === form.availability_slot_id) || null)

const activeDeal = computed<OfferRow | null>(() => {
  const offers = site.publicConfig?.offers || []
  return findOfferByQuery(
    offers,
    {
      offer: typeof route.query.offer === 'string' ? route.query.offer : null,
      code: typeof route.query.code === 'string' ? route.query.code : null,
    },
    new Date(nowTick.value),
  )
})

const dealState = computed(() => (activeDeal.value ? offerLifecycle(activeDeal.value, new Date(nowTick.value)) : null))
const dealLive = computed(() => dealState.value === 'live')
const dealCountdown = computed(() => {
  if (!activeDeal.value || !dealLive.value) return ''
  return formatCountdown(offerSecondsRemaining(activeDeal.value, new Date(nowTick.value)))
})

const slotsByDay = computed(() => {
  const groups = new Map<string, AvailabilitySlot[]>()
  for (const slot of slots.value) {
    const key = new Date(slot.starts_at).toLocaleDateString(undefined, {
      weekday: 'short',
      month: 'short',
      day: 'numeric',
    })
    const list = groups.get(key) || []
    list.push(slot)
    groups.set(key, list)
  }
  return Array.from(groups.entries()).map(([day, daySlots]) => ({ day, slots: daySlots }))
})

function ensurePromoInNotes() {
  const deal = activeDeal.value
  if (!deal || dealState.value === 'closed') return
  const line = offerBookingNote(deal)
  if (!form.customer_notes.includes(line)) {
    form.customer_notes = form.customer_notes.trim()
      ? `${form.customer_notes.trim()}\n\n${line}`
      : line
  }
}

function clearDeal() {
  const nextQuery = { ...route.query }
  delete nextQuery.offer
  delete nextQuery.code
  void router.replace({ query: nextQuery })
}

async function load() {
  loading.value = true
  error.value = null
  try {
    if (!site.publicConfig) {
      await site.fetchPublic().catch(() => null)
    }
    const [appointmentsRes, slotsRes] = await Promise.all([
      http.get<{ items: Appointment[] }>('/portal/appointments'),
      http.get<{ items: AvailabilitySlot[] }>('/portal/queues/slots'),
    ])
    items.value = appointmentsRes.data.items
    slots.value = slotsRes.data.items
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load appointments')
  } finally {
    loading.value = false
  }
}

function pickSlot(slot: AvailabilitySlot) {
  form.availability_slot_id = slot.id
  form.service_category = slot.service_category || form.service_category || 'General service'
  ensurePromoInNotes()
  showForm.value = true
}

async function requestAppointment() {
  if (!form.availability_slot_id) {
    error.value = 'Pick an available queue slot first'
    return
  }
  ensurePromoInNotes()
  saving.value = true
  error.value = null
  try {
    await http.post('/portal/appointments', {
      availability_slot_id: form.availability_slot_id,
      service_category: form.service_category || null,
      customer_notes: form.customer_notes || null,
    })
    showForm.value = false
    form.availability_slot_id = null
    form.customer_notes = ''
    clearDeal()
    await load()
    toast.success('Appointment requested')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to request appointment')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

watch(
  activeDeal,
  (deal) => {
    if (deal && dealState.value !== 'closed') {
      ensurePromoInNotes()
    }
  },
  { immediate: true },
)

let dealTick: ReturnType<typeof setInterval> | null = null

onMounted(() => {
  dealTick = setInterval(() => {
    nowTick.value = Date.now()
  }, 1000)
  void load()
})

onBeforeUnmount(() => {
  if (dealTick) clearInterval(dealTick)
})
</script>

<template>
  <div class="space-y-8">
    <section class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <p class="text-xs font-bold uppercase tracking-[0.16em] text-[#b8962d]">Bookings</p>
        <h1 class="font-display mt-1 text-3xl font-semibold text-black">Appointments</h1>
        <p class="mt-2 text-sm text-black/55">
          Choose an open bay queue — only slots with remaining capacity are shown.
        </p>
      </div>
    </section>

    <section
      v-if="activeDeal"
      class="overflow-hidden rounded-[1.25rem] border border-[#d4af37]/55 bg-[#111] text-[#f7f3e8]"
    >
      <div class="flex flex-wrap items-start justify-between gap-4 px-5 py-4">
        <div class="min-w-0">
          <p class="text-[0.65rem] font-extrabold uppercase tracking-[0.16em] text-[#d4af37]">
            {{ dealLive ? 'Claiming deal' : dealState === 'upcoming' ? 'Deal coming soon' : 'Deal closed' }}
          </p>
          <h2 class="font-display mt-1 text-xl font-semibold text-white">
            <span class="text-[#e8c547]">{{ activeDeal.discount_label }}</span>
            <span class="text-white/35"> · </span>
            {{ activeDeal.title }}
          </h2>
          <p class="mt-1 text-sm text-white/55">{{ activeDeal.description }}</p>
          <p v-if="activeDeal.code && dealState !== 'closed'" class="mt-2 text-xs font-semibold uppercase tracking-wide text-white/40">
            Code {{ activeDeal.code }}
            <span v-if="dealCountdown"> · Ends in {{ dealCountdown }}</span>
          </p>
          <p v-if="dealLive" class="mt-3 text-sm font-semibold text-[#e8c547]">
            Pick a slot below — the promo is attached to your booking for the workshop.
          </p>
          <p v-else-if="dealState === 'upcoming'" class="mt-3 text-sm text-white/55">
            You can still book a slot now; tell the advisor this deal when it goes live.
          </p>
        </div>
        <button
          type="button"
          class="rounded-full px-3 py-1.5 text-xs font-semibold text-white/45 hover:bg-white/10 hover:text-white"
          @click="clearDeal"
        >
          Remove deal
        </button>
      </div>
    </section>

    <p v-if="error" class="rounded-2xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{{ error }}</p>
    <p v-if="loading" class="text-sm text-black/50">Loading available dates…</p>

    <template v-else>
      <section class="space-y-4">
        <div class="flex items-end justify-between gap-3">
          <h2 class="font-display text-xl font-semibold">
            {{ dealLive ? 'Pick a slot to claim the deal' : 'Available dates' }}
          </h2>
          <p class="text-xs text-black/45">{{ slots.length }} open slot{{ slots.length === 1 ? '' : 's' }}</p>
        </div>

        <div v-if="slotsByDay.length" class="space-y-5">
          <div v-for="group in slotsByDay" :key="group.day" class="space-y-2">
            <p class="text-xs font-bold uppercase tracking-[0.14em] text-[#b8962d]">{{ group.day }}</p>
            <div class="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              <button
                v-for="slot in group.slots"
                :key="slot.id"
                type="button"
                class="rounded-[1.15rem] border px-4 py-3 text-left transition"
                :class="
                  form.availability_slot_id === slot.id
                    ? 'border-[#d4af37] bg-[#f7f3e8] ring-1 ring-[#d4af37]/50'
                    : 'border-[#e8dfc4] bg-white hover:border-[#d4af37]/70 hover:bg-[#faf7f0]'
                "
                @click="pickSlot(slot)"
              >
                <p class="font-semibold text-black">
                  {{
                    new Date(slot.starts_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                  }}
                  –
                  {{ new Date(slot.ends_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) }}
                </p>
                <p class="mt-1 text-sm text-black/55">{{ slot.label || slot.service_category || 'Bay queue' }}</p>
                <p class="mt-2 text-xs font-semibold text-[#1a3a1f]">
                  {{ slot.remaining }} of {{ slot.capacity }} left
                </p>
              </button>
            </div>
          </div>
        </div>
        <p
          v-else
          class="rounded-[1.25rem] border border-dashed border-[#e8dfc4] bg-white px-5 py-12 text-center text-black/45"
        >
          No open slots right now. Check back soon or call the workshop.
        </p>
      </section>

      <form
        v-if="showForm && selectedSlot"
        class="grid gap-4 rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 sm:grid-cols-2"
        @submit.prevent="requestAppointment"
      >
        <div class="sm:col-span-2 rounded-2xl bg-[#faf7f0] px-4 py-3">
          <p class="text-xs font-semibold uppercase tracking-wide text-[#b8962d]">Selected queue</p>
          <p class="mt-1 font-semibold text-black">{{ new Date(selectedSlot.starts_at).toLocaleString() }}</p>
          <p class="text-sm text-black/55">
            {{ selectedSlot.label || 'Bay queue' }} · {{ selectedSlot.remaining }} remaining
          </p>
        </div>
        <div
          v-if="activeDeal && dealState !== 'closed'"
          class="sm:col-span-2 rounded-2xl border border-[#d4af37]/40 bg-[#111] px-4 py-3 text-[#f7f3e8]"
        >
          <p class="text-xs font-bold uppercase tracking-wide text-[#d4af37]">Deal on this booking</p>
          <p class="mt-1 text-sm font-semibold">
            {{ activeDeal.discount_label }} · {{ activeDeal.title }}
            <span v-if="activeDeal.code" class="text-white/45"> · {{ activeDeal.code }}</span>
          </p>
        </div>
        <div>
          <label class="ab-label">Service</label>
          <input v-model="form.service_category" class="ab-input" placeholder="General service" />
        </div>
        <div class="sm:col-span-2">
          <label class="ab-label">What seems wrong?</label>
          <textarea
            v-model="form.customer_notes"
            class="ab-input min-h-24"
            placeholder="Optional notes for the advisor"
          />
        </div>
        <p class="text-xs text-black/45 sm:col-span-2">
          Booking claims one seat in this queue. AutoBay still confirms every request.
          <span v-if="activeDeal && dealLive"> Your promo code is included for the advisor.</span>
        </p>
        <div class="flex flex-wrap gap-2 sm:col-span-2">
          <button class="ab-btn ab-btn-primary !rounded-2xl" type="submit" :disabled="saving">
            {{ saving ? 'Booking…' : dealLive ? 'Book with this deal' : 'Book this slot' }}
          </button>
          <button class="ab-btn ab-btn-ghost !rounded-2xl" type="button" @click="showForm = false">Cancel</button>
        </div>
      </form>

      <section class="space-y-3">
        <h2 class="font-display text-xl font-semibold">Your requests</h2>
        <div
          v-if="items.length"
          class="divide-y divide-[#efe6cf] overflow-hidden rounded-[1.25rem] border border-[#e8dfc4] bg-white"
        >
          <article v-for="item in items" :key="item.id" class="flex flex-col gap-2 px-4 py-4 sm:flex-row sm:items-start sm:justify-between sm:gap-4 sm:px-5">
            <div class="min-w-0">
              <p class="font-semibold text-black">{{ new Date(item.scheduled_start).toLocaleString() }}</p>
              <p class="mt-1 text-sm text-black/55">
                {{ item.slot_label || item.service_category || 'Service' }}
                <span v-if="item.vehicle_registration"> · {{ item.vehicle_registration }}</span>
              </p>
              <p v-if="item.customer_notes" class="mt-2 text-sm text-black/45">{{ item.customer_notes }}</p>
            </div>
            <StatusBadge :status="item.status" />
          </article>
        </div>
        <p
          v-else
          class="rounded-[1.25rem] border border-dashed border-[#e8dfc4] bg-white px-5 py-12 text-center text-black/45"
        >
          No appointments yet. Pick an available date above.
        </p>
      </section>
    </template>
  </div>
</template>
