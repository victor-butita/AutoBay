<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import BrandMark from '@/components/BrandMark.vue'
import { VEHICLE_MAKES, type VehicleMakeOption } from '@/content/vehicleMakes'
import { useToast } from '@/composables/useToast'
import { useSiteStore } from '@/stores/site'

type Slot = {
  id: number
  starts_at: string
  ends_at: string
  capacity: number
  booked_count: number
  remaining: number
  label: string | null
  service_category: string | null
  is_bookable: boolean
}

const toast = useToast()
const site = useSiteStore()
const loading = ref(true)
const submitting = ref(false)
const slots = ref<Slot[]>([])
const selectedSlotId = ref<number | null>(null)
const selectedDay = ref<string | null>(null)
const done = ref(false)
const loadError = ref<string | null>(null)
const confirmation = ref<{ id: number; when: string } | null>(null)
const makes = ref<VehicleMakeOption[]>(VEHICLE_MAKES)
const makeChoice = ref('')
const modelChoice = ref('')
const customMake = ref('')
const customModel = ref('')

const SERVICES = [
  'General service',
  'Diagnostics',
  'Oil & filters',
  'Brakes',
  'Suspension',
  'Electrical',
  'Body & paint',
  'Detailing',
]

const form = reactive({
  full_name: '',
  email: '',
  phone: '',
  vehicle_registration: '',
  vehicle_make: '',
  vehicle_model: '',
  service_category: 'General service',
  customer_notes: '',
})

const bookableSlots = computed(() => slots.value.filter((s) => s.is_bookable))

const days = computed(() => {
  const groups = new Map<string, Slot[]>()
  for (const slot of bookableSlots.value) {
    const key = asDate(slot.starts_at).toLocaleDateString('en-KE', {
      weekday: 'short',
      month: 'short',
      day: 'numeric',
      timeZone: 'Africa/Nairobi',
    })
    const list = groups.get(key) || []
    list.push(slot)
    groups.set(key, list)
  }
  return Array.from(groups.entries()).map(([label, items]) => ({ label, items }))
})

const visibleSlots = computed(() => {
  const day = days.value.find((row) => row.label === selectedDay.value) || days.value[0]
  return day?.items ?? []
})

const selectedSlot = computed(() => bookableSlots.value.find((s) => s.id === selectedSlotId.value) || null)

const modelsForMake = computed(() => {
  const match = makes.value.find((row) => row.name === makeChoice.value)
  return match?.models ?? []
})

const usingCustomMake = computed(() => makeChoice.value === '__custom__')
const usingCustomModel = computed(() => modelChoice.value === '__custom__' || usingCustomMake.value)

watch(days, (rows) => {
  if (!rows.length) {
    selectedDay.value = null
    return
  }
  if (!selectedDay.value || !rows.some((row) => row.label === selectedDay.value)) {
    selectedDay.value = rows[0].label
  }
})

watch([makeChoice, customMake], () => {
  form.vehicle_make = usingCustomMake.value ? customMake.value.trim() : makeChoice.value
  if (!usingCustomMake.value) {
    modelChoice.value = ''
    customModel.value = ''
    form.vehicle_model = ''
  }
})

watch([modelChoice, customModel, customMake], () => {
  if (usingCustomMake.value || modelChoice.value === '__custom__') {
    form.vehicle_model = customModel.value.trim()
  } else {
    form.vehicle_model = modelChoice.value
  }
})

function asDate(value: string) {
  const normalized = /Z$|[+-]\d{2}:\d{2}$/.test(value) ? value : `${value}Z`
  return new Date(normalized)
}

function formatTime(slot: Slot) {
  const opts: Intl.DateTimeFormatOptions = {
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'Africa/Nairobi',
  }
  return `${asDate(slot.starts_at).toLocaleTimeString('en-KE', opts)} – ${asDate(slot.ends_at).toLocaleTimeString('en-KE', opts)}`
}

