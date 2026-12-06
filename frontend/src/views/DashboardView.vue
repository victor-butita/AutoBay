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
const recentJobs = ref<WorkOrder[]>([])
const statusCounts = ref({
  inspection: 0,
  inProgress: 0,
  awaitingParts: 0,
  quality: 0,
  completed: 0,
})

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

const donutSegments = computed(() => {
  const total = Math.max(totalTracked.value, 1)
  const parts = [
    { key: 'inProgress', value: statusCounts.value.inProgress, color: '#d4af37' },
    { key: 'inspection', value: statusCounts.value.inspection, color: '#2d5a34' },
    { key: 'awaitingParts', value: statusCounts.value.awaitingParts, color: '#1a3a1f' },
    { key: 'quality', value: statusCounts.value.quality, color: '#8fa894' },
    { key: 'completed', value: statusCounts.value.completed, color: '#c6d6c8' },
  ]
  let offset = 0
  return parts.map((part) => {
    const pct = (part.value / total) * 100
    const segment = { ...part, pct, offset }
    offset += pct
    return segment
  })
})

const donutStyle = computed(() => {
  if (!totalTracked.value) {
    return { background: 'conic-gradient(#e7ebe6 0 100%)' }
  }
  const stops = donutSegments.value
    .map((s) => `${s.color} ${s.offset}% ${s.offset + s.pct}%`)
    .join(', ')
  return { background: `conic-gradient(${stops})` }
})

