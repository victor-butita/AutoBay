<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import StatusBadge from '@/components/ui/StatusBadge.vue'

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

const search = ref('')
const searching = ref(false)
const busy = ref(false)
const error = ref<string | null>(null)
const stage = ref<Stage>('idle')
const openInvoices = ref<Invoice[]>([])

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
    if (data.message && !data.open_invoice) {
      error.value = null
    }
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

function addLine() {
  lines.value.push({
    key: `l-${++lineSeq}`,
    line_type: 'LABOUR',
    description: '',
    quantity: 1,
    unit_price: 0,
    tax_rate: 16,
  })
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
  } catch (err) {
    error.value = getErrorMessage(err, 'Could not issue invoice')
  } finally {
    busy.value = false
  }
}

async function refreshInvoice() {
  if (!invoice.value) return
  const { data } = await http.get<Invoice>(`/invoices/${invoice.value.id}`)
  invoice.value = data
  if (Number(data.balance_due) <= 0) {
    stage.value = 'receipt'
  }
}

function setQuickTender(amount: number) {
  tendered.value = String(round2(amount))
}

function appendDigit(d: string) {
  if (d === 'C') {
    tendered.value = ''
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
    stage.value = 'receipt'
    await loadOpenInvoices()
    setTimeout(() => printReceipt(), 250)
  } catch (err) {
    error.value = getErrorMessage(err, 'Payment failed')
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
  } catch (err) {
    error.value = getErrorMessage(err, 'STK push failed')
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
      stage.value = 'receipt'
      await loadOpenInvoices()
      setTimeout(() => printReceipt(), 250)
    } else if (data.status === 'FAILED') {
      stopPoll()
      error.value = 'M-Pesa payment failed or was cancelled'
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
      stage.value = 'receipt'
      await loadOpenInvoices()
      setTimeout(() => printReceipt(), 250)
    } else {
      stopPoll()
      error.value = 'Customer cancelled on phone'
      stage.value = 'pay'
    }
  } catch (err) {
    error.value = getErrorMessage(err, 'Could not confirm payment')
  } finally {
    busy.value = false
  }
}

function esc(value: string | number | null | undefined) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

function formatWhen(iso?: string | null) {
  if (!iso) return new Date().toLocaleString()
  try {
    return new Date(iso).toLocaleString()
  } catch {
    return iso
  }
}

function buildPrintLines() {
  if (invoice.value?.items?.length) {
    return invoice.value.items.map((item) => ({
      description: item.description,
      quantity: Number(item.quantity),
      unit_price: Number(item.unit_price),
      line_total: Number(item.line_total),
      line_type: item.line_type,
    }))
  }
  return lines.value.map((line) => ({
    description: line.description,
    quantity: line.quantity,
    unit_price: line.unit_price,
    line_total: lineTotal(line),
    line_type: line.line_type,
  }))
}

function openPrintWindow(title: string, bodyHtml: string) {
  const win = window.open('', '_blank', 'noopener,noreferrer,width=420,height=720')
  if (!win) {
    error.value = 'Allow pop-ups to print receipts'
    return
  }
  win.document.write(`<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>${esc(title)}</title>
  <style>
    @page { size: 80mm auto; margin: 4mm; }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      color: #111;
      font-family: "Courier New", Courier, monospace;
      font-size: 12px;
      line-height: 1.35;
      background: #fff;
    }
    .ticket {
      width: 72mm;
      max-width: 100%;
      margin: 0 auto;
      padding: 4mm 2mm 8mm;
    }
    .brand { text-align: center; margin-bottom: 10px; }
    .brand h1 { margin: 0; font-size: 18px; letter-spacing: 0.08em; }
    .brand p { margin: 2px 0 0; font-size: 11px; }
    .muted { color: #444; }
    .center { text-align: center; }
    .row { display: flex; justify-content: space-between; gap: 8px; }
    .sep { border: 0; border-top: 1px dashed #222; margin: 8px 0; }
    .sep-thick { border-top-style: solid; }
    table { width: 100%; border-collapse: collapse; }
    th, td { padding: 3px 0; vertical-align: top; }
    th { font-size: 10px; text-transform: uppercase; text-align: left; }
    .num { text-align: right; white-space: nowrap; }
    .totals td { padding-top: 4px; }
    .totals .grand { font-size: 14px; font-weight: 700; }
    .badge {
      display: inline-block;
      margin-top: 6px;
      padding: 2px 8px;
      border: 1px solid #111;
      font-weight: 700;
      letter-spacing: 0.08em;
      font-size: 11px;
    }
    .footer { margin-top: 12px; text-align: center; font-size: 11px; }
    @media print {
      body { background: #fff; }
      .no-print { display: none !important; }
    }
  </style>
</head>
<body>
  <div class="ticket">${bodyHtml}</div>
  <script>
    window.onload = function () {
      setTimeout(function () {
        window.focus();
        window.print();
      }, 120);
    };
  <\/script>
</body>
</html>`)
  win.document.close()
}

