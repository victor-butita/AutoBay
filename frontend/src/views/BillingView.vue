<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import { useToast } from '@/composables/useToast'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import {
  downloadReceiptHtml,
  downloadReceiptPdf,
  printReceiptHtml,
  type ReceiptPayload,
} from '@/lib/posReceipt'

interface PosLine {
  key: string
  quotation_item_id?: number | null
  line_type: string
  description: string
  quantity: number
  unit_price: number
  tax_rate: number
}

interface Invoice {
  id: number
  invoice_number: string
  work_order_id: number
  status: string
  currency: string
  subtotal: string | number
  tax_amount: string | number
  discount_amount: string | number
  total: string | number
  amount_paid: string | number
  balance_due: string | number
  job_card_number?: string | null
  customer_name?: string | null
  customer_phone?: string | null
  vehicle_registration?: string | null
  issued_at?: string
  paid_at?: string | null
  items?: Array<{
    id: number
    line_type: string
    description: string
    quantity: string | number
    unit_price: string | number
    tax_rate: string | number
    line_total: string | number
    quotation_item_id?: number | null
  }>
  payments?: Array<{
    id: number
    method: string
    status: string
    amount: string | number
    provider_receipt?: string | null
    reference?: string | null
    phone?: string | null
    verified_at?: string | null
  }>
}

interface PosLookup {
  work_order_id: number
  job_card_number: string
  status: string
  customer_id: number
  customer_name: string
  customer_phone?: string | null
  vehicle_registration?: string | null
  vehicle_label?: string | null
  quotation_id?: number | null
  quotation_number?: string | null
  discount_amount: string | number
  lines: Array<{
    quotation_item_id?: number | null
    line_type: string
    description: string
    quantity: string | number
    unit_price: string | number
    tax_rate: string | number
    line_total: string | number
  }>
  open_invoice?: Invoice | null
  can_invoice: boolean
  message?: string | null
}

interface Payment {
  id: number
  invoice_id: number
  method: string
  status: string
  amount: string | number
  phone?: string | null
  provider_receipt?: string | null
  reference?: string | null
}

interface CashPaymentResult {
  payment: Payment
  invoice: Invoice
  amount_tendered?: string | number | null
  change_due: string | number
}

type TenderMethod = 'CASH' | 'MPESA' | 'CARD' | 'BANK_TRANSFER'
type Stage = 'idle' | 'cart' | 'pay' | 'mpesa_pending' | 'receipt'

const CASH_DENOMS = [200, 500, 1000, 2000, 5000]
const TENDERS: Array<{ id: TenderMethod; label: string; hint: string; tone: string }> = [
  { id: 'CASH', label: 'Cash', hint: 'Change calc', tone: 'cash' },
  { id: 'MPESA', label: 'M-Pesa', hint: 'STK push', tone: 'mpesa' },
  { id: 'CARD', label: 'Card', hint: 'Verified', tone: 'card' },
  { id: 'BANK_TRANSFER', label: 'Bank', hint: 'Transfer', tone: 'bank' },
]

const toast = useToast()
const search = ref('')
const searching = ref(false)
const busy = ref(false)
const error = ref<string | null>(null)
const stage = ref<Stage>('idle')
const openInvoices = ref<Invoice[]>([])
const flash = ref<string | null>(null)

const session = ref<PosLookup | null>(null)
const lines = ref<PosLine[]>([])
const discount = ref(0)
const invoice = ref<Invoice | null>(null)

const tenderMethod = ref<TenderMethod>('CASH')
const tendered = ref('')
const mpesaPhone = ref('')
const mpesaAmount = ref('')
const pendingPayment = ref<Payment | null>(null)
const lastChange = ref(0)
const lastTendered = ref<number | null>(null)
const receiptPayment = ref<Payment | null>(null)
const autoDownloadPdf = ref(true)

let pollTimer: ReturnType<typeof setInterval> | null = null
let lineSeq = 0