function slotSummary(slot: Slot) {
  return asDate(slot.starts_at).toLocaleString('en-KE', {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'Africa/Nairobi',
  })
}

function pickDay(label: string) {
  selectedDay.value = label
  const first = days.value.find((row) => row.label === label)?.items[0]
  if (first) selectedSlotId.value = first.id
}

async function loadMakes() {
  try {
    const { data } = await http.get<{ makes: VehicleMakeOption[] }>('/public/vehicle-makes', {
      skipLoader: true,
    })
    if (data.makes?.length) makes.value = data.makes
  } catch {
    makes.value = VEHICLE_MAKES
  }
}

async function loadSlots() {
  loading.value = true
  loadError.value = null
  try {
    const { data } = await http.get<{ items: Slot[]; total: number }>('/public/slots', {
      params: { page: 1, page_size: 100 },
      skipLoader: true,
    })
    slots.value = data.items
    if (!selectedSlotId.value || !data.items.some((s) => s.id === selectedSlotId.value && s.is_bookable)) {
      selectedSlotId.value = data.items.find((s) => s.is_bookable)?.id ?? null
    }
  } catch (err) {
    slots.value = []
    const message = getErrorMessage(err, 'Could not load available slots')
    loadError.value =
      message.includes('404') || message.toLowerCase().includes('not found')
        ? 'Bay times could not be loaded. Refresh in a moment, or call the workshop.'
        : message
    toast.error(loadError.value)
  } finally {
    loading.value = false
  }
}

async function submit() {
  if (!selectedSlotId.value) {
    toast.warning('Choose an available slot')
    return
  }
  submitting.value = true
  try {
    const { data } = await http.post<{ id: number; scheduled_start: string }>('/public/appointments', {
      availability_slot_id: selectedSlotId.value,
      full_name: form.full_name.trim(),
      email: form.email.trim(),
      phone: form.phone.trim(),
      vehicle_registration: form.vehicle_registration.trim() || null,
      vehicle_make: form.vehicle_make.trim() || null,
      vehicle_model: form.vehicle_model.trim() || null,
      service_category: form.service_category.trim() || null,
      customer_notes: form.customer_notes.trim() || null,
    })
    confirmation.value = {
      id: data.id,
      when: asDate(data.scheduled_start).toLocaleString('en-KE', {
        weekday: 'short',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        timeZone: 'Africa/Nairobi',
      }),
    }
    done.value = true
    toast.success('Appointment requested — we will update you by email and SMS')
  } catch (err) {
    toast.error(getErrorMessage(err, 'Booking failed'))
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  void site.fetchPublic().catch(() => null)
  void loadMakes()
  void loadSlots()
})
</script>

