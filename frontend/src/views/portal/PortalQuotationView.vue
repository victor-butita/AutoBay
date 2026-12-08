<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import { useToast } from '@/composables/useToast'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import type { Quotation } from '@/types/api'

const route = useRoute()
const router = useRouter()
const toast = useToast()
const quote = ref<Quotation | null>(null)
const loading = ref(true)
const saving = ref(false)
const error = ref<string | null>(null)
const comment = ref('')

function money(value: string | number) {
  return Number(value || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

async function load() {
  loading.value = true
  error.value = null
  try {
    const { data } = await http.get<Quotation>(`/portal/quotations/${route.params.id}`)
    quote.value = data
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load quotation')
  } finally {
    loading.value = false
  }
}

async function decide(decision: 'APPROVED' | 'REJECTED') {
  if (!quote.value) return
  saving.value = true
  error.value = null
  try {
    const { data } = await http.post<Quotation>(`/portal/quotations/${quote.value.id}/decide`, {
      decision,
      comment: comment.value || null,
    })
    quote.value = data
    toast.success(decision === 'APPROVED' ? 'Quotation approved' : 'Quotation rejected')
  } catch (err) {
    error.value = getErrorMessage(err, 'Decision failed')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

onMounted(() => void load())
</script>

<template>
  <div class="space-y-6">
    <button
      class="text-sm font-semibold text-[#b8962d]"
      type="button"
      @click="quote ? router.push({ name: 'portal-job', params: { id: quote.work_order_id } }) : router.push({ name: 'portal-home' })"
    >
      ← Back
    </button>

    <p v-if="loading" class="text-sm text-black/50">Loading…</p>
    <p v-else-if="error && !quote" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>

    <template v-else-if="quote">
      <section class="ab-panel p-5">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p class="text-xs font-semibold uppercase tracking-[0.14em] text-[#b8962d]">Quotation</p>
            <h1 class="font-display mt-1 text-3xl font-semibold text-black">{{ quote.quotation_number }}</h1>
            <p class="mt-2 text-black/55">{{ quote.job_card_number }} · {{ quote.vehicle_registration }}</p>
          </div>
          <StatusBadge :status="quote.status" />
        </div>
        <p v-if="quote.customer_message" class="mt-4 rounded-xl bg-[#f7f3e8] px-4 py-3 text-sm text-black/70">
          {{ quote.customer_message }}
        </p>
      </section>

      <section class="ab-panel overflow-hidden">
        <div class="border-b border-[#e8dfc4] px-5 py-3">
          <h2 class="font-display text-lg font-semibold text-black">Line items</h2>
        </div>
        <div class="divide-y divide-[#f3efe4]">
          <div v-for="item in quote.items" :key="item.id" class="flex items-start justify-between gap-3 px-5 py-4">
            <div>
              <p class="font-semibold text-black">{{ item.description }}</p>
              <p class="text-xs uppercase tracking-wide text-black/40">{{ item.line_type }}</p>
            </div>
            <p class="font-semibold text-black">{{ quote.currency }} {{ money(item.line_total) }}</p>
          </div>
        </div>
        <div class="space-y-1 border-t border-[#e8dfc4] bg-[#faf7f0] px-5 py-4 text-sm">
          <div class="flex justify-between text-black/55"><span>Subtotal</span><span>{{ money(quote.subtotal) }}</span></div>
          <div class="flex justify-between text-black/55"><span>VAT</span><span>{{ money(quote.tax_amount) }}</span></div>
          <div class="flex justify-between text-black/55"><span>Discount</span><span>- {{ money(quote.discount_amount) }}</span></div>
          <div class="flex justify-between pt-2 text-lg font-semibold text-black">
            <span>Total</span><span>{{ quote.currency }} {{ money(quote.total) }}</span>
          </div>
        </div>
      </section>

      <p v-if="error" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>

      <section v-if="quote.status === 'AWAITING_APPROVAL' || quote.status === 'SENT'" class="ab-panel space-y-4 p-5">
        <h2 class="font-display text-xl font-semibold text-black">Your decision</h2>
        <div>
          <label class="ab-label">Comment (optional)</label>
          <textarea v-model="comment" class="ab-input min-h-20" placeholder="Questions or notes for the garage" />
        </div>
        <div class="flex flex-wrap gap-3">
          <button class="ab-btn ab-btn-primary" type="button" :disabled="saving" @click="decide('APPROVED')">
            {{ saving ? 'Saving…' : 'Approve quotation' }}
          </button>
          <button class="ab-btn ab-btn-ghost" type="button" :disabled="saving" @click="decide('REJECTED')">
            Reject
          </button>
        </div>
      </section>

      <section v-else class="ab-panel p-5 text-sm text-black/60">
        Decision recorded as <strong class="text-black">{{ quote.status }}</strong>
        <span v-if="quote.decided_at"> on {{ new Date(quote.decided_at).toLocaleString() }}</span>.
      </section>
    </template>
  </div>
</template>