function printDocument(kind: 'invoice' | 'receipt') {
  if (!session.value) {
    error.value = 'Nothing to print'
    return
  }
  const printLines = buildPrintLines()
  if (!printLines.length) {
    error.value = 'Add lines before printing'
    return
  }

  const inv = invoice.value
  const isPaid = kind === 'receipt' || (inv && Number(inv.balance_due) <= 0 && inv.status === 'PAID')
  const title = isPaid
    ? `Receipt ${inv?.invoice_number || session.value.job_card_number}`
    : `Invoice ${inv?.invoice_number || session.value.job_card_number}`

  const sub = Number(inv?.subtotal ?? subtotal.value)
  const tax = Number(inv?.tax_amount ?? taxTotal.value)
  const disc = Number(inv?.discount_amount ?? discount.value)
  const total = Number(inv?.total ?? grandTotal.value)
  const paid = Number(inv?.amount_paid ?? (isPaid ? total : 0))
  const due = Number(inv?.balance_due ?? (isPaid ? 0 : total))

  const lineRows = printLines
    .map(
      (line) => `<tr>
        <td>
          <div>${esc(line.description)}</div>
          <div class="muted">${esc(line.line_type)} · ${esc(line.quantity)} × ${money(line.unit_price)}</div>
        </td>
        <td class="num">${money(line.line_total)}</td>
      </tr>`,
    )
    .join('')

  const paymentBits: string[] = []
  if (receiptPayment.value) {
    paymentBits.push(`<div class="row"><span>Method</span><strong>${esc(receiptPayment.value.method)}</strong></div>`)
    paymentBits.push(`<div class="row"><span>Paid</span><strong>KES ${money(receiptPayment.value.amount)}</strong></div>`)
    const ref = receiptPayment.value.provider_receipt || receiptPayment.value.reference
    if (ref) paymentBits.push(`<div class="row"><span>Ref</span><strong>${esc(ref)}</strong></div>`)
    if (receiptPayment.value.phone) {
      paymentBits.push(`<div class="row"><span>Phone</span><strong>${esc(receiptPayment.value.phone)}</strong></div>`)
    }
  } else if (inv?.payments?.length) {
    for (const p of inv.payments.filter((x) => x.status === 'VERIFIED')) {
      paymentBits.push(`<div class="row"><span>${esc(p.method)}</span><strong>KES ${money(p.amount)}</strong></div>`)
      const ref = p.provider_receipt || p.reference
      if (ref) paymentBits.push(`<div class="row"><span>Ref</span><strong>${esc(ref)}</strong></div>`)
    }
  }
  if (lastTendered.value != null) {
    paymentBits.push(`<div class="row"><span>Tendered</span><strong>KES ${money(lastTendered.value)}</strong></div>`)
  }
  if (lastChange.value > 0) {
    paymentBits.push(`<div class="row"><span>Change</span><strong>KES ${money(lastChange.value)}</strong></div>`)
  }

  const body = `
    <div class="brand">
      <h1>AUTOBAY</h1>
      <p>Premium garage · Kenya</p>
      <p class="muted">${esc(formatWhen(inv?.issued_at as string | undefined))}</p>
      <div class="badge">${isPaid ? 'PAID RECEIPT' : 'INVOICE'}</div>
    </div>
    <div class="row"><span>Doc</span><strong>${esc(inv?.invoice_number || 'DRAFT')}</strong></div>
    <div class="row"><span>Job</span><strong>${esc(session.value.job_card_number)}</strong></div>
    <div class="row"><span>Customer</span><strong>${esc(session.value.customer_name)}</strong></div>
    ${session.value.customer_phone ? `<div class="row"><span>Phone</span><strong>${esc(session.value.customer_phone)}</strong></div>` : ''}
    <div class="row"><span>Vehicle</span><strong>${esc(session.value.vehicle_registration || '—')}</strong></div>
    ${session.value.vehicle_label ? `<div class="row"><span>Model</span><strong>${esc(session.value.vehicle_label)}</strong></div>` : ''}
    <hr class="sep" />
    <table>
      <thead><tr><th>Item</th><th class="num">KES</th></tr></thead>
      <tbody>${lineRows}</tbody>
    </table>
    <hr class="sep" />
    <table class="totals">
      <tr><td>Subtotal</td><td class="num">${money(sub)}</td></tr>
      <tr><td>VAT</td><td class="num">${money(tax)}</td></tr>
      <tr><td>Discount</td><td class="num">${money(disc)}</td></tr>
      <tr><td class="grand">Total</td><td class="num grand">KES ${money(total)}</td></tr>
      <tr><td>Paid</td><td class="num">KES ${money(paid)}</td></tr>
      <tr><td>Balance</td><td class="num">KES ${money(due)}</td></tr>
    </table>
    ${
      paymentBits.length
        ? `<hr class="sep" /><div>${paymentBits.join('')}</div>`
        : ''
    }
    <hr class="sep sep-thick" />
    <div class="footer">
      <p>${isPaid ? 'Thank you for choosing AutoBay.' : 'Pay at reception / POS.'}</p>
      <p class="muted">Prices include applicable VAT where shown.</p>
    </div>
  `

  openPrintWindow(title, body)
}

