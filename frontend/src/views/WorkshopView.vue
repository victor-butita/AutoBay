<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import { useConfirm } from '@/composables/useConfirm'
import { useToast } from '@/composables/useToast'
import type { WorkOrder, WorkshopBoardResponse } from '@/types/api'

type StaffOption = { id: number; full_name: string }

const router = useRouter()
const { confirm } = useConfirm()
const toast = useToast()
const columns = ref<Record<string, WorkOrder[]>>({})
const staff = ref<StaffOption[]>([])
const loading = ref(true)
const actionBusyId = ref<number | null>(null)
const error = ref<string | null>(null)

const advisorId = ref<string>('')
const dateFrom = ref('')
const dateTo = ref('')
const unassignedOnly = ref(false)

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

const filtersActive = computed(
  () => Boolean(advisorId.value || dateFrom.value || dateTo.value || unassignedOnly.value),
)

function jobsFor(statuses: string[]) {
  return statuses.flatMap((status) => columns.value[status] || [])
}

function formatReceived(iso: string) {
  try {
    return new Date(iso).toLocaleDateString(undefined, {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    })
  } catch {
    return iso
  }
}

function openJob(job: WorkOrder) {
  void router.push({ name: 'job-detail', params: { id: job.id } })
}

async function loadStaff() {
  try {
    const { data } = await http.get<StaffOption[]>('/users/staff')
    staff.value = data
  } catch {
    staff.value = []
  }
}

async function loadBoard() {
  loading.value = true
  error.value = null
  try {
    const { data } = await http.get<WorkshopBoardResponse>('/work-orders/board', {
      params: {
        advisor_id: advisorId.value ? Number(advisorId.value) : undefined,
        date_from: dateFrom.value || undefined,
        date_to: dateTo.value || undefined,
        unassigned_only: unassignedOnly.value || undefined,
      },
    })
    columns.value = data.columns
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load workshop board')
  } finally {
    loading.value = false
  }
}

function clearFilters() {
  advisorId.value = ''
  dateFrom.value = ''
  dateTo.value = ''
  unassignedOnly.value = false
}

async function archiveJob(job: WorkOrder, event: Event) {
  event.stopPropagation()
  const ok = await confirm({
    title: `Archive ${job.job_card_number}?`,
    message: 'It will leave the bay board. You can restore it later from Job cards → Archived.',
    confirmLabel: 'Archive job',
    tone: 'warning',
  })
  if (!ok) return
  actionBusyId.value = job.id
  error.value = null
  try {
    await http.post('/work-orders/bulk-archive', { ids: [job.id] })
    await loadBoard()
    toast.success(`${job.job_card_number} archived`)
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to archive job')
    toast.error(error.value)
  } finally {
    actionBusyId.value = null
  }
}

async function deleteJob(job: WorkOrder, event: Event) {
  event.stopPropagation()
  const ok = await confirm({
    title: `Delete ${job.job_card_number}?`,
    message: 'This permanently removes the job card. Jobs with invoices cannot be deleted — archive those instead.',
    detail: `${job.vehicle_registration || ''} · ${job.customer_name || ''}`.trim(),
    confirmLabel: 'Delete permanently',
    tone: 'danger',
  })
  if (!ok) return
  actionBusyId.value = job.id
  error.value = null
  try {
    await http.delete(`/work-orders/${job.id}`)
    await loadBoard()
    toast.success(`${job.job_card_number} deleted`)
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to delete job')
    toast.error(error.value)
  } finally {
    actionBusyId.value = null
  }
}

watch([advisorId, dateFrom, dateTo, unassignedOnly], () => {
  if (unassignedOnly.value && advisorId.value) advisorId.value = ''
  void loadBoard()
})

onMounted(async () => {
  await loadStaff()
  await loadBoard()
})
</script>

