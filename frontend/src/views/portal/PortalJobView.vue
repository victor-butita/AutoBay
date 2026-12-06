<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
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
      <section class="ab-panel p-5">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p class="text-xs font-semibold uppercase tracking-[0.14em] text-[#b8962d]">Job card</p>
            <h1 class="font-display mt-1 text-3xl font-semibold text-black">{{ job.job_card_number }}</h1>
            <p class="mt-2 text-black/55">{{ job.vehicle_registration }} · {{ job.vehicle_label }}</p>
          </div>
          <StatusBadge :status="job.status" />
        </div>
        <p class="mt-4 text-lg font-semibold text-black">{{ job.reported_issue }}</p>
      </section>

      <section class="space-y-3">
        <h2 class="font-display text-xl font-semibold text-black">Quotations</h2>
        <article
          v-for="quote in quotations"
          :key="quote.id"
          class="ab-panel cursor-pointer p-5 transition hover:border-[#d4af37]/50"
          @click="router.push({ name: 'portal-quotation', params: { id: quote.id } })"
        >
          <div class="flex items-start justify-between gap-3">
            <div>
              <p class="font-semibold text-black">{{ quote.quotation_number }}</p>
              <p class="mt-1 text-sm text-black/55">{{ quote.currency }} {{ money(quote.total) }}</p>
            </div>
            <StatusBadge :status="quote.status" />
          </div>
          <p v-if="quote.status === 'AWAITING_APPROVAL'" class="mt-3 text-sm font-semibold text-[#b8962d]">
            Tap to review and approve →
          </p>
        </article>
        <p v-if="!quotations.length" class="ab-panel py-8 text-center text-black/45">No quotations sent yet.</p>
      </section>
    </template>
  </div>
</template>
