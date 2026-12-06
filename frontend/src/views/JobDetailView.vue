<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import type { WorkOrder } from '@/types/api'

const route = useRoute()
const job = ref<WorkOrder | null>(null)
const loading = ref(true)
const error = ref<string | null>(null)
const saving = ref(false)
const nextStatus = ref('')
const reason = ref('')

const notes = reactive({
  inspection_summary: '',
  diagnosis_notes: '',
  internal_notes: '',
})

const nextOptions = computed(() => {
  const map: Record<string, string[]> = {
    RECEIVED: ['INSPECTION_PENDING', 'ON_HOLD', 'CANCELLED'],
    INSPECTION_PENDING: ['DIAGNOSIS_IN_PROGRESS', 'ON_HOLD', 'CANCELLED'],
    DIAGNOSIS_IN_PROGRESS: ['AWAITING_CUSTOMER_APPROVAL', 'APPROVED', 'ON_HOLD', 'CANCELLED'],
    AWAITING_CUSTOMER_APPROVAL: ['APPROVED', 'REJECTED', 'ON_HOLD', 'CANCELLED'],
    APPROVED: ['AWAITING_PARTS', 'IN_PROGRESS', 'ON_HOLD', 'CANCELLED'],
    AWAITING_PARTS: ['IN_PROGRESS', 'ON_HOLD', 'CANCELLED'],
    IN_PROGRESS: ['QUALITY_CHECK', 'AWAITING_CUSTOMER_APPROVAL', 'AWAITING_PARTS', 'ON_HOLD', 'CANCELLED'],
    QUALITY_CHECK: ['COMPLETED', 'IN_PROGRESS', 'ON_HOLD'],
    COMPLETED: ['READY_FOR_COLLECTION', 'IN_PROGRESS'],
    READY_FOR_COLLECTION: ['COLLECTED', 'ON_HOLD'],
    ON_HOLD: ['INSPECTION_PENDING', 'DIAGNOSIS_IN_PROGRESS', 'IN_PROGRESS', 'CANCELLED'],
    REJECTED: ['AWAITING_CUSTOMER_APPROVAL', 'CANCELLED'],
  }
  return map[job.value?.status || ''] || []
})

async function load() {
  loading.value = true
  error.value = null
  try {
    const { data } = await http.get<WorkOrder>(`/work-orders/${route.params.id}`)
    job.value = data
    notes.inspection_summary = data.inspection_summary || ''
    notes.diagnosis_notes = data.diagnosis_notes || ''
    notes.internal_notes = data.internal_notes || ''
    nextStatus.value = nextOptions.value[0] || ''
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load job card')
  } finally {
    loading.value = false
  }
}

async function saveNotes() {
  if (!job.value) return
  saving.value = true
  error.value = null
  try {
    const { data } = await http.patch<WorkOrder>(`/work-orders/${job.value.id}`, notes)
    job.value = data
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to save notes')
  } finally {
    saving.value = false
  }
}

async function moveStatus() {
  if (!job.value || !nextStatus.value) return
  saving.value = true
  error.value = null
  try {
    const { data } = await http.patch<WorkOrder>(`/work-orders/${job.value.id}/status`, {
      status: nextStatus.value,
      reason: reason.value || null,
    })
    job.value = data
    reason.value = ''
    nextStatus.value = (nextOptions.value[0] || '')
  } catch (err) {
    error.value = getErrorMessage(err, 'Status update failed')
  } finally {
    saving.value = false
  }
}

watch(nextOptions, (options) => {
  if (!options.includes(nextStatus.value)) {
    nextStatus.value = options[0] || ''
  }
})

onMounted(() => void load())
</script>

