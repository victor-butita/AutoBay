<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import PageHero from '@/components/ui/PageHero.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'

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
}

interface AuditRow {
  id: number
  actor_user_id?: number | null
  actor_name?: string | null
  action: string
  entity_type?: string | null
  entity_id?: string | null
  summary?: string | null
  created_at: string
}

type Tab = 'kpis' | 'audit'

const tab = ref<Tab>('kpis')
const days = ref(7)
const loading = ref(true)
const error = ref<string | null>(null)
const bundle = ref<AnalyticsBundle | null>(null)

const auditLoading = ref(false)
const auditError = ref<string | null>(null)
const auditAction = ref('')
const audits = ref<AuditRow[]>([])
const auditTotal = ref(0)

const maxStatus = computed(() =>
  Math.max(1, ...(bundle.value?.operations.jobs_by_status.map((s) => s.count) || [1])),
)

const revenueMix = computed(() => {
  if (!bundle.value) return []
  const f = bundle.value.financial
  return [
    { label: 'Labour', amount: Number(f.labour_invoiced), color: '#d4af37' },
    { label: 'Parts', amount: Number(f.parts_invoiced), color: '#1a3a1f' },
    { label: 'Other', amount: Number(f.other_invoiced), color: '#e8dfc4' },
  ]
})

const mixTotal = computed(() => Math.max(1, revenueMix.value.reduce((s, r) => s + r.amount, 0)))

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

