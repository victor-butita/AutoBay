<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import type { WorkOrder, WorkshopBoardResponse } from '@/types/api'

const router = useRouter()
const columns = ref<Record<string, WorkOrder[]>>({})
const loading = ref(true)
const error = ref<string | null>(null)

const boardColumns = [
  {
    key: 'inspection',
    title: 'Inspection',
    statuses: ['RECEIVED', 'INSPECTION_PENDING', 'DIAGNOSIS_IN_PROGRESS'],
    header: 'bg-[#f7f3e8] text-black border-[#e8dfc4]',
    card: 'border-[#e8dfc4] bg-white hover:border-[#d4af37]/50',
  },
  {
    key: 'inProgress',
    title: 'In progress',
    statuses: ['APPROVED', 'IN_PROGRESS'],
    header: 'bg-[#f7f3e8] text-black border-[#d4af37]/50',
    card: 'border-[#e8dfc4] bg-white hover:border-[#d4af37]/60',
  },
  {
    key: 'awaitingParts',
    title: 'Awaiting parts',
    statuses: ['AWAITING_PARTS', 'AWAITING_CUSTOMER_APPROVAL', 'ON_HOLD'],
    header: 'bg-white text-black border-[#e8dfc4]',
    card: 'border-[#e8dfc4] bg-white hover:border-[#d4af37]/50',
  },
  {
    key: 'quality',
    title: 'Quality check',
    statuses: ['QUALITY_CHECK', 'COMPLETED', 'READY_FOR_COLLECTION'],
    header: 'bg-[#eef5ef] text-black border-[#c5d6c8]',
    card: 'border-[#e7ebe6] bg-white hover:border-[#1a3a1f]/30',
  },
]

const totalOnFloor = computed(() =>
  boardColumns.reduce((sum, col) => sum + jobsFor(col.statuses).length, 0),
)

function jobsFor(statuses: string[]) {
  return statuses.flatMap((status) => columns.value[status] || [])
}

async function loadBoard() {
  loading.value = true
  error.value = null
  try {
    const { data } = await http.get<WorkshopBoardResponse>('/work-orders/board')
    columns.value = data.columns
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load workshop board')
  } finally {
    loading.value = false
  }
}

onMounted(() => void loadBoard())
</script>

<template>
  <div class="space-y-6">
    <section class="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#b8962d]">Workshop management</p>
        <h1 class="font-display mt-1 text-2xl font-semibold text-black sm:text-4xl">Bay board</h1>
        <p class="mt-2 text-sm text-black/55">
          {{ loading ? 'Loading…' : `${totalOnFloor} active jobs across the floor` }}
        </p>
      </div>
      <div class="flex flex-wrap gap-2">
        <button class="ab-btn ab-btn-ghost !px-3 !py-2" type="button" @click="loadBoard">Refresh</button>
        <RouterLink class="ab-btn ab-btn-primary !px-3 !py-2" :to="{ name: 'reception' }">+ Add job</RouterLink>
      </div>
    </section>

    <p v-if="error" class="rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">{{ error }}</p>

    <div class="-mx-3 overflow-x-auto overscroll-x-contain pb-2 sm:-mx-1" style="-webkit-overflow-scrolling: touch">
      <div class="flex min-w-max gap-3 px-3 sm:gap-4 sm:px-1">
        <section
          v-for="col in boardColumns"
          :key="col.key"
          class="w-[min(86vw,300px)] shrink-0 overflow-hidden rounded-[1.25rem] border border-[#e8dfc4] bg-white shadow-[0_14px_28px_-24px_rgba(26,26,26,0.16)] sm:w-[300px]"
        >
          <div class="flex items-center justify-between border-b px-4 py-3" :class="col.header">
            <h2 class="font-display text-lg font-semibold">{{ col.title }}</h2>
            <span class="rounded-full bg-black/5 px-2.5 py-0.5 text-xs font-bold text-black">
              {{ jobsFor(col.statuses).length }}
            </span>
          </div>

          <div class="space-y-3 p-3">
            <button
              v-for="job in jobsFor(col.statuses)"
              :key="job.id"
              class="w-full rounded-2xl border px-3 py-3 text-left text-black transition hover:-translate-y-0.5"
              :class="col.card"
              type="button"
              @click="router.push({ name: 'job-detail', params: { id: job.id } })"
            >
              <div class="flex items-start justify-between gap-2">
                <p class="font-semibold">{{ job.job_card_number }}</p>
                <span class="text-[0.65rem] font-bold uppercase tracking-wide text-black/50">{{ job.priority }}</span>
              </div>
              <p class="mt-1 font-display text-lg font-semibold tracking-wide">{{ job.vehicle_registration }}</p>
              <p class="mt-1 text-sm text-black/55">{{ job.vehicle_label }}</p>
              <p class="mt-2 line-clamp-2 text-sm text-black/60">{{ job.reported_issue }}</p>
              <div v-if="job.tracking" class="mt-3">
                <div class="flex items-center justify-between gap-2 text-[11px]">
                  <span class="font-semibold text-[#8a6d1d]">{{ job.tracking.current_stage_label }}</span>
                  <span class="font-semibold text-black/45">{{ job.tracking.percent_complete }}%</span>
                </div>
                <div class="mt-1.5 h-1.5 overflow-hidden rounded-full bg-[#f0e8d4]">
                  <div
                    class="h-full rounded-full bg-[#d4af37]"
                    :style="{ width: `${job.tracking.percent_complete}%` }"
                  />
                </div>
              </div>
              <p class="mt-3 text-xs text-black/45">{{ job.customer_name }}</p>
            </button>

            <p v-if="!jobsFor(col.statuses).length" class="rounded-2xl border border-dashed border-[#e8dfc4] px-3 py-8 text-center text-xs text-black/35">
              No jobs in this lane
            </p>

            <RouterLink
              class="block rounded-xl border border-dashed border-[#d4af37]/45 px-3 py-2 text-center text-sm font-semibold text-black hover:bg-[#f7f3e8]"
              :to="{ name: 'reception' }"
            >
              + Add job
            </RouterLink>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>