function printInvoice() {
  printDocument('invoice')
}

function printReceipt() {
  printDocument('receipt')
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
  <div class="pos-shell -mx-1 space-y-4 lg:-mx-0">
    <!-- Header / search -->
    <header class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
      <div>
        <p class="text-xs font-bold uppercase tracking-[0.18em] text-[#b8962d]">Point of sale</p>
        <h1 class="font-display text-3xl font-semibold tracking-tight text-black">POS</h1>
      </div>
      <form class="flex w-full max-w-2xl gap-2" @submit.prevent="lookup()">
        <input
          v-model="search"
          class="ab-input !rounded-2xl !py-3.5 font-display text-lg tracking-wide"
          placeholder="Job card, plate, or customer phone…"
          autofocus
          autocomplete="off"
        />
        <button class="ab-btn ab-btn-primary !rounded-2xl !px-6" type="submit" :disabled="searching">
          {{ searching ? '…' : 'Find' }}
        </button>
        <button v-if="stage !== 'idle'" class="ab-btn ab-btn-ghost !rounded-2xl" type="button" @click="resetSale">
          New
        </button>
      </form>
    </header>

    <p v-if="error" class="rounded-2xl bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">{{ error }}</p>

    <!-- Idle: open tickets -->
    <section v-if="stage === 'idle'" class="space-y-4">
      <div class="ab-panel overflow-hidden">
        <div class="border-b border-[#e8dfc4] bg-[#faf7f0] px-5 py-4">
          <p class="font-display text-lg font-semibold">Open tickets</p>
          <p class="text-sm text-black/50">Resume an unpaid invoice or look up a job above.</p>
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
              <p class="font-display text-xl font-semibold">KES {{ money(inv.balance_due) }}</p>
              <StatusBadge :status="inv.status" />
            </div>
          </button>
        </div>
        <p v-else class="px-5 py-12 text-center text-black/45">No open invoices. Search a completed job to start.</p>
      </div>
    </section>

    <!-- Active sale -->
    <section v-else class="grid gap-4 xl:grid-cols-[1.35fr_0.9fr]">
      <!-- Left: customer + lines -->
      <div class="space-y-4">
        <article v-if="session" class="ab-panel flex flex-wrap items-center justify-between gap-4 p-5">
          <div>
            <p class="font-display text-2xl font-semibold">{{ session.customer_name }}</p>
            <p class="mt-1 text-sm text-black/55">
              {{ session.job_card_number }}
              <span v-if="session.vehicle_registration"> · {{ session.vehicle_registration }}</span>
              <span v-if="session.vehicle_label"> · {{ session.vehicle_label }}</span>
            </p>
            <p v-if="session.customer_phone" class="mt-1 text-sm text-black/45">{{ session.customer_phone }}</p>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            <StatusBadge :status="session.status" />
            <span
              v-if="invoice"
              class="rounded-full bg-black px-3 py-1 text-xs font-bold uppercase tracking-wide text-[#e8c547]"
            >
              {{ invoice.invoice_number }}
            </span>
            <span
              v-else-if="session.quotation_number"
              class="rounded-full bg-[#f7f3e8] px-3 py-1 text-xs font-bold uppercase tracking-wide text-[#b8962d]"
            >
              {{ session.quotation_number }}
            </span>
          </div>
        </article>

        <article class="ab-panel overflow-hidden">
          <div class="flex flex-wrap items-center justify-between gap-2 border-b border-[#e8dfc4] px-5 py-3">
            <p class="font-semibold">Sale lines</p>
            <div class="flex flex-wrap gap-2">
              <button
                v-if="invoice || lines.length"
                class="ab-btn ab-btn-ghost !py-1.5 !text-xs"
                type="button"
                @click="printInvoice"
              >
                Print invoice
              </button>
              <button
                v-if="stage === 'cart'"
                class="ab-btn ab-btn-ghost !py-1.5 !text-xs"
                type="button"
                @click="addLine"
              >
                + Add line
              </button>
            </div>
          </div>

          <div class="overflow-x-auto">
            <table class="min-w-full text-sm">
              <thead class="bg-[#faf7f0] text-left text-xs uppercase tracking-wide text-black/45">
                <tr>
                  <th class="px-4 py-3 font-semibold">Type</th>
                  <th class="px-4 py-3 font-semibold">Description</th>
                  <th class="px-4 py-3 font-semibold">Qty</th>
                  <th class="px-4 py-3 font-semibold">Price</th>
                  <th class="px-4 py-3 font-semibold text-right">Total</th>
                  <th v-if="stage === 'cart'" class="px-3 py-3" />
                </tr>
              </thead>
              <tbody>
                <tr v-for="line in lines" :key="line.key" class="border-t border-[#efe6cf]">
                  <td class="px-4 py-2">
                    <select
                      v-model="line.line_type"
                      class="ab-input !rounded-xl !px-2 !py-2"
                      :disabled="stage !== 'cart'"
                    >
                      <option value="LABOUR">Labour</option>
                      <option value="PART">Part</option>
                      <option value="OTHER">Other</option>
                    </select>
                  </td>
                  <td class="px-4 py-2 min-w-[220px]">
                    <input
                      v-model="line.description"
                      class="ab-input !rounded-xl !py-2"
                      :disabled="stage !== 'cart'"
                      placeholder="Description"
                    />
                  </td>
                  <td class="px-4 py-2 w-24">
                    <input
                      v-model.number="line.quantity"
                      class="ab-input !rounded-xl !py-2"
                      type="number"
                      min="0.01"
                      step="0.01"
                      :disabled="stage !== 'cart'"
                    />
                  </td>
                  <td class="px-4 py-2 w-32">
                    <input
                      v-model.number="line.unit_price"
                      class="ab-input !rounded-xl !py-2"
                      type="number"
                      min="0"
                      step="0.01"
                      :disabled="stage !== 'cart'"
                    />
                  </td>
                  <td class="px-4 py-2 text-right font-semibold tabular-nums">
                    {{ money(lineTotal(line)) }}
                  </td>
                  <td v-if="stage === 'cart'" class="px-3 py-2">
                    <button class="text-rose-600 hover:underline" type="button" @click="removeLine(line.key)">
                      Remove
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
            <p v-if="!lines.length" class="px-5 py-10 text-center text-black/45">No lines yet.</p>
          </div>

          <div v-if="stage === 'cart'" class="flex flex-wrap items-end justify-between gap-3 border-t border-[#e8dfc4] bg-[#faf7f0] px-5 py-4">
            <div class="w-40">
              <label class="ab-label">Discount (KES)</label>
              <input v-model.number="discount" class="ab-input" type="number" min="0" step="0.01" />
            </div>
            <button class="ab-btn ab-btn-primary !rounded-2xl !px-8 !py-3 text-base" type="button" :disabled="busy" @click="issueInvoice">
              {{ busy ? 'Issuing…' : 'Issue invoice & pay' }}
            </button>
          </div>
        </article>
      </div>

      <!-- Right: tender / receipt -->
      <aside class="space-y-4 xl:sticky xl:top-4 xl:self-start">
        <article class="ab-panel overflow-hidden">
          <div class="bg-black px-5 py-5 text-[#f7f3e8]">
            <p class="text-xs font-bold uppercase tracking-[0.16em] text-[#e8c547]">Balance due</p>
            <p class="font-display mt-1 text-4xl font-semibold tracking-tight">
              KES {{ money(balanceDue) }}
            </p>
            <div class="mt-4 grid grid-cols-3 gap-2 text-xs text-white/70">
              <div>
                <p>Subtotal</p>
                <p class="mt-0.5 font-semibold text-white">{{ money(invoice ? invoice.subtotal : subtotal) }}</p>
              </div>
              <div>
                <p>VAT</p>
                <p class="mt-0.5 font-semibold text-white">{{ money(invoice ? invoice.tax_amount : taxTotal) }}</p>
              </div>
              <div>
                <p>Discount</p>
                <p class="mt-0.5 font-semibold text-white">{{ money(invoice ? invoice.discount_amount : discount) }}</p>
              </div>
            </div>
          </div>

          <!-- Pay panel -->
          <div v-if="stage === 'pay' || stage === 'cart'" class="space-y-4 p-5">
            <template v-if="stage === 'pay'">
              <button class="ab-btn ab-btn-ghost w-full !rounded-2xl" type="button" @click="printInvoice">
                Print invoice copy
              </button>
              <div class="grid grid-cols-4 gap-2">
                <button
                  v-for="m in [
                    { id: 'CASH', label: 'Cash' },
                    { id: 'MPESA', label: 'M-Pesa' },
                    { id: 'CARD', label: 'Card' },
                    { id: 'BANK_TRANSFER', label: 'Bank' },
                  ] as const"
                  :key="m.id"
                  type="button"
                  class="rounded-2xl px-2 py-3 text-sm font-bold transition"
                  :class="
                    tenderMethod === m.id
                      ? 'bg-[#d4af37] text-black shadow-sm'
                      : 'bg-[#f7f3e8] text-black/70 hover:bg-[#efe6cf]'
                  "
                  @click="tenderMethod = m.id"
                >
                  {{ m.label }}
                </button>
              </div>

              <!-- Cash -->
              <div v-if="tenderMethod === 'CASH'" class="space-y-3">
                <div>
                  <label class="ab-label">Amount tendered</label>
                  <input
                    v-model="tendered"
                    class="ab-input !rounded-2xl !py-3 font-display text-2xl font-semibold tabular-nums"
                    inputmode="decimal"
                  />
                </div>
                <div class="flex flex-wrap gap-2">
                  <button
                    v-for="q in [balanceDue, balanceDue + 100, balanceDue + 500, Math.ceil(balanceDue / 1000) * 1000 || 1000]"
                    :key="q"
                    type="button"
                    class="rounded-full border border-[#e8dfc4] px-3 py-1.5 text-xs font-semibold hover:bg-[#faf7f0]"
                    @click="setQuickTender(q)"
                  >
                    {{ money(q) }}
                  </button>
                </div>
                <div class="grid grid-cols-3 gap-2">
                  <button
                    v-for="d in ['1', '2', '3', '4', '5', '6', '7', '8', '9', '.', '0', 'C']"
                    :key="d"
                    type="button"
                    class="rounded-2xl bg-[#faf7f0] py-3 font-display text-lg font-semibold hover:bg-[#efe6cf] active:scale-[0.98]"
                    @click="appendDigit(d)"
                  >
                    {{ d === 'C' ? 'CLR' : d }}
                  </button>
                </div>
                <div class="flex items-center justify-between rounded-2xl bg-[#eef5ef] px-4 py-3">
                  <span class="text-sm font-semibold text-[#1a3a1f]">Change</span>
                  <span class="font-display text-2xl font-semibold text-[#1a3a1f]">KES {{ money(changeDue) }}</span>
                </div>
                <button
                  class="ab-btn ab-btn-primary w-full !rounded-2xl !py-4 text-base"
                  type="button"
                  :disabled="busy || !canChargeCash"
                  @click="chargeCashOrCard"
                >
                  {{ busy ? 'Processing…' : `Charge KES ${money(balanceDue)}` }}
                </button>
              </div>

              <!-- M-Pesa -->
              <div v-else-if="tenderMethod === 'MPESA'" class="space-y-3">
                <div>
                  <label class="ab-label">Customer phone</label>
                  <input v-model="mpesaPhone" class="ab-input !rounded-2xl" placeholder="2547…" />
                </div>
                <div>
                  <label class="ab-label">Amount</label>
                  <input v-model="mpesaAmount" class="ab-input !rounded-2xl font-display text-xl" type="number" min="1" step="0.01" />
                </div>
                <p class="text-xs text-black/45">STK initiate is not payment. We wait until the callback verifies.</p>
                <button
                  class="ab-btn ab-btn-primary w-full !rounded-2xl !py-4 text-base"
                  type="button"
                  :disabled="busy"
                  @click="startMpesa"
                >
                  {{ busy ? 'Sending…' : 'Send STK Push' }}
                </button>
              </div>

              <!-- Card / Bank -->
              <div v-else class="space-y-3">
                <p class="text-sm text-black/55">
                  Record a verified {{ tenderMethod === 'CARD' ? 'card' : 'bank transfer' }} receipt for the full balance.
                </p>
                <button
                  class="ab-btn ab-btn-primary w-full !rounded-2xl !py-4 text-base"
                  type="button"
                  :disabled="busy"
                  @click="chargeCashOrCard"
                >
                  {{ busy ? 'Recording…' : `Record KES ${money(balanceDue)}` }}
                </button>
              </div>
            </template>

            <p v-else class="text-sm text-black/50">Issue the invoice to unlock tender.</p>
          </div>

          <!-- M-Pesa pending -->
          <div v-else-if="stage === 'mpesa_pending'" class="space-y-4 p-5">
            <div class="rounded-2xl border border-[#e8dfc4] bg-[#faf7f0] p-5 text-center">
              <div class="mx-auto mb-3 h-10 w-10 animate-pulse rounded-full bg-[#d4af37]" />
              <p class="font-display text-xl font-semibold">Waiting on phone</p>
              <p class="mt-1 text-sm text-black/55">
                STK sent to {{ pendingPayment?.phone || mpesaPhone }}. Status: {{ pendingPayment?.status || 'PENDING' }}
              </p>
            </div>
            <div class="grid gap-2">
              <button class="ab-btn ab-btn-primary w-full !rounded-2xl" type="button" :disabled="busy" @click="confirmSandboxCallback(true)">
                Confirm payment (sandbox)
              </button>
              <button class="ab-btn ab-btn-ghost w-full !rounded-2xl" type="button" :disabled="busy" @click="confirmSandboxCallback(false)">
                Mark cancelled
              </button>
              <button class="ab-btn ab-btn-ghost w-full !rounded-2xl" type="button" @click="stopPoll(); stage = 'pay'">
                Back
              </button>
            </div>
          </div>

          <!-- Receipt -->
          <div v-else-if="stage === 'receipt'" class="space-y-4 p-5">
            <div class="rounded-2xl border border-[#1a3a1f]/20 bg-[#eef5ef] p-5 text-center">
              <p class="text-xs font-bold uppercase tracking-[0.16em] text-[#1a3a1f]">Paid</p>
              <p class="font-display mt-2 text-3xl font-semibold">KES {{ money(invoice?.total || 0) }}</p>
              <p class="mt-1 text-sm text-black/55">{{ invoice?.invoice_number }}</p>
            </div>
            <dl class="space-y-2 text-sm">
              <div class="flex justify-between"><dt class="text-black/50">Customer</dt><dd class="font-semibold">{{ session?.customer_name }}</dd></div>
              <div class="flex justify-between"><dt class="text-black/50">Vehicle</dt><dd class="font-semibold">{{ session?.vehicle_registration }}</dd></div>
              <div v-if="receiptPayment" class="flex justify-between"><dt class="text-black/50">Method</dt><dd class="font-semibold">{{ receiptPayment.method }}</dd></div>
              <div v-if="receiptPayment?.provider_receipt || receiptPayment?.reference" class="flex justify-between gap-3">
                <dt class="text-black/50">Receipt</dt>
                <dd class="font-semibold">{{ receiptPayment.provider_receipt || receiptPayment.reference }}</dd>
              </div>
              <div v-if="lastTendered != null" class="flex justify-between"><dt class="text-black/50">Tendered</dt><dd class="font-semibold">KES {{ money(lastTendered) }}</dd></div>
              <div v-if="lastChange > 0" class="flex justify-between"><dt class="text-black/50">Change</dt><dd class="font-semibold text-[#1a3a1f]">KES {{ money(lastChange) }}</dd></div>
            </dl>
            <div class="grid grid-cols-2 gap-2">
              <button class="ab-btn ab-btn-ghost !rounded-2xl" type="button" @click="printReceipt">Print receipt</button>
              <button class="ab-btn ab-btn-primary !rounded-2xl" type="button" @click="resetSale">Next sale</button>
            </div>
            <button class="ab-btn ab-btn-ghost w-full !rounded-2xl" type="button" @click="printInvoice">
              Print invoice copy
            </button>
          </div>
        </article>
      </aside>
    </section>
  </div>
</template>