async function loadAnalytics() {
  loading.value = true
  error.value = null
  try {
    const { data } = await http.get<AnalyticsBundle>('/analytics', { params: { days: days.value } })
    bundle.value = data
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
        page: 1,
        page_size: 40,
        action: auditAction.value.trim() || undefined,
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

watch(days, () => {
  void loadAnalytics()
})

watch(tab, (next) => {
  if (next === 'audit' && !audits.value.length) void loadAudits()
})

onMounted(() => {
  void loadAnalytics()
})
</script>

<template>
  <div class="space-y-6">
    <PageHero
      eyebrow="Phase 6"
      title="Analytics"
      subtitle="Weekly KPI pack, floor pressure, revenue mix, stock risk and audit trail."
    >
      <template #actions>
        <div class="flex flex-wrap items-center gap-2">
          <select v-model.number="days" class="ab-input !w-auto !rounded-full !py-2">
            <option :value="7">Last 7 days</option>
            <option :value="14">Last 14 days</option>
            <option :value="30">Last 30 days</option>
            <option :value="90">Last 90 days</option>
          </select>
          <button class="ab-btn ab-btn-ghost" type="button" @click="tab === 'kpis' ? loadAnalytics() : loadAudits()">
            Refresh
          </button>
        </div>
      </template>
    </PageHero>

    <div class="flex gap-2">
      <button
        type="button"
        class="rounded-full px-4 py-2 text-sm font-semibold transition"
        :class="tab === 'kpis' ? 'bg-[#d4af37] text-black' : 'bg-[#f7f3e8] text-black/65'"
        @click="tab = 'kpis'"
      >
        KPI pack
      </button>
      <button
        type="button"
        class="rounded-full px-4 py-2 text-sm font-semibold transition"
        :class="tab === 'audit' ? 'bg-[#d4af37] text-black' : 'bg-[#f7f3e8] text-black/65'"
        @click="tab = 'audit'"
      >
        Audit log
      </button>
    </div>

    <p v-if="error || auditError" class="rounded-2xl bg-rose-50 px-4 py-3 text-sm text-rose-700">
      {{ error || auditError }}
    </p>

    <template v-if="tab === 'kpis'">
      <p v-if="loading" class="text-sm text-black/50">Loading KPIs…</p>
      <template v-else-if="bundle">
        <section class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <article class="ab-panel p-5">
            <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Invoiced (period)</p>
            <p class="font-display mt-2 text-3xl font-semibold">KES {{ money(bundle.weekly.invoiced_period) }}</p>
          </article>
          <article class="ab-panel p-5">
            <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Collected (period)</p>
            <p class="font-display mt-2 text-3xl font-semibold">KES {{ money(bundle.weekly.collected_period) }}</p>
          </article>
          <article class="ab-panel p-5">
            <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Outstanding AR</p>
            <p class="font-display mt-2 text-3xl font-semibold">KES {{ money(bundle.weekly.outstanding_ar) }}</p>
          </article>
          <article class="ab-panel p-5">
            <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Active / overdue jobs</p>
            <p class="font-display mt-2 text-3xl font-semibold">
              {{ bundle.weekly.active_jobs }}
              <span class="text-lg text-black/40">/ {{ bundle.weekly.overdue_jobs }}</span>
            </p>
          </article>
        </section>

        <section class="grid gap-4 xl:grid-cols-3">
          <article class="ab-panel space-y-3 p-5 xl:col-span-2">
            <div class="flex items-start justify-between gap-3">
              <div>
                <h2 class="font-display text-xl font-semibold">Operations</h2>
                <p class="text-sm text-black/50">WIP {{ bundle.operations.wip_job_count }} · Ready {{ bundle.operations.ready_for_collection }}</p>
              </div>
              <div class="flex flex-wrap gap-2 text-xs">
                <span class="rounded-full bg-[#f7f3e8] px-3 py-1 font-semibold">Awaiting approval {{ bundle.operations.awaiting_approval }}</span>
                <span class="rounded-full bg-[#f7f3e8] px-3 py-1 font-semibold">Awaiting parts {{ bundle.operations.awaiting_parts }}</span>
              </div>
            </div>
            <div class="space-y-2">
              <div v-for="row in bundle.operations.jobs_by_status" :key="row.key" class="grid grid-cols-[140px_1fr_40px] items-center gap-3">
                <p class="truncate text-sm text-black/60">{{ row.label }}</p>
                <div class="h-2 overflow-hidden rounded-full bg-[#f7f3e8]">
                  <div class="h-full rounded-full bg-[#d4af37]" :style="{ width: `${(row.count / maxStatus) * 100}%` }" />
                </div>
                <p class="text-right text-sm font-semibold">{{ row.count }}</p>
              </div>
              <p v-if="!bundle.operations.jobs_by_status.length" class="text-sm text-black/45">No jobs yet.</p>
            </div>
          </article>

          <article class="ab-panel space-y-4 p-5">
            <div>
              <h2 class="font-display text-xl font-semibold">Period activity</h2>
              <p class="text-sm text-black/50">{{ when(bundle.weekly.period_start) }} → {{ when(bundle.weekly.period_end) }}</p>
            </div>
            <dl class="space-y-3 text-sm">
              <div class="flex justify-between gap-3"><dt class="text-black/50">Jobs opened</dt><dd class="font-semibold">{{ bundle.weekly.jobs_opened_period }}</dd></div>
              <div class="flex justify-between gap-3"><dt class="text-black/50">Jobs collected</dt><dd class="font-semibold">{{ bundle.weekly.jobs_collected_period }}</dd></div>
              <div class="flex justify-between gap-3"><dt class="text-black/50">Quotes sent</dt><dd class="font-semibold">{{ bundle.weekly.quotations_sent_period }}</dd></div>
              <div class="flex justify-between gap-3"><dt class="text-black/50">Quotes approved</dt><dd class="font-semibold">{{ bundle.weekly.quotations_approved_period }}</dd></div>
              <div class="flex justify-between gap-3"><dt class="text-black/50">Appointments</dt><dd class="font-semibold">{{ bundle.weekly.appointments_requested_period }}</dd></div>
              <div class="flex justify-between gap-3"><dt class="text-black/50">Customers / vehicles</dt><dd class="font-semibold">{{ bundle.weekly.customers_total }} / {{ bundle.weekly.vehicles_total }}</dd></div>
            </dl>
          </article>
        </section>

        <section class="grid gap-4 xl:grid-cols-2">
          <article class="ab-panel space-y-4 p-5">
            <div>
              <h2 class="font-display text-xl font-semibold">Financial snapshot</h2>
              <p class="text-sm text-black/50">Lifetime-to-date · {{ bundle.financial.paid_invoice_count }} paid · {{ bundle.financial.open_invoice_count }} open</p>
            </div>
            <div class="grid grid-cols-3 gap-3">
              <div class="rounded-2xl bg-[#faf7f0] p-3">
                <p class="text-xs text-black/45">Invoiced</p>
                <p class="mt-1 font-semibold">{{ moneyExact(bundle.financial.invoiced_total) }}</p>
              </div>
              <div class="rounded-2xl bg-[#eef5ef] p-3">
                <p class="text-xs text-black/45">Collected</p>
                <p class="mt-1 font-semibold">{{ moneyExact(bundle.financial.collected_total) }}</p>
              </div>
              <div class="rounded-2xl bg-[#f7f3e8] p-3">
                <p class="text-xs text-black/45">AR</p>
                <p class="mt-1 font-semibold">{{ moneyExact(bundle.financial.outstanding_total) }}</p>
              </div>
            </div>
            <div>
              <p class="mb-2 text-xs font-semibold uppercase tracking-wide text-black/45">Revenue mix</p>
              <div class="flex h-3 overflow-hidden rounded-full">
                <div
                  v-for="slice in revenueMix"
                  :key="slice.label"
                  :style="{ width: `${(slice.amount / mixTotal) * 100}%`, background: slice.color }"
                />
              </div>
              <div class="mt-3 grid gap-2 sm:grid-cols-3">
                <div v-for="slice in revenueMix" :key="slice.label" class="text-sm">
                  <span class="mr-2 inline-block h-2.5 w-2.5 rounded-full" :style="{ background: slice.color }" />
                  {{ slice.label }} · {{ moneyExact(slice.amount) }}
                </div>
              </div>
            </div>
          </article>

          <article class="ab-panel space-y-4 p-5">
            <div>
              <h2 class="font-display text-xl font-semibold">Inventory risk</h2>
              <p class="text-sm text-black/50">
                {{ bundle.inventory.parts_count }} parts · stock value KES {{ moneyExact(bundle.inventory.valuation_at_buy) }}
              </p>
            </div>
            <div class="flex flex-wrap gap-2 text-sm">
              <span class="rounded-full bg-rose-50 px-3 py-1 font-semibold text-rose-700">
                Low stock {{ bundle.weekly.low_stock_parts }}
              </span>
              <span class="rounded-full bg-[#f7f3e8] px-3 py-1 font-semibold">
                Reserved KES {{ moneyExact(bundle.inventory.reserved_value) }}
              </span>
            </div>
            <div class="divide-y divide-[#efe6cf] rounded-2xl border border-[#e8dfc4]">
              <div
                v-for="part in bundle.inventory.low_stock"
                :key="part.id"
                class="flex items-center justify-between gap-3 px-4 py-3 text-sm"
              >
                <div>
                  <p class="font-semibold">{{ part.sku }} · {{ part.name }}</p>
                  <p class="text-black/45">Min {{ part.min_level }}</p>
                </div>
                <p class="font-semibold text-rose-700">{{ part.qty_available }} avail</p>
              </div>
              <p v-if="!bundle.inventory.low_stock.length" class="px-4 py-8 text-center text-black/45">No low-stock alerts.</p>
            </div>
          </article>
        </section>
      </template>
    </template>

    <template v-else>
      <form class="ab-panel flex flex-wrap items-end gap-3 p-4" @submit.prevent="loadAudits">
        <div class="min-w-[220px] flex-1">
          <label class="ab-label">Filter by action</label>
          <input v-model="auditAction" class="ab-input" placeholder="payment.verified, invoice.created…" />
        </div>
        <button class="ab-btn ab-btn-primary" type="submit">Search</button>
      </form>

      <p v-if="auditLoading" class="text-sm text-black/50">Loading audit trail…</p>
      <section v-else class="ab-panel overflow-hidden">
        <div class="border-b border-[#e8dfc4] px-5 py-3 text-sm text-black/50">{{ auditTotal }} events</div>
        <div class="divide-y divide-[#efe6cf]">
          <article v-for="row in audits" :key="row.id" class="flex flex-wrap items-start justify-between gap-3 px-5 py-4">
            <div>
              <p class="font-semibold">{{ row.summary || row.action }}</p>
              <p class="mt-1 text-sm text-black/50">
                {{ row.actor_name || 'System' }}
                <span v-if="row.entity_type"> · {{ row.entity_type }} #{{ row.entity_id }}</span>
              </p>
            </div>
            <div class="text-right">
              <StatusBadge :status="row.action.split('.')[0]?.toUpperCase() || 'EVENT'" />
              <p class="mt-2 text-xs text-black/45">{{ when(row.created_at) }}</p>
            </div>
          </article>
          <p v-if="!audits.length" class="px-5 py-10 text-center text-black/45">No audit events matched.</p>
        </div>
      </section>
    </template>
  </div>
</template>
