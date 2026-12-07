<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import OrderTracker from '@/components/OrderTracker.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import type { Quotation, WorkOrder } from '@/types/api'

const route = useRoute()
const router = useRouter()
const job = ref<WorkOrder | null>(null)
const quotations = ref<Quotation[]>([])
const loading = ref(true)
const error = ref<string | null>(null)

function money(value: string | number) {
  return Number(value || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

onMounted(async () => {
  try {
    const [{ data: jobData }, { data: quoteData }] = await Promise.all([
      http.get<WorkOrder>(`/portal/jobs/${route.params.id}`),
      http.get<{ items: Quotation[] }>(`/portal/jobs/${route.params.id}/quotations`),
    ])
    job.value = jobData
    quotations.value = quoteData.items
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load job')
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="space-y-6">
    <button class="text-sm font-semibold text-[#b8962d]" type="button" @click="router.push({ name: 'portal-home' })">
      ← My jobs
    </button>

    <p v-if="loading" class="text-sm text-black/50">Loading…</p>
    <p v-else-if="error" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>

    <template v-else-if="job">
      <section class="overflow-hidden rounded-[1.5rem] border border-[#e8dfc4] bg-white">
        <div class="border-b border-[#e8dfc4] bg-[#faf7f0] px-5 py-5">
          <div class="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p class="text-xs font-bold uppercase tracking-[0.14em] text-[#b8962d]">Job card</p>
              <h1 class="font-display mt-1 text-3xl font-semibold text-black">{{ job.job_card_number }}</h1>
              <p class="mt-2 text-black/55">{{ job.vehicle_registration }} · {{ job.vehicle_label }}</p>
            </div>
            <StatusBadge :status="job.status" />
          </div>
        </div>
        <div class="px-5 py-5">
          <p class="text-xs font-semibold uppercase tracking-wide text-black/40">Reported issue</p>
          <p class="mt-2 text-lg font-semibold text-black">{{ job.reported_issue }}</p>
          <p v-if="job.service_category" class="mt-3 text-sm text-black/50">Category · {{ job.service_category }}</p>
        </div>
      </section>

      <OrderTracker v-if="job.tracking" :tracking="job.tracking" />

      <section v-if="job.status_history?.length" class="rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5">
        <h2 class="font-display text-xl font-semibold text-black">Activity</h2>
        <ol class="mt-4 space-y-3">
          <li
            v-for="item in [...job.status_history].reverse()"
            :key="item.id"
            class="flex items-start justify-between gap-3 border-b border-[#efe6cf] pb-3 text-sm last:border-0"
          >
            <div>
              <p class="font-semibold text-black">
                {{ item.from_status ? `${item.from_status.replaceAll('_', ' ')} → ` : '' }}
                {{ item.to_status.replaceAll('_', ' ') }}
              </p>
              <p v-if="item.reason" class="mt-1 text-black/45">{{ item.reason }}</p>
            </div>
            <p class="shrink-0 text-xs text-black/40">
              {{ new Date(item.created_at).toLocaleString() }}
            </p>
          </li>
        </ol>
      </section>

      <section class="space-y-3">
        <h2 class="font-display text-xl font-semibold text-black">Quotations</h2>
        <div class="divide-y divide-[#efe6cf] overflow-hidden rounded-[1.25rem] border border-[#e8dfc4] bg-white">
          <button
            v-for="quote in quotations"
            :key="quote.id"
            class="flex w-full items-start justify-between gap-3 px-5 py-4 text-left transition hover:bg-[#faf7f0]"
            type="button"
            @click="router.push({ name: 'portal-quotation', params: { id: quote.id } })"
          >
            <div>
              <p class="font-semibold text-black">{{ quote.quotation_number }}</p>
              <p class="mt-1 text-sm text-black/55">{{ quote.currency }} {{ money(quote.total) }}</p>
              <p v-if="quote.status === 'AWAITING_APPROVAL'" class="mt-2 text-sm font-semibold text-[#b8962d]">
                Needs your decision →
              </p>
            </div>
            <StatusBadge :status="quote.status" />
          </button>
          <p v-if="!quotations.length" class="px-5 py-10 text-center text-black/45">No quotations sent yet.</p>
        </div>
      </section>
    </template>
  </div>
</template>