const subtotal = computed(() =>
  lines.value.reduce((sum, line) => sum + line.quantity * line.unit_price, 0),
)
const taxTotal = computed(() =>
  lines.value.reduce((sum, line) => {
    const base = line.quantity * line.unit_price
    return sum + (base * line.tax_rate) / 100
  }, 0),
)
const grandTotal = computed(() => Math.max(0, subtotal.value + taxTotal.value - (discount.value || 0)))
const balanceDue = computed(() => Number(invoice.value?.balance_due ?? grandTotal.value))
const tenderedNum = computed(() => Number(tendered.value || 0))
const changeDue = computed(() => {
  if (tenderMethod.value !== 'CASH') return 0
  return Math.max(0, tenderedNum.value - balanceDue.value)
})
const canChargeCash = computed(() => {
  if (!invoice.value || balanceDue.value <= 0) return false
  if (tenderMethod.value === 'CASH') return tenderedNum.value >= balanceDue.value
  return true
})
const stepIndex = computed(() => {
  if (stage.value === 'idle') return 0
  if (stage.value === 'cart') return 1
  if (stage.value === 'pay' || stage.value === 'mpesa_pending') return 2
  return 3
})
const cashShortcuts = computed(() => {
  const due = balanceDue.value
  const rounded = Math.ceil(due / 1000) * 1000 || 1000
  const set = new Set<number>([due, ...CASH_DENOMS.filter((d) => d >= due), rounded, due + 500, due + 1000])
  return [...set].filter((n) => n > 0).sort((a, b) => a - b).slice(0, 6)
})

