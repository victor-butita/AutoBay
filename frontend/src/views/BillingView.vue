<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import PageHero from '@/components/ui/PageHero.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import type { WorkOrder } from '@/types/api'

interface Invoice {
  id: number
  invoice_number: string
  work_order_id: number
  status: string
  currency: string
  total: string | number
  amount_paid: string | number
  balance_due: string | number
  job_card_number?: string | null
  customer_name?: string | null
  customer_phone?: string | null
  vehicle_registration?: string | null
  payments?: Array<{
    id: number
    method: string
    status: string
    amount: string | number
    provider_receipt?: string | null
  }>
}

interface RevenueReport {
  currency: string
  invoice_count: number
  invoiced_total: string | number
  collected_total: string | number
  outstanding_total: string | number
  paid_invoice_count: number
}

const invoices = ref<Invoice[]>([])
const jobs = ref<WorkOrder[]>([])
const report = ref<RevenueReport | null>(null)
const loading = ref(true)
const error = ref<string | null>(null)
const showCreate = ref(false)
const payInvoice = ref<Invoice | null>(null)

const createForm = reactive({
  work_order_id: '' as string | number,
})
const cashForm = reactive({ amount: '', method: 'CASH', reference: '' })
const stkForm = reactive({ phone: '', amount: '' })

const payableJobs = computed(() =>
  jobs.value.filter((j) => ['APPROVED', 'IN_PROGRESS', 'QUALITY_CHECK', 'COMPLETED', 'READY_FOR_COLLECTION', 'COLLECTED'].includes(j.status)),
)

