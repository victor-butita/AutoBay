<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import { useToast } from '@/composables/useToast'
import StatusBadge from '@/components/ui/StatusBadge.vue'

interface Invoice {
  id: number
  invoice_number: string
  status: string
  currency: string
  total: string | number
  amount_paid: string | number
  balance_due: string | number
  customer_phone?: string | null
  items: Array<{ id: number; description: string; line_total: string | number }>
}

const route = useRoute()
const router = useRouter()
const toast = useToast()
const invoice = ref<Invoice | null>(null)
const loading = ref(true)
const saving = ref(false)
const error = ref<string | null>(null)
const form = reactive({ phone: '', amount: '' })

async function load() {
  loading.value = true
  error.value = null
  try {
    const { data } = await http.get<Invoice>(`/portal/invoices/${route.params.id}`)
    invoice.value = data
    form.phone = data.customer_phone || ''
    form.amount = String(data.balance_due)
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load invoice')
  } finally {
    loading.value = false
  }
}

async function payStk() {
  if (!invoice.value) return
  saving.value = true
  error.value = null
  try {
    await http.post(`/portal/invoices/${invoice.value.id}/payments/mpesa/stk`, {
      phone: form.phone,
      amount: Number(form.amount || invoice.value.balance_due),
    })
    error.value = 'STK prompt sent. Payment will show as paid after M-Pesa confirmation.'
    toast.success('M-Pesa prompt sent — check your phone')
    await load()
  } catch (err) {
    error.value = getErrorMessage(err, 'STK failed')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

onMounted(() => void load())
</script>

<template>
  <div class="space-y-6">
    <button class="text-sm font-semibold text-[#b8962d]" type="button" @click="router.push({ name: 'portal-invoices' })">← Invoices</button>
    <p v-if="loading" class="text-sm text-black/50">Loading…</p>
    <template v-else-if="invoice">
      <section class="ab-panel p-5">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p class="text-xs font-semibold uppercase tracking-[0.14em] text-[#b8962d]">Invoice</p>
            <h1 class="font-display mt-1 text-3xl font-semibold">{{ invoice.invoice_number }}</h1>
          </div>
          <StatusBadge :status="invoice.status" />
        </div>
        <ul class="mt-4 space-y-2 text-sm">
          <li v-for="item in invoice.items" :key="item.id" class="flex justify-between gap-3">
            <span>{{ item.description }}</span>
            <span class="font-semibold">{{ Number(item.line_total).toLocaleString() }}</span>
          </li>
        </ul>
        <div class="mt-4 border-t border-[#e8dfc4] pt-3 text-sm">
          <div class="flex justify-between"><span>Total</span><span>{{ Number(invoice.total).toLocaleString() }}</span></div>
          <div class="flex justify-between"><span>Paid</span><span>{{ Number(invoice.amount_paid).toLocaleString() }}</span></div>
          <div class="flex justify-between font-semibold"><span>Balance</span><span>{{ Number(invoice.balance_due).toLocaleString() }}</span></div>
        </div>
      </section>

      <p v-if="error" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>

      <section v-if="Number(invoice.balance_due) > 0" class="ab-panel space-y-3 p-5">
        <h2 class="font-display text-xl font-semibold">Pay with M-Pesa</h2>
        <input v-model="form.phone" class="ab-input" placeholder="2547…" />
        <input v-model="form.amount" class="ab-input" type="number" min="0.01" step="0.01" />
        <button class="ab-btn ab-btn-primary" type="button" :disabled="saving" @click="payStk">
          {{ saving ? 'Sending…' : 'Send STK Push' }}
        </button>
      </section>
    </template>
  </div>
</template>
