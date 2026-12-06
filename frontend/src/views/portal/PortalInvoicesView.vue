<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import StatusBadge from '@/components/ui/StatusBadge.vue'

interface Invoice {
  id: number
  invoice_number: string
  status: string
  total: string | number
  balance_due: string | number
  job_card_number?: string | null
  vehicle_registration?: string | null
}

const router = useRouter()
const items = ref<Invoice[]>([])
const loading = ref(true)
const error = ref<string | null>(null)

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
  <div class="space-y-6">
    <section>
      <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#b8962d]">Billing</p>
      <h1 class="font-display mt-1 text-3xl font-semibold text-black">Invoices</h1>
    </section>
    <p v-if="error" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>
    <p v-if="loading" class="text-sm text-black/50">Loading…</p>
    <section v-else class="space-y-3">
      <button
        v-for="inv in items"
        :key="inv.id"
        class="ab-panel flex w-full items-start justify-between gap-3 p-4 text-left"
        type="button"
        @click="router.push({ name: 'portal-invoice', params: { id: inv.id } })"
      >
        <div>
          <p class="font-semibold">{{ inv.invoice_number }} · {{ inv.job_card_number }}</p>
          <p class="mt-1 text-sm text-black/55">{{ inv.vehicle_registration }} · Due {{ Number(inv.balance_due).toLocaleString() }}</p>
        </div>
        <StatusBadge :status="inv.status" />
      </button>
      <p v-if="!items.length" class="ab-panel py-10 text-center text-black/45">No invoices yet.</p>
    </section>
  </div>
</template>