<template>
  <div class="space-y-6">
    <RouterLink class="text-sm font-bold text-signal hover:text-signal-dark" :to="{ name: 'jobs' }">← All job cards</RouterLink>

    <p v-if="loading" class="text-ink-500">Loading job card…</p>
    <p v-else-if="error && !job" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>

    <template v-else-if="job">
      <section class="ab-fade-up overflow-hidden rounded-[1.75rem] bg-ink-950 text-white shadow-xl shadow-ink-950/20">
        <div class="relative px-6 py-8">
          <div class="pointer-events-none absolute -right-10 -top-10 h-40 w-40 rounded-full bg-[#c6a338]/15 blur-3xl" />
          <div class="relative flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <div>
              <p class="text-xs font-extrabold uppercase tracking-[0.22em] text-white/40">Job card</p>
              <h1 class="font-display mt-2 text-4xl font-extrabold tracking-tight sm:text-5xl">{{ job.job_card_number }}</h1>
              <p class="mt-3 text-lg text-white/70">
                <span class="font-display font-bold tracking-wide text-white">{{ job.vehicle_registration }}</span>
                · {{ job.vehicle_label }} · {{ job.customer_name }}
              </p>
            </div>
            <StatusBadge :status="job.status" />
          </div>
        </div>
      </section>

      <p v-if="error" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>

      <section class="grid gap-4 xl:grid-cols-[1.2fr_0.8fr]">
        <div class="space-y-4">
          <article class="ab-panel p-5">
            <p class="text-xs font-extrabold uppercase tracking-[0.14em] text-ink-500">Reported issue</p>
            <p class="mt-2 text-xl font-semibold text-ink-950">{{ job.reported_issue }}</p>
            <p v-if="job.customer_description" class="mt-3 text-ink-500">{{ job.customer_description }}</p>
            <div class="mt-5 grid gap-3 sm:grid-cols-3 text-sm">
              <div>
                <p class="text-ink-500">Priority</p>
                <p class="font-bold">{{ job.priority }}</p>
              </div>
              <div>
                <p class="text-ink-500">Fuel in</p>
                <p class="font-bold">{{ job.fuel_level?.replaceAll('_', ' ') || '—' }}</p>
              </div>
              <div>
                <p class="text-ink-500">Odometer in</p>
                <p class="font-bold">{{ job.odometer_in?.toLocaleString() || '—' }}</p>
              </div>
            </div>
          </article>

          <article class="ab-panel p-5">
            <h2 class="font-display text-xl font-bold">Inspection & diagnosis</h2>
            <div class="mt-4 space-y-3">
              <div>
                <label class="ab-label">Inspection summary</label>
                <textarea v-model="notes.inspection_summary" class="ab-input min-h-24" />
              </div>
              <div>
                <label class="ab-label">Diagnosis notes</label>
                <textarea v-model="notes.diagnosis_notes" class="ab-input min-h-24" />
              </div>
              <div>
                <label class="ab-label">Internal notes</label>
                <textarea v-model="notes.internal_notes" class="ab-input min-h-20" />
              </div>
              <button class="ab-btn ab-btn-dark" type="button" :disabled="saving" @click="saveNotes">
                {{ saving ? 'Saving…' : 'Save notes' }}
              </button>
            </div>
          </article>
        </div>

        <div class="space-y-4">
          <article class="ab-panel p-5">
            <h2 class="font-display text-xl font-bold">Advance status</h2>
            <div v-if="nextOptions.length" class="mt-4 space-y-3">
              <div>
                <label class="ab-label">Next status</label>
                <select v-model="nextStatus" class="ab-input">
                  <option v-for="status in nextOptions" :key="status" :value="status">
                    {{ status.replaceAll('_', ' ') }}
                  </option>
                </select>
              </div>
              <div>
                <label class="ab-label">Reason / note</label>
                <input v-model="reason" class="ab-input" placeholder="Optional" />
              </div>
              <button class="ab-btn ab-btn-primary w-full" type="button" :disabled="saving" @click="moveStatus">
                Update status
              </button>
            </div>
            <p v-else class="mt-3 text-sm text-ink-500">No further transitions from this state.</p>
          </article>

          <article class="ab-panel p-5">
            <h2 class="font-display text-xl font-bold">Condition at intake</h2>
            <div class="mt-3 space-y-3 text-sm">
              <div>
                <p class="text-ink-500">Damage / exterior</p>
                <p class="font-medium text-ink-900">{{ job.damage_notes || job.exterior_condition || '—' }}</p>
              </div>
              <div>
                <p class="text-ink-500">Belongings</p>
                <p class="font-medium text-ink-900">{{ job.belongings || '—' }}</p>
              </div>
              <div>
                <p class="text-ink-500">Customer phone</p>
                <p class="font-medium text-ink-900">{{ job.customer_phone || '—' }}</p>
              </div>
            </div>
          </article>

          <article class="ab-panel p-5">
            <h2 class="font-display text-xl font-bold">Status history</h2>
            <ol class="mt-4 space-y-3">
              <li
                v-for="item in job.status_history || []"
                :key="item.id"
                class="rounded-xl border border-ink-900/6 bg-white/70 px-3 py-3"
              >
                <div class="flex items-center justify-between gap-2">
                  <StatusBadge :status="item.to_status" />
                  <span class="text-xs text-ink-500">{{ new Date(item.created_at).toLocaleString() }}</span>
                </div>
                <p v-if="item.reason" class="mt-2 text-sm text-ink-500">{{ item.reason }}</p>
              </li>
            </ol>
          </article>
        </div>
      </section>
    </template>
  </div>
</template>