<template>
  <div class="space-y-6">
    <section class="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#b8962d]">Workshop management</p>
        <h1 class="font-display mt-1 text-2xl font-semibold text-black sm:text-4xl">Bay board</h1>
        <p class="mt-2 text-sm text-black/55">
          {{ loading ? 'Loading…' : `${totalOnFloor} active jobs across the floor` }}
          <span v-if="filtersActive" class="text-[#b8962d]"> · filtered</span>
        </p>
      </div>
      <div class="flex flex-wrap gap-2">
        <button class="ab-btn ab-btn-ghost !px-3 !py-2" type="button" @click="loadBoard">Refresh</button>
        <RouterLink class="ab-btn ab-btn-primary !px-3 !py-2" :to="{ name: 'reception' }">+ Add job</RouterLink>
      </div>
    </section>

    <section class="ab-panel grid gap-3 p-4 sm:grid-cols-2 sm:p-5 lg:grid-cols-4">
      <div>
        <label class="ab-label" for="board-advisor">Assigned staff</label>
        <select
          id="board-advisor"
          v-model="advisorId"
          class="ab-input"
          :disabled="unassignedOnly"
        >
          <option value="">All staff</option>
          <option v-for="person in staff" :key="person.id" :value="String(person.id)">
            {{ person.full_name }}
          </option>
        </select>
      </div>
      <div>
        <label class="ab-label" for="board-from">Received from</label>
        <input id="board-from" v-model="dateFrom" class="ab-input" type="date" />
      </div>
      <div>
        <label class="ab-label" for="board-to">Received to</label>
        <input id="board-to" v-model="dateTo" class="ab-input" type="date" />
      </div>
      <div class="flex flex-col justify-end gap-2">
        <label class="flex items-center gap-2 text-sm font-semibold text-black/70">
          <input v-model="unassignedOnly" type="checkbox" />
          Unassigned only
        </label>
        <button
          v-if="filtersActive"
          class="ab-btn ab-btn-ghost !rounded-2xl !px-3 !py-2 text-xs"
          type="button"
          @click="clearFilters"
        >
          Clear filters
        </button>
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
            <article
              v-for="job in jobsFor(col.statuses)"
              :key="job.id"
              class="w-full rounded-2xl border px-3 py-3 text-left text-black transition hover:-translate-y-0.5"
              :class="[col.card, actionBusyId === job.id ? 'opacity-60' : '']"
            >
              <button class="w-full text-left" type="button" @click="openJob(job)">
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
                <div class="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-black/45">
                  <span>{{ job.customer_name }}</span>
                  <span>{{ formatReceived(job.received_at) }}</span>
                </div>
                <p class="mt-1 text-xs font-semibold text-black/55">
                  {{ job.advisor_name || 'Unassigned' }}
                </p>
              </button>

              <div
                class="mt-3 flex flex-wrap items-center gap-1.5 border-t border-[#efe6cf] pt-3"
                @click.stop
              >
                <button
                  class="rounded-full bg-[#d4af37] px-3 py-1.5 text-[0.7rem] font-bold text-black hover:brightness-105 disabled:opacity-50"
                  type="button"
                  :disabled="actionBusyId === job.id"
                  :aria-label="`Edit ${job.job_card_number}`"
                  @click="openJob(job)"
                >
                  Edit
                </button>
                <button
                  class="rounded-full border border-[#e8dfc4] bg-[#faf7ef] px-3 py-1.5 text-[0.7rem] font-bold text-black/75 hover:border-[#d4af37] disabled:opacity-50"
                  type="button"
                  :disabled="actionBusyId === job.id"
                  :aria-label="`Archive ${job.job_card_number}`"
                  @click="archiveJob(job, $event)"
                >
                  Archive
                </button>
                <button
                  class="rounded-full bg-rose-700 px-3 py-1.5 text-[0.7rem] font-bold text-white hover:bg-rose-800 disabled:opacity-50"
                  type="button"
                  :disabled="actionBusyId === job.id"
                  :aria-label="`Delete ${job.job_card_number}`"
                  @click="deleteJob(job, $event)"
                >
                  Delete
                </button>
              </div>
            </article>

            <p
              v-if="!jobsFor(col.statuses).length"
              class="rounded-2xl border border-dashed border-[#e8dfc4] px-3 py-8 text-center text-xs text-black/35"
            >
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
