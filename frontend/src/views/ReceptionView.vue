<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import PageHero from '@/components/ui/PageHero.vue'
import type { Customer, CustomerListResponse, Vehicle, WorkOrder } from '@/types/api'

const router = useRouter()
const step = ref(1)
const error = ref<string | null>(null)
const submitting = ref(false)
const created = ref<WorkOrder | null>(null)

const customerQuery = ref('')
const customers = ref<Customer[]>([])
const selectedCustomer = ref<Customer | null>(null)
const vehicles = ref<Vehicle[]>([])
const selectedVehicle = ref<Vehicle | null>(null)

const form = reactive({
  reported_issue: '',
  customer_description: '',
  customer_instructions: '',
  service_category: 'General service',
  odometer_in: '' as string | number,
  fuel_level: 'HALF',
  exterior_condition: '',
  damage_notes: '',
  belongings: '',
  priority: 'NORMAL',
  internal_notes: '',
})

const steps = [
  { id: 1, label: 'Customer' },
  { id: 2, label: 'Vehicle' },
  { id: 3, label: 'Condition' },
  { id: 4, label: 'Confirm' },
]

const canNext = computed(() => {
  if (step.value === 1) return Boolean(selectedCustomer.value)
  if (step.value === 2) return Boolean(selectedVehicle.value)
  if (step.value === 3) return form.reported_issue.trim().length >= 3
  return true
})

const fuelMarks = ['E', '1/4', '1/2', '3/4', 'F']
const fuelValues = ['EMPTY', 'QUARTER', 'HALF', 'THREE_QUARTERS', 'FULL']

async function searchCustomers() {
  const { data } = await http.get<CustomerListResponse>('/customers', {
    params: { page: 1, page_size: 8, search: customerQuery.value || undefined, active_only: true },
  })
  customers.value = data.items
}

async function loadVehicles(customerId: number) {
  const { data } = await http.get<Vehicle[]>(`/customers/${customerId}/vehicles`)
  vehicles.value = data
  selectedVehicle.value = data[0] || null
}

function selectCustomer(customer: Customer) {
  selectedCustomer.value = customer
  selectedVehicle.value = null
  void loadVehicles(customer.id)
}

function next() {
  if (!canNext.value) return
  step.value = Math.min(4, step.value + 1)
}

function back() {
  step.value = Math.max(1, step.value - 1)
}

async function submitReception() {
  if (!selectedCustomer.value || !selectedVehicle.value) return
  submitting.value = true
  error.value = null
  try {
    const { data } = await http.post<WorkOrder>('/reception', {
      customer_id: selectedCustomer.value.id,
      vehicle_id: selectedVehicle.value.id,
      reported_issue: form.reported_issue,
      customer_description: form.customer_description || null,
      customer_instructions: form.customer_instructions || null,
      service_category: form.service_category || null,
      odometer_in: form.odometer_in ? Number(form.odometer_in) : null,
      fuel_level: form.fuel_level,
      exterior_condition: form.exterior_condition || null,
      damage_notes: form.damage_notes || null,
      belongings: form.belongings || null,
      priority: form.priority,
      internal_notes: form.internal_notes || null,
    })
    created.value = data
    step.value = 5
  } catch (err) {
    error.value = getErrorMessage(err, 'Could not create job card')
  } finally {
    submitting.value = false
  }
}

let searchTimer: number | undefined
watch(customerQuery, () => {
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(() => void searchCustomers(), 220)
})

onMounted(() => void searchCustomers())
</script>

