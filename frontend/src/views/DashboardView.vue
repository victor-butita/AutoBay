<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { http } from '@/api/http'
import { useAuthStore } from '@/stores/auth'
import type { CustomerListResponse, VehicleListResponse, WorkOrder, WorkOrderListResponse, WorkshopBoardResponse } from '@/types/api'

const auth = useAuthStore()
const loading = ref(true)
const customerTotal = ref(0)
const vehicleTotal = ref(0)
const activeJobs = ref(0)
const collectedPeriod = ref<number | null>(null)
const outstandingAr = ref<number | null>(null)
/** Cashier, manager, owner, administrator — monetary KPIs */
const canViewFinance = computed(
  () => auth.hasPermission('finance.read') || auth.hasPermission('system.admin'),
)
const recentJobs = ref<WorkOrder[]>([])
const statusCounts = ref({
  inspection: 0,
  inProgress: 0,
  awaitingParts: 0,
  quality: 0,
  completed: 0,
})

function money(v: number) {
  return v.toLocaleString(undefined, { maximumFractionDigits: 0 })
}

const greetingName = computed(() => {
  const parts = (auth.user?.full_name || '').trim().split(/\s+/).filter(Boolean)
  if (!parts.length) return 'there'
  if (parts.length > 1 && /autobay|garage|admin/i.test(parts[0])) return parts[1]
  return parts[0]
})

const totalTracked = computed(
  () =>
    statusCounts.value.inspection +
    statusCounts.value.inProgress +
    statusCounts.value.awaitingParts +
    statusCounts.value.quality +
    statusCounts.value.completed,
)

const donutStyle = computed(() => {
  const total = Math.max(totalTracked.value, 1)
  const parts = [
    { value: statusCounts.value.inProgress, color: '#d4af37' },
    { value: statusCounts.value.inspection, color: '#e8dfc4' },
    { value: statusCounts.value.awaitingParts, color: '#f3efe4' },
    { value: statusCounts.value.quality + statusCounts.value.completed, color: '#1a3a1f' },
  ]
  let offset = 0
  const stops = parts.map((part) => {
    const pct = (part.value / total) * 100
    const start = offset
    offset += pct
    return `${part.color} ${start}% ${offset}%`
  })
  if (!totalTracked.value) return { background: 'conic-gradient(#e8dfc4 0 100%)' }
  return { background: `conic-gradient(${stops.join(', ')})` }
})

