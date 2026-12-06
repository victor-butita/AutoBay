<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import type { Vehicle, VehicleListResponse } from '@/types/api'

const items = ref<Vehicle[]>([])
const total = ref(0)
const search = ref('')
const loading = ref(false)
const error = ref<string | null>(null)

async function loadVehicles() {
  loading.value = true
  error.value = null
  try {
    const { data } = await http.get<VehicleListResponse>('/vehicles', {
      params: {
        page: 1,
        page_size: 50,
        search: search.value || undefined,
      },
    })
    items.value = data.items
    total.value = data.total
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load vehicles')
  } finally {
    loading.value = false
  }
}

let searchTimer: number | undefined
watch(search, () => {
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(() => {
    void loadVehicles()
  }, 250)
})

onMounted(() => {
  void loadVehicles()
})
</script>

<template>
  <div class="space-y-5">
    <div>
      <p class="text-sm uppercase tracking-[0.2em] text-slate-500">Fleet registry</p>
      <h2 class="mt-1 text-3xl font-semibold text-navy-900">Vehicles</h2>
      <p class="mt-1 text-ink-700">{{ total }} registered vehicle{{ total === 1 ? '' : 's' }}</p>
    </div>

    <div class="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <input
        v-model="search"
        class="w-full rounded-lg border border-slate-300 px-3 py-2"
        placeholder="Search by plate, make, model or VIN"
        type="search"
      />
      <p v-if="error" class="mt-3 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{{ error }}</p>
      <p v-if="loading" class="mt-4 text-sm text-slate-500">Loading vehicles…</p>

      <div v-else class="mt-4 overflow-x-auto">
        <table class="min-w-full text-left text-sm">
          <thead class="border-b border-slate-200 text-slate-500">
            <tr>
              <th class="px-2 py-2 font-medium">Plate</th>
              <th class="px-2 py-2 font-medium">Vehicle</th>
              <th class="px-2 py-2 font-medium">Owner</th>
              <th class="px-2 py-2 font-medium">Fuel</th>
              <th class="px-2 py-2 font-medium">Mileage</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="vehicle in items" :key="vehicle.id" class="border-b border-slate-100">
              <td class="px-2 py-3 font-medium text-navy-900">{{ vehicle.registration_number }}</td>
              <td class="px-2 py-3">{{ vehicle.make }} {{ vehicle.model }} <span v-if="vehicle.year" class="text-slate-500">({{ vehicle.year }})</span></td>
              <td class="px-2 py-3">
                <RouterLink
                  class="text-accent-500 hover:text-accent-600"
                  :to="{ name: 'customer-detail', params: { id: vehicle.customer_id } }"
                >
                  {{ vehicle.customer_name || `Customer #${vehicle.customer_id}` }}
                </RouterLink>
              </td>
              <td class="px-2 py-3">{{ vehicle.fuel_type || '—' }}</td>
              <td class="px-2 py-3">{{ vehicle.current_mileage?.toLocaleString() || '—' }}</td>
            </tr>
          </tbody>
        </table>
        <p v-if="!items.length" class="py-8 text-center text-slate-500">No vehicles found.</p>
      </div>
    </div>
  </div>
</template>
