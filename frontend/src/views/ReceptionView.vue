<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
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
  { id: 1, label: 'Customer & vehicle' },
  { id: 2, label: 'Issue description' },
  { id: 3, label: 'Inspection intake' },
  { id: 4, label: 'Job card summary' },
]

const canNext = computed(() => {
  if (step.value === 1) return Boolean(selectedCustomer.value && selectedVehicle.value)
  if (step.value === 2) return form.reported_issue.trim().length >= 3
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
  <div class="space-y-5">
    <div>
      <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#1a3a1f]">Vehicle reception</p>
      <h1 class="font-display mt-1 text-3xl font-semibold text-black sm:text-4xl">Register incoming vehicle</h1>
    </div>

    <section v-if="step < 5" class="ab-panel grid overflow-hidden lg:grid-cols-[280px_1fr]">
      <aside class="relative overflow-hidden bg-black px-5 py-6 text-white">
        <div class="absolute inset-0 bg-[radial-gradient(circle_at_30%_20%,rgba(212,175,55,0.35),transparent_45%),linear-gradient(180deg,#1a3a1f_0%,#0a0a0a_70%)]" />
        <div class="relative">
          <p class="text-xs font-semibold uppercase tracking-[0.18em] text-[#d4af37]">Intake steps</p>
          <ol class="mt-6 space-y-3">
            <li
              v-for="item in steps"
              :key="item.id"
              class="rounded-2xl border px-3 py-3 transition"
              :class="
                step === item.id
                  ? 'border-[#d4af37] bg-[#d4af37] text-black'
                  : step > item.id
                    ? 'border-[#2d5a34] bg-[#1a3a1f] text-[#d4e5d7]'
                    : 'border-white/10 bg-white/5 text-white/55'
              "
            >
              <p class="text-[0.65rem] font-bold uppercase tracking-[0.14em] opacity-70">Step {{ item.id }}</p>
              <p class="mt-1 font-semibold">{{ item.label }}</p>
            </li>
          </ol>
        </div>
      </aside>

      <div class="p-5 sm:p-6">
        <p v-if="error" class="mb-4 rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">{{ error }}</p>

        <div v-if="step === 1" class="space-y-5">
          <div>
            <label class="ab-label">Find customer</label>
            <div class="flex flex-col gap-2 sm:flex-row">
              <input v-model="customerQuery" class="ab-input" placeholder="Name or phone…" type="search" />
              <RouterLink class="ab-btn ab-btn-forest whitespace-nowrap" :to="{ name: 'customers' }">Search / New</RouterLink>
            </div>
          </div>

          <div class="grid gap-3 sm:grid-cols-2">
            <button
              v-for="customer in customers"
              :key="customer.id"
              class="rounded-2xl border p-4 text-left transition"
              :class="selectedCustomer?.id === customer.id ? 'border-[#d4af37] bg-[#fbf8ef]' : 'border-[#e7ebe6] bg-white hover:border-[#d4af37]/60'"
              type="button"
              @click="selectCustomer(customer)"
            >
              <p class="font-display text-lg font-semibold text-black">{{ customer.full_name }}</p>
              <p class="mt-1 text-sm text-neutral-500">{{ customer.phone }} · {{ customer.city || 'No city' }}</p>
            </button>
          </div>

          <div v-if="selectedCustomer">
            <p class="ab-label">Select vehicle</p>
            <div class="grid gap-3 sm:grid-cols-2">
              <button
                v-for="vehicle in vehicles"
                :key="vehicle.id"
                class="rounded-2xl border p-4 text-left transition"
                :class="selectedVehicle?.id === vehicle.id ? 'border-[#d4af37] bg-[#fbf8ef]' : 'border-[#e7ebe6] bg-white hover:border-[#d4af37]/60'"
                type="button"
                @click="selectedVehicle = vehicle"
              >
                <p class="font-display text-xl font-semibold tracking-wide text-black">{{ vehicle.registration_number }}</p>
                <p class="mt-1 text-sm text-neutral-500">{{ vehicle.make }} {{ vehicle.model }}</p>
              </button>
            </div>
            <p v-if="!vehicles.length" class="mt-2 text-sm text-neutral-500">No vehicles on this customer yet.</p>
          </div>
        </div>

        <div v-else-if="step === 2" class="space-y-4">
          <div class="rounded-2xl border border-[#d4af37]/40 bg-[#fbf8ef] px-4 py-3">
            <p class="text-sm text-neutral-500">Vehicle</p>
            <p class="font-display text-xl font-semibold text-black">
              {{ selectedVehicle?.registration_number }} · {{ selectedVehicle?.make }} {{ selectedVehicle?.model }}
            </p>
          </div>
          <div>
            <label class="ab-label">Reported issue</label>
            <textarea v-model="form.reported_issue" class="ab-input min-h-28" placeholder="What brought them in?" />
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
            <label class="ab-label">Additional notes</label>
            <textarea v-model="form.customer_description" class="ab-input min-h-24" placeholder="Customer description / extra context" />
          </div>
        </div>

        <div v-else-if="step === 3" class="grid gap-4 lg:grid-cols-2">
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
                  :class="form.fuel_level === fuelValues[idx] ? 'border-[#d4af37] bg-[#fbf8ef] text-[#b8942b]' : 'border-[#e7ebe6] bg-white text-neutral-500'"
                  type="button"
                  @click="form.fuel_level = fuelValues[idx]"
                >
                  {{ mark }}
                </button>
              </div>
            </div>
            <div>
              <label class="ab-label">Customer instructions</label>
              <input v-model="form.customer_instructions" class="ab-input" placeholder="Call before extra work" />
            </div>
          </div>
          <div class="space-y-3">
            <div>
              <label class="ab-label">Damage / exterior notes</label>
              <textarea v-model="form.damage_notes" class="ab-input min-h-24" placeholder="Scratches, dents…" />
            </div>
            <div>
              <label class="ab-label">Belongings handed over</label>
              <input v-model="form.belongings" class="ab-input" placeholder="Spare key, mats…" />
            </div>
            <div class="rounded-2xl border border-dashed border-[#d4af37]/50 bg-[#fbf8ef] px-4 py-6 text-center">
              <p class="font-semibold text-black">Inspection photos</p>
              <p class="mt-1 text-sm text-neutral-500">Upload support lands with attachments module next.</p>
            </div>
          </div>
        </div>

        <div v-else-if="step === 4" class="space-y-4">
          <div class="grid gap-4 lg:grid-cols-3">
            <div class="rounded-2xl bg-[#1a3a1f] p-4 text-white">
              <p class="text-xs uppercase tracking-[0.14em] text-[#d4af37]">Ready to open</p>
              <p class="font-display mt-2 text-2xl font-semibold">{{ selectedVehicle?.registration_number }}</p>
              <p class="mt-1 text-white/70">{{ selectedCustomer?.full_name }}</p>
            </div>
            <div class="rounded-2xl border border-[#e7ebe6] bg-white p-4 lg:col-span-2">
              <p class="text-xs font-bold uppercase tracking-[0.12em] text-neutral-500">Complaint</p>
              <p class="mt-2 text-lg font-semibold text-black">{{ form.reported_issue }}</p>
              <div class="mt-4 grid gap-3 text-sm sm:grid-cols-3">
                <div>
                  <p class="text-neutral-500">Priority</p>
                  <p class="font-bold">{{ form.priority }}</p>
                </div>
                <div>
                  <p class="text-neutral-500">Fuel</p>
                  <p class="font-bold">{{ form.fuel_level.replaceAll('_', ' ') }}</p>
                </div>
                <div>
                  <p class="text-neutral-500">Category</p>
                  <p class="font-bold">{{ form.service_category }}</p>
                </div>
              </div>
            </div>
          </div>
          <div>
            <label class="ab-label">Internal notes</label>
            <textarea v-model="form.internal_notes" class="ab-input min-h-20" />
          </div>
        </div>

        <div class="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-[#e7ebe6] pt-4">
          <button class="ab-btn ab-btn-ghost" type="button" :disabled="step === 1" @click="back">Cancel / Back</button>
          <button v-if="step < 4" class="ab-btn ab-btn-primary" type="button" :disabled="!canNext" @click="next">
            Continue
          </button>
          <button v-else class="ab-btn ab-btn-forest" type="button" :disabled="submitting" @click="submitReception">
            {{ submitting ? 'Creating…' : 'Create job card' }}
          </button>
        </div>
      </div>
    </section>

    <section v-else class="ab-panel overflow-hidden">
      <div class="bg-[linear-gradient(135deg,#1a3a1f_0%,#0a0a0a_60%)] px-6 py-10 text-white">
        <p class="text-xs font-semibold uppercase tracking-[0.18em] text-[#d4af37]">Reception complete</p>
        <h2 class="font-display mt-3 text-4xl font-semibold tracking-tight sm:text-5xl">{{ created?.job_card_number }}</h2>
        <p class="mt-3 max-w-xl text-white/70">
          {{ created?.vehicle_registration }} is now on the floor as {{ created?.status.replaceAll('_', ' ').toLowerCase() }}.
        </p>
        <div class="mt-8 flex flex-wrap gap-3">
          <button class="ab-btn ab-btn-primary" type="button" @click="router.push({ name: 'job-detail', params: { id: created?.id } })">
            Open job card
          </button>
          <button class="ab-btn ab-btn-ghost !border-white/20 !bg-white/5 !text-white" type="button" @click="router.push({ name: 'workshop' })">
            Workshop board
          </button>
        </div>
      </div>
    </section>
  </div>
</template>