onMounted(async () => {
  try {
    const [customers, vehicles, jobs, board, analytics] = await Promise.all([
      http.get<CustomerListResponse>('/customers', { params: { page: 1, page_size: 1 } }).catch(() => null),
      http.get<VehicleListResponse>('/vehicles', { params: { page: 1, page_size: 1 } }).catch(() => null),
      http.get<WorkOrderListResponse>('/work-orders', { params: { page: 1, page_size: 5 } }).catch(() => null),
      http.get<WorkshopBoardResponse>('/work-orders/board').catch(() => null),
      canViewFinance.value
        ? http
            .get<{ weekly: { collected_period: string | number; outstanding_ar: string | number; active_jobs: number } }>(
              '/analytics',
              { params: { days: 30 } },
            )
            .catch(() => null)
        : Promise.resolve(null),
    ])
    customerTotal.value = customers?.data.total ?? 0
    vehicleTotal.value = vehicles?.data.total ?? 0
    recentJobs.value = jobs?.data.items ?? []
    const cols = board?.data.columns
    if (cols) {
      statusCounts.value = {
        inspection: (cols.INSPECTION_PENDING?.length || 0) + (cols.RECEIVED?.length || 0) + (cols.DIAGNOSIS_IN_PROGRESS?.length || 0),
        inProgress: cols.IN_PROGRESS?.length || 0,
        awaitingParts: (cols.AWAITING_PARTS?.length || 0) + (cols.AWAITING_CUSTOMER_APPROVAL?.length || 0),
        quality: cols.QUALITY_CHECK?.length || 0,
        completed: cols.READY_FOR_COLLECTION?.length || 0,
      }
      activeJobs.value =
        statusCounts.value.inspection +
        statusCounts.value.inProgress +
        statusCounts.value.awaitingParts +
        statusCounts.value.quality
    }
    if (canViewFinance.value && analytics?.data?.weekly) {
      collectedPeriod.value = Number(analytics.data.weekly.collected_period || 0)
      outstandingAr.value = Number(analytics.data.weekly.outstanding_ar || 0)
      if (analytics.data.weekly.active_jobs != null) {
        activeJobs.value = analytics.data.weekly.active_jobs
      }
    }
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="space-y-6">
    <section class="ab-fade-up flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#b8962d]">Dashboard</p>
        <h1 class="font-display mt-1 text-3xl font-semibold tracking-tight text-black sm:text-4xl">
          Welcome back, {{ greetingName }}!
        </h1>
        <p class="mt-2 text-sm text-black/55">A bright operations view of customers, jobs and workshop movement.</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <RouterLink class="ab-btn ab-btn-primary" :to="{ name: 'reception' }">New job card</RouterLink>
        <RouterLink class="ab-btn ab-btn-ghost" :to="{ name: 'workshop' }">Workshop</RouterLink>
      </div>
    </section>

    <section class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <article class="ab-panel ab-fade-up flex items-center gap-4 p-4 sm:p-5">
        <span class="ab-kpi-icon" aria-hidden="true">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
            <circle cx="9" cy="7" r="4" />
            <path d="M22 21v-2a4 4 0 0 0-3-3.87" />
            <path d="M16 3.13a4 4 0 0 1 0 7.75" />
          </svg>
        </span>
        <div class="min-w-0">
          <p class="text-xs font-semibold uppercase tracking-[0.12em] text-black/45">Customers</p>
          <p class="font-display mt-1 text-3xl font-semibold text-black sm:text-4xl">{{ loading ? '—' : customerTotal }}</p>
        </div>
      </article>
      <article class="ab-panel ab-fade-up ab-fade-up-delay-1 flex items-center gap-4 p-4 sm:p-5">
        <span class="ab-kpi-icon" aria-hidden="true">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <circle cx="12" cy="12" r="3" />
            <path d="M12 1v2M12 21v2M4.2 4.2l1.4 1.4M18.4 18.4l1.4 1.4M1 12h2M21 12h2M4.2 19.8l1.4-1.4M18.4 5.6l1.4-1.4" />
          </svg>
        </span>
        <div class="min-w-0">
          <p class="text-xs font-semibold uppercase tracking-[0.12em] text-black/45">Active jobs</p>
          <p class="font-display mt-1 text-3xl font-semibold text-black sm:text-4xl">{{ loading ? '—' : activeJobs }}</p>
        </div>
      </article>
      <article class="ab-panel ab-fade-up ab-fade-up-delay-2 flex items-center gap-4 p-4 sm:p-5">
        <span class="ab-kpi-icon" aria-hidden="true">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <path d="M5 17h14v-5H5v5z" />
            <path d="M7 12V9l3-3h4l3 3v3" />
            <circle cx="8.5" cy="17" r="1.5" />
            <circle cx="15.5" cy="17" r="1.5" />
          </svg>
        </span>
        <div class="min-w-0">
          <p class="text-xs font-semibold uppercase tracking-[0.12em] text-black/45">Vehicles</p>
          <p class="font-display mt-1 text-3xl font-semibold text-black sm:text-4xl">{{ loading ? '—' : vehicleTotal }}</p>
        </div>
      </article>
      <article
        v-if="canViewFinance"
        class="ab-panel ab-fade-up ab-fade-up-delay-3 flex items-center gap-4 p-4 sm:p-5"
      >
        <span class="ab-kpi-icon" aria-hidden="true">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <rect x="3" y="6" width="18" height="12" rx="2" />
            <path d="M3 10h18" />
            <path d="M8 15h4" />
          </svg>
        </span>
        <div class="min-w-0">
          <p class="text-xs font-semibold uppercase tracking-[0.12em] text-black/45">Collected (30d)</p>
          <p class="font-display mt-1 text-2xl font-semibold text-black sm:text-3xl">
            {{ loading || collectedPeriod == null ? '—' : `KES ${money(collectedPeriod)}` }}
          </p>
          <p class="mt-0.5 text-xs text-black/40">
            AR {{ outstandingAr == null ? '—' : `KES ${money(outstandingAr)}` }}
          </p>
        </div>
      </article>
      <article
        v-else
        class="ab-panel ab-fade-up ab-fade-up-delay-3 flex items-center gap-4 p-4 sm:p-5"
      >
        <span class="ab-kpi-icon" aria-hidden="true">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
            <path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
            <rect x="4" y="7" width="16" height="13" rx="2" />
          </svg>
        </span>
        <div class="min-w-0">
          <p class="text-xs font-semibold uppercase tracking-[0.12em] text-black/45">Workshop focus</p>
          <p class="font-display mt-1 text-2xl font-semibold text-black sm:text-3xl">
            {{ loading ? '—' : statusCounts.inProgress }}
          </p>
          <p class="mt-0.5 text-xs text-black/40">Jobs in bay right now</p>
        </div>
      </article>
    </section>

    <section class="grid gap-4 xl:grid-cols-[1.3fr_0.9fr]">
      <article class="ab-panel p-5">
        <h2 class="font-display text-xl font-semibold text-black">Floor overview</h2>
        <p class="text-sm text-black/50">Live job mix</p>
        <div class="mt-5 grid gap-4 md:grid-cols-[170px_1fr] md:items-center">
          <div class="relative mx-auto h-40 w-40 rounded-full" :style="donutStyle">
            <div class="absolute inset-5 flex flex-col items-center justify-center rounded-full bg-white">
              <p class="text-xs uppercase tracking-[0.12em] text-black/40">Jobs</p>
              <p class="font-display text-3xl font-semibold text-black">{{ totalTracked }}</p>
            </div>
          </div>
          <div class="grid gap-2 sm:grid-cols-2">
            <div class="rounded-xl border border-[#e8dfc4] bg-[#f7f3e8] px-3 py-3">
              <p class="text-xs text-black/45">In progress</p>
              <p class="mt-1 font-semibold text-black">{{ statusCounts.inProgress }}</p>
            </div>
            <div class="rounded-xl border border-[#e8dfc4] px-3 py-3">
              <p class="text-xs text-black/45">Inspection</p>
              <p class="mt-1 font-semibold text-black">{{ statusCounts.inspection }}</p>
            </div>
            <div class="rounded-xl border border-[#e8dfc4] px-3 py-3">
              <p class="text-xs text-black/45">Waiting</p>
              <p class="mt-1 font-semibold text-black">{{ statusCounts.awaitingParts }}</p>
            </div>
            <div class="rounded-xl border border-[#e8dfc4] px-3 py-3">
              <p class="text-xs text-black/45">Quality / ready</p>
              <p class="mt-1 font-semibold text-black">{{ statusCounts.quality + statusCounts.completed }}</p>
            </div>
          </div>
        </div>
      </article>

      <article class="overflow-hidden rounded-[1.25rem] border border-[#e8dfc4] bg-[#f7f3e8] p-5 text-black">
        <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#b8962d]">AutoBay care</p>
        <h2 class="font-display mt-3 text-3xl font-semibold leading-tight">Keep every bay in top shape.</h2>
        <p class="mt-3 text-sm leading-relaxed text-black/60">
          Bright workflows from gate intake to ready-for-collection.
        </p>
        <div class="mt-6">
          <RouterLink class="ab-btn ab-btn-primary" :to="{ name: 'reception' }">Start reception</RouterLink>
        </div>
      </article>
    </section>

    <section class="grid gap-4 lg:grid-cols-[0.9fr_1.1fr]">
      <article class="ab-panel p-5">
        <h2 class="font-display text-xl font-semibold text-black">Quick actions</h2>
        <div class="mt-4 grid gap-3 sm:grid-cols-2">
          <RouterLink class="rounded-2xl border border-[#d4af37]/50 bg-[#f7f3e8] px-4 py-4 font-semibold text-black" :to="{ name: 'reception' }">
            New job card
          </RouterLink>
          <RouterLink class="rounded-2xl border border-[#e8dfc4] px-4 py-4 font-semibold text-black hover:border-[#d4af37]/50 hover:bg-[#faf7f0]" :to="{ name: 'workshop' }">
            Workshop board
          </RouterLink>
          <RouterLink class="rounded-2xl border border-[#e8dfc4] px-4 py-4 font-semibold text-black hover:border-[#d4af37]/50 hover:bg-[#faf7f0]" :to="{ name: 'billing' }">
            Open POS
          </RouterLink>
          <RouterLink class="rounded-2xl border border-[#e8dfc4] px-4 py-4 font-semibold text-black hover:border-[#d4af37]/50 hover:bg-[#faf7f0]" :to="{ name: 'analytics' }">
            Analytics
          </RouterLink>
        </div>
      </article>

      <article class="ab-panel p-5">
        <div class="mb-3 flex items-center justify-between">
          <h2 class="font-display text-xl font-semibold text-black">Recent job cards</h2>
          <RouterLink class="text-sm font-semibold text-[#b8962d]" :to="{ name: 'jobs' }">View all</RouterLink>
        </div>
        <div class="space-y-2">
          <button
            v-for="job in recentJobs"
            :key="job.id"
            class="flex w-full items-center justify-between gap-3 rounded-2xl border border-[#e8dfc4] px-3 py-3 text-left transition hover:border-[#d4af37]/50 hover:bg-[#faf7f0]"
            type="button"
            @click="$router.push({ name: 'job-detail', params: { id: job.id } })"
          >
            <div>
              <p class="font-semibold text-black">{{ job.job_card_number }} · {{ job.vehicle_registration }}</p>
              <p class="text-sm text-black/50">{{ job.customer_name }} — {{ job.reported_issue }}</p>
            </div>
            <span class="rounded-full bg-[#f7f3e8] px-2.5 py-1 text-[0.65rem] font-bold uppercase tracking-wide text-black">
              {{ job.status.replaceAll('_', ' ') }}
            </span>
          </button>
          <p v-if="!loading && !recentJobs.length" class="py-8 text-center text-black/45">No jobs yet.</p>
        </div>
      </article>
    </section>
  </div>
</template>
