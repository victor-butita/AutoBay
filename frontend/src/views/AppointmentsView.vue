<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import { useToast } from '@/composables/useToast'

type Appointment = {
  id: number
  scheduled_start: string
  scheduled_end: string | null
  status: string
  service_category: string | null
  customer_name: string | null
  vehicle_registration: string | null
  slot_label: string | null
  customer_notes: string | null
  notes: string | null
}

const toast = useToast()
const loading = ref(true)
const items = ref<Appointment[]>([])
const total = ref(0)
const busyId = ref<number | null>(null)

const statuses = ['REQUESTED', 'CONFIRMED', 'CHECKED_IN', 'COMPLETED', 'CANCELLED', 'NO_SHOW']

async function load() {
  loading.value = true
  try {
    const { data } = await http.get<{ items: Appointment[]; total: number }>('/appointments', {
      params: { page: 1, page_size: 100 },
    })
    items.value = data.items
    total.value = data.total
  } catch (err) {
    toast.error(getErrorMessage(err, 'Failed to load appointments'))
  } finally {
    loading.value = false
  }
}

async function setStatus(row: Appointment, status: string) {
  if (row.status === status) return
  busyId.value = row.id
  try {
    await http.patch(`/appointments/${row.id}/status`, { status })
    toast.success(`Appointment #${row.id} → ${status}`)
    await load()
  } catch (err) {
    toast.error(getErrorMessage(err, 'Status update failed'))
  } finally {
    busyId.value = null
  }
}

function when(iso: string) {
  return new Date(iso).toLocaleString()
}

onMounted(() => {
  void load()
})
</script>

<template>
  <div class="space-y-6">
    <section class="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#b8962d]">Front desk</p>
        <h1 class="font-display mt-1 text-3xl font-semibold tracking-tight">Appointments</h1>
        <p class="mt-2 text-sm text-black/55">
          All booked bay slots — including guest bookings without customer accounts.
        </p>
      </div>
      <div class="flex flex-wrap gap-2">
        <RouterLink class="ab-btn ab-btn-ghost !rounded-2xl" :to="{ name: 'queues' }">Manage slots</RouterLink>
        <button class="ab-btn ab-btn-primary !rounded-2xl" type="button" @click="load">Refresh</button>
      </div>
    </section>

    <p v-if="loading" class="text-sm text-black/50">Loading appointments…</p>
    <p v-else-if="!items.length" class="rounded-2xl border border-[#e8dfc4] bg-white px-4 py-8 text-center text-sm text-black/50">
      No appointments yet.
    </p>

    <div v-else class="overflow-hidden rounded-[1.25rem] border border-[#e8dfc4] bg-white">
      <div class="border-b border-[#e8dfc4] px-4 py-3 text-xs font-semibold uppercase tracking-wide text-black/40">
        {{ total }} booking{{ total === 1 ? '' : 's' }}
      </div>
      <ul class="divide-y divide-[#e8dfc4]">
        <li v-for="row in items" :key="row.id" class="grid gap-3 px-4 py-4 md:grid-cols-[1.2fr_1fr_auto] md:items-center">
          <div>
            <p class="font-semibold">{{ row.customer_name || 'Customer' }}</p>
            <p class="mt-0.5 text-sm text-black/50">
              {{ row.vehicle_registration || 'No plate' }}
              <span v-if="row.service_category"> · {{ row.service_category }}</span>
            </p>
            <p class="mt-1 text-xs text-black/40">{{ when(row.scheduled_start) }} · {{ row.slot_label || 'Slot' }}</p>
            <p v-if="row.customer_notes" class="mt-2 text-sm text-black/55">{{ row.customer_notes }}</p>
          </div>
          <div>
            <span
              class="inline-flex rounded-full px-2.5 py-1 text-[0.65rem] font-bold uppercase tracking-wide"
              :class="{
                'bg-[#f7f3e8] text-[#8a6d1d]': row.status === 'REQUESTED',
                'bg-[#1a3a1f] text-white': row.status === 'CONFIRMED' || row.status === 'CHECKED_IN',
                'bg-black/10 text-black/50': row.status === 'CANCELLED' || row.status === 'NO_SHOW',
                'bg-[#d4af37] text-black': row.status === 'COMPLETED',
              }"
            >
              {{ row.status.replaceAll('_', ' ') }}
            </span>
          </div>
          <div class="flex flex-wrap gap-2">
            <select
              class="ab-input !w-auto !py-1.5 text-xs"
              :disabled="busyId === row.id"
              :value="row.status"
              @change="setStatus(row, ($event.target as HTMLSelectElement).value)"
            >
              <option v-for="s in statuses" :key="s" :value="s">{{ s.replaceAll('_', ' ') }}</option>
            </select>
          </div>
        </li>
      </ul>
    </div>
  </div>
</template>
