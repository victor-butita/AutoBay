<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import { useToast } from '@/composables/useToast'
import PageHero from '@/components/ui/PageHero.vue'
import type { Customer, Vehicle } from '@/types/api'

const route = useRoute()
const toast = useToast()
const customer = ref<Customer | null>(null)
const vehicles = ref<Vehicle[]>([])
const error = ref<string | null>(null)
const loading = ref(true)
const showVehicleForm = ref(false)

const vehicleForm = reactive({
  registration_number: '',
  make: '',
  model: '',
  year: '' as string | number,
  colour: '',
  fuel_type: 'Petrol',
  current_mileage: '' as string | number,
})

async function load() {
  loading.value = true
  error.value = null
  const id = Number(route.params.id)
  try {
    const [customerRes, vehiclesRes] = await Promise.all([
      http.get<Customer>(`/customers/${id}`),
      http.get<Vehicle[]>(`/customers/${id}/vehicles`),
    ])
    customer.value = customerRes.data
    vehicles.value = vehiclesRes.data
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load customer')
  } finally {
    loading.value = false
  }
}

async function addVehicle() {
  if (!customer.value) return
  error.value = null
  try {
    await http.post('/vehicles', {
      customer_id: customer.value.id,
      registration_number: vehicleForm.registration_number,
      make: vehicleForm.make,
      model: vehicleForm.model,
      year: vehicleForm.year ? Number(vehicleForm.year) : null,
      colour: vehicleForm.colour || null,
      fuel_type: vehicleForm.fuel_type || null,
      current_mileage: vehicleForm.current_mileage ? Number(vehicleForm.current_mileage) : null,
    })
    showVehicleForm.value = false
    Object.assign(vehicleForm, {
      registration_number: '',
      make: '',
      model: '',
      year: '',
      colour: '',
      fuel_type: 'Petrol',
      current_mileage: '',
    })
    await load()
    toast.success('Vehicle registered')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to register vehicle')
    toast.error(error.value)
  }
}

onMounted(() => void load())
</script>

<template>
  <div class="space-y-6">
    <RouterLink class="text-sm font-bold text-signal hover:text-signal-dark" :to="{ name: 'customers' }">
      ← Customers
    </RouterLink>

    <p v-if="loading" class="text-ink-500">Loading…</p>
    <p v-else-if="error && !customer" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>

    <template v-else-if="customer">
      <PageHero
        eyebrow="Customer profile"
        :title="customer.full_name"
        :subtitle="`${customer.phone}${customer.city ? ' · ' + customer.city : ''}`"
      >
        <template #actions>
          <RouterLink class="ab-btn ab-btn-primary" :to="{ name: 'reception' }">Start reception</RouterLink>
        </template>
      </PageHero>

      <section class="grid gap-4 lg:grid-cols-3">
        <article class="ab-panel p-5 lg:col-span-1">
          <p class="text-xs font-extrabold uppercase tracking-[0.14em] text-ink-500">Contact</p>
          <dl class="mt-4 space-y-3 text-sm">
            <div>
              <dt class="text-ink-500">Email</dt>
              <dd class="font-semibold">{{ customer.email || '—' }}</dd>
            </div>
            <div>
              <dt class="text-ink-500">Segment</dt>
              <dd class="font-semibold capitalize">{{ customer.segment || 'retail' }}</dd>
            </div>
            <div>
              <dt class="text-ink-500">Notes</dt>
              <dd class="font-medium text-ink-700">{{ customer.notes || 'No notes yet.' }}</dd>
            </div>
          </dl>
        </article>

        <article class="ab-panel p-5 lg:col-span-2">
          <div class="flex items-center justify-between gap-3">
            <h2 class="font-display text-2xl font-bold">Vehicles</h2>
            <button class="ab-btn ab-btn-primary" type="button" @click="showVehicleForm = !showVehicleForm">
              {{ showVehicleForm ? 'Close' : 'Add vehicle' }}
            </button>
          </div>

          <p v-if="error" class="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>

          <form v-if="showVehicleForm" class="mt-4 grid gap-3 md:grid-cols-2" @submit.prevent="addVehicle">
            <input v-model="vehicleForm.registration_number" class="ab-input" placeholder="Registration" required />
            <input v-model="vehicleForm.make" class="ab-input" placeholder="Make" required />
            <input v-model="vehicleForm.model" class="ab-input" placeholder="Model" required />
            <input v-model="vehicleForm.year" class="ab-input" type="number" placeholder="Year" />
            <input v-model="vehicleForm.colour" class="ab-input" placeholder="Colour" />
            <input v-model="vehicleForm.current_mileage" class="ab-input" type="number" placeholder="Mileage" />
            <select v-model="vehicleForm.fuel_type" class="ab-input">
              <option>Petrol</option>
              <option>Diesel</option>
              <option>Hybrid</option>
              <option>Electric</option>
            </select>
            <button class="ab-btn ab-btn-primary" type="submit">Save vehicle</button>
          </form>

          <div class="ab-table-wrap mt-4">
            <table class="ab-table">
              <thead>
                <tr>
                  <th>Plate</th>
                  <th>Vehicle</th>
                  <th>Year</th>
                  <th>Mileage</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="vehicle in vehicles" :key="vehicle.id">
                  <td class="font-display font-bold tracking-wide">{{ vehicle.registration_number }}</td>
                  <td>{{ vehicle.make }} {{ vehicle.model }}</td>
                  <td>{{ vehicle.year || '—' }}</td>
                  <td>{{ vehicle.current_mileage?.toLocaleString() || '—' }}</td>
                </tr>
              </tbody>
            </table>
            <p v-if="!vehicles.length" class="py-8 text-center text-ink-500">No vehicles yet.</p>
          </div>
        </article>
      </section>
    </template>
  </div>
</template>