function money(v: string | number) {
  return Number(v || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

async function load() {
  loading.value = true
  error.value = null
  try {
    const [inv, jobRes, rev] = await Promise.all([
      http.get<{ items: Invoice[] }>('/invoices'),
      http.get<{ items: WorkOrder[] }>('/work-orders', { params: { page_size: 100 } }),
      http.get<RevenueReport>('/reports/revenue'),
    ])
    invoices.value = inv.data.items
    jobs.value = jobRes.data.items
    report.value = rev.data
    if (payableJobs.value.length && !createForm.work_order_id) {
      createForm.work_order_id = payableJobs.value[0].id
    }
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load billing')
  } finally {
    loading.value = false
  }
}

async function createInvoice() {
  error.value = null
  try {
    await http.post('/invoices', { work_order_id: Number(createForm.work_order_id) })
    showCreate.value = false
    await load()
  } catch (err) {
    error.value = getErrorMessage(err, 'Invoice create failed — need an approved quotation')
  }
}

async function takeCash() {
  if (!payInvoice.value) return
  error.value = null
  try {
    await http.post(`/invoices/${payInvoice.value.id}/payments/cash`, {
      amount: Number(cashForm.amount || payInvoice.value.balance_due),
      method: cashForm.method,
      reference: cashForm.reference || null,
    })
    payInvoice.value = null
    await load()
  } catch (err) {
    error.value = getErrorMessage(err, 'Cash payment failed')
  }
}

async function startStk() {
  if (!payInvoice.value) return
  error.value = null
  try {
    const { data } = await http.post(`/invoices/${payInvoice.value.id}/payments/mpesa/stk`, {
      phone: stkForm.phone || payInvoice.value.customer_phone,
      amount: Number(stkForm.amount || payInvoice.value.balance_due),
    })
    // Mock/sandbox: STK initiate is not payment. Simulate verified callback.
    await http.post(`/payments/${data.id}/mpesa/simulate`, { success: true })
    payInvoice.value = null
    await load()
  } catch (err) {
    error.value = getErrorMessage(err, 'M-Pesa STK failed')
  }
}

function openPay(inv: Invoice) {
  payInvoice.value = inv
  cashForm.amount = String(inv.balance_due)
  stkForm.amount = String(inv.balance_due)
  stkForm.phone = inv.customer_phone || ''
}

onMounted(() => void load())
</script>

<template>
  <div class="space-y-6">
    <PageHero eyebrow="POS & finance" title="Billing" subtitle="Invoice approved work and collect verified payments.">
      <template #actions>
        <button class="ab-btn ab-btn-primary" type="button" @click="showCreate = !showCreate">New invoice</button>
      </template>
    </PageHero>

    <section v-if="report" class="grid gap-3 sm:grid-cols-3">
      <article class="ab-panel p-4">
        <p class="text-xs uppercase tracking-wide text-black/45">Invoiced</p>
        <p class="font-display mt-2 text-2xl font-semibold">KES {{ money(report.invoiced_total) }}</p>
      </article>
      <article class="ab-panel p-4">
        <p class="text-xs uppercase tracking-wide text-black/45">Collected</p>
        <p class="font-display mt-2 text-2xl font-semibold">KES {{ money(report.collected_total) }}</p>
      </article>
      <article class="ab-panel p-4">
        <p class="text-xs uppercase tracking-wide text-black/45">Outstanding</p>
        <p class="font-display mt-2 text-2xl font-semibold">KES {{ money(report.outstanding_total) }}</p>
      </article>
    </section>

    <p v-if="error" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>

    <form v-if="showCreate" class="ab-panel flex flex-wrap items-end gap-3 p-5" @submit.prevent="createInvoice">
      <div class="min-w-[240px] flex-1">
        <label class="ab-label">Job card (uses approved quotation)</label>
        <select v-model="createForm.work_order_id" class="ab-input" required>
          <option v-for="job in payableJobs" :key="job.id" :value="job.id">
            {{ job.job_card_number }} · {{ job.vehicle_registration }} · {{ job.status }}
          </option>
        </select>
      </div>
      <button class="ab-btn ab-btn-primary" type="submit">Create invoice</button>
    </form>

    <section v-if="payInvoice" class="ab-panel space-y-4 p-5">
      <div class="flex items-start justify-between gap-3">
        <div>
          <h2 class="font-display text-xl font-semibold">Pay {{ payInvoice.invoice_number }}</h2>
          <p class="text-sm text-black/55">Balance KES {{ money(payInvoice.balance_due) }}</p>
        </div>
        <button class="ab-btn ab-btn-ghost" type="button" @click="payInvoice = null">Close</button>
      </div>
      <div class="grid gap-4 lg:grid-cols-2">
        <div class="space-y-3 rounded-2xl border border-[#e8dfc4] p-4">
          <p class="font-semibold">Cash / bank / card</p>
          <select v-model="cashForm.method" class="ab-input">
            <option value="CASH">Cash</option>
            <option value="BANK_TRANSFER">Bank transfer</option>
            <option value="CARD">Card</option>
          </select>
          <input v-model="cashForm.amount" class="ab-input" type="number" min="0.01" step="0.01" />
          <input v-model="cashForm.reference" class="ab-input" placeholder="Reference (optional)" />
          <button class="ab-btn ab-btn-primary" type="button" @click="takeCash">Record payment</button>
        </div>
        <div class="space-y-3 rounded-2xl border border-[#e8dfc4] p-4">
          <p class="font-semibold">M-Pesa STK Push</p>
          <p class="text-xs text-black/45">Initiate ≠ paid. Verification happens on callback (simulated locally).</p>
          <input v-model="stkForm.phone" class="ab-input" placeholder="2547…" />
          <input v-model="stkForm.amount" class="ab-input" type="number" min="0.01" step="0.01" />
          <button class="ab-btn ab-btn-primary" type="button" @click="startStk">Send STK & verify</button>
        </div>
      </div>
    </section>

    <p v-if="loading" class="text-sm text-black/50">Loading…</p>
    <section v-else class="space-y-3">
      <article v-for="inv in invoices" :key="inv.id" class="ab-panel p-5">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p class="font-semibold text-black">{{ inv.invoice_number }} · {{ inv.job_card_number }}</p>
            <p class="mt-1 text-sm text-black/55">{{ inv.customer_name }} · {{ inv.vehicle_registration }}</p>
            <p class="mt-2 text-sm">Total {{ money(inv.total) }} · Paid {{ money(inv.amount_paid) }} · Due {{ money(inv.balance_due) }}</p>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            <StatusBadge :status="inv.status" />
            <button
              v-if="Number(inv.balance_due) > 0"
              class="ab-btn ab-btn-primary"
              type="button"
              @click="openPay(inv)"
            >
              Collect
            </button>
          </div>
        </div>
      </article>
      <p v-if="!invoices.length" class="ab-panel py-10 text-center text-black/45">No invoices yet.</p>
    </section>
  </div>
</template>
