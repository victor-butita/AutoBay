<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import ListLifecycleBar from '@/components/ui/ListLifecycleBar.vue'
import PageHero from '@/components/ui/PageHero.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import { useLifecycleActions } from '@/composables/useLifecycleActions'
import { useListSelection } from '@/composables/useListSelection'
import type { WorkOrder, WorkOrderListResponse } from '@/types/api'

const router = useRouter()
const items = ref<WorkOrder[]>([])
const total = ref(0)
const search = ref('')
const loading = ref(false)
const error = ref<string | null>(null)

const { selected, selectedCount, allSelected, isSelected, toggle, toggleAll, clear } = useListSelection(items)
const {
  visibility,
  busy,
  archiveSelected,
  unarchiveSelected,
  deleteSelected,
} = useLifecycleActions({
  resourceLabel: 'job',
  archivePath: '/work-orders/bulk-archive',
  unarchivePath: '/work-orders/bulk-unarchive',
  deletePath: '/work-orders/bulk-delete',
  onDone: async () => {
    clear()
    await loadJobs()
  },
  errorRef: error,
})

async function loadJobs() {
  loading.value = true
  error.value = null
  try {
    const { data } = await http.get<WorkOrderListResponse>('/work-orders', {
      params: {
        page: 1,
        page_size: 50,
        search: search.value || undefined,
        visibility: visibility.value,
      },
    })
    items.value = data.items
    total.value = data.total
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load job cards')
  } finally {
    loading.value = false
  }
}

let searchTimer: number | undefined
watch(search, () => {
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(() => void loadJobs(), 250)
})
watch(visibility, () => void loadJobs())

onMounted(() => void loadJobs())
</script>

<template>
  <div class="space-y-6">
    <PageHero
      eyebrow="Work orders"
      title="Job cards"
      :subtitle="`${total} job cards in the system of record.`"
    >
      <template #actions>
        <RouterLink class="ab-btn ab-btn-primary" :to="{ name: 'reception' }">New reception</RouterLink>
      </template>
    </PageHero>

    <section class="ab-panel p-4 sm:p-5">
      <div class="space-y-3">
        <input
          v-model="search"
          class="ab-input"
          type="search"
          placeholder="Search job number, plate, customer or issue…"
        />
        <ListLifecycleBar
          v-model:visibility="visibility"
          :selected-count="selectedCount"
          :archiving="busy"
          @archive="archiveSelected(selected)"
          @unarchive="unarchiveSelected(selected)"
          @remove="deleteSelected(selected)"
        />
      </div>
      <p v-if="error" class="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>
      <p v-if="loading" class="mt-4 text-sm text-ink-500">Loading…</p>
      <div v-else class="mt-4 space-y-3 md:hidden">
        <article
          v-for="job in items"
          :key="`m-${job.id}`"
          class="rounded-2xl border border-[#e8dfc4] bg-white p-3"
        >
          <div class="flex items-start gap-3">
            <input
              class="mt-1"
              type="checkbox"
              :checked="isSelected(job.id)"
              @change="toggle(job.id)"
            />
            <button
              class="min-w-0 flex-1 text-left"
              type="button"
              @click="router.push({ name: 'job-detail', params: { id: job.id } })"
            >
              <p class="font-semibold text-ink-950">{{ job.job_card_number }}</p>
              <p class="mt-0.5 font-display font-bold tracking-wide">{{ job.vehicle_registration || 'No plate' }}</p>
              <p class="mt-0.5 text-sm text-black/60">{{ job.customer_name }}</p>
              <p class="mt-1 text-sm text-black/55">{{ job.reported_issue }}</p>
              <div class="mt-2 flex flex-wrap items-center gap-2">
                <StatusBadge :status="job.status" />
                <span class="text-xs font-semibold text-[#8a6d1d]">{{ job.tracking?.current_stage_label || '—' }}</span>
                <span v-if="job.tracking" class="text-xs font-semibold text-black/45">{{ job.tracking.percent_complete }}%</span>
              </div>
            </button>
          </div>
        </article>
        <p v-if="!items.length" class="py-10 text-center text-ink-500">No job cards found.</p>
      </div>
      <div v-if="!loading" class="ab-table-wrap mt-4 hidden md:block">
        <table class="ab-table">
          <thead>
            <tr>
              <th class="w-10">
                <input type="checkbox" :checked="allSelected" @change="toggleAll()" />
              </th>
              <th>Job card</th>
              <th>Vehicle</th>
              <th>Customer</th>
              <th>Issue</th>
              <th>Stage</th>
              <th>Progress</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="job in items" :key="job.id">
              <td @click.stop>
                <input type="checkbox" :checked="isSelected(job.id)" @change="toggle(job.id)" />
              </td>
              <td
                class="cursor-pointer font-semibold text-ink-950 hover:text-[#b8962d]"
                @click="router.push({ name: 'job-detail', params: { id: job.id } })"
              >
                {{ job.job_card_number }}
              </td>
              <td class="font-display font-bold tracking-wide">{{ job.vehicle_registration }}</td>
              <td>{{ job.customer_name }}</td>
              <td class="max-w-[14rem] truncate">{{ job.reported_issue }}</td>
              <td class="whitespace-nowrap text-sm font-semibold text-[#8a6d1d]">
                {{ job.tracking?.current_stage_label || '—' }}
              </td>
              <td class="min-w-[7rem]">
                <div v-if="job.tracking" class="flex items-center gap-2">
                  <div class="h-1.5 w-16 overflow-hidden rounded-full bg-[#f0e8d4]">
                    <div
                      class="h-full rounded-full bg-[#d4af37]"
                      :style="{ width: `${job.tracking.percent_complete}%` }"
                    />
                  </div>
                  <span class="text-xs font-semibold text-black/50">{{ job.tracking.percent_complete }}%</span>
                </div>
                <span v-else class="text-xs text-black/35">—</span>
              </td>
              <td><StatusBadge :status="job.status" /></td>
            </tr>
          </tbody>
        </table>
        <p v-if="!items.length" class="py-10 text-center text-ink-500">No job cards found.</p>
      </div>
    </section>
  </div>
</template>