function money(v: string | number) {
  return Number(v || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function round2(n: number) {
  return Math.round(n * 100) / 100
}

function lineTotal(line: PosLine) {
  const base = line.quantity * line.unit_price
  return round2(base + (base * line.tax_rate) / 100)
}

function stopPoll() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

function showFlash(message: string) {
  flash.value = message
  setTimeout(() => {
    if (flash.value === message) flash.value = null
  }, 2200)
}

function resetSale() {
  stopPoll()
  search.value = ''
  session.value = null
  lines.value = []
  discount.value = 0
  invoice.value = null
  tenderMethod.value = 'CASH'
  tendered.value = ''
  mpesaPhone.value = ''
  mpesaAmount.value = ''
  pendingPayment.value = null
  lastChange.value = 0
  lastTendered.value = null
  receiptPayment.value = null
  error.value = null
  stage.value = 'idle'
}

function applyLookup(data: PosLookup) {
  session.value = data
  discount.value = Number(data.discount_amount || 0)
  mpesaPhone.value = data.customer_phone || ''
  lines.value = data.lines.map((item) => ({
    key: `l-${++lineSeq}`,
    quotation_item_id: item.quotation_item_id,
    line_type: item.line_type || 'LABOUR',
    description: item.description,
    quantity: Number(item.quantity),
    unit_price: Number(item.unit_price),
    tax_rate: Number(item.tax_rate ?? 16),
  }))

  if (data.open_invoice) {
    invoice.value = data.open_invoice
    tendered.value = String(data.open_invoice.balance_due)
    mpesaAmount.value = String(data.open_invoice.balance_due)
    stage.value = Number(data.open_invoice.balance_due) > 0 ? 'pay' : 'receipt'
  } else {
    invoice.value = null
    tendered.value = ''
    mpesaAmount.value = ''
    stage.value = 'cart'
  }
}

async function loadOpenInvoices() {
  try {
    const { data } = await http.get<{ items: Invoice[] }>('/invoices', {
      params: { status: 'ISSUED,PARTIAL', page_size: 12 },
    })
    openInvoices.value = data.items
  } catch {
    openInvoices.value = []
  }
}

async function lookup(q?: string) {
  const query = (q ?? search.value).trim()
  if (query.length < 2) {
    error.value = 'Scan or type a job card / plate'
    return
  }
  searching.value = true
  error.value = null
  stopPoll()
  try {
    const { data } = await http.get<PosLookup>('/pos/lookup', { params: { q: query } })
    search.value = query
    applyLookup(data)
  } catch (err) {
    error.value = getErrorMessage(err, 'No matching job')
    stage.value = 'idle'
    session.value = null
  } finally {
    searching.value = false
  }
}

async function resumeInvoice(inv: Invoice) {
  search.value = inv.job_card_number || inv.invoice_number
  await lookup(inv.job_card_number || String(inv.work_order_id))
}

function addLine(type: string = 'LABOUR') {
  lines.value.push({
    key: `l-${++lineSeq}`,
    line_type: type,
    description: type === 'PART' ? 'Part' : type === 'LABOUR' ? 'Labour' : 'Item',
    quantity: 1,
    unit_price: 0,
    tax_rate: 16,
  })
}

function bumpQty(line: PosLine, delta: number) {
  const next = round2(Math.max(0.01, Number(line.quantity) + delta))
  line.quantity = next
}

function removeLine(key: string) {
  lines.value = lines.value.filter((l) => l.key !== key)
}

async function issueInvoice() {
  if (!session.value) return
  if (!lines.value.length || lines.value.some((l) => !l.description.trim())) {
    error.value = 'Every line needs a description'
    return
  }
  busy.value = true
  error.value = null
  try {
    const { data } = await http.post<Invoice>('/invoices', {
      work_order_id: session.value.work_order_id,
      quotation_id: session.value.quotation_id || null,
      discount_amount: discount.value || 0,
      items: lines.value.map((l, idx) => ({
        line_type: l.line_type,
        description: l.description.trim(),
        quantity: l.quantity,
        unit_price: l.unit_price,
        tax_rate: l.tax_rate,
        quotation_item_id: l.quotation_item_id || null,
        sort_order: idx,
      })),
    })
    invoice.value = data
    tendered.value = String(data.balance_due)
    mpesaAmount.value = String(data.balance_due)
    mpesaPhone.value = data.customer_phone || session.value.customer_phone || ''
    stage.value = 'pay'
    await loadOpenInvoices()
    toast.success(`Invoice ${data.invoice_number} issued`)
  } catch (err) {
    error.value = getErrorMessage(err, 'Could not issue invoice')
    toast.error(error.value)
  } finally {
    busy.value = false
  }
}

async function refreshInvoice() {
  if (!invoice.value) return
  const { data } = await http.get<Invoice>(`/invoices/${invoice.value.id}`)
  invoice.value = data
  if (Number(data.balance_due) <= 0) stage.value = 'receipt'
}

function setQuickTender(amount: number) {
  tendered.value = String(round2(amount))
}

function appendDigit(d: string) {
  if (d === 'C') {
    tendered.value = ''
    return
  }
  if (d === '⌫') {
    tendered.value = tendered.value.slice(0, -1)
    return
  }
  if (d === '.') {
    if (tendered.value.includes('.')) return
    tendered.value = tendered.value ? `${tendered.value}.` : '0.'
    return
  }
  const next = `${tendered.value}${d}`
  if (next.replace(/\D/g, '').length > 10) return
  tendered.value = next.replace(/^0+(?=\d)/, '')
}

function buildReceiptPayload(kind: 'invoice' | 'receipt'): ReceiptPayload | null {
  if (!session.value) return null
  const printLines =
    invoice.value?.items?.length
      ? invoice.value.items.map((item) => ({
          description: item.description,
          quantity: Number(item.quantity),
          unit_price: Number(item.unit_price),
          line_total: Number(item.line_total),
          line_type: item.line_type,
        }))
      : lines.value.map((line) => ({
          description: line.description,
          quantity: line.quantity,
          unit_price: line.unit_price,
          line_total: lineTotal(line),
          line_type: line.line_type,
        }))
  if (!printLines.length) return null

  const inv = invoice.value
  const total = Number(inv?.total ?? grandTotal.value)
  const paid = Number(inv?.amount_paid ?? (kind === 'receipt' ? total : 0))
  const balance = Number(inv?.balance_due ?? (kind === 'receipt' ? 0 : total))
  const payment = receiptPayment.value || inv?.payments?.find((p) => p.status === 'VERIFIED')

  return {
    kind,
    docNumber: inv?.invoice_number || 'DRAFT',
    jobCard: session.value.job_card_number,
    customerName: session.value.customer_name,
    customerPhone: session.value.customer_phone,
    vehicleRegistration: session.value.vehicle_registration,
    vehicleLabel: session.value.vehicle_label,
    issuedAt: inv?.issued_at || inv?.paid_at || null,
    lines: printLines,
    subtotal: Number(inv?.subtotal ?? subtotal.value),
    tax: Number(inv?.tax_amount ?? taxTotal.value),
    discount: Number(inv?.discount_amount ?? discount.value),
    total,
    paid,
    balance,
    paymentMethod: payment?.method || null,
    paymentRef: payment?.provider_receipt || payment?.reference || null,
    paymentPhone: payment?.phone || null,
    tendered: lastTendered.value,
    change: lastChange.value || null,
  }
}

function onPrint(kind: 'invoice' | 'receipt' = stage.value === 'receipt' ? 'receipt' : 'invoice') {
  const payload = buildReceiptPayload(kind)
  if (!payload) {
    error.value = 'Nothing to print'
    return
  }
  if (!printReceiptHtml(payload)) error.value = 'Allow pop-ups to print'
}

function onDownloadPdf(kind: 'invoice' | 'receipt' = stage.value === 'receipt' ? 'receipt' : 'invoice') {
  const payload = buildReceiptPayload(kind)
  if (!payload) {
    error.value = 'Nothing to download'
    return
  }
  downloadReceiptPdf(payload)
  showFlash('PDF downloaded')
}

function onDownloadHtml(kind: 'invoice' | 'receipt' = stage.value === 'receipt' ? 'receipt' : 'invoice') {
  const payload = buildReceiptPayload(kind)
  if (!payload) {
    error.value = 'Nothing to download'
    return
  }
  downloadReceiptHtml(payload)
  showFlash('HTML receipt downloaded')
}

function afterPaid() {
  stage.value = 'receipt'
  if (autoDownloadPdf.value) {
    setTimeout(() => onDownloadPdf('receipt'), 200)
  }
}

async function chargeCashOrCard() {
  if (!invoice.value || !canChargeCash.value) return
  busy.value = true
  error.value = null
  try {
    const amount = balanceDue.value
    const { data } = await http.post<CashPaymentResult>(`/invoices/${invoice.value.id}/payments/cash`, {
      amount,
      amount_tendered: tenderMethod.value === 'CASH' ? tenderedNum.value : amount,
      method: tenderMethod.value === 'MPESA' ? 'CASH' : tenderMethod.value,
      reference: tenderMethod.value === 'CASH' ? null : `POS-${Date.now()}`,
    })
    invoice.value = data.invoice
    lastChange.value = Number(data.change_due || 0)
    lastTendered.value = data.amount_tendered != null ? Number(data.amount_tendered) : null
    receiptPayment.value = data.payment
    await loadOpenInvoices()
    afterPaid()
    toast.success('Payment recorded')
  } catch (err) {
    error.value = getErrorMessage(err, 'Payment failed')
    toast.error(error.value)
  } finally {
    busy.value = false
  }
}

async function startMpesa() {
  if (!invoice.value) return
  const phone = mpesaPhone.value.trim()
  if (phone.length < 9) {
    error.value = 'Enter a valid M-Pesa phone'
    return
  }
  busy.value = true
  error.value = null
  try {
    const { data } = await http.post<Payment>(`/invoices/${invoice.value.id}/payments/mpesa/stk`, {
      phone,
      amount: Number(mpesaAmount.value || balanceDue.value),
    })
    pendingPayment.value = data
    stage.value = 'mpesa_pending'
    startPoll(data.id)
    toast.success('M-Pesa prompt sent — check your phone')
  } catch (err) {
    error.value = getErrorMessage(err, 'STK push failed')
    toast.error(error.value)
  } finally {
    busy.value = false
  }
}

function startPoll(paymentId: number) {
  stopPoll()
  pollTimer = setInterval(() => {
    void pollPayment(paymentId)
  }, 2000)
}

async function pollPayment(paymentId: number) {
  try {
    const { data } = await http.get<Payment>(`/payments/${paymentId}`)
    pendingPayment.value = data
    if (data.status === 'VERIFIED') {
      stopPoll()
      receiptPayment.value = data
      lastChange.value = 0
      lastTendered.value = null
      await refreshInvoice()
      await loadOpenInvoices()
      afterPaid()
      toast.success('M-Pesa payment confirmed')
    } else if (data.status === 'FAILED') {
      stopPoll()
      error.value = 'M-Pesa payment failed or was cancelled'
      toast.error(error.value)
      stage.value = 'pay'
    }
  } catch {
    /* keep polling */
  }
}

async function confirmSandboxCallback(success = true) {
  if (!pendingPayment.value) return
  busy.value = true
  error.value = null
  try {
    const { data } = await http.post<Payment>(`/payments/${pendingPayment.value.id}/mpesa/simulate`, {
      success,
    })
    pendingPayment.value = data
    if (data.status === 'VERIFIED') {
      stopPoll()
      receiptPayment.value = data
      await refreshInvoice()
      await loadOpenInvoices()
      afterPaid()
      toast.success('M-Pesa payment confirmed')
    } else {
      stopPoll()
      error.value = 'Customer cancelled on phone'
      toast.error(error.value)
      stage.value = 'pay'
    }
  } catch (err) {
    error.value = getErrorMessage(err, 'Could not confirm payment')
    toast.error(error.value)
  } finally {
    busy.value = false
  }
}

watch(tenderMethod, (method) => {
  if (method === 'CASH' && invoice.value) {
    tendered.value = tendered.value || String(invoice.value.balance_due)
  }
})

onMounted(() => {
  void loadOpenInvoices()
})

onBeforeUnmount(() => stopPoll())
</script>

<template>
  <div class="pos-register space-y-4">
    <header class="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
      <div>
        <p class="text-xs font-bold uppercase tracking-[0.18em] text-[#b8962d]">Counter</p>
        <h1 class="font-display text-2xl font-semibold tracking-tight text-black sm:text-3xl">POS</h1>
        <div class="mt-3 flex gap-1.5 overflow-x-auto text-[0.65rem] font-semibold sm:flex-wrap sm:gap-2 sm:text-xs">
          <span
            v-for="(label, idx) in ['Lookup', 'Cart', 'Tender', 'Done']"
            :key="label"
            class="shrink-0 rounded-full px-2.5 py-1 sm:px-3"
            :class="stepIndex >= idx ? 'bg-[#d4af37] text-black' : 'bg-[#f7f3e8] text-black/45'"
          >
            {{ idx + 1 }}. {{ label }}
          </span>
        </div>
      </div>
      <form class="flex w-full max-w-2xl flex-col gap-2 sm:flex-row" @submit.prevent="lookup()">
        <input
          v-model="search"
          class="ab-input !rounded-2xl !py-3 font-display text-base tracking-wide sm:!py-3.5 sm:text-lg"
          placeholder="Plate / job card / phone…"
          autofocus
          autocomplete="off"
        />
        <div class="flex gap-2">
          <button class="ab-btn ab-btn-primary flex-1 !rounded-2xl !px-6 sm:flex-none" type="submit" :disabled="searching">
            {{ searching ? '…' : 'Find' }}
          </button>
          <button v-if="stage !== 'idle'" class="ab-btn ab-btn-ghost !rounded-2xl" type="button" @click="resetSale">
            New
          </button>
        </div>
      </form>
    </header>

    <p v-if="error" class="rounded-2xl bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">{{ error }}</p>
    <p v-if="flash" class="rounded-2xl bg-[#eef5ef] px-4 py-3 text-sm font-medium text-[#1a3a1f]">{{ flash }}</p>

    <!-- Idle -->
    <section v-if="stage === 'idle'">
      <div class="ab-panel overflow-hidden">
        <div class="border-b border-[#e8dfc4] bg-[#faf7f0] px-5 py-4">
          <p class="font-display text-lg font-semibold">Open tickets</p>
          <p class="text-sm text-black/50">Tap a ticket to collect, or search plate / job card above.</p>
        </div>
        <div v-if="openInvoices.length" class="divide-y divide-[#efe6cf]">
          <button
            v-for="inv in openInvoices"
            :key="inv.id"
            type="button"
            class="flex w-full items-center justify-between gap-4 px-5 py-4 text-left transition hover:bg-[#faf7f0]"
            @click="resumeInvoice(inv)"
          >
            <div>
              <p class="font-semibold">{{ inv.invoice_number }} · {{ inv.job_card_number }}</p>
              <p class="text-sm text-black/55">{{ inv.customer_name }} · {{ inv.vehicle_registration }}</p>
            </div>
            <div class="text-right">
              <p class="font-display text-xl font-semibold tabular-nums">KES {{ money(inv.balance_due) }}</p>
              <StatusBadge :status="inv.status" />
            </div>
          </button>
        </div>
        <p v-else class="px-5 py-14 text-center text-black/45">No open invoices. Search a job to start.</p>
      </div>
    </section>

    <!-- Active register -->
    <section v-else class="grid gap-4 xl:grid-cols-[minmax(0,1.4fr)_380px]">
      <div class="space-y-4">
        <article v-if="session" class="ab-panel flex flex-wrap items-center justify-between gap-4 p-5">
          <div>
            <p class="font-display text-2xl font-semibold">{{ session.customer_name }}</p>
            <p class="mt-1 text-sm text-black/55">
              {{ session.job_card_number }}
              <span v-if="session.vehicle_registration"> · {{ session.vehicle_registration }}</span>
              <span v-if="session.vehicle_label"> · {{ session.vehicle_label }}</span>
            </p>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            <StatusBadge :status="session.status" />
            <span v-if="invoice" class="rounded-full bg-black px-3 py-1 text-xs font-bold uppercase tracking-wide text-[#e8c547]">
              {{ invoice.invoice_number }}
            </span>
          </div>
        </article>

        <article class="ab-panel overflow-hidden">
          <div class="flex flex-wrap items-center justify-between gap-2 border-b border-[#e8dfc4] px-5 py-3">
            <p class="font-semibold">Cart</p>
            <div class="flex flex-wrap gap-2">
              <button class="ab-btn ab-btn-ghost !py-1.5 !text-xs" type="button" @click="onDownloadPdf(stage === 'receipt' ? 'receipt' : 'invoice')">
                Download PDF
              </button>
              <button class="ab-btn ab-btn-ghost !py-1.5 !text-xs" type="button" @click="onPrint(stage === 'receipt' ? 'receipt' : 'invoice')">
                Print
              </button>
              <template v-if="stage === 'cart'">
                <button class="ab-btn ab-btn-ghost !py-1.5 !text-xs" type="button" @click="addLine('LABOUR')">+ Labour</button>
                <button class="ab-btn ab-btn-ghost !py-1.5 !text-xs" type="button" @click="addLine('PART')">+ Part</button>
              </template>
            </div>
          </div>

          <div class="divide-y divide-[#efe6cf]">
            <div
              v-for="line in lines"
              :key="line.key"
              class="grid gap-3 px-4 py-3 sm:grid-cols-[88px_1fr_auto] sm:items-center"
            >
              <select v-model="line.line_type" class="ab-input !rounded-xl !px-2 !py-2 text-xs" :disabled="stage !== 'cart'">
                <option value="LABOUR">Labour</option>
                <option value="PART">Part</option>
                <option value="OTHER">Other</option>
              </select>
              <div class="space-y-2">
                <input
                  v-model="line.description"
                  class="ab-input !rounded-xl !py-2"
                  :disabled="stage !== 'cart'"
                  placeholder="Description"
                />
                <div class="flex flex-wrap items-center gap-2">
                  <div class="inline-flex items-center overflow-hidden rounded-xl border border-[#e8dfc4]">
                    <button
                      class="px-3 py-2 text-lg font-bold disabled:opacity-40"
                      type="button"
                      :disabled="stage !== 'cart'"
                      @click="bumpQty(line, -1)"
                    >
                      −
                    </button>
                    <input
                      v-model.number="line.quantity"
                      class="w-16 border-x border-[#e8dfc4] py-2 text-center tabular-nums outline-none"
                      type="number"
                      min="0.01"
                      step="0.01"
                      :disabled="stage !== 'cart'"
                    />
                    <button
                      class="px-3 py-2 text-lg font-bold disabled:opacity-40"
                      type="button"
                      :disabled="stage !== 'cart'"
                      @click="bumpQty(line, 1)"
                    >
                      +
                    </button>
                  </div>
                  <div class="relative">
                    <span class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-xs text-black/40">KES</span>
                    <input
                      v-model.number="line.unit_price"
                      class="ab-input !w-32 !rounded-xl !py-2 !pl-12 tabular-nums"
                      type="number"
                      min="0"
                      step="0.01"
                      :disabled="stage !== 'cart'"
                    />
                  </div>
                  <button
                    v-if="stage === 'cart'"
                    class="text-sm text-rose-600 hover:underline"
                    type="button"
                    @click="removeLine(line.key)"
                  >
                    Remove
                  </button>
                </div>
              </div>
              <p class="text-right font-display text-lg font-semibold tabular-nums">{{ money(lineTotal(line)) }}</p>
            </div>
            <p v-if="!lines.length" class="px-5 py-10 text-center text-black/45">Cart is empty.</p>
          </div>

          <div
            v-if="stage === 'cart'"
            class="flex flex-wrap items-end justify-between gap-3 border-t border-[#e8dfc4] bg-[#faf7f0] px-5 py-4"
          >
            <div class="w-40">
              <label class="ab-label">Discount (KES)</label>
              <input v-model.number="discount" class="ab-input" type="number" min="0" step="0.01" />
            </div>
            <button class="ab-btn ab-btn-primary !rounded-2xl !px-8 !py-3.5 text-base" type="button" :disabled="busy" @click="issueInvoice">
              {{ busy ? 'Issuing…' : `Charge KES ${money(grandTotal)}` }}
            </button>
          </div>
        </article>
      </div>

      <!-- Tender rail — always visible -->
      <aside class="space-y-4 xl:sticky xl:top-[4.5rem] xl:self-start">
        <article class="ab-panel overflow-hidden">
          <div class="bg-black px-5 py-5 text-[#f7f3e8]">
            <p class="text-xs font-bold uppercase tracking-[0.16em] text-[#e8c547]">
              {{ stage === 'receipt' ? 'Paid' : 'Balance due' }}
            </p>
            <p class="font-display mt-1 text-4xl font-semibold tracking-tight tabular-nums">
              KES {{ money(stage === 'receipt' ? invoice?.total || 0 : balanceDue) }}
            </p>
            <div class="mt-4 grid grid-cols-3 gap-2 text-xs text-white/65">
              <div>
                <p>Subtotal</p>
                <p class="mt-0.5 font-semibold text-white tabular-nums">{{ money(invoice ? invoice.subtotal : subtotal) }}</p>
              </div>
              <div>
                <p>VAT</p>
                <p class="mt-0.5 font-semibold text-white tabular-nums">{{ money(invoice ? invoice.tax_amount : taxTotal) }}</p>
              </div>
              <div>
                <p>Discount</p>
                <p class="mt-0.5 font-semibold text-white tabular-nums">{{ money(invoice ? invoice.discount_amount : discount) }}</p>
              </div>
            </div>
          </div>

          <!-- Pay -->
          <div v-if="stage === 'pay'" class="space-y-4 p-4">
            <div class="grid grid-cols-2 gap-2">
              <button
                v-for="m in TENDERS"
                :key="m.id"
                type="button"
                class="rounded-2xl px-3 py-4 text-left transition"
                :class="[
                  tenderMethod === m.id ? 'ring-2 ring-black' : 'opacity-90',
                  m.tone === 'cash' && 'bg-[#eef5ef]',
                  m.tone === 'mpesa' && 'bg-[#f3efe4]',
                  m.tone === 'card' && 'bg-[#f7f3e8]',
                  m.tone === 'bank' && 'bg-[#faf7f0]',
                ]"
                @click="tenderMethod = m.id"
              >
                <p class="font-display text-lg font-semibold">{{ m.label }}</p>
                <p class="text-xs text-black/50">{{ m.hint }}</p>
              </button>
            </div>

            <div v-if="tenderMethod === 'CASH'" class="space-y-3">
              <div class="flex gap-2">
                <button class="ab-btn ab-btn-ghost flex-1 !rounded-2xl" type="button" @click="setQuickTender(balanceDue)">
                  Exact
                </button>
              </div>
              <div>
                <label class="ab-label">Cash tendered</label>
                <input
                  v-model="tendered"
                  class="ab-input !rounded-2xl !py-3 font-display text-2xl font-semibold tabular-nums"
                  inputmode="decimal"
                />
              </div>
              <div class="flex flex-wrap gap-2">
                <button
                  v-for="q in cashShortcuts"
                  :key="q"
                  type="button"
                  class="rounded-full border border-[#e8dfc4] px-3 py-2 text-xs font-semibold hover:bg-[#faf7f0]"
                  @click="setQuickTender(q)"
                >
                  {{ money(q) }}
                </button>
              </div>
              <div class="grid grid-cols-3 gap-2">
                <button
                  v-for="d in ['1', '2', '3', '4', '5', '6', '7', '8', '9', '.', '0', '⌫']"
                  :key="d"
                  type="button"
                  class="rounded-2xl bg-[#faf7f0] py-3.5 font-display text-lg font-semibold hover:bg-[#efe6cf] active:scale-[0.98]"
                  @click="appendDigit(d)"
                >
                  {{ d }}
                </button>
              </div>
              <div class="flex items-center justify-between rounded-2xl bg-[#eef5ef] px-4 py-3">
                <span class="text-sm font-semibold text-[#1a3a1f]">Change due</span>
                <span class="font-display text-2xl font-semibold tabular-nums text-[#1a3a1f]">KES {{ money(changeDue) }}</span>
              </div>
              <button
                class="ab-btn ab-btn-primary w-full !rounded-2xl !py-4 text-base"
                type="button"
                :disabled="busy || !canChargeCash"
                @click="chargeCashOrCard"
              >
                {{ busy ? 'Processing…' : `Take payment · KES ${money(balanceDue)}` }}
              </button>
            </div>

            <div v-else-if="tenderMethod === 'MPESA'" class="space-y-3">
              <div>
                <label class="ab-label">Customer phone</label>
                <input v-model="mpesaPhone" class="ab-input !rounded-2xl !py-3" placeholder="2547…" />
              </div>
              <div>
                <label class="ab-label">Amount</label>
                <input v-model="mpesaAmount" class="ab-input !rounded-2xl !py-3 font-display text-xl tabular-nums" type="number" min="1" step="0.01" />
              </div>
              <p class="text-xs text-black/45">STK initiate ≠ paid. We wait for verified callback.</p>
              <button class="ab-btn ab-btn-primary w-full !rounded-2xl !py-4 text-base" type="button" :disabled="busy" @click="startMpesa">
                {{ busy ? 'Sending…' : 'Send STK Push' }}
              </button>
            </div>

            <div v-else class="space-y-3">
              <p class="text-sm text-black/55">
                Record a verified {{ tenderMethod === 'CARD' ? 'card' : 'bank' }} payment for the full balance.
              </p>
              <button class="ab-btn ab-btn-primary w-full !rounded-2xl !py-4 text-base" type="button" :disabled="busy" @click="chargeCashOrCard">
                {{ busy ? 'Recording…' : `Record KES ${money(balanceDue)}` }}
              </button>
            </div>
          </div>

          <div v-else-if="stage === 'cart'" class="space-y-3 p-5">
            <p class="text-sm text-black/50">Review the cart, then charge to unlock tender.</p>
            <button class="ab-btn ab-btn-primary w-full !rounded-2xl !py-4" type="button" :disabled="busy" @click="issueInvoice">
              {{ busy ? 'Issuing…' : `Issue & pay · KES ${money(grandTotal)}` }}
            </button>
          </div>

          <div v-else-if="stage === 'mpesa_pending'" class="space-y-4 p-5">
            <div class="rounded-2xl border border-[#e8dfc4] bg-[#faf7f0] p-5 text-center">
              <div class="mx-auto mb-3 h-10 w-10 animate-pulse rounded-full bg-[#d4af37]" />
              <p class="font-display text-xl font-semibold">Waiting on phone</p>
              <p class="mt-1 text-sm text-black/55">
                STK sent to {{ pendingPayment?.phone || mpesaPhone }} · {{ pendingPayment?.status || 'PENDING' }}
              </p>
            </div>
            <button class="ab-btn ab-btn-primary w-full !rounded-2xl" type="button" :disabled="busy" @click="confirmSandboxCallback(true)">
              Confirm payment (sandbox)
            </button>
            <button class="ab-btn ab-btn-ghost w-full !rounded-2xl" type="button" :disabled="busy" @click="confirmSandboxCallback(false)">
              Mark cancelled
            </button>
            <button class="ab-btn ab-btn-ghost w-full !rounded-2xl" type="button" @click="stopPoll(); stage = 'pay'">Back</button>
          </div>

          <!-- Done / receipt actions -->
          <div v-else-if="stage === 'receipt'" class="space-y-4 p-5">
            <div class="rounded-2xl border border-[#1a3a1f]/15 bg-[#eef5ef] p-5 text-center">
              <p class="text-xs font-bold uppercase tracking-[0.16em] text-[#1a3a1f]">Sale complete</p>
              <p class="font-display mt-2 text-3xl font-semibold tabular-nums">KES {{ money(invoice?.total || 0) }}</p>
              <p class="mt-1 text-sm text-black/55">{{ invoice?.invoice_number }}</p>
              <p v-if="lastChange > 0" class="mt-3 font-display text-xl font-semibold text-[#1a3a1f]">
                Change KES {{ money(lastChange) }}
              </p>
            </div>
            <label class="flex items-center gap-2 text-sm text-black/60">
              <input v-model="autoDownloadPdf" type="checkbox" class="rounded border-[#e8dfc4]" />
              Auto-download PDF after payment
            </label>
            <div class="grid gap-2">
              <button class="ab-btn ab-btn-primary w-full !rounded-2xl !py-3.5" type="button" @click="onDownloadPdf('receipt')">
                Download receipt PDF
              </button>
              <div class="grid grid-cols-2 gap-2">
                <button class="ab-btn ab-btn-ghost !rounded-2xl" type="button" @click="onDownloadHtml('receipt')">HTML</button>
                <button class="ab-btn ab-btn-ghost !rounded-2xl" type="button" @click="onPrint('receipt')">Print</button>
              </div>
              <button class="ab-btn ab-btn-ghost w-full !rounded-2xl" type="button" @click="onDownloadPdf('invoice')">
                Download invoice PDF
              </button>
              <button class="w-full !rounded-2xl !py-3.5 font-semibold bg-black text-[#e8c547] hover:bg-black/90 transition rounded-2xl py-3.5 text-sm" type="button" @click="resetSale">
                ↻ Next sale
              </button>
            </div>
          </div>
        </article>
      </aside>
    </section>
  </div>
</template>
