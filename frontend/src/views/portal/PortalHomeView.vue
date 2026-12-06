<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import type { PortalMe, WorkOrder, WorkOrderListResponse } from '@/types/api'

const router = useRouter()
const me = ref<PortalMe | null>(null)
const jobs = ref<WorkOrder[]>([])
const loading = ref(true)
const error = ref<string | null>(null)

onMounted(async () => {
  try {
    const [meRes, jobsRes] = await Promise.all([
      http.get<PortalMe>('/portal/me'),
      http.get<WorkOrderListResponse>('/portal/jobs'),
    ])
    me.value = meRes.data
    jobs.value = jobsRes.data.items
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load portal')
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="space-y-6">
    <section>
      <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#b8962d]">Customer portal</p>
      <h1 class="font-display mt-1 text-3xl font-semibold text-black sm:text-4xl">
        Hello, {{ me?.customer_name?.split(' ')[0] || 'there' }}
      </h1>
      <p class="mt-2 text-sm text-black/55">Track jobs and approve quotations from your phone.</p>
    </section>

    <p v-if="error" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>
    <p v-if="loading" class="text-sm text-black/50">Loading…</p>

    <section v-else class="space-y-3">
      <button
        v-for="job in jobs"
        :key="job.id"
        class="ab-panel flex w-full items-start justify-between gap-3 p-4 text-left transition hover:border-[#d4af37]/50"
        type="button"
        @click="router.push({ name: 'portal-job', params: { id: job.id } })"
      >
        <div>
          <p class="font-semibold text-black">{{ job.job_card_number }} · {{ job.vehicle_registration }}</p>
          <p class="mt-1 text-sm text-black/55">{{ job.reported_issue }}</p>
        </div>
        <StatusBadge :status="job.status" />
      </button>
      <p v-if="!jobs.length" class="ab-panel py-10 text-center text-black/45">No active jobs yet.</p>
    </section>
  </div>
</template>
