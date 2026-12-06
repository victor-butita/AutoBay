<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import PageHero from '@/components/ui/PageHero.vue'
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
      params: { page: 1, page_size: 50, search: search.value || undefined },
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
  searchTimer = window.setTimeout(() => void loadVehicles(), 250)
})

onMounted(() => void loadVehicles())
</script>

<template>
  <div class="space-y-6">
    <PageHero
      eyebrow="Fleet book"
      title="Vehicles"
      :subtitle="`${total} registered vehicles with plate-normalised identity and ownership links.`"
    />

    <section class="ab-panel p-4 sm:p-5">
      <input v-model="search" class="ab-input" type="search" placeholder="Search plate, make, model or VIN…" />
      <p v-if="error" class="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>
      <p v-if="loading" class="mt-4 text-sm text-ink-500">Loading…</p>
      <div v-else class="ab-table-wrap mt-4">
        <table class="ab-table">
          <thead>
            <tr>
              <th>Plate</th>
              <th>Vehicle</th>
              <th>Owner</th>
              <th>Fuel</th>
              <th>Mileage</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="vehicle in items" :key="vehicle.id">
              <td class="font-display text-base font-bold tracking-wide text-ink-950">{{ vehicle.registration_number }}</td>
              <td>{{ vehicle.make }} {{ vehicle.model }} <span v-if="vehicle.year" class="text-ink-500">({{ vehicle.year }})</span></td>
              <td>
                <RouterLink class="font-semibold text-signal hover:text-signal-dark" :to="{ name: 'customer-detail', params: { id: vehicle.customer_id } }">
                  {{ vehicle.customer_name || `Customer #${vehicle.customer_id}` }}
                </RouterLink>
              </td>
              <td>{{ vehicle.fuel_type || '—' }}</td>
              <td>{{ vehicle.current_mileage?.toLocaleString() || '—' }}</td>
            </tr>
          </tbody>
        </table>
        <p v-if="!items.length" class="py-10 text-center text-ink-500">No vehicles found.</p>
      </div>
    </section>
  </div>
</template>