<template>
  <div class="space-y-6">
    <PageHero
      eyebrow="Gate intake"
      title="Vehicle reception"
      subtitle="A guided intake that captures the customer, vehicle condition and complaint — then opens a real job card."
    />

    <section v-if="step < 5" class="ab-panel overflow-hidden">
      <div class="border-b border-ink-900/6 bg-gradient-to-r from-ink-950 to-ink-800 px-5 py-4 text-white">
        <div class="flex flex-wrap gap-2">
          <button
            v-for="item in steps"
            :key="item.id"
            class="rounded-full px-3 py-1.5 text-xs font-extrabold uppercase tracking-[0.12em] transition"
            :class="step === item.id ? 'bg-signal text-white' : step > item.id ? 'bg-white/15 text-white' : 'bg-white/5 text-white/45'"
            type="button"
            @click="step = item.id <= step ? item.id : step"
          >
            {{ item.id }}. {{ item.label }}
          </button>
        </div>
      </div>

      <div class="p-5 sm:p-6">
        <p v-if="error" class="mb-4 rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>

        <div v-if="step === 1" class="ab-fade-up space-y-4">
          <div>
            <label class="ab-label">Find customer</label>
            <input v-model="customerQuery" class="ab-input" placeholder="Name or phone…" type="search" />
          </div>
          <div class="grid gap-3 sm:grid-cols-2">
            <button
              v-for="customer in customers"
              :key="customer.id"
              class="rounded-2xl border p-4 text-left transition"
              :class="selectedCustomer?.id === customer.id ? 'border-signal bg-orange-50 shadow-sm' : 'border-ink-900/8 bg-white hover:border-ink-900/20'"
              type="button"
              @click="selectCustomer(customer)"
            >
              <p class="font-display text-lg font-bold text-ink-950">{{ customer.full_name }}</p>
              <p class="mt-1 text-sm text-ink-500">{{ customer.phone }} · {{ customer.city || 'No city' }}</p>
              <p class="mt-2 text-xs font-bold uppercase tracking-[0.12em] text-ink-500">{{ customer.vehicle_count }} vehicles</p>
            </button>
          </div>
          <p v-if="!customers.length" class="text-sm text-ink-500">No matches. Create the customer first, then return here.</p>
        </div>

        <div v-else-if="step === 2" class="ab-fade-up space-y-4">
          <div class="rounded-2xl bg-ink-950 px-4 py-3 text-white">
            <p class="text-xs uppercase tracking-[0.16em] text-white/40">Customer</p>
            <p class="font-display text-xl font-bold">{{ selectedCustomer?.full_name }}</p>
          </div>
          <div class="grid gap-3 sm:grid-cols-2">
            <button
              v-for="vehicle in vehicles"
              :key="vehicle.id"
              class="rounded-2xl border p-4 text-left transition"
              :class="selectedVehicle?.id === vehicle.id ? 'border-signal bg-orange-50' : 'border-ink-900/8 bg-white hover:border-ink-900/20'"
              type="button"
              @click="selectedVehicle = vehicle"
            >
              <p class="font-display text-xl font-bold tracking-wide text-ink-950">{{ vehicle.registration_number }}</p>
              <p class="mt-1 text-sm text-ink-500">{{ vehicle.make }} {{ vehicle.model }} · {{ vehicle.year || 'Year n/a' }}</p>
              <p class="mt-2 text-xs text-ink-500">Mileage {{ vehicle.current_mileage?.toLocaleString() || '—' }}</p>
            </button>
          </div>
          <p v-if="!vehicles.length" class="text-sm text-ink-500">This customer has no vehicles yet. Register one from their profile.</p>
        </div>

        <div v-else-if="step === 3" class="ab-fade-up grid gap-4 lg:grid-cols-2">
          <div class="space-y-3">
            <div>
              <label class="ab-label">Reported issue</label>
              <textarea v-model="form.reported_issue" class="ab-input min-h-24" required placeholder="What brought them in?" />
            </div>
            <div>
              <label class="ab-label">Customer description</label>
              <textarea v-model="form.customer_description" class="ab-input min-h-24" placeholder="Their words…" />
            </div>
            <div>
              <label class="ab-label">Instructions</label>
              <input v-model="form.customer_instructions" class="ab-input" placeholder="Call before any extra work" />
            </div>
          </div>
          <div class="space-y-3">
            <div class="grid grid-cols-2 gap-3">
              <div>
                <label class="ab-label">Odometer in</label>
                <input v-model="form.odometer_in" class="ab-input" type="number" min="0" />
              </div>
              <div>
                <label class="ab-label">Priority</label>
                <select v-model="form.priority" class="ab-input">
                  <option value="LOW">Low</option>
                  <option value="NORMAL">Normal</option>
                  <option value="HIGH">High</option>
                  <option value="URGENT">Urgent</option>
                </select>
              </div>
            </div>
            <div>
              <label class="ab-label">Fuel level</label>
              <div class="mt-2 grid grid-cols-5 gap-2">
                <button
                  v-for="(mark, idx) in fuelMarks"
                  :key="mark"
                  class="rounded-xl border px-2 py-3 text-center text-sm font-bold transition"
                  :class="form.fuel_level === fuelValues[idx] ? 'border-signal bg-orange-50 text-signal-dark' : 'border-ink-900/10 bg-white text-ink-500'"
                  type="button"
                  @click="form.fuel_level = fuelValues[idx]"
                >
                  {{ mark }}
                </button>
              </div>
            </div>
            <div>
              <label class="ab-label">Service category</label>
              <select v-model="form.service_category" class="ab-input">
                <option>General service</option>
                <option>Brakes</option>
                <option>Engine</option>
                <option>Electrical</option>
                <option>Body / paint</option>
                <option>Diagnostics</option>
              </select>
            </div>
            <div>
              <label class="ab-label">Visible condition / damage</label>
              <textarea v-model="form.damage_notes" class="ab-input min-h-20" placeholder="Scratches, dents, missing trim…" />
            </div>
            <div>
              <label class="ab-label">Belongings handed over</label>
              <input v-model="form.belongings" class="ab-input" placeholder="Spare key, mats, documents…" />
            </div>
          </div>
        </div>

        <div v-else-if="step === 4" class="ab-fade-up space-y-4">
          <div class="grid gap-4 lg:grid-cols-3">
            <div class="rounded-2xl bg-ink-950 p-4 text-white lg:col-span-1">
              <p class="text-xs uppercase tracking-[0.16em] text-white/40">Ready to open</p>
              <p class="font-display mt-2 text-2xl font-bold">{{ selectedVehicle?.registration_number }}</p>
              <p class="mt-1 text-white/65">{{ selectedCustomer?.full_name }}</p>
              <p class="mt-4 text-sm text-white/55">{{ selectedVehicle?.make }} {{ selectedVehicle?.model }}</p>
            </div>
            <div class="rounded-2xl border border-ink-900/8 bg-white p-4 lg:col-span-2">
              <p class="text-xs font-extrabold uppercase tracking-[0.14em] text-ink-500">Complaint</p>
              <p class="mt-2 text-lg font-semibold text-ink-950">{{ form.reported_issue }}</p>
              <div class="mt-4 grid gap-3 sm:grid-cols-3 text-sm">
                <div>
                  <p class="text-ink-500">Priority</p>
                  <p class="font-bold">{{ form.priority }}</p>
                </div>
                <div>
                  <p class="text-ink-500">Fuel</p>
                  <p class="font-bold">{{ form.fuel_level.replaceAll('_', ' ') }}</p>
                </div>
                <div>
                  <p class="text-ink-500">Odometer</p>
                  <p class="font-bold">{{ form.odometer_in || '—' }}</p>
                </div>
              </div>
            </div>
          </div>
          <div>
            <label class="ab-label">Internal notes</label>
            <textarea v-model="form.internal_notes" class="ab-input min-h-20" placeholder="Advisor-only notes" />
          </div>
        </div>

        <div class="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-ink-900/6 pt-4">
          <button class="ab-btn ab-btn-ghost" type="button" :disabled="step === 1" @click="back">Back</button>
          <button
            v-if="step < 4"
            class="ab-btn ab-btn-primary"
            type="button"
            :disabled="!canNext"
            @click="next"
          >
            Continue
          </button>
          <button
            v-else
            class="ab-btn ab-btn-primary"
            type="button"
            :disabled="submitting"
            @click="submitReception"
          >
            {{ submitting ? 'Opening job card…' : 'Create job card' }}
          </button>
        </div>
      </div>
    </section>

    <section v-else class="ab-panel ab-fade-up overflow-hidden">
      <div class="bg-gradient-to-br from-ink-950 via-ink-900 to-ink-800 px-6 py-10 text-white">
        <p class="text-xs font-extrabold uppercase tracking-[0.22em] text-aqua">Reception complete</p>
        <h2 class="font-display mt-3 text-4xl font-extrabold tracking-tight sm:text-5xl">{{ created?.job_card_number }}</h2>
        <p class="mt-3 max-w-xl text-white/65">
          {{ created?.vehicle_registration }} is now on the floor as {{ created?.status.replaceAll('_', ' ').toLowerCase() }}.
        </p>
        <div class="mt-8 flex flex-wrap gap-3">
          <button class="ab-btn ab-btn-primary" type="button" @click="router.push({ name: 'job-detail', params: { id: created?.id } })">
            Open job card
          </button>
          <button class="ab-btn ab-btn-ghost !border-white/15 !bg-white/10 !text-white" type="button" @click="router.push({ name: 'workshop' })">
            Workshop board
          </button>
          <button
            class="ab-btn ab-btn-ghost !border-white/15 !bg-transparent !text-white"
            type="button"
            @click="created = null; step = 1; form.reported_issue = ''; selectedCustomer = null; selectedVehicle = null"
          >
            New reception
          </button>
        </div>
      </div>
    </section>
  </div>
</template>
