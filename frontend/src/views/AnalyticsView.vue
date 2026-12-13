<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import { useToast } from '@/composables/useToast'
import PageHero from '@/components/ui/PageHero.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import { useAuthStore } from '@/stores/auth'
import { downloadTextPdf } from '@/utils/downloadPdf'

interface DayPoint {
  date: string
  invoiced: string | number
  collected: string | number
  jobs_opened: number
}

interface StaffRow {
  user_id: number
  full_name: string
  email: string
  roles: string[]
  jobs_advised: number
  jobs_collected: number
  invoices_created: number
  payments_received_count: number
  payments_received_amount: string | number
  audit_actions: number
}

interface InvoiceRow {
  id: number
  invoice_number: string
  customer_name?: string | null
  job_card_number?: string | null
  vehicle_registration?: string | null
  status: string
  total: string | number
  amount_paid: string | number
  balance_due: string | number
  issued_at: string
  created_by_name?: string | null
}

interface PaymentRow {
  id: number
  invoice_number?: string | null
  method: string
  status: string
  amount: string | number
  reference?: string | null
  received_by_name?: string | null
  verified_at?: string | null
  created_at: string
}

interface AnalyticsBundle {
  weekly: {
    generated_at: string
    period_start: string
    period_end: string
    currency: string
    customers_total: number
    vehicles_total: number
    active_jobs: number
    overdue_jobs: number
    jobs_opened_period: number
    jobs_collected_period: number
    quotations_sent_period: number
    quotations_approved_period: number
    invoiced_period: string | number
    collected_period: string | number
    outstanding_ar: string | number
    low_stock_parts: number
    inventory_valuation: string | number
    appointments_requested_period: number
  }
  operations: {
    jobs_by_status: Array<{ key: string; label: string; count: number }>
    wip_job_count: number
    awaiting_approval: number
    awaiting_parts: number
    ready_for_collection: number
  }
  financial: {
    currency: string
    invoiced_total: string | number
    collected_total: string | number
    outstanding_total: string | number
    labour_invoiced: string | number
    parts_invoiced: string | number
    other_invoiced: string | number
    paid_invoice_count: number
    open_invoice_count: number
  }
  inventory: {
    parts_count: number
    valuation_at_buy: string | number
    reserved_value: string | number
    low_stock: Array<{
      id: number
      sku: string
      name: string
      qty_available: number
      min_level: number
    }>
  }
  series: DayPoint[]
  staff: StaffRow[]
  payments_by_method: Array<{ key: string; label: string; amount: string | number }>
  invoices: InvoiceRow[]
  payments: PaymentRow[]
}

interface AuditRow {
  id: number
  actor_user_id?: number | null
  actor_name?: string | null
  actor_email?: string | null
  action: string
  entity_type?: string | null
  entity_id?: string | null
  summary?: string | null
  ip_address?: string | null
  created_at: string
}

type Tab = 'overview' | 'finance' | 'staff' | 'audit'

function isoDate(d: Date) {
  return d.toISOString().slice(0, 10)
}

function defaultRange(daysBack = 30) {
  const end = new Date()
  const start = new Date()
  start.setDate(end.getDate() - (daysBack - 1))
  return { start: isoDate(start), end: isoDate(end) }
}

const tab = ref<Tab>('overview')
const range = defaultRange(30)
const startDate = ref(range.start)
const endDate = ref(range.end)
const preset = ref<'7' | '14' | '30' | '90' | 'custom'>('30')
const loading = ref(true)
const error = ref<string | null>(null)
const bundle = ref<AnalyticsBundle | null>(null)
const selectedStaff = ref<StaffRow | null>(null)
const toast = useToast()
const authStore = useAuthStore()
const canAudit = computed(() => authStore.hasPermission('audit.read'))
const tabs = computed(() => {
  const base: Array<{ id: Tab; label: string }> = [
    { id: 'overview', label: 'Overview' },
    { id: 'finance', label: 'Finance' },
    { id: 'staff', label: 'Staff' },
  ]
  if (canAudit.value) base.push({ id: 'audit', label: 'Audit' })
  return base
})

const auditLoading = ref(false)
const auditError = ref<string | null>(null)
const auditAction = ref('')
const auditActor = ref('')
const auditEntity = ref('')
const audits = ref<AuditRow[]>([])
const auditTotal = ref(0)
const auditPage = ref(1)
const selectedAudit = ref<AuditRow | null>(null)
const auditDetailLoading = ref(false)

const maxStatus = computed(() =>
  Math.max(1, ...(bundle.value?.operations.jobs_by_status.map((s) => s.count) || [1])),
)

const chartMax = computed(() => {
  const series = bundle.value?.series || []
  const peak = Math.max(
    1,
    ...series.map((d) => Math.max(Number(d.invoiced || 0), Number(d.collected || 0))),
  )
  return peak
})

