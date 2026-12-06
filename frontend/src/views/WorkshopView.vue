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
    tone: 'bg-[#e8f0e9] text-[#1a3a1f] border-[#c5d6c8]',
    header: 'bg-[#1a3a1f] text-white',
  },
  {
    key: 'inProgress',
    title: 'In progress',
    statuses: ['APPROVED', 'IN_PROGRESS'],
    tone: 'bg-[#fbf8ef] text-[#8a7020] border-[#e5d59a]',
    header: 'bg-[#d4af37] text-black',
  },
  {
    key: 'awaitingParts',
    title: 'Awaiting parts',
    statuses: ['AWAITING_PARTS', 'AWAITING_CUSTOMER_APPROVAL', 'ON_HOLD'],
    tone: 'bg-[#f3f4f6] text-neutral-700 border-neutral-200',
    header: 'bg-neutral-700 text-white',
  },
  {
    key: 'quality',
    title: 'Quality check',
    statuses: ['QUALITY_CHECK', 'COMPLETED', 'READY_FOR_COLLECTION'],
    tone: 'bg-[#f7eef1] text-[#7a3b4d] border-[#e6c9d2]',
    header: 'bg-[#7a3b4d] text-white',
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
        <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#1a3a1f]">Workshop management</p>
        <h1 class="font-display mt-1 text-3xl font-semibold text-black sm:text-4xl">Bay board</h1>
        <p class="mt-2 text-sm text-neutral-500">
          {{ loading ? 'Loading…' : `${totalOnFloor} active jobs across the floor` }}
        </p>
      </div>
      <div class="flex flex-wrap gap-2">
        <button class="ab-btn ab-btn-ghost" type="button" @click="loadBoard">Refresh</button>
        <RouterLink class="ab-btn ab-btn-primary" :to="{ name: 'reception' }">+ Add job</RouterLink>
      </div>
    </section>

    <p v-if="error" class="rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">{{ error }}</p>

    <div class="-mx-1 overflow-x-auto pb-2">
      <div class="flex min-w-max gap-4 px-1">
        <section
          v-for="col in boardColumns"
          :key="col.key"
          class="w-[300px] shrink-0 overflow-hidden rounded-[1.25rem] border border-[#e7ebe6] bg-white shadow-[0_10px_28px_-22px_rgba(0,0,0,0.35)]"
        >
          <div class="flex items-center justify-between px-4 py-3" :class="col.header">
            <h2 class="font-display text-lg font-semibold">{{ col.title }}</h2>
            <span class="rounded-full bg-black/10 px-2.5 py-0.5 text-xs font-bold">
              {{ jobsFor(col.statuses).length }}
            </span>
          </div>

          <div class="space-y-3 p-3">
            <button
              v-for="job in jobsFor(col.statuses)"
              :key="job.id"
              class="w-full rounded-2xl border px-3 py-3 text-left transition hover:-translate-y-0.5 hover:shadow-md"
              :class="col.tone"
              type="button"
              @click="router.push({ name: 'job-detail', params: { id: job.id } })"
            >
              <div class="flex items-start justify-between gap-2">
                <p class="font-semibold">{{ job.job_card_number }}</p>
                <span class="text-[0.65rem] font-bold uppercase tracking-wide opacity-70">{{ job.priority }}</span>
              </div>
              <p class="mt-1 font-display text-lg font-semibold tracking-wide">
                {{ job.vehicle_registration }}
              </p>
              <p class="mt-1 text-sm opacity-80">{{ job.vehicle_label }}</p>
              <p class="mt-2 line-clamp-2 text-sm opacity-75">{{ job.reported_issue }}</p>
              <p class="mt-3 text-xs opacity-70">{{ job.customer_name }}</p>
            </button>

            <p v-if="!jobsFor(col.statuses).length" class="rounded-2xl border border-dashed border-neutral-200 px-3 py-8 text-center text-xs text-neutral-400">
              No jobs in this lane
            </p>

            <RouterLink
              class="block rounded-xl border border-dashed border-[#d4af37]/50 px-3 py-2 text-center text-sm font-semibold text-[#b8942b] hover:bg-[#fbf8ef]"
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
