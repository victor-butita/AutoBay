<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import ListLifecycleBar from '@/components/ui/ListLifecycleBar.vue'
import PageHero from '@/components/ui/PageHero.vue'
import { useLifecycleActions } from '@/composables/useLifecycleActions'
import { useListSelection } from '@/composables/useListSelection'
import type { Vehicle, VehicleListResponse } from '@/types/api'

const items = ref<Vehicle[]>([])
const total = ref(0)
const search = ref('')
const loading = ref(false)
const error = ref<string | null>(null)

const { selected, selectedCount, allSelected, isSelected, toggle, toggleAll, clear } = useListSelection(items)
const {
  visibility,
  busy,
  archiveSelected,
  unarchiveSelected,
  deleteSelected,
} = useLifecycleActions({
  resourceLabel: 'vehicle',
  archivePath: '/vehicles/bulk-archive',
  unarchivePath: '/vehicles/bulk-unarchive',
  deletePath: '/vehicles/bulk-delete',
  onDone: async () => {
    clear()
    await loadVehicles()
  },
  errorRef: error,
})

async function loadVehicles() {
  loading.value = true
  error.value = null
  try {
    const { data } = await http.get<VehicleListResponse>('/vehicles', {
      params: {
        page: 1,
        page_size: 50,
        search: search.value || undefined,
        visibility: visibility.value,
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
  searchTimer = window.setTimeout(() => void loadVehicles(), 250)
})
watch(visibility, () => void loadVehicles())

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
      <div class="space-y-3">
        <input v-model="search" class="ab-input" type="search" placeholder="Search plate, make, model or VIN…" />
        <ListLifecycleBar
          v-model:visibility="visibility"
          :selected-count="selectedCount"
          :archiving="busy"
          @archive="archiveSelected(selected)"
          @unarchive="unarchiveSelected(selected)"
          @remove="deleteSelected(selected)"
        />
      </div>
      <p v-if="error" class="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>
      <p v-if="loading" class="mt-4 text-sm text-ink-500">Loading…</p>
      <div v-else class="mt-4 space-y-3 md:hidden">
        <article v-for="vehicle in items" :key="`m-${vehicle.id}`" class="rounded-2xl border border-[#e8dfc4] bg-white p-3">
          <div class="flex items-start gap-3">
            <input class="mt-1" type="checkbox" :checked="isSelected(vehicle.id)" @change="toggle(vehicle.id)" />
            <div class="min-w-0 flex-1">
              <p class="font-display text-base font-bold tracking-wide text-ink-950">{{ vehicle.registration_number }}</p>
              <p class="mt-0.5 text-sm text-black/65">
                {{ vehicle.make }} {{ vehicle.model }}
                <span v-if="vehicle.year">({{ vehicle.year }})</span>
              </p>
              <RouterLink
                class="mt-1 inline-block text-sm font-semibold text-signal"
                :to="{ name: 'customer-detail', params: { id: vehicle.customer_id } }"
              >
                {{ vehicle.customer_name || `Customer #${vehicle.customer_id}` }}
              </RouterLink>
              <p class="mt-1 text-xs text-black/45">
                {{ vehicle.fuel_type || 'Fuel —' }} · {{ vehicle.current_mileage?.toLocaleString() || '—' }} km
              </p>
              <span
                class="mt-2 inline-flex rounded-full px-2 py-0.5 text-[0.65rem] font-bold uppercase tracking-wide"
                :class="vehicle.is_active ? 'bg-[#1a3a1f]/10 text-[#1a3a1f]' : 'bg-black/10 text-black/45'"
              >
                {{ vehicle.is_active ? 'Active' : 'Archived' }}
              </span>
            </div>
          </div>
        </article>
        <p v-if="!items.length" class="py-10 text-center text-ink-500">No vehicles found.</p>
      </div>
      <div v-if="!loading" class="ab-table-wrap mt-4 hidden md:block">
        <table class="ab-table">
          <thead>
            <tr>
              <th class="w-10">
                <input type="checkbox" :checked="allSelected" @change="toggleAll()" />
              </th>
              <th>Plate</th>
              <th>Vehicle</th>
              <th>Owner</th>
              <th>Fuel</th>
              <th>Mileage</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="vehicle in items" :key="vehicle.id">
              <td>
                <input type="checkbox" :checked="isSelected(vehicle.id)" @change="toggle(vehicle.id)" />
              </td>
              <td class="font-display text-base font-bold tracking-wide text-ink-950">{{ vehicle.registration_number }}</td>
              <td>
                {{ vehicle.make }} {{ vehicle.model }}
                <span v-if="vehicle.year" class="text-ink-500">({{ vehicle.year }})</span>
              </td>
              <td>
                <RouterLink
                  class="font-semibold text-signal hover:text-signal-dark"
                  :to="{ name: 'customer-detail', params: { id: vehicle.customer_id } }"
                >
                  {{ vehicle.customer_name || `Customer #${vehicle.customer_id}` }}
                </RouterLink>
              </td>
              <td>{{ vehicle.fuel_type || '—' }}</td>
              <td>{{ vehicle.current_mileage?.toLocaleString() || '—' }}</td>
              <td>
                <span
                  class="rounded-full px-2 py-0.5 text-[0.65rem] font-bold uppercase tracking-wide"
                  :class="vehicle.is_active ? 'bg-[#1a3a1f]/10 text-[#1a3a1f]' : 'bg-black/10 text-black/45'"
                >
                  {{ vehicle.is_active ? 'Active' : 'Archived' }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
        <p v-if="!items.length" class="py-10 text-center text-ink-500">No vehicles found.</p>
      </div>
    </section>
  </div>
</template>