<template>
  <div class="min-h-screen bg-[#fcfbf8] text-black">
    <header class="sticky top-0 z-20 border-b border-[#e8dfc4] bg-white/90 backdrop-blur" style="padding-top: env(safe-area-inset-top)">
      <div class="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-3 sm:px-6 sm:py-4">
        <RouterLink to="/" class="min-w-0 no-underline">
          <BrandMark size="sm" :subtitle="site.publicConfig?.city ? `${site.publicConfig.city} · Book a bay` : 'Book a bay slot'" />
        </RouterLink>
        <div class="flex shrink-0 items-center gap-3">
          <a
            v-if="site.publicConfig?.phone_tel"
            class="hidden text-sm font-semibold text-black/55 hover:text-black sm:inline"
            :href="`tel:${site.publicConfig.phone_tel}`"
          >
            {{ site.publicConfig.phone_display }}
          </a>
          <RouterLink class="rounded-full border border-[#e8dfc4] bg-white px-3 py-1.5 text-sm font-semibold text-black/70 hover:text-black" to="/">
            Home
          </RouterLink>
        </div>
      </div>
    </header>

    <main class="mx-auto max-w-6xl px-4 py-6 pb-[max(1.5rem,env(safe-area-inset-bottom))] sm:px-6 sm:py-10">
      <div class="max-w-2xl">
        <p class="text-xs font-bold uppercase tracking-[0.18em] text-[#b8962d]">No account needed</p>
        <h1 class="font-display mt-2 text-[1.85rem] font-semibold tracking-tight sm:text-4xl">Book a service</h1>
        <p class="mt-2 text-black/55">
          Choose an open bay time and leave your contact details. Progress updates go to your email and SMS.
        </p>
      </div>

      <div v-if="done && confirmation" class="mt-8 max-w-xl rounded-[1.5rem] border border-[#d4af37] bg-[#f7f3e8] p-6 shadow-sm">
        <p class="font-display text-xl font-semibold">Request received</p>
        <p class="mt-2 text-sm text-black/60">Appointment #{{ confirmation.id }} · {{ confirmation.when }}</p>
        <p class="mt-3 text-sm text-black/55">Watch {{ form.email }} and {{ form.phone }} for confirmation and bay updates.</p>
        <RouterLink class="ab-btn ab-btn-primary mt-5 inline-flex !rounded-2xl" to="/">Back to home</RouterLink>
      </div>

      <form v-else class="mt-6 grid min-w-0 items-start gap-4 sm:mt-8 sm:gap-6 lg:grid-cols-[minmax(0,1.05fr)_minmax(0,0.95fr)]" @submit.prevent="submit">
        <section class="min-w-0 max-w-full overflow-hidden rounded-[1.5rem] border border-[#e8dfc4] bg-white p-4 shadow-[0_18px_40px_-32px_rgba(26,26,26,0.35)] sm:p-6">
          <div class="flex items-start justify-between gap-3">
            <div class="min-w-0">
              <h2 class="font-display text-xl font-semibold">Available slots</h2>
              <p class="mt-1 text-sm text-black/45">Pick a day, then a time that still has space.</p>
            </div>
            <button class="shrink-0 pt-1 text-xs font-bold uppercase tracking-wide text-[#b8962d]" type="button" @click="loadSlots">
              Refresh
            </button>
          </div>

          <p v-if="loading" class="mt-5 text-sm text-black/45">Loading open bay times…</p>
          <p v-else-if="loadError" class="mt-5 rounded-2xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{{ loadError }}</p>
          <p v-else-if="!bookableSlots.length" class="mt-5 text-sm text-black/45">
            No open slots right now. Call the workshop or try again later.
          </p>
          <template v-else>
            <div class="mt-5 flex max-w-full min-w-0 gap-2 overflow-x-auto overscroll-x-contain pb-2 [-webkit-overflow-scrolling:touch]">
              <button
                v-for="day in days"
                :key="day.label"
                type="button"
                class="min-h-11 shrink-0 rounded-full border px-3 py-2 text-sm font-semibold transition"
                :class="
                  selectedDay === day.label
                    ? 'border-[#d4af37] bg-[#d4af37] text-black'
                    : 'border-[#e8dfc4] bg-[#faf7f0] text-black/70 hover:border-[#d4af37]/70'
                "
                @click="pickDay(day.label)"
              >
                {{ day.label }}
                <span class="ml-1 text-xs font-bold opacity-70">{{ day.items.length }}</span>
              </button>
            </div>

            <div class="mt-4 grid gap-2 sm:grid-cols-2">
              <button
                v-for="slot in visibleSlots"
                :key="slot.id"
                type="button"
                class="rounded-2xl border px-4 py-3 text-left transition"
                :class="
                  selectedSlotId === slot.id
                    ? 'border-[#d4af37] bg-[#f7f3e8] ring-1 ring-[#d4af37]/40'
                    : 'border-[#e8dfc4] hover:border-[#d4af37]/60'
                "
                @click="selectedSlotId = slot.id"
              >
                <p class="font-semibold">{{ formatTime(slot) }}</p>
                <p class="mt-1 text-xs text-black/50">
                  {{ slot.label || 'Bay slot' }} · {{ slot.remaining }} left
                </p>
              </button>
            </div>
          </template>
        </section>

        <section class="min-w-0 max-w-full rounded-[1.5rem] border border-[#e8dfc4] bg-white p-4 shadow-[0_18px_40px_-32px_rgba(26,26,26,0.35)] sm:p-6">
          <h2 class="font-display text-xl font-semibold">Your details</h2>
          <p v-if="selectedSlot" class="mt-1 text-sm text-black/50">Selected: {{ slotSummary(selectedSlot) }}</p>
          <p v-else class="mt-1 text-sm text-black/50">Select a slot to continue.</p>

          <div class="mt-5 grid gap-4 sm:grid-cols-2">
            <div class="sm:col-span-2">
              <label class="ab-label" for="guest-name">Full name</label>
              <input id="guest-name" v-model="form.full_name" class="ab-input" required autocomplete="name" />
            </div>
            <div>
              <label class="ab-label" for="guest-email">Email for updates</label>
              <input id="guest-email" v-model="form.email" class="ab-input" type="email" required autocomplete="email" />
            </div>
            <div>
              <label class="ab-label" for="guest-phone">Phone / SMS</label>
              <input id="guest-phone" v-model="form.phone" class="ab-input" required autocomplete="tel" placeholder="+2547…" />
            </div>
            <div class="sm:col-span-2">
              <label class="ab-label" for="guest-reg">Registration (optional)</label>
              <input id="guest-reg" v-model="form.vehicle_registration" class="ab-input" placeholder="KDA 123A" />
            </div>
            <div>
              <label class="ab-label" for="guest-make">Make</label>
              <select id="guest-make" v-model="makeChoice" class="ab-input">
                <option value="">Select make</option>
                <option v-for="row in makes" :key="row.name" :value="row.name">{{ row.name }}</option>
                <option value="__custom__">Other — type make</option>
              </select>
              <input
                v-if="usingCustomMake"
                v-model="customMake"
                class="ab-input mt-2"
                placeholder="Type the make"
              />
            </div>
            <div>
              <label class="ab-label" for="guest-model">Model</label>
              <select id="guest-model" v-model="modelChoice" class="ab-input" :disabled="!makeChoice">
                <option value="">Select model</option>
                <option v-for="model in modelsForMake" :key="model" :value="model">{{ model }}</option>
                <option value="__custom__">Other — type model</option>
              </select>
              <input
                v-if="usingCustomModel"
                v-model="customModel"
                class="ab-input mt-2"
                placeholder="Type the model"
              />
            </div>
            <div class="sm:col-span-2">
              <p class="ab-label">What do you need?</p>
              <div class="flex flex-wrap gap-2">
                <button
                  v-for="service in SERVICES"
                  :key="service"
                  type="button"
                  class="min-h-10 rounded-full border px-3 py-2 text-sm font-semibold transition"
                  :class="
                    form.service_category === service
                      ? 'border-[#d4af37] bg-[#f7f3e8] text-black'
                      : 'border-[#e8dfc4] text-black/60 hover:border-[#d4af37]/60'
                  "
                  @click="form.service_category = service"
                >
                  {{ service }}
                </button>
              </div>
              <input v-model="form.service_category" class="ab-input mt-3" placeholder="Or type the service you need" />
            </div>
            <div class="sm:col-span-2">
              <label class="ab-label" for="guest-notes">Notes</label>
              <textarea id="guest-notes" v-model="form.customer_notes" class="ab-input min-h-24" placeholder="Anything the workshop should know" />
            </div>
          </div>

          <button
            class="ab-btn ab-btn-primary mt-5 w-full !rounded-2xl !py-3.5"
            type="submit"
            :disabled="submitting || !selectedSlotId"
          >
            {{ submitting ? 'Booking…' : 'Request appointment' }}
          </button>
        </section>
      </form>
    </main>
  </div>
</template>
