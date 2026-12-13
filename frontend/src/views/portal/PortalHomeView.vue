<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import OrderTracker from '@/components/OrderTracker.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import { useSiteStore } from '@/stores/site'
import type { PortalMe, WorkOrder, WorkOrderListResponse } from '@/types/api'

const site = useSiteStore()
const garage = computed(() => ({
  brand: site.brand,
  phoneTel: site.publicConfig?.phone_tel || '',
  whatsappLink: site.publicConfig?.whatsapp_link || '#',
  whatsappDisplay: site.publicConfig?.whatsapp_display || 'WhatsApp',
}))

const DONE = new Set(['COLLECTED', 'CANCELLED'])

const router = useRouter()
const me = ref<PortalMe | null>(null)
const jobs = ref<WorkOrder[]>([])
const openInvoiceCount = ref(0)
const outstanding = ref(0)
const loading = ref(true)
const error = ref<string | null>(null)

const firstName = computed(() => me.value?.customer_name?.split(' ')[0] || 'there')
const activeJobs = computed(() => jobs.value.filter((j) => !DONE.has(j.status)))
const pastJobs = computed(() => jobs.value.filter((j) => DONE.has(j.status)))
const featured = computed(() => activeJobs.value[0] || null)

function friendlyStatus(status: string) {
  const map: Record<string, string> = {
    RECEIVED: 'Received at the gate',
    INSPECTION_PENDING: 'Inspection starting',
    DIAGNOSIS_IN_PROGRESS: 'Being diagnosed',
    AWAITING_CUSTOMER_APPROVAL: 'Needs your approval',
    APPROVED: 'Approved — work can proceed',
    AWAITING_PARTS: 'Waiting on parts',
    IN_PROGRESS: 'Work in progress',
    QUALITY_CHECK: 'Quality check',
    READY_FOR_COLLECTION: 'Ready for collection',
    COLLECTED: 'Collected',
    CANCELLED: 'Cancelled',
  }
  return map[status] || status.replaceAll('_', ' ').toLowerCase()
}

