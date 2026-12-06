<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import PageHero from '@/components/ui/PageHero.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import type { WorkOrder, WorkshopBoardResponse } from '@/types/api'

const router = useRouter()
const columns = ref<Record<string, WorkOrder[]>>({})
const loading = ref(true)
const error = ref<string | null>(null)

const columnOrder = [
  'RECEIVED',
  'INSPECTION_PENDING',
  'DIAGNOSIS_IN_PROGRESS',
  'AWAITING_CUSTOMER_APPROVAL',
  'APPROVED',
  'AWAITING_PARTS',
  'IN_PROGRESS',
  'QUALITY_CHECK',
  'READY_FOR_COLLECTION',
]

const totalOnFloor = computed(() =>
  Object.values(columns.value).reduce((sum, list) => sum + list.length, 0),
)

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

function label(status: string) {
  return status.replaceAll('_', ' ')
}

onMounted(() => void loadBoard())
</script>

<template>
  <div class="space-y-6">
    <PageHero
      eyebrow="Live floor"
      title="Workshop board"
      :subtitle="loading ? 'Loading bay movement…' : `${totalOnFloor} active jobs across the floor.`"
    >
      <template #actions>
        <button class="ab-btn ab-btn-ghost" type="button" @click="loadBoard">Refresh</button>
        <RouterLink class="ab-btn ab-btn-primary" :to="{ name: 'reception' }">New reception</RouterLink>
      </template>
    </PageHero>

    <p v-if="error" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>

    <div class="ab-fade-up -mx-1 overflow-x-auto pb-3">
      <div class="flex min-w-max gap-4 px-1">
        <section
          v-for="status in columnOrder"
          :key="status"
          class="w-[280px] shrink-0 rounded-[1.4rem] border border-ink-900/8 bg-white/70 p-3 shadow-sm backdrop-blur"
        >
          <div class="mb-3 flex items-center justify-between gap-2 px-1">
            <div>
              <p class="text-[0.68rem] font-extrabold uppercase tracking-[0.14em] text-ink-500">{{ label(status) }}</p>
              <p class="font-display text-2xl font-bold text-ink-950">{{ columns[status]?.length || 0 }}</p>
            </div>
            <StatusBadge :status="status" />
          </div>

          <div class="space-y-3">
            <button
              v-for="job in columns[status] || []"
              :key="job.id"
              class="w-full rounded-2xl border border-ink-900/8 bg-gradient-to-br from-white to-paper-2 p-3 text-left transition hover:-translate-y-0.5 hover:border-signal/40 hover:shadow-lg hover:shadow-ink-950/5"
              type="button"
              @click="router.push({ name: 'job-detail', params: { id: job.id } })"
            >
              <div class="flex items-start justify-between gap-2">
                <p class="font-display text-lg font-bold tracking-wide text-ink-950">{{ job.vehicle_registration }}</p>
                <span
                  class="rounded-full px-2 py-0.5 text-[0.65rem] font-extrabold uppercase tracking-[0.08em]"
                  :class="job.priority === 'HIGH' || job.priority === 'URGENT' ? 'bg-signal/15 text-signal-dark' : 'bg-ink-900/5 text-ink-500'"
                >
                  {{ job.priority }}
                </span>
              </div>
              <p class="mt-1 text-sm font-semibold text-ink-800">{{ job.job_card_number }}</p>
              <p class="mt-2 line-clamp-2 text-sm text-ink-500">{{ job.reported_issue }}</p>
              <p class="mt-3 text-xs text-ink-500">{{ job.customer_name }}</p>
            </button>

            <p v-if="!(columns[status] || []).length" class="rounded-2xl border border-dashed border-ink-900/10 px-3 py-8 text-center text-xs text-ink-500">
              Empty lane
            </p>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>
