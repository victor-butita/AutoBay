<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import { useToast } from '@/composables/useToast'
import OrderTracker from '@/components/OrderTracker.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import type { Part, PartReservation, Quotation, WorkOrder } from '@/types/api'

const route = useRoute()
const router = useRouter()
const toast = useToast()
const job = ref<WorkOrder | null>(null)
const quotations = ref<Quotation[]>([])
const reservations = ref<PartReservation[]>([])
const partsCatalog = ref<Part[]>([])
const loading = ref(true)
const error = ref<string | null>(null)
const saving = ref(false)
const nextStatus = ref('')
const reason = ref('')
const showQuoteForm = ref(false)
const shortfallHint = ref<{ part: Part; needed: number; available: number; short: number } | null>(null)
const reserveForm = reactive({ part_id: '' as string | number, quantity: '1' })

const notes = reactive({
  inspection_summary: '',
  diagnosis_notes: '',
  internal_notes: '',
})

const quoteForm = reactive({
  customer_message: '',
  discount_amount: '0',
  items: [
    { line_type: 'LABOUR', description: '', quantity: '1', unit_price: '', tax_rate: '16' },
  ],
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

function money(value: string | number) {
  return Number(value || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

const selectedReservePart = computed(() =>
  partsCatalog.value.find((p) => p.id === Number(reserveForm.part_id)) || null,
)

const reserveShortfall = computed(() => {
  const part = selectedReservePart.value
  if (!part) return null
  const needed = Number(reserveForm.quantity || 0)
  const available = Number(part.qty_available || 0)
  if (needed <= 0 || needed <= available) return null
  return { part, needed, available, short: needed - available }
})

function orderShortfall(part: Part, shortQty: number) {
  if (!job.value) return
  const qty = Math.max(1, Math.ceil(shortQty))
  void router.push({
    name: 'procurement',
    query: {
      job: String(job.value.id),
      job_card: job.value.job_card_number,
      lines: `${part.id}:${qty}`,
    },
  })
}

function orderAllJobShortfalls() {
  if (!job.value) return
  const lines: string[] = []
  if (reserveShortfall.value) {
    lines.push(`${reserveShortfall.value.part.id}:${Math.ceil(reserveShortfall.value.short)}`)
  }
  for (const row of reservations.value) {
    const part = partsCatalog.value.find((p) => p.id === row.part_id)
    if (!part) continue
    if (part.is_low_stock || Number(part.qty_available) <= 0) {
      const qty = Math.max(1, Number(part.min_level) || 1)
      lines.push(`${part.id}:${qty}`)
    }
  }
  const unique = [...new Set(lines)]
  if (!unique.length && shortfallHint.value) {
    unique.push(`${shortfallHint.value.part.id}:${Math.ceil(shortfallHint.value.short)}`)
  }
  if (!unique.length) {
    error.value = 'No short parts to order for this job'
    return
  }
  void router.push({
    name: 'procurement',
    query: {
      job: String(job.value.id),
      job_card: job.value.job_card_number,
      lines: unique.join(','),
    },
  })
}

async function load() {
  loading.value = true
  error.value = null
  try {
    const [{ data: jobData }, { data: quoteData }, { data: partsData }, { data: catalogData }] = await Promise.all([
      http.get<WorkOrder>(`/work-orders/${route.params.id}`),
      http.get<{ items: Quotation[] }>(`/work-orders/${route.params.id}/quotations`),
      http.get<{ items: PartReservation[] }>(`/work-orders/${route.params.id}/parts`),
      http.get<{ items: Part[] }>('/parts', { params: { page_size: 100 } }),
    ])
    job.value = jobData
    quotations.value = quoteData.items
    reservations.value = partsData.items
    partsCatalog.value = catalogData.items
    if (partsCatalog.value.length && !reserveForm.part_id) reserveForm.part_id = partsCatalog.value[0].id
    notes.inspection_summary = jobData.inspection_summary || ''
    notes.diagnosis_notes = jobData.diagnosis_notes || ''
    notes.internal_notes = jobData.internal_notes || ''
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
    toast.success('Notes saved')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to save notes')
    toast.error(error.value)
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
    nextStatus.value = nextOptions.value[0] || ''
    toast.success(`Status updated to ${data.status.replaceAll('_', ' ').toLowerCase()}`)
  } catch (err) {
    error.value = getErrorMessage(err, 'Status update failed')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

function addQuoteLine() {
  quoteForm.items.push({
    line_type: 'PART',
    description: '',
    quantity: '1',
    unit_price: '',
    tax_rate: '16',
  })
}

async function createQuotation() {
  if (!job.value) return
  saving.value = true
  error.value = null
  try {
    await http.post(`/work-orders/${job.value.id}/quotations`, {
      customer_message: quoteForm.customer_message || null,
      discount_amount: Number(quoteForm.discount_amount || 0),
      items: quoteForm.items.map((item, index) => ({
        line_type: item.line_type,
        description: item.description,
        quantity: Number(item.quantity || 1),
        unit_price: Number(item.unit_price || 0),
        tax_rate: Number(item.tax_rate || 16),
        sort_order: index,
      })),
    })
    showQuoteForm.value = false
    quoteForm.customer_message = ''
    quoteForm.discount_amount = '0'
    quoteForm.items = [
      { line_type: 'LABOUR', description: '', quantity: '1', unit_price: '', tax_rate: '16' },
    ]
    await load()
    toast.success('Quotation created')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to create quotation')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

async function sendQuotation(id: number) {
  saving.value = true
  error.value = null
  try {
    await http.post(`/quotations/${id}/send`)
    await load()
    toast.success('Quotation sent')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to send quotation')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

async function decideQuotation(id: number, decision: 'APPROVED' | 'REJECTED') {
  saving.value = true
  error.value = null
  try {
    await http.post(`/quotations/${id}/decide`, { decision })
    await load()
    toast.success(decision === 'APPROVED' ? 'Quotation approved' : 'Quotation rejected')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to record decision')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

async function reservePart() {
  if (!job.value) return
  saving.value = true
  error.value = null
  shortfallHint.value = null
  const needed = Number(reserveForm.quantity || 1)
  const part = selectedReservePart.value
  if (part && needed > Number(part.qty_available)) {
    shortfallHint.value = {
      part,
      needed,
      available: Number(part.qty_available),
      short: needed - Number(part.qty_available),
    }
    error.value = `Only ${part.qty_available} available for ${part.sku}. Order the shortfall or reserve less.`
    saving.value = false
    return
  }
  try {
    await http.post(`/work-orders/${job.value.id}/parts/reserve`, {
      part_id: Number(reserveForm.part_id),
      quantity: needed,
    })
    reserveForm.quantity = '1'
    await load()
    toast.success('Part reserved')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to reserve part')
    toast.error(error.value)
    if (part && /available/i.test(error.value)) {
      shortfallHint.value = {
        part,
        needed,
        available: Number(part.qty_available),
        short: Math.max(1, needed - Number(part.qty_available)),
      }
    }
  } finally {
    saving.value = false
  }
}

async function issueReservation(id: number) {
  saving.value = true
  error.value = null
  try {
    await http.post(`/part-reservations/${id}/issue`, {})
    await load()
    toast.success('Part issued')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to issue part')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

async function releaseReservation(id: number) {
  saving.value = true
  error.value = null
  try {
    await http.post(`/part-reservations/${id}/release`)
    await load()
    toast.success('Reservation released')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to release reservation')
    toast.error(error.value)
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
      <section class="ab-fade-up overflow-hidden rounded-[1.5rem] border border-[#e8dfc4] bg-[#faf7f0]">
        <div class="relative px-6 py-8">
          <div class="relative flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <div>
              <p class="text-xs font-semibold uppercase tracking-[0.18em] text-[#b8962d]">Job card</p>
              <h1 class="font-display mt-2 text-4xl font-semibold tracking-tight text-black sm:text-5xl">{{ job.job_card_number }}</h1>
              <p class="mt-3 text-lg text-black/60">
                <span class="font-display font-bold tracking-wide text-black">{{ job.vehicle_registration }}</span>
                · {{ job.vehicle_label }} · {{ job.customer_name }}
              </p>
            </div>
            <div class="text-right">
              <StatusBadge :status="job.status" />
              <p v-if="job.tracking" class="mt-2 text-sm font-semibold text-[#b8962d]">
                {{ job.tracking.current_stage_label }} · {{ job.tracking.percent_complete }}%
              </p>
            </div>
          </div>
        </div>
      </section>

      <OrderTracker v-if="job.tracking" :tracking="job.tracking" />

      <p v-if="error" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>

      <section class="grid gap-4 xl:grid-cols-[1.2fr_0.8fr]">
        <div class="space-y-4">
          <article class="ab-panel p-5">
            <p class="text-xs font-extrabold uppercase tracking-[0.14em] text-ink-500">Reported issue</p>
            <p class="mt-2 text-xl font-semibold text-ink-950">{{ job.reported_issue }}</p>
            <p v-if="job.customer_description" class="mt-3 text-ink-500">{{ job.customer_description }}</p>
          </article>

          <article class="ab-panel p-5">
            <div class="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 class="font-display text-xl font-bold text-black">Quotations</h2>
                <p class="text-sm text-black/50">Estimates stay separate from invoices.</p>
              </div>
              <button class="ab-btn ab-btn-primary" type="button" @click="showQuoteForm = !showQuoteForm">
                {{ showQuoteForm ? 'Close' : 'New quotation' }}
              </button>
            </div>

            <form v-if="showQuoteForm" class="mt-4 space-y-3 border-t border-[#e8dfc4] pt-4" @submit.prevent="createQuotation">
              <div>
                <label class="ab-label">Message to customer</label>
                <textarea v-model="quoteForm.customer_message" class="ab-input min-h-16" placeholder="Optional note on the estimate" />
              </div>
              <div v-for="(item, index) in quoteForm.items" :key="index" class="grid gap-2 rounded-xl border border-[#e8dfc4] bg-[#faf7f0] p-3 md:grid-cols-12">
                <select v-model="item.line_type" class="ab-input md:col-span-2">
                  <option value="LABOUR">Labour</option>
                  <option value="PART">Part</option>
                  <option value="OTHER">Other</option>
                </select>
                <input v-model="item.description" class="ab-input md:col-span-5" placeholder="Description" required />
                <input v-model="item.quantity" class="ab-input md:col-span-1" type="number" min="0.01" step="0.01" required />
                <input v-model="item.unit_price" class="ab-input md:col-span-2" type="number" min="0" step="0.01" placeholder="Unit KES" required />
                <input v-model="item.tax_rate" class="ab-input md:col-span-2" type="number" min="0" step="0.01" placeholder="VAT %" />
              </div>
              <div class="flex flex-wrap items-end gap-3">
                <div class="w-40">
                  <label class="ab-label">Discount (KES)</label>
                  <input v-model="quoteForm.discount_amount" class="ab-input" type="number" min="0" step="0.01" />
                </div>
                <button class="ab-btn ab-btn-ghost" type="button" @click="addQuoteLine">Add line</button>
                <button class="ab-btn ab-btn-primary" type="submit" :disabled="saving">Save draft</button>
              </div>
            </form>

            <div class="mt-4 space-y-3">
              <article
                v-for="quote in quotations"
                :key="quote.id"
                class="rounded-2xl border border-[#e8dfc4] p-4"
              >
                <div class="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p class="font-semibold text-black">{{ quote.quotation_number }} · v{{ quote.version }}</p>
                    <p class="text-sm text-black/50">{{ quote.currency }} {{ money(quote.total) }}</p>
                  </div>
                  <StatusBadge :status="quote.status" />
                </div>
                <ul class="mt-3 space-y-1 text-sm text-black/70">
                  <li v-for="item in quote.items" :key="item.id">
                    {{ item.description }} — {{ money(item.line_total) }}
                  </li>
                </ul>
                <div class="mt-4 flex flex-wrap gap-2">
                  <button
                    v-if="quote.status === 'DRAFT'"
                    class="ab-btn ab-btn-primary"
                    type="button"
                    :disabled="saving"
                    @click="sendQuotation(quote.id)"
                  >
                    Send for approval
                  </button>
                  <template v-if="quote.status === 'AWAITING_APPROVAL' || quote.status === 'SENT'">
                    <button class="ab-btn ab-btn-primary" type="button" :disabled="saving" @click="decideQuotation(quote.id, 'APPROVED')">
                      Mark approved
                    </button>
                    <button class="ab-btn ab-btn-ghost" type="button" :disabled="saving" @click="decideQuotation(quote.id, 'REJECTED')">
                      Mark rejected
                    </button>
                  </template>
                </div>
              </article>
              <p v-if="!quotations.length" class="py-6 text-center text-sm text-black/45">No quotations yet.</p>
            </div>
          </article>

          <article class="ab-panel p-5">
            <div class="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 class="font-display text-xl font-bold text-black">Parts for this job</h2>
                <p class="text-sm text-black/50">Reserve from stock, then issue to the bay. Short stock opens a PO.</p>
              </div>
              <button
                v-if="job.status === 'AWAITING_PARTS' || shortfallHint || reserveShortfall"
                class="ab-btn ab-btn-ghost !px-3 !py-2"
                type="button"
                @click="orderAllJobShortfalls"
              >
                Order short parts
              </button>
            </div>
            <form class="mt-4 grid gap-2 sm:grid-cols-[1fr_100px_auto]" @submit.prevent="reservePart">
              <select v-model="reserveForm.part_id" class="ab-input" required>
                <option v-for="part in partsCatalog" :key="part.id" :value="part.id">
                  {{ part.sku }} — {{ part.name }} (avail {{ part.qty_available }})
                </option>
              </select>
              <input v-model="reserveForm.quantity" class="ab-input" type="number" min="0.01" step="0.01" required />
              <button class="ab-btn ab-btn-primary" type="submit" :disabled="saving">Reserve</button>
            </form>
            <p v-if="reserveShortfall" class="mt-2 rounded-xl bg-amber-50 px-3 py-2 text-sm text-amber-900">
              Need {{ reserveShortfall.needed }}, only {{ reserveShortfall.available }} on hand
              (short {{ reserveShortfall.short }}).
              <button
                class="ml-2 font-bold text-[#8a6d1d] underline"
                type="button"
                @click="orderShortfall(reserveShortfall.part, reserveShortfall.short)"
              >
                Create PO for shortfall
              </button>
            </p>
            <p v-else-if="shortfallHint" class="mt-2 rounded-xl bg-amber-50 px-3 py-2 text-sm text-amber-900">
              Short {{ shortfallHint.short }} of {{ shortfallHint.part.sku }}.
              <button
                class="ml-2 font-bold text-[#8a6d1d] underline"
                type="button"
                @click="orderShortfall(shortfallHint.part, shortfallHint.short)"
              >
                Create PO for shortfall
              </button>
            </p>
            <div class="mt-4 space-y-2">
              <div
                v-for="row in reservations"
                :key="row.id"
                class="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#e8dfc4] px-3 py-3"
              >
                <div>
                  <p class="font-semibold text-black">{{ row.part_sku }} · {{ row.part_name }}</p>
                  <p class="text-sm text-black/50">Reserved {{ row.quantity }} · issued {{ row.qty_issued }}</p>
                </div>
                <div class="flex flex-wrap items-center gap-2">
                  <StatusBadge :status="row.status" />
                  <button
                    v-if="row.status === 'RESERVED' || row.status === 'PARTIAL'"
                    class="ab-btn ab-btn-primary !px-3 !py-1.5"
                    type="button"
                    :disabled="saving"
                    @click="issueReservation(row.id)"
                  >
                    Issue
                  </button>
                  <button
                    v-if="row.status === 'RESERVED' || row.status === 'PARTIAL'"
                    class="ab-btn ab-btn-ghost !px-3 !py-1.5"
                    type="button"
                    :disabled="saving"
                    @click="releaseReservation(row.id)"
                  >
                    Release
                  </button>
                </div>
              </div>
              <p v-if="!reservations.length" class="py-4 text-center text-sm text-black/45">No parts reserved yet.</p>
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
              <button class="ab-btn ab-btn-primary" type="button" :disabled="saving" @click="saveNotes">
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
            <h2 class="font-display text-xl font-bold">Status history</h2>
            <ol class="mt-4 space-y-3">
              <li
                v-for="item in job.status_history || []"
                :key="item.id"
                class="rounded-xl border border-[#e8dfc4] bg-white px-3 py-3"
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