onMounted(async () => {
  try {
    const [meRes, jobsRes, invRes] = await Promise.all([
      http.get<PortalMe>('/portal/me'),
      http.get<WorkOrderListResponse>('/portal/jobs'),
      http.get<{ items: Array<{ status: string; balance_due: string | number }> }>('/portal/invoices').catch(() => null),
    ])
    me.value = meRes.data
    jobs.value = jobsRes.data.items
    if (invRes?.data?.items) {
      const open = invRes.data.items.filter((i) => ['ISSUED', 'PARTIAL'].includes(i.status))
      openInvoiceCount.value = open.length
      outstanding.value = open.reduce((sum, i) => sum + Number(i.balance_due || 0), 0)
    }
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load portal')
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="space-y-8">
    <section class="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <p class="text-xs font-bold uppercase tracking-[0.16em] text-[#b8962d]">Welcome back</p>
        <h1 class="font-display mt-1 text-3xl font-semibold tracking-tight text-black sm:text-4xl">
          Hello, {{ firstName }}
        </h1>
        <p class="mt-2 max-w-xl text-sm text-black/55">
          Track your vehicle, approve quotations, and settle invoices with {{ garage.brand }}.
        </p>
      </div>
      <a class="ab-btn ab-btn-ghost !rounded-2xl self-start sm:self-auto" :href="`tel:${garage.phoneTel}`">
        Call workshop
      </a>
    </section>

    <p v-if="error" class="rounded-2xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{{ error }}</p>
    <p v-if="loading" class="text-sm text-black/50">Loading your garage…</p>

    <template v-else>
      <!-- Snapshot -->
      <section class="grid gap-3 sm:grid-cols-3">
        <div class="rounded-2xl border border-[#e8dfc4] bg-white px-4 py-4">
          <p class="text-xs font-semibold uppercase tracking-wide text-black/40">Active jobs</p>
          <p class="font-display mt-2 text-3xl font-semibold">{{ activeJobs.length }}</p>
        </div>
        <div class="rounded-2xl border border-[#e8dfc4] bg-white px-4 py-4">
          <p class="text-xs font-semibold uppercase tracking-wide text-black/40">Open invoices</p>
          <p class="font-display mt-2 text-3xl font-semibold">{{ openInvoiceCount }}</p>
        </div>
        <div class="rounded-2xl border border-[#e8dfc4] bg-[#faf7f0] px-4 py-4">
          <p class="text-xs font-semibold uppercase tracking-wide text-black/40">Amount due</p>
          <p class="font-display mt-2 text-3xl font-semibold">
            KES {{ outstanding.toLocaleString(undefined, { maximumFractionDigits: 0 }) }}
          </p>
        </div>
      </section>

      <!-- Quick actions -->
      <section class="grid gap-3 sm:grid-cols-3">
        <RouterLink
          class="rounded-2xl border border-[#d4af37]/50 bg-[#f7f3e8] px-4 py-4 transition hover:border-[#d4af37]"
          :to="{ name: 'portal-appointments' }"
        >
          <p class="font-display text-lg font-semibold">Book a service</p>
          <p class="mt-1 text-sm text-black/50">Request a drop-off slot</p>
        </RouterLink>
        <RouterLink
          class="rounded-2xl border border-[#e8dfc4] bg-white px-4 py-4 transition hover:border-[#d4af37]/50"
          :to="{ name: 'portal-invoices' }"
        >
          <p class="font-display text-lg font-semibold">Pay invoices</p>
          <p class="mt-1 text-sm text-black/50">
            {{ openInvoiceCount ? `${openInvoiceCount} open` : 'View billing history' }}
          </p>
        </RouterLink>
        <a
          class="rounded-2xl border border-[#e8dfc4] bg-white px-4 py-4 transition hover:border-[#d4af37]/50"
          :href="garage.whatsappLink"
          target="_blank"
          rel="noopener"
        >
          <p class="font-display text-lg font-semibold">WhatsApp us</p>
          <p class="mt-1 text-sm text-black/50">{{ garage.whatsappDisplay }}</p>
        </a>
      </section>

      <!-- Featured active job -->
      <section v-if="featured" class="space-y-4">
        <div class="overflow-hidden rounded-[1.5rem] border border-[#e8dfc4] bg-black text-[#f7f3e8]">
          <div class="grid gap-6 p-6 sm:grid-cols-[1.2fr_0.8fr] sm:items-end">
            <div>
              <p class="text-xs font-bold uppercase tracking-[0.16em] text-[#e8c547]">Track your vehicle</p>
              <p class="font-display mt-2 text-3xl font-semibold">
                {{ featured.vehicle_registration || 'Vehicle' }}
              </p>
              <p class="mt-1 text-sm text-white/55">{{ featured.vehicle_label || featured.job_card_number }}</p>
              <p class="mt-4 text-base text-white/80">{{ featured.reported_issue }}</p>
              <p class="mt-3 text-sm text-[#e8c547]">
                {{ featured.tracking?.current_stage_label || friendlyStatus(featured.status) }}
              </p>
            </div>
            <div class="flex flex-col items-start gap-3 sm:items-end">
              <StatusBadge :status="featured.status" />
              <button
                class="ab-btn ab-btn-primary !rounded-2xl"
                type="button"
                @click="router.push({ name: 'portal-job', params: { id: featured.id } })"
              >
                Open full tracker
              </button>
            </div>
          </div>
        </div>
        <OrderTracker v-if="featured.tracking" :tracking="featured.tracking" compact />
      </section>

      <!-- Active list -->
      <section class="space-y-3">
        <div class="flex items-end justify-between gap-3">
          <div>
            <h2 class="font-display text-xl font-semibold text-black">Active jobs</h2>
            <p class="text-sm text-black/45">Jobs still in the workshop</p>
          </div>
        </div>

        <div v-if="activeJobs.length" class="divide-y divide-[#efe6cf] overflow-hidden rounded-[1.25rem] border border-[#e8dfc4] bg-white">
          <button
            v-for="job in activeJobs"
            :key="job.id"
            class="flex w-full items-start justify-between gap-3 px-4 py-4 text-left transition hover:bg-[#faf7f0] sm:gap-4 sm:px-5"
            type="button"
            @click="router.push({ name: 'portal-job', params: { id: job.id } })"
          >
            <div class="min-w-0">
              <p class="font-semibold text-black">
                {{ job.job_card_number }}
                <span class="text-black/35">·</span>
                {{ job.vehicle_registration }}
              </p>
              <p class="mt-1 truncate text-sm text-black/55">{{ job.reported_issue }}</p>
              <p class="mt-2 text-xs font-medium text-[#b8962d]">
                {{ job.tracking?.current_stage_label || friendlyStatus(job.status) }}
                <span v-if="job.tracking" class="text-black/35"> · {{ job.tracking.percent_complete }}%</span>
              </p>
              <div v-if="job.tracking" class="mt-2 h-1.5 max-w-[12rem] overflow-hidden rounded-full bg-[#f0e8d4]">
                <div class="h-full rounded-full bg-[#d4af37]" :style="{ width: `${job.tracking.percent_complete}%` }" />
              </div>
            </div>
            <div class="shrink-0 text-right">
              <StatusBadge :status="job.status" />
              <p class="mt-2 text-xs font-semibold text-black/40">Track →</p>
            </div>
          </button>
        </div>
        <div v-else class="rounded-[1.25rem] border border-dashed border-[#e8dfc4] bg-white px-5 py-12 text-center">
          <p class="font-display text-xl font-semibold text-black">No active jobs</p>
          <p class="mt-2 text-sm text-black/50">When you book with us, live status shows up here.</p>
          <RouterLink class="ab-btn ab-btn-primary mt-5 !rounded-2xl" :to="{ name: 'portal-appointments' }">
            Book a service
          </RouterLink>
        </div>
      </section>

      <!-- History -->
      <section v-if="pastJobs.length" class="space-y-3">
        <div>
          <h2 class="font-display text-xl font-semibold text-black">Recent history</h2>
          <p class="text-sm text-black/45">Collected or closed jobs</p>
        </div>
        <div class="divide-y divide-[#efe6cf] overflow-hidden rounded-[1.25rem] border border-[#e8dfc4] bg-white">
          <button
            v-for="job in pastJobs.slice(0, 5)"
            :key="job.id"
            class="flex w-full items-center justify-between gap-4 px-4 py-3.5 text-left hover:bg-[#faf7f0] sm:px-5"
            type="button"
            @click="router.push({ name: 'portal-job', params: { id: job.id } })"
          >
            <div>
              <p class="font-semibold text-black/80">{{ job.job_card_number }} · {{ job.vehicle_registration }}</p>
              <p class="mt-1 text-sm text-black/45">{{ job.reported_issue }}</p>
            </div>
            <StatusBadge :status="job.status" />
          </button>
        </div>
      </section>
    </template>
  </div>
</template>
