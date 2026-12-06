<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import type { Appointment } from '@/types/api'

const items = ref<Appointment[]>([])
const loading = ref(true)
const saving = ref(false)
const error = ref<string | null>(null)
const showForm = ref(false)
const form = reactive({
  scheduled_start: '',
  service_category: 'General service',
  customer_notes: '',
})

async function load() {
  loading.value = true
  error.value = null
  try {
    const { data } = await http.get<{ items: Appointment[] }>('/portal/appointments')
    items.value = data.items
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load appointments')
  } finally {
    loading.value = false
  }
}

async function requestAppointment() {
  saving.value = true
  error.value = null
  try {
    await http.post('/portal/appointments', {
      scheduled_start: new Date(form.scheduled_start).toISOString(),
      service_category: form.service_category || null,
      customer_notes: form.customer_notes || null,
    })
    showForm.value = false
    form.scheduled_start = ''
    form.customer_notes = ''
    await load()
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to request appointment')
  } finally {
    saving.value = false
  }
}

onMounted(() => void load())
</script>

<template>
  <div class="space-y-8">
    <section class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <p class="text-xs font-bold uppercase tracking-[0.16em] text-[#b8962d]">Bookings</p>
        <h1 class="font-display mt-1 text-3xl font-semibold text-black">Appointments</h1>
        <p class="mt-2 text-sm text-black/55">Request a slot — we’ll confirm by phone or WhatsApp.</p>
      </div>
      <button class="ab-btn ab-btn-primary !rounded-2xl" type="button" @click="showForm = !showForm">
        {{ showForm ? 'Close form' : 'Request appointment' }}
      </button>
    </section>

    <form
      v-if="showForm"
      class="grid gap-4 rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 sm:grid-cols-2"
      @submit.prevent="requestAppointment"
    >
      <div>
        <label class="ab-label">Preferred date & time</label>
        <input v-model="form.scheduled_start" class="ab-input" type="datetime-local" required />
      </div>
      <div>
        <label class="ab-label">Service</label>
        <input v-model="form.service_category" class="ab-input" />
      </div>
      <div class="sm:col-span-2">
        <label class="ab-label">What seems wrong?</label>
        <textarea v-model="form.customer_notes" class="ab-input min-h-24" placeholder="Optional notes for the advisor" />
      </div>
      <p class="text-xs text-black/45 sm:col-span-2">
        Submitting a request does not lock a bay. AutoBay confirms every booking.
      </p>
      <button class="ab-btn ab-btn-primary !rounded-2xl sm:col-span-2" type="submit" :disabled="saving">
        {{ saving ? 'Sending…' : 'Submit request' }}
      </button>
    </form>

    <p v-if="error" class="rounded-2xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{{ error }}</p>
    <p v-if="loading" class="text-sm text-black/50">Loading appointments…</p>

    <section v-else class="space-y-3">
      <h2 class="font-display text-xl font-semibold">Your requests</h2>
      <div v-if="items.length" class="divide-y divide-[#efe6cf] overflow-hidden rounded-[1.25rem] border border-[#e8dfc4] bg-white">
        <article v-for="item in items" :key="item.id" class="flex items-start justify-between gap-4 px-4 py-4 sm:px-5">
          <div>
            <p class="font-semibold text-black">{{ new Date(item.scheduled_start).toLocaleString() }}</p>
            <p class="mt-1 text-sm text-black/55">
              {{ item.service_category || 'Service' }}
              <span v-if="item.vehicle_registration"> · {{ item.vehicle_registration }}</span>
            </p>
            <p v-if="item.customer_notes" class="mt-2 text-sm text-black/45">{{ item.customer_notes }}</p>
          </div>
          <StatusBadge :status="item.status" />
        </article>
      </div>
      <p v-else class="rounded-[1.25rem] border border-dashed border-[#e8dfc4] bg-white px-5 py-12 text-center text-black/45">
        No appointments yet. Request your first slot above.
      </p>
    </section>
  </div>
</template>