const revenueMix = computed(() => {
  if (!bundle.value) return []
  const f = bundle.value.financial
  return [
    { label: 'Labour', amount: Number(f.labour_invoiced), color: '#d4af37' },
    { label: 'Parts', amount: Number(f.parts_invoiced), color: '#1a3a1f' },
    { label: 'Other', amount: Number(f.other_invoiced), color: '#c4b48a' },
  ]
})

const mixTotal = computed(() => Math.max(1, revenueMix.value.reduce((s, r) => s + r.amount, 0)))

const methodMax = computed(() =>
  Math.max(1, ...(bundle.value?.payments_by_method.map((m) => Number(m.amount || 0)) || [1])),
)

function money(v: string | number) {
  return Number(v || 0).toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 0 })
}

function moneyExact(v: string | number) {
  return Number(v || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function when(iso: string) {
  try {
    return new Date(iso).toLocaleString()
  } catch {
    return iso
  }
}

function shortDay(isoDate: string) {
  const d = new Date(`${isoDate}T12:00:00Z`)
  return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
}

function periodParams() {
  return {
    start_date: startDate.value,
    end_date: endDate.value,
  }
}

function applyPreset(value: '7' | '14' | '30' | '90' | 'custom') {
  preset.value = value
  if (value === 'custom') return
  const next = defaultRange(Number(value))
  startDate.value = next.start
  endDate.value = next.end
  void loadAnalytics()
}

async function downloadCsv(path: string, filename: string) {
  try {
    const { data } = await http.get(path, {
      params: {
        ...periodParams(),
        action: auditAction.value.trim() || undefined,
        actor: auditActor.value.trim() || undefined,
        entity_type: auditEntity.value.trim() || undefined,
      },
      responseType: 'blob',
    })
    const url = URL.createObjectURL(data)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    a.click()
    URL.revokeObjectURL(url)
  } catch (err) {
    error.value = getErrorMessage(err, 'Export failed')
  }
}

function downloadPdfReport(title: string) {
  const b = bundle.value
  if (!b) {
    toast.warning('Load analytics before exporting a PDF', 'No data')
    return
  }
  try {
  const lines: string[] = [
    `Generated ${new Date().toLocaleString()}`,
    `Period ${startDate.value} → ${endDate.value}`,
    '',
    'Snapshot',
    `  Active jobs: ${b.weekly.active_jobs}`,
    `  Overdue jobs: ${b.weekly.overdue_jobs}`,
    `  Jobs opened (period): ${b.weekly.jobs_opened_period}`,
    `  Jobs collected (period): ${b.weekly.jobs_collected_period}`,
    '',
    'Operations',
    `  WIP: ${b.operations.wip_job_count}`,
    `  Awaiting approval: ${b.operations.awaiting_approval}`,
    `  Awaiting parts: ${b.operations.awaiting_parts}`,
    `  Ready for collection: ${b.operations.ready_for_collection}`,
    ...b.operations.jobs_by_status.map((row) => `  ${row.label}: ${row.count}`),
    '',
    'Financial (KES)',
    `  Invoiced: ${moneyExact(b.financial.invoiced_total)}`,
    `  Collected: ${moneyExact(b.financial.collected_total)}`,
    `  Outstanding: ${moneyExact(b.financial.outstanding_total)}`,
    `  Labour: ${moneyExact(b.financial.labour_invoiced)}`,
    `  Parts: ${moneyExact(b.financial.parts_invoiced)}`,
    `  Other: ${moneyExact(b.financial.other_invoiced)}`,
    `  Paid invoices: ${b.financial.paid_invoice_count}`,
    `  Open invoices: ${b.financial.open_invoice_count}`,
    '',
    'Payments by method',
    ...(b.payments_by_method.length
      ? b.payments_by_method.map((m) => `  ${m.label}: ${moneyExact(m.amount)}`)
      : ['  (none)']),
    '',
    'Staff',
    ...(b.staff.length
      ? b.staff.map(
          (s) =>
            `  ${s.full_name}: ${s.jobs_advised} advised · ${s.jobs_collected} collected · payments ${moneyExact(s.payments_received_amount)}`,
        )
      : ['  (none)']),
  ]
  const slug = title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
  downloadTextPdf(`autobay-${slug}-${startDate.value}-${endDate.value}.pdf`, title, lines)
  toast.success('PDF report downloaded')
  } catch (err) {
    toast.error(getErrorMessage(err, 'Failed to generate PDF'))
  }
}

async function loadAnalytics() {
  loading.value = true
  error.value = null
  try {
    if (startDate.value > endDate.value) {
      error.value = 'Start date must be on or before end date'
      loading.value = false
      return
    }
    const { data } = await http.get<AnalyticsBundle>('/analytics', { params: periodParams() })
    bundle.value = data
    if (selectedStaff.value) {
      selectedStaff.value = data.staff.find((s) => s.user_id === selectedStaff.value?.user_id) || null
    }
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load analytics')
  } finally {
    loading.value = false
  }
}

async function loadAudits() {
  auditLoading.value = true
  auditError.value = null
  try {
    const { data } = await http.get<{ items: AuditRow[]; total: number }>('/audit-logs', {
      params: {
        page: auditPage.value,
        page_size: 30,
        action: auditAction.value.trim() || undefined,
        actor: auditActor.value.trim() || undefined,
        entity_type: auditEntity.value.trim() || undefined,
      },
    })
    audits.value = data.items
    auditTotal.value = data.total
  } catch (err) {
    auditError.value = getErrorMessage(err, 'Failed to load audit logs')
  } finally {
    auditLoading.value = false
  }
}

async function openAudit(row: AuditRow) {
  selectedAudit.value = row
  auditDetailLoading.value = true
  try {
    const { data } = await http.get<AuditRow>(`/audit-logs/${row.id}`)
    selectedAudit.value = data
  } catch {
    selectedAudit.value = row
  } finally {
    auditDetailLoading.value = false
  }
}

watch(tab, (next) => {
  if (next === 'audit') {
    if (!canAudit.value) {
      tab.value = 'overview'
      return
    }
    if (!audits.value.length) void loadAudits()
  }
})

onMounted(() => {
  void loadAnalytics()
})
</script>

<template>
  <div class="min-w-0 space-y-5">
    <PageHero
      eyebrow="Reports"
      title="Analytics"
      subtitle="Business reports, staff performance, finance detail, charts and audit trail."
    >
      <template #actions>
        <div class="grid w-full grid-cols-1 gap-2 sm:flex sm:w-auto sm:flex-wrap sm:items-end">
          <div class="min-w-0">
            <label class="ab-label !mb-1">From</label>
            <input
              v-model="startDate"
              class="ab-input w-full !rounded-xl !py-2 sm:!w-auto"
              type="date"
              @change="preset = 'custom'"
            />
          </div>
          <div class="min-w-0">
            <label class="ab-label !mb-1">To</label>
            <input
              v-model="endDate"
              class="ab-input w-full !rounded-xl !py-2 sm:!w-auto"
              type="date"
              @change="preset = 'custom'"
            />
          </div>
          <button class="ab-btn ab-btn-primary !rounded-xl !py-2" type="button" @click="loadAnalytics">
            Apply
          </button>
          <button class="ab-btn ab-btn-ghost !rounded-xl !py-2" type="button" @click="tab === 'audit' ? loadAudits() : loadAnalytics()">
            Refresh
          </button>
        </div>
      </template>
    </PageHero>

    <div class="flex flex-wrap gap-2">
      <button
        v-for="item in [
          { id: '7', label: '7d' },
          { id: '14', label: '14d' },
          { id: '30', label: '30d' },
          { id: '90', label: '90d' },
        ] as const"
        :key="item.id"
        type="button"
        class="rounded-full px-3 py-1.5 text-xs font-semibold"
        :class="preset === item.id ? 'bg-black text-[#e8c547]' : 'bg-[#f7f3e8] text-black/60'"
        @click="applyPreset(item.id)"
      >
        {{ item.label }}
      </button>
      <span
        class="rounded-full px-3 py-1.5 text-xs font-semibold"
        :class="preset === 'custom' ? 'bg-[#d4af37] text-black' : 'bg-[#f7f3e8] text-black/45'"
      >
        Custom {{ startDate }} → {{ endDate }}
      </span>
    </div>

    <div class="flex gap-2 overflow-x-auto pb-1">
      <button
        v-for="item in tabs"
        :key="item.id"
        type="button"
        class="shrink-0 rounded-full px-4 py-2 text-sm font-semibold transition"
        :class="tab === item.id ? 'bg-[#d4af37] text-black' : 'bg-[#f7f3e8] text-black/65'"
        @click="tab = item.id"
      >
        {{ item.label }}
      </button>
    </div>

    <p v-if="error || auditError" class="rounded-2xl bg-rose-50 px-4 py-3 text-sm text-rose-700">
      {{ error || auditError }}
    </p>

    <!-- OVERVIEW -->
    <template v-if="tab === 'overview'">
      <p v-if="loading" class="text-sm text-black/50">Loading reports…</p>
      <template v-else-if="bundle">
        <section class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <article class="ab-panel p-4">
            <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Invoiced</p>
            <p class="font-display mt-2 text-3xl font-semibold">KES {{ money(bundle.weekly.invoiced_period) }}</p>
          </article>
          <article class="ab-panel p-4">
            <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Collected</p>
            <p class="font-display mt-2 text-3xl font-semibold">KES {{ money(bundle.weekly.collected_period) }}</p>
          </article>
          <article class="ab-panel p-4">
            <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Outstanding AR</p>
            <p class="font-display mt-2 text-3xl font-semibold">KES {{ money(bundle.weekly.outstanding_ar) }}</p>
          </article>
          <article class="ab-panel p-4">
            <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Active / overdue</p>
            <p class="font-display mt-2 text-3xl font-semibold">
              {{ bundle.weekly.active_jobs }}
              <span class="text-lg text-black/35">/ {{ bundle.weekly.overdue_jobs }}</span>
            </p>
          </article>
        </section>

        <section class="grid min-w-0 gap-4 xl:grid-cols-[1.4fr_1fr]">
          <article class="ab-panel min-w-0 max-w-full p-4 sm:p-5">
            <div class="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 class="font-display text-xl font-semibold">Revenue trend</h2>
                <p class="text-sm text-black/50">Invoiced vs collected by day</p>
              </div>
              <div class="flex gap-3 text-xs font-semibold">
                <span class="inline-flex items-center gap-1.5"><span class="h-2.5 w-2.5 rounded-full bg-[#d4af37]" /> Invoiced</span>
                <span class="inline-flex items-center gap-1.5"><span class="h-2.5 w-2.5 rounded-full bg-[#1a3a1f]" /> Collected</span>
              </div>
            </div>
            <div class="mt-5 max-w-full overflow-x-auto overscroll-x-contain pb-1">
            <div class="flex h-48 min-w-[34rem] items-end gap-1.5 sm:min-w-0 sm:gap-2">
              <div
                v-for="point in bundle.series"
                :key="point.date"
                class="group relative flex min-w-0 flex-1 flex-col items-center justify-end gap-1"
              >
                <div class="flex h-40 w-full items-end justify-center gap-0.5">
                  <div
                    class="w-[42%] rounded-t bg-[#d4af37] transition group-hover:brightness-105"
                    :style="{ height: `${Math.max(4, (Number(point.invoiced) / chartMax) * 100)}%` }"
                    :title="`Invoiced KES ${moneyExact(point.invoiced)}`"
                  />
                  <div
                    class="w-[42%] rounded-t bg-[#1a3a1f] transition group-hover:brightness-110"
                    :style="{ height: `${Math.max(4, (Number(point.collected) / chartMax) * 100)}%` }"
                    :title="`Collected KES ${moneyExact(point.collected)}`"
                  />
                </div>
                <p class="truncate text-[10px] text-black/40">{{ shortDay(point.date) }}</p>
              </div>
            </div>
            </div>
          </article>

          <article class="ab-panel min-w-0 space-y-4 p-4 sm:p-5">
            <div>
              <h2 class="font-display text-xl font-semibold">Floor pressure</h2>
              <p class="text-sm text-black/50">WIP {{ bundle.operations.wip_job_count }} · Ready {{ bundle.operations.ready_for_collection }}</p>
            </div>
            <div class="space-y-2">
              <div
                v-for="row in bundle.operations.jobs_by_status.slice(0, 8)"
                :key="row.key"
                class="grid grid-cols-[1fr_3rem] items-center gap-2 sm:grid-cols-[120px_1fr_2.5rem]"
              >
                <p class="truncate text-sm text-black/60">{{ row.label }}</p>
                <div class="hidden h-2 overflow-hidden rounded-full bg-[#f7f3e8] sm:block">
                  <div class="h-full rounded-full bg-[#d4af37]" :style="{ width: `${(row.count / maxStatus) * 100}%` }" />
                </div>
                <p class="text-right text-sm font-semibold">{{ row.count }}</p>
              </div>
            </div>
          </article>
        </section>

        <section class="grid gap-4 lg:grid-cols-3">
          <article class="ab-panel p-5">
            <h2 class="font-display text-lg font-semibold">Period activity</h2>
            <dl class="mt-4 space-y-2.5 text-sm">
              <div class="flex justify-between gap-3"><dt class="text-black/50">Jobs opened</dt><dd class="font-semibold">{{ bundle.weekly.jobs_opened_period }}</dd></div>
              <div class="flex justify-between gap-3"><dt class="text-black/50">Jobs collected</dt><dd class="font-semibold">{{ bundle.weekly.jobs_collected_period }}</dd></div>
              <div class="flex justify-between gap-3"><dt class="text-black/50">Quotes sent / approved</dt><dd class="font-semibold">{{ bundle.weekly.quotations_sent_period }} / {{ bundle.weekly.quotations_approved_period }}</dd></div>
              <div class="flex justify-between gap-3"><dt class="text-black/50">Appointments</dt><dd class="font-semibold">{{ bundle.weekly.appointments_requested_period }}</dd></div>
              <div class="flex justify-between gap-3"><dt class="text-black/50">Customers / vehicles</dt><dd class="font-semibold">{{ bundle.weekly.customers_total }} / {{ bundle.weekly.vehicles_total }}</dd></div>
            </dl>
          </article>
          <article class="ab-panel p-5">
            <h2 class="font-display text-lg font-semibold">Revenue mix</h2>
            <div class="mt-4 flex h-3 overflow-hidden rounded-full">
              <div
                v-for="slice in revenueMix"
                :key="slice.label"
                :style="{ width: `${(slice.amount / mixTotal) * 100}%`, background: slice.color }"
              />
            </div>
            <div class="mt-4 space-y-2 text-sm">
              <div v-for="slice in revenueMix" :key="slice.label" class="flex justify-between gap-3">
                <span class="inline-flex items-center gap-2 text-black/60">
                  <span class="h-2.5 w-2.5 rounded-full" :style="{ background: slice.color }" />
                  {{ slice.label }}
                </span>
                <span class="font-semibold">KES {{ moneyExact(slice.amount) }}</span>
              </div>
            </div>
          </article>
          <article class="ab-panel p-5">
            <h2 class="font-display text-lg font-semibold">Export reports</h2>
            <p class="mt-1 text-sm text-black/50">Excel-ready CSV · PDF download</p>
            <div class="mt-4 grid gap-2">
              <button class="ab-btn ab-btn-primary w-full !rounded-xl" type="button" @click="downloadCsv('/analytics/export/finance.csv', `autobay-finance-${startDate}-${endDate}.csv`)">
                Download finance Excel/CSV
              </button>
              <button class="ab-btn ab-btn-ghost w-full !rounded-xl" type="button" @click="downloadCsv('/analytics/export/staff.csv', `autobay-staff-${startDate}-${endDate}.csv`)">
                Download staff Excel/CSV
              </button>
              <button class="ab-btn ab-btn-ghost w-full !rounded-xl" type="button" @click="downloadPdfReport('AutoBay business report')">
                Download PDF
              </button>
            </div>
          </article>
        </section>
      </template>
    </template>

    <!-- FINANCE -->
    <template v-else-if="tab === 'finance'">
      <p v-if="loading" class="text-sm text-black/50">Loading finance…</p>
      <template v-else-if="bundle">
        <div class="flex flex-wrap gap-2">
          <button class="ab-btn ab-btn-primary !rounded-xl" type="button" @click="downloadCsv('/analytics/export/finance.csv', `autobay-finance-${startDate}-${endDate}.csv`)">
            Excel / CSV
          </button>
          <button class="ab-btn ab-btn-ghost !rounded-xl" type="button" @click="downloadPdfReport('AutoBay finance report')">
            Download PDF
          </button>
        </div>

        <section class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <article class="ab-panel p-4">
            <p class="text-xs font-semibold uppercase text-black/45">Lifetime invoiced</p>
            <p class="font-display mt-2 text-2xl font-semibold">KES {{ moneyExact(bundle.financial.invoiced_total) }}</p>
          </article>
          <article class="ab-panel p-4">
            <p class="text-xs font-semibold uppercase text-black/45">Lifetime collected</p>
            <p class="font-display mt-2 text-2xl font-semibold">KES {{ moneyExact(bundle.financial.collected_total) }}</p>
          </article>
          <article class="ab-panel p-4">
            <p class="text-xs font-semibold uppercase text-black/45">Open AR</p>
            <p class="font-display mt-2 text-2xl font-semibold">KES {{ moneyExact(bundle.financial.outstanding_total) }}</p>
          </article>
          <article class="ab-panel p-4">
            <p class="text-xs font-semibold uppercase text-black/45">Paid / open invoices</p>
            <p class="font-display mt-2 text-2xl font-semibold">{{ bundle.financial.paid_invoice_count }} / {{ bundle.financial.open_invoice_count }}</p>
          </article>
        </section>

        <section class="grid gap-4 xl:grid-cols-2">
          <article class="ab-panel p-5">
            <h2 class="font-display text-xl font-semibold">Payments by method</h2>
            <div class="mt-4 space-y-3">
              <div v-for="row in bundle.payments_by_method" :key="row.key">
                <div class="mb-1 flex justify-between text-sm">
                  <span class="font-medium">{{ row.label }}</span>
                  <span class="font-semibold">KES {{ moneyExact(row.amount) }}</span>
                </div>
                <div class="h-2 overflow-hidden rounded-full bg-[#f7f3e8]">
                  <div class="h-full rounded-full bg-[#d4af37]" :style="{ width: `${(Number(row.amount) / methodMax) * 100}%` }" />
                </div>
              </div>
              <p v-if="!bundle.payments_by_method.length" class="text-sm text-black/45">No verified payments in period.</p>
            </div>
          </article>
          <article class="ab-panel p-5">
            <h2 class="font-display text-xl font-semibold">Line mix</h2>
            <div class="mt-4 space-y-3 text-sm">
              <div v-for="slice in revenueMix" :key="slice.label" class="flex items-center justify-between rounded-xl border border-[#e8dfc4] px-3 py-3">
                <span class="inline-flex items-center gap-2 font-medium">
                  <span class="h-2.5 w-2.5 rounded-full" :style="{ background: slice.color }" />
                  {{ slice.label }}
                </span>
                <span class="font-semibold">KES {{ moneyExact(slice.amount) }}</span>
              </div>
            </div>
          </article>
        </section>

        <section class="ab-panel min-w-0 overflow-hidden">
          <div class="border-b border-[#e8dfc4] px-5 py-4">
            <h2 class="font-display text-xl font-semibold">Invoices in period</h2>
            <p class="text-sm text-black/50">{{ bundle.invoices.length }} invoices</p>
          </div>
          <div class="ab-table-wrap">
            <table class="ab-table">
              <thead>
                <tr>
                  <th>Invoice</th>
                  <th>Customer</th>
                  <th>Job / plate</th>
                  <th>Status</th>
                  <th>Total</th>
                  <th>Paid</th>
                  <th>Balance</th>
                  <th>Staff</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="inv in bundle.invoices" :key="inv.id">
                  <td class="font-semibold">{{ inv.invoice_number }}</td>
                  <td>{{ inv.customer_name || '—' }}</td>
                  <td class="text-sm">{{ inv.job_card_number || '—' }} · {{ inv.vehicle_registration || '—' }}</td>
                  <td><StatusBadge :status="inv.status" /></td>
                  <td class="tabular-nums">{{ moneyExact(inv.total) }}</td>
                  <td class="tabular-nums">{{ moneyExact(inv.amount_paid) }}</td>
                  <td class="tabular-nums font-semibold">{{ moneyExact(inv.balance_due) }}</td>
                  <td class="text-sm text-black/55">{{ inv.created_by_name || '—' }}</td>
                </tr>
              </tbody>
            </table>
            <p v-if="!bundle.invoices.length" class="px-5 py-8 text-center text-sm text-black/45">No invoices in this period.</p>
          </div>
        </section>

        <section class="ab-panel min-w-0 overflow-hidden">
          <div class="border-b border-[#e8dfc4] px-5 py-4">
            <h2 class="font-display text-xl font-semibold">Payments ledger</h2>
          </div>
          <div class="ab-table-wrap">
            <table class="ab-table">
              <thead>
                <tr>
                  <th>When</th>
                  <th>Invoice</th>
                  <th>Method</th>
                  <th>Status</th>
                  <th>Amount</th>
                  <th>Reference</th>
                  <th>Received by</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="pay in bundle.payments" :key="pay.id">
                  <td class="text-sm">{{ when(pay.verified_at || pay.created_at) }}</td>
                  <td class="font-semibold">{{ pay.invoice_number || '—' }}</td>
                  <td>{{ pay.method }}</td>
                  <td><StatusBadge :status="pay.status" /></td>
                  <td class="tabular-nums font-semibold">{{ moneyExact(pay.amount) }}</td>
                  <td class="text-sm text-black/55">{{ pay.reference || '—' }}</td>
                  <td class="text-sm">{{ pay.received_by_name || '—' }}</td>
                </tr>
              </tbody>
            </table>
            <p v-if="!bundle.payments.length" class="px-5 py-8 text-center text-sm text-black/45">No payments in this period.</p>
          </div>
        </section>
      </template>
    </template>

    <!-- STAFF -->
    <template v-else-if="tab === 'staff'">
      <p v-if="loading" class="text-sm text-black/50">Loading staff reports…</p>
      <template v-else-if="bundle">
        <div class="flex flex-wrap gap-2">
          <button class="ab-btn ab-btn-primary !rounded-xl" type="button" @click="downloadCsv('/analytics/export/staff.csv', `autobay-staff-${startDate}-${endDate}.csv`)">
            Excel / CSV
          </button>
          <button class="ab-btn ab-btn-ghost !rounded-xl" type="button" @click="downloadPdfReport('AutoBay staff report')">
            Download PDF
          </button>
        </div>

        <section class="grid gap-4 xl:grid-cols-[1.1fr_0.9fr]">
          <article class="ab-panel overflow-hidden">
            <div class="border-b border-[#e8dfc4] px-5 py-4">
              <h2 class="font-display text-xl font-semibold">Individual staff</h2>
              <p class="text-sm text-black/50">Tap a person for their detailed report</p>
            </div>
            <div class="divide-y divide-[#efe6cf]">
              <button
                v-for="row in bundle.staff"
                :key="row.user_id"
                type="button"
                class="flex w-full items-start justify-between gap-3 px-5 py-4 text-left transition hover:bg-[#faf7f0]"
                :class="selectedStaff?.user_id === row.user_id ? 'bg-[#f7f3e8]' : ''"
                @click="selectedStaff = row"
              >
                <div>
                  <p class="font-semibold text-black">{{ row.full_name }}</p>
                  <p class="text-xs text-black/45">{{ row.roles.map((r) => r.replaceAll('_', ' ')).join(', ') || 'Staff' }}</p>
                </div>
                <div class="text-right text-sm">
                  <p class="font-semibold">KES {{ money(row.payments_received_amount) }}</p>
                  <p class="text-xs text-black/45">{{ row.jobs_advised }} jobs · {{ row.audit_actions }} actions</p>
                </div>
              </button>
              <p v-if="!bundle.staff.length" class="px-5 py-10 text-center text-sm text-black/45">No staff activity in period.</p>
            </div>
          </article>

          <article v-if="selectedStaff" class="ab-panel p-5">
            <p class="text-xs font-semibold uppercase tracking-[0.14em] text-[#b8962d]">Staff report</p>
            <h2 class="font-display mt-1 text-2xl font-semibold">{{ selectedStaff.full_name }}</h2>
            <p class="text-sm text-black/50">{{ selectedStaff.email }}</p>
            <dl class="mt-5 grid grid-cols-2 gap-3 text-sm">
              <div class="rounded-2xl border border-[#e8dfc4] bg-[#faf7f0] p-3">
                <dt class="text-black/45">Jobs advised</dt>
                <dd class="font-display mt-1 text-2xl font-semibold">{{ selectedStaff.jobs_advised }}</dd>
              </div>
              <div class="rounded-2xl border border-[#e8dfc4] bg-[#faf7f0] p-3">
                <dt class="text-black/45">Jobs collected</dt>
                <dd class="font-display mt-1 text-2xl font-semibold">{{ selectedStaff.jobs_collected }}</dd>
              </div>
              <div class="rounded-2xl border border-[#e8dfc4] bg-[#faf7f0] p-3">
                <dt class="text-black/45">Invoices created</dt>
                <dd class="font-display mt-1 text-2xl font-semibold">{{ selectedStaff.invoices_created }}</dd>
              </div>
              <div class="rounded-2xl border border-[#e8dfc4] bg-[#faf7f0] p-3">
                <dt class="text-black/45">Payments taken</dt>
                <dd class="font-display mt-1 text-2xl font-semibold">{{ selectedStaff.payments_received_count }}</dd>
              </div>
              <div class="col-span-2 rounded-2xl border border-[#e8dfc4] bg-black p-4 text-[#f7f3e8]">
                <dt class="text-xs uppercase tracking-wide text-[#e8c547]">Cash / collections handled</dt>
                <dd class="font-display mt-1 text-3xl font-semibold">KES {{ moneyExact(selectedStaff.payments_received_amount) }}</dd>
              </div>
              <div class="col-span-2 rounded-2xl border border-[#e8dfc4] p-3">
                <dt class="text-black/45">Audit actions logged</dt>
                <dd class="mt-1 font-semibold">{{ selectedStaff.audit_actions }}</dd>
              </div>
            </dl>
          </article>
          <article v-else class="ab-panel flex items-center justify-center p-8 text-sm text-black/45">
            Select a staff member to open their report
          </article>
        </section>
      </template>
    </template>

    <!-- AUDIT -->
    <template v-else>
      <form class="ab-panel grid gap-3 p-4 md:grid-cols-[1fr_1fr_1fr_auto]" @submit.prevent="auditPage = 1; loadAudits()">
        <div>
          <label class="ab-label">Action / summary</label>
          <input v-model="auditAction" class="ab-input" placeholder="payment.verified…" />
        </div>
        <div>
          <label class="ab-label">Actor</label>
          <input v-model="auditActor" class="ab-input" placeholder="Victor, email…" />
        </div>
        <div>
          <label class="ab-label">Entity</label>
          <input v-model="auditEntity" class="ab-input" placeholder="invoice, work_order…" />
        </div>
        <div class="flex items-end gap-2">
          <button class="ab-btn ab-btn-primary" type="submit">Search</button>
          <button class="ab-btn ab-btn-ghost" type="button" @click="downloadCsv('/analytics/export/audit.csv', 'autobay-audit.csv')">
            CSV
          </button>
        </div>
      </form>

      <div class="grid gap-4 xl:grid-cols-[1.15fr_0.85fr]">
        <section class="ab-panel overflow-hidden">
          <div class="border-b border-[#e8dfc4] px-5 py-3 text-sm text-black/50">{{ auditTotal }} events · click one for full detail</div>
          <p v-if="auditLoading" class="px-5 py-8 text-sm text-black/50">Loading audit trail…</p>
          <div v-else class="divide-y divide-[#efe6cf]">
            <button
              v-for="row in audits"
              :key="row.id"
              type="button"
              class="flex w-full items-start justify-between gap-3 px-5 py-4 text-left transition hover:bg-[#faf7f0]"
              :class="selectedAudit?.id === row.id ? 'bg-[#f7f3e8]' : ''"
              @click="openAudit(row)"
            >
              <div class="min-w-0">
                <p class="font-semibold text-black">{{ row.summary || row.action }}</p>
                <p class="mt-1 text-sm text-black/50">
                  {{ row.actor_name || 'System' }}
                  <span v-if="row.entity_type"> · {{ row.entity_type }} #{{ row.entity_id }}</span>
                </p>
              </div>
              <div class="shrink-0 text-right">
                <StatusBadge :status="row.action.split('.')[0]?.toUpperCase() || 'EVENT'" />
                <p class="mt-2 text-xs text-black/45">{{ when(row.created_at) }}</p>
              </div>
            </button>
            <p v-if="!audits.length" class="px-5 py-10 text-center text-black/45">No audit events matched.</p>
          </div>
          <div v-if="auditTotal > 30" class="flex items-center justify-between border-t border-[#e8dfc4] px-5 py-3">
            <button
              class="ab-btn ab-btn-ghost !py-1.5"
              type="button"
              :disabled="auditPage <= 1"
              @click="auditPage -= 1; loadAudits()"
            >
              Previous
            </button>
            <p class="text-xs text-black/45">Page {{ auditPage }}</p>
            <button
              class="ab-btn ab-btn-ghost !py-1.5"
              type="button"
              :disabled="auditPage * 30 >= auditTotal"
              @click="auditPage += 1; loadAudits()"
            >
              Next
            </button>
          </div>
        </section>

        <aside class="ab-panel p-5">
          <template v-if="selectedAudit">
            <p class="text-xs font-semibold uppercase tracking-[0.14em] text-[#b8962d]">Event detail</p>
            <h2 class="font-display mt-2 text-2xl font-semibold">{{ selectedAudit.summary || selectedAudit.action }}</h2>
            <p v-if="auditDetailLoading" class="mt-2 text-sm text-black/45">Loading…</p>
            <dl class="mt-5 space-y-3 text-sm">
              <div class="rounded-xl border border-[#e8dfc4] bg-[#faf7f0] px-3 py-3">
                <dt class="text-xs uppercase tracking-wide text-black/40">When</dt>
                <dd class="mt-1 font-semibold">{{ when(selectedAudit.created_at) }}</dd>
              </div>
              <div class="rounded-xl border border-[#e8dfc4] px-3 py-3">
                <dt class="text-xs uppercase tracking-wide text-black/40">Who</dt>
                <dd class="mt-1 font-semibold">{{ selectedAudit.actor_name || 'System' }}</dd>
                <dd class="text-black/50">{{ selectedAudit.actor_email || '—' }}</dd>
                <dd v-if="selectedAudit.actor_user_id" class="text-black/40">User #{{ selectedAudit.actor_user_id }}</dd>
              </div>
              <div class="rounded-xl border border-[#e8dfc4] px-3 py-3">
                <dt class="text-xs uppercase tracking-wide text-black/40">Action</dt>
                <dd class="mt-1 font-semibold">{{ selectedAudit.action }}</dd>
              </div>
              <div class="rounded-xl border border-[#e8dfc4] px-3 py-3">
                <dt class="text-xs uppercase tracking-wide text-black/40">Entity</dt>
                <dd class="mt-1 font-semibold">
                  {{ selectedAudit.entity_type || '—' }}
                  <span v-if="selectedAudit.entity_id"> #{{ selectedAudit.entity_id }}</span>
                </dd>
              </div>
              <div class="rounded-xl border border-[#e8dfc4] px-3 py-3">
                <dt class="text-xs uppercase tracking-wide text-black/40">Summary</dt>
                <dd class="mt-1">{{ selectedAudit.summary || '—' }}</dd>
              </div>
              <div class="rounded-xl border border-[#e8dfc4] px-3 py-3">
                <dt class="text-xs uppercase tracking-wide text-black/40">IP address</dt>
                <dd class="mt-1 font-mono text-xs">{{ selectedAudit.ip_address || 'Not recorded' }}</dd>
              </div>
              <div class="rounded-xl border border-[#e8dfc4] px-3 py-3">
                <dt class="text-xs uppercase tracking-wide text-black/40">Event ID</dt>
                <dd class="mt-1 font-semibold">#{{ selectedAudit.id }}</dd>
              </div>
            </dl>
          </template>
          <div v-else class="flex h-full min-h-48 items-center justify-center text-sm text-black/45">
            Select an audit event to inspect who did what and when
          </div>
        </aside>
      </div>
    </template>

    <!-- Hidden print source -->
    <div id="analytics-print" class="hidden">
      <template v-if="bundle">
        <h2>KPIs</h2>
        <table>
          <tbody>
            <tr><td>Invoiced</td><td>KES {{ moneyExact(bundle.weekly.invoiced_period) }}</td></tr>
            <tr><td>Collected</td><td>KES {{ moneyExact(bundle.weekly.collected_period) }}</td></tr>
            <tr><td>Outstanding AR</td><td>KES {{ moneyExact(bundle.weekly.outstanding_ar) }}</td></tr>
            <tr><td>Active jobs</td><td>{{ bundle.weekly.active_jobs }}</td></tr>
          </tbody>
        </table>
        <h2>Staff</h2>
        <table>
          <thead><tr><th>Name</th><th>Jobs</th><th>Invoices</th><th>Payments</th><th>Actions</th></tr></thead>
          <tbody>
            <tr v-for="s in bundle.staff" :key="s.user_id">
              <td>{{ s.full_name }}</td>
              <td>{{ s.jobs_advised }}</td>
              <td>{{ s.invoices_created }}</td>
              <td>{{ moneyExact(s.payments_received_amount) }}</td>
              <td>{{ s.audit_actions }}</td>
            </tr>
          </tbody>
        </table>
        <h2>Invoices</h2>
        <table>
          <thead><tr><th>Number</th><th>Customer</th><th>Status</th><th>Total</th><th>Balance</th></tr></thead>
          <tbody>
            <tr v-for="inv in bundle.invoices" :key="inv.id">
              <td>{{ inv.invoice_number }}</td>
              <td>{{ inv.customer_name }}</td>
              <td>{{ inv.status }}</td>
              <td>{{ moneyExact(inv.total) }}</td>
              <td>{{ moneyExact(inv.balance_due) }}</td>
            </tr>
          </tbody>
        </table>
      </template>
    </div>
  </div>
</template>