onMounted(async () => {
  try {
    const [customers, vehicles, jobs, board] = await Promise.all([
      http.get<CustomerListResponse>('/customers', { params: { page: 1, page_size: 1 } }),
      http.get<VehicleListResponse>('/vehicles', { params: { page: 1, page_size: 1 } }),
      http.get<WorkOrderListResponse>('/work-orders', { params: { page: 1, page_size: 5 } }),
      http.get<WorkshopBoardResponse>('/work-orders/board'),
    ])
    customerTotal.value = customers.data.total
    vehicleTotal.value = vehicles.data.total
    recentJobs.value = jobs.data.items
    const cols = board.data.columns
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
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="space-y-6">
    <section class="ab-fade-up flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#1a3a1f]">Dashboard</p>
        <h1 class="font-display mt-1 text-3xl font-semibold tracking-tight text-black sm:text-4xl">
          Welcome back, {{ greetingName }}!
        </h1>
        <p class="mt-2 text-sm text-neutral-500">Garage performance and floor movement at a glance.</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <RouterLink class="ab-btn ab-btn-primary" :to="{ name: 'reception' }">New job card</RouterLink>
        <RouterLink class="ab-btn ab-btn-forest" :to="{ name: 'workshop' }">Workshop</RouterLink>
      </div>
    </section>

    <section class="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <article class="ab-panel ab-fade-up p-5">
        <div class="flex items-start justify-between">
          <div>
            <p class="text-xs font-semibold uppercase tracking-[0.12em] text-neutral-500">Total customers</p>
            <p class="font-display mt-3 text-4xl font-semibold text-black">{{ loading ? '—' : customerTotal }}</p>
          </div>
          <span class="ab-kpi-icon">👥</span>
        </div>
      </article>
      <article class="ab-panel ab-fade-up ab-fade-up-delay-1 p-5">
        <div class="flex items-start justify-between">
          <div>
            <p class="text-xs font-semibold uppercase tracking-[0.12em] text-neutral-500">Active jobs</p>
            <p class="font-display mt-3 text-4xl font-semibold text-black">{{ loading ? '—' : activeJobs }}</p>
          </div>
          <span class="ab-kpi-icon gold">⚙</span>
        </div>
      </article>
      <article class="ab-panel ab-fade-up ab-fade-up-delay-2 p-5">
        <div class="flex items-start justify-between">
          <div>
            <p class="text-xs font-semibold uppercase tracking-[0.12em] text-neutral-500">Vehicles</p>
            <p class="font-display mt-3 text-4xl font-semibold text-black">{{ loading ? '—' : vehicleTotal }}</p>
          </div>
          <span class="ab-kpi-icon">🚗</span>
        </div>
      </article>
      <article class="ab-panel ab-fade-up ab-fade-up-delay-3 p-5">
        <div class="flex items-start justify-between">
          <div>
            <p class="text-xs font-semibold uppercase tracking-[0.12em] text-neutral-500">Revenue (MTD)</p>
            <p class="font-display mt-3 text-4xl font-semibold text-black">—</p>
            <p class="mt-1 text-xs text-neutral-400">Billing module coming next</p>
          </div>
          <span class="ab-kpi-icon gold">KES</span>
        </div>
      </article>
    </section>

    <section class="grid gap-4 xl:grid-cols-[1.35fr_0.9fr]">
      <article class="ab-panel p-5">
        <div class="mb-4 flex items-center justify-between">
          <div>
            <h2 class="font-display text-xl font-semibold text-black">Floor overview</h2>
            <p class="text-sm text-neutral-500">Live job mix across workshop stages</p>
          </div>
        </div>
        <div class="grid gap-4 md:grid-cols-[180px_1fr] md:items-center">
          <div class="relative mx-auto h-40 w-40 rounded-full" :style="donutStyle">
            <div class="absolute inset-5 flex flex-col items-center justify-center rounded-full bg-white">
              <p class="text-xs uppercase tracking-[0.14em] text-neutral-400">Jobs</p>
              <p class="font-display text-3xl font-semibold text-black">{{ totalTracked }}</p>
            </div>
          </div>
          <div class="grid gap-2 sm:grid-cols-2">
            <div class="rounded-xl border border-[#e7ebe6] px-3 py-3">
              <p class="text-xs text-neutral-500">In progress</p>
              <p class="mt-1 font-semibold text-[#b8942b]">{{ statusCounts.inProgress }}</p>
            </div>
            <div class="rounded-xl border border-[#e7ebe6] px-3 py-3">
              <p class="text-xs text-neutral-500">Inspection</p>
              <p class="mt-1 font-semibold text-[#2d5a34]">{{ statusCounts.inspection }}</p>
            </div>
            <div class="rounded-xl border border-[#e7ebe6] px-3 py-3">
              <p class="text-xs text-neutral-500">Waiting parts / approval</p>
              <p class="mt-1 font-semibold text-[#1a3a1f]">{{ statusCounts.awaitingParts }}</p>
            </div>
            <div class="rounded-xl border border-[#e7ebe6] px-3 py-3">
              <p class="text-xs text-neutral-500">Quality / ready</p>
              <p class="mt-1 font-semibold text-neutral-700">{{ statusCounts.quality + statusCounts.completed }}</p>
            </div>
          </div>
        </div>
      </article>

      <article class="overflow-hidden rounded-[1.15rem] bg-[#1a3a1f] p-5 text-white shadow-[0_18px_40px_-24px_rgba(26,58,31,0.8)]">
        <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#d4af37]">AutoBay care</p>
        <h2 class="font-display mt-3 text-3xl font-semibold leading-tight">Keep every bay in top shape.</h2>
        <p class="mt-3 text-sm leading-relaxed text-white/70">
          Move vehicles from gate intake to ready-for-collection with clear ownership and status.
        </p>
        <div class="mt-6 flex flex-wrap gap-2">
          <RouterLink class="ab-btn ab-btn-primary" :to="{ name: 'reception' }">Start reception</RouterLink>
          <RouterLink class="ab-btn ab-btn-ghost !border-white/15 !bg-white/5 !text-white" :to="{ name: 'jobs' }">
            View job cards
          </RouterLink>
        </div>
      </article>
    </section>

    <section class="grid gap-4 lg:grid-cols-[0.9fr_1.1fr]">
      <article class="ab-panel p-5">
        <h2 class="font-display text-xl font-semibold text-black">Quick actions</h2>
        <div class="mt-4 grid gap-3 sm:grid-cols-2">
          <RouterLink class="rounded-2xl border border-[#e7ebe6] bg-[#fbf8ef] px-4 py-4 font-semibold text-black transition hover:border-[#d4af37]" :to="{ name: 'reception' }">
            New job card
          </RouterLink>
          <RouterLink class="rounded-2xl border border-[#e7ebe6] px-4 py-4 font-semibold text-black transition hover:border-[#d4af37]" :to="{ name: 'workshop' }">
            Workshop board
          </RouterLink>
          <RouterLink class="rounded-2xl border border-[#e7ebe6] px-4 py-4 font-semibold text-black transition hover:border-[#d4af37]" :to="{ name: 'customers' }">
            Add customer
          </RouterLink>
          <div class="rounded-2xl border border-dashed border-[#d8ddd6] px-4 py-4 text-neutral-400">
            Generate invoice
            <p class="mt-1 text-xs">Phase 5</p>
          </div>
        </div>
      </article>

      <article class="ab-panel p-5">
        <div class="mb-3 flex items-center justify-between">
          <h2 class="font-display text-xl font-semibold text-black">Recent job cards</h2>
          <RouterLink class="text-sm font-semibold text-[#1a3a1f]" :to="{ name: 'jobs' }">View all</RouterLink>
        </div>
        <div class="space-y-2">
          <button
            v-for="job in recentJobs"
            :key="job.id"
            class="flex w-full items-center justify-between gap-3 rounded-2xl border border-[#e7ebe6] px-3 py-3 text-left transition hover:border-[#d4af37] hover:bg-[#fbf8ef]"
            type="button"
            @click="$router.push({ name: 'job-detail', params: { id: job.id } })"
          >
            <div>
              <p class="font-semibold text-black">{{ job.job_card_number }} · {{ job.vehicle_registration }}</p>
              <p class="text-sm text-neutral-500">{{ job.customer_name }} — {{ job.reported_issue }}</p>
            </div>
            <span class="rounded-full bg-[#e8f0e9] px-2.5 py-1 text-[0.65rem] font-bold uppercase tracking-wide text-[#1a3a1f]">
              {{ job.status.replaceAll('_', ' ') }}
            </span>
          </button>
          <p v-if="!loading && !recentJobs.length" class="py-8 text-center text-neutral-500">No jobs yet.</p>
        </div>
      </article>
    </section>
  </div>
</template>
