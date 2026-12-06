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
  <div class="space-y-6">
    <section class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#b8962d]">Bookings</p>
        <h1 class="font-display mt-1 text-3xl font-semibold text-black">Appointments</h1>
      </div>
      <button class="ab-btn ab-btn-primary" type="button" @click="showForm = !showForm">
        {{ showForm ? 'Close' : 'Request appointment' }}
      </button>
    </section>

    <form v-if="showForm" class="ab-panel grid gap-3 p-5 sm:grid-cols-2" @submit.prevent="requestAppointment">
      <div>
        <label class="ab-label">Preferred date & time</label>
        <input v-model="form.scheduled_start" class="ab-input" type="datetime-local" required />
      </div>
      <div>
        <label class="ab-label">Service</label>
        <input v-model="form.service_category" class="ab-input" />
      </div>
      <div class="sm:col-span-2">
        <label class="ab-label">Notes</label>
        <textarea v-model="form.customer_notes" class="ab-input min-h-20" />
      </div>
      <button class="ab-btn ab-btn-primary sm:col-span-2" type="submit" :disabled="saving">
        {{ saving ? 'Sending…' : 'Submit request' }}
      </button>
    </form>

    <p v-if="error" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>
    <p v-if="loading" class="text-sm text-black/50">Loading…</p>

    <section v-else class="space-y-3">
      <article v-for="item in items" :key="item.id" class="ab-panel flex items-start justify-between gap-3 p-4">
        <div>
          <p class="font-semibold text-black">{{ new Date(item.scheduled_start).toLocaleString() }}</p>
          <p class="mt-1 text-sm text-black/55">{{ item.service_category || 'Service' }} · {{ item.vehicle_registration || 'Vehicle TBD' }}</p>
        </div>
        <StatusBadge :status="item.status" />
      </article>
      <p v-if="!items.length" class="ab-panel py-10 text-center text-black/45">No appointments yet.</p>
    </section>
  </div>
</template>
