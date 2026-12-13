<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import StatusBadge from '@/components/ui/StatusBadge.vue'

interface Invoice {
  id: number
  invoice_number: string
  status: string
  total: string | number
  amount_paid?: string | number
  balance_due: string | number
  job_card_number?: string | null
  vehicle_registration?: string | null
}

const router = useRouter()
const items = ref<Invoice[]>([])
const loading = ref(true)
const error = ref<string | null>(null)

const open = computed(() => items.value.filter((i) => ['ISSUED', 'PARTIAL'].includes(i.status)))
const paid = computed(() => items.value.filter((i) => i.status === 'PAID'))
const dueTotal = computed(() => open.value.reduce((s, i) => s + Number(i.balance_due || 0), 0))

function money(v: string | number) {
  return Number(v || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

onMounted(async () => {
  try {
    const { data } = await http.get<{ items: Invoice[] }>('/portal/invoices')
    items.value = data.items
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load invoices')
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="space-y-8">
    <section class="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <p class="text-xs font-bold uppercase tracking-[0.16em] text-[#b8962d]">Billing</p>
        <h1 class="font-display mt-1 text-3xl font-semibold text-black">Invoices</h1>
        <p class="mt-2 text-sm text-black/55">Pay open balances or review past receipts.</p>
      </div>
      <div v-if="open.length" class="rounded-2xl bg-[#faf7f0] px-4 py-3 text-right">
        <p class="text-xs uppercase tracking-wide text-black/45">Outstanding</p>
        <p class="font-display text-2xl font-semibold">KES {{ money(dueTotal) }}</p>
      </div>
    </section>

    <p v-if="error" class="rounded-2xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{{ error }}</p>
    <p v-if="loading" class="text-sm text-black/50">Loading invoices…</p>

    <template v-else>
      <section class="space-y-3">
        <h2 class="font-display text-xl font-semibold">To pay</h2>
        <div v-if="open.length" class="divide-y divide-[#efe6cf] overflow-hidden rounded-[1.25rem] border border-[#e8dfc4] bg-white">
          <button
            v-for="inv in open"
            :key="inv.id"
            class="flex w-full items-start justify-between gap-3 px-4 py-4 text-left hover:bg-[#faf7f0] sm:px-5"
            type="button"
            @click="router.push({ name: 'portal-invoice', params: { id: inv.id } })"
          >
            <div>
              <p class="font-semibold">{{ inv.invoice_number }}</p>
              <p class="mt-1 text-sm text-black/55">
                {{ inv.job_card_number }} · {{ inv.vehicle_registration }}
              </p>
            </div>
            <div class="shrink-0 text-right">
              <p class="font-display text-lg font-semibold tabular-nums">KES {{ money(inv.balance_due) }}</p>
              <div class="mt-2 flex justify-end"><StatusBadge :status="inv.status" /></div>
            </div>
          </button>
        </div>
        <p v-else class="rounded-[1.25rem] border border-dashed border-[#e8dfc4] bg-white px-5 py-10 text-center text-black/45">
          Nothing outstanding. You’re all paid up.
        </p>
      </section>

      <section v-if="paid.length" class="space-y-3">
        <h2 class="font-display text-xl font-semibold">Paid</h2>
        <div class="divide-y divide-[#efe6cf] overflow-hidden rounded-[1.25rem] border border-[#e8dfc4] bg-white">
          <button
            v-for="inv in paid"
            :key="inv.id"
            class="flex w-full items-center justify-between gap-4 px-4 py-3.5 text-left hover:bg-[#faf7f0] sm:px-5"
            type="button"
            @click="router.push({ name: 'portal-invoice', params: { id: inv.id } })"
          >
            <div>
              <p class="font-semibold text-black/80">{{ inv.invoice_number }} · {{ inv.vehicle_registration }}</p>
              <p class="mt-1 text-sm text-black/45">Total KES {{ money(inv.total) }}</p>
            </div>
            <StatusBadge :status="inv.status" />
          </button>
        </div>
      </section>
    </template>
  </div>
</template>
