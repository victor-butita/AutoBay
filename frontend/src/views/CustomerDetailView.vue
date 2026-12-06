<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import type { Customer, Vehicle } from '@/types/api'

const route = useRoute()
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
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to register vehicle')
  }
}

onMounted(() => {
  void load()
})
</script>

<template>
  <div class="space-y-5">
    <RouterLink class="text-sm font-medium text-accent-500 hover:text-accent-600" :to="{ name: 'customers' }">
      ← Back to customers
    </RouterLink>

    <p v-if="loading" class="text-slate-500">Loading…</p>
    <p v-else-if="error && !customer" class="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{{ error }}</p>

    <template v-else-if="customer">
      <section class="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <p class="text-sm uppercase tracking-[0.2em] text-slate-500">Customer</p>
        <h2 class="mt-1 text-3xl font-semibold text-navy-900">{{ customer.full_name }}</h2>
        <div class="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <p class="text-xs uppercase tracking-wide text-slate-500">Phone</p>
            <p class="font-medium">{{ customer.phone }}</p>
          </div>
          <div>
            <p class="text-xs uppercase tracking-wide text-slate-500">Email</p>
            <p class="font-medium">{{ customer.email || '—' }}</p>
          </div>
          <div>
            <p class="text-xs uppercase tracking-wide text-slate-500">City</p>
            <p class="font-medium">{{ customer.city || '—' }}</p>
          </div>
          <div>
            <p class="text-xs uppercase tracking-wide text-slate-500">Segment</p>
            <p class="font-medium capitalize">{{ customer.segment || 'retail' }}</p>
          </div>
        </div>
        <p v-if="customer.notes" class="mt-4 rounded-lg bg-surface-50 px-3 py-2 text-sm text-ink-700">{{ customer.notes }}</p>
      </section>

      <section class="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div class="flex items-center justify-between gap-3">
          <h3 class="text-lg font-semibold text-navy-900">Vehicles</h3>
          <button
            class="rounded-lg bg-navy-900 px-3 py-2 text-sm font-semibold text-white hover:bg-navy-800"
            type="button"
            @click="showVehicleForm = !showVehicleForm"
          >
            {{ showVehicleForm ? 'Close' : 'Add vehicle' }}
          </button>
        </div>

        <p v-if="error" class="mt-3 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{{ error }}</p>

        <form v-if="showVehicleForm" class="mt-4 grid gap-3 md:grid-cols-2" @submit.prevent="addVehicle">
          <input v-model="vehicleForm.registration_number" class="rounded-lg border border-slate-300 px-3 py-2" placeholder="Registration e.g. KDA 123A" required />
          <input v-model="vehicleForm.make" class="rounded-lg border border-slate-300 px-3 py-2" placeholder="Make" required />
          <input v-model="vehicleForm.model" class="rounded-lg border border-slate-300 px-3 py-2" placeholder="Model" required />
          <input v-model="vehicleForm.year" class="rounded-lg border border-slate-300 px-3 py-2" type="number" placeholder="Year" />
          <input v-model="vehicleForm.colour" class="rounded-lg border border-slate-300 px-3 py-2" placeholder="Colour" />
          <input v-model="vehicleForm.current_mileage" class="rounded-lg border border-slate-300 px-3 py-2" type="number" placeholder="Mileage" />
          <select v-model="vehicleForm.fuel_type" class="rounded-lg border border-slate-300 px-3 py-2">
            <option>Petrol</option>
            <option>Diesel</option>
            <option>Hybrid</option>
            <option>Electric</option>
          </select>
          <button class="rounded-lg bg-accent-500 px-4 py-2.5 font-semibold text-white hover:bg-accent-600" type="submit">
            Save vehicle
          </button>
        </form>

        <div class="mt-4 overflow-x-auto">
          <table class="min-w-full text-left text-sm">
            <thead class="border-b border-slate-200 text-slate-500">
              <tr>
                <th class="px-2 py-2 font-medium">Plate</th>
                <th class="px-2 py-2 font-medium">Vehicle</th>
                <th class="px-2 py-2 font-medium">Year</th>
                <th class="px-2 py-2 font-medium">Mileage</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="vehicle in vehicles" :key="vehicle.id" class="border-b border-slate-100">
                <td class="px-2 py-3 font-medium text-navy-900">{{ vehicle.registration_number }}</td>
                <td class="px-2 py-3">{{ vehicle.make }} {{ vehicle.model }}</td>
                <td class="px-2 py-3">{{ vehicle.year || '—' }}</td>
                <td class="px-2 py-3">{{ vehicle.current_mileage?.toLocaleString() || '—' }}</td>
              </tr>
            </tbody>
          </table>
          <p v-if="!vehicles.length" class="py-6 text-center text-slate-500">No vehicles registered yet.</p>
        </div>
      </section>
    </template>
  </div>
</template>
