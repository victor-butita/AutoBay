<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import BrandMark from '@/components/BrandMark.vue'
import { useToast } from '@/composables/useToast'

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
const loading = ref(true)
const submitting = ref(false)
const slots = ref<Slot[]>([])
const selectedSlotId = ref<number | null>(null)
const done = ref(false)
const confirmation = ref<{ id: number; when: string } | null>(null)

const form = reactive({
  full_name: '',
  email: '',
  phone: '',
  vehicle_registration: '',
  vehicle_make: '',
  vehicle_model: '',
  service_category: '',
  customer_notes: '',
})

const bookableSlots = computed(() => slots.value.filter((s) => s.is_bookable))

function formatSlot(slot: Slot) {
  const start = new Date(slot.starts_at)
  const end = new Date(slot.ends_at)
  return {
    day: start.toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric' }),
    time: `${start.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })} – ${end.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })}`,
    remaining: slot.remaining,
    label: slot.label || 'Bay slot',
  }
}

async function loadSlots() {
  loading.value = true
  try {
    const { data } = await http.get<{ items: Slot[]; total: number }>('/public/slots', {
      params: { page: 1, page_size: 50 },
      skipLoader: true,
    })
    slots.value = data.items
    if (!selectedSlotId.value && data.items[0]) {
      selectedSlotId.value = data.items.find((s) => s.is_bookable)?.id ?? null
    }
  } catch (err) {
    toast.error(getErrorMessage(err, 'Could not load available slots'))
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
      when: new Date(data.scheduled_start).toLocaleString(),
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
  void loadSlots()
})
</script>

<template>
  <div class="min-h-screen bg-[#fcfbf8] text-black">
    <header class="border-b border-[#e8dfc4] bg-white/90">
      <div class="mx-auto flex max-w-3xl items-center justify-between px-4 py-4 sm:px-6">
        <RouterLink to="/"><BrandMark size="sm" subtitle="Book a bay slot" /></RouterLink>
        <RouterLink class="text-sm font-semibold text-black/55 hover:text-black" to="/">Home</RouterLink>
      </div>
    </header>

    <main class="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <p class="text-xs font-bold uppercase tracking-[0.18em] text-[#b8962d]">No account needed</p>
      <h1 class="font-display mt-2 text-3xl font-semibold tracking-tight sm:text-4xl">Book a service</h1>
      <p class="mt-2 max-w-2xl text-black/55">
        Pick an open slot and leave your contact details. Job progress is sent by email and SMS — you do not create a login.
      </p>

      <div v-if="done && confirmation" class="mt-8 rounded-[1.25rem] border border-[#d4af37] bg-[#f7f3e8] p-6">
        <p class="font-display text-xl font-semibold">Request received</p>
        <p class="mt-2 text-sm text-black/60">
          Appointment #{{ confirmation.id }} · {{ confirmation.when }}
        </p>
        <p class="mt-3 text-sm text-black/55">
          Watch {{ form.email }} and {{ form.phone }} for confirmation and bay updates.
        </p>
        <RouterLink class="ab-btn ab-btn-primary mt-5 inline-flex !rounded-2xl" to="/">Back to home</RouterLink>
      </div>

      <form v-else class="mt-8 space-y-6" @submit.prevent="submit">
        <section class="rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5">
          <div class="flex items-center justify-between gap-2">
            <h2 class="font-display text-xl font-semibold">Available slots</h2>
            <button class="text-xs font-bold uppercase tracking-wide text-[#b8962d]" type="button" @click="loadSlots">
              Refresh
            </button>
          </div>
          <p v-if="loading" class="mt-4 text-sm text-black/45">Loading open bay times…</p>
          <p v-else-if="!bookableSlots.length" class="mt-4 text-sm text-black/45">
            No open slots right now. Call the workshop or try again later.
          </p>
          <div v-else class="mt-4 grid gap-2 sm:grid-cols-2">
            <button
              v-for="slot in bookableSlots"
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
              <p class="text-xs font-semibold uppercase tracking-wide text-black/40">{{ formatSlot(slot).day }}</p>
              <p class="mt-1 font-semibold">{{ formatSlot(slot).time }}</p>
              <p class="mt-1 text-xs text-black/50">
                {{ formatSlot(slot).label }} · {{ formatSlot(slot).remaining }} left
              </p>
            </button>
          </div>
        </section>

        <section class="grid gap-4 rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 sm:grid-cols-2">
          <h2 class="font-display text-xl font-semibold sm:col-span-2">Your contact</h2>
          <div class="sm:col-span-2">
            <label class="ab-label">Full name</label>
            <input v-model="form.full_name" class="ab-input" required autocomplete="name" />
          </div>
          <div>
            <label class="ab-label">Email (for updates)</label>
            <input v-model="form.email" class="ab-input" type="email" required autocomplete="email" />
          </div>
          <div>
            <label class="ab-label">Phone / SMS</label>
            <input v-model="form.phone" class="ab-input" required autocomplete="tel" placeholder="+2547…" />
          </div>
          <div>
            <label class="ab-label">Registration (optional)</label>
            <input v-model="form.vehicle_registration" class="ab-input" placeholder="KDA 123A" />
          </div>
          <div>
            <label class="ab-label">Make / model (optional)</label>
            <div class="grid grid-cols-2 gap-2">
              <input v-model="form.vehicle_make" class="ab-input" placeholder="Toyota" />
              <input v-model="form.vehicle_model" class="ab-input" placeholder="Axio" />
            </div>
          </div>
          <div class="sm:col-span-2">
            <label class="ab-label">What do you need?</label>
            <input v-model="form.service_category" class="ab-input" placeholder="Service, brakes, diagnostics…" />
          </div>
          <div class="sm:col-span-2">
            <label class="ab-label">Notes</label>
            <textarea v-model="form.customer_notes" class="ab-input min-h-24" />
          </div>
          <button
            class="ab-btn ab-btn-primary !rounded-2xl sm:col-span-2"
            type="submit"
            :disabled="submitting || !bookableSlots.length"
          >
            {{ submitting ? 'Booking…' : 'Request appointment' }}
          </button>
        </section>
      </form>
    </main>
  </div>
</template>
