<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import PageHero from '@/components/ui/PageHero.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import type { Part, PurchaseOrder, Supplier } from '@/types/api'

const orders = ref<PurchaseOrder[]>([])
const parts = ref<Part[]>([])
const suppliers = ref<Supplier[]>([])
const loading = ref(true)
const error = ref<string | null>(null)
const showForm = ref(false)
const selected = ref<PurchaseOrder | null>(null)

const form = reactive({
  supplier_id: '' as string | number,
  notes: '',
  part_id: '' as string | number,
  quantity_ordered: '1',
  unit_cost: '',
})

async function load() {
  loading.value = true
  error.value = null
  try {
    const [poRes, partsRes, suppliersRes] = await Promise.all([
      http.get<{ items: PurchaseOrder[] }>('/purchase-orders'),
      http.get<{ items: Part[] }>('/parts', { params: { page_size: 100 } }),
      http.get<{ items: Supplier[] }>('/suppliers'),
    ])
    orders.value = poRes.data.items
    parts.value = partsRes.data.items
    suppliers.value = suppliersRes.data.items
    if (suppliers.value.length && !form.supplier_id) form.supplier_id = suppliers.value[0].id
    if (parts.value.length && !form.part_id) {
      form.part_id = parts.value[0].id
      form.unit_cost = String(parts.value[0].buy_price)
    }
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load procurement')
  } finally {
    loading.value = false
  }
}

async function createPo() {
  error.value = null
  try {
    await http.post('/purchase-orders', {
      supplier_id: Number(form.supplier_id),
      notes: form.notes || null,
      items: [
        {
          part_id: Number(form.part_id),
          quantity_ordered: Number(form.quantity_ordered),
          unit_cost: Number(form.unit_cost || 0),
        },
      ],
    })
    showForm.value = false
    form.notes = ''
    await load()
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to create purchase order')
  }
}

async function receiveAll(po: PurchaseOrder) {
  error.value = null
  try {
    await http.post(`/purchase-orders/${po.id}/receive`, {
      items: po.items
        .filter((i) => Number(i.quantity_ordered) - Number(i.quantity_received) > 0)
        .map((i) => ({
          purchase_order_item_id: i.id,
          quantity_received: Number(i.quantity_ordered) - Number(i.quantity_received),
        })),
    })
    await load()
  } catch (err) {
    error.value = getErrorMessage(err, 'GRN failed')
  }
}

onMounted(() => void load())
</script>

<template>
  <div class="space-y-6">
    <PageHero eyebrow="Procurement" title="Purchase orders" subtitle="Order from suppliers and receive stock via GRN.">
      <template #actions>
        <button class="ab-btn ab-btn-primary" type="button" @click="showForm = !showForm">New PO</button>
      </template>
    </PageHero>

    <p v-if="error" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>

    <form v-if="showForm" class="ab-panel grid gap-3 p-5 sm:grid-cols-2" @submit.prevent="createPo">
      <select v-model="form.supplier_id" class="ab-input" required>
        <option v-for="s in suppliers" :key="s.id" :value="s.id">{{ s.name }}</option>
      </select>
      <select v-model="form.part_id" class="ab-input" required @change="form.unit_cost = String(parts.find(p => p.id === Number(form.part_id))?.buy_price || '')">
        <option v-for="p in parts" :key="p.id" :value="p.id">{{ p.sku }} — {{ p.name }}</option>
      </select>
      <input v-model="form.quantity_ordered" class="ab-input" type="number" min="0.01" step="0.01" placeholder="Qty" required />
      <input v-model="form.unit_cost" class="ab-input" type="number" min="0" step="0.01" placeholder="Unit cost" required />
      <input v-model="form.notes" class="ab-input sm:col-span-2" placeholder="Notes" />
      <button class="ab-btn ab-btn-primary sm:col-span-2" type="submit">Create purchase order</button>
    </form>

    <p v-if="loading" class="text-sm text-black/50">Loading…</p>
    <section v-else class="space-y-3">
      <article v-for="po in orders" :key="po.id" class="ab-panel p-5">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p class="font-semibold text-black">{{ po.po_number }} · {{ po.supplier_name }}</p>
            <p class="mt-1 text-sm text-black/55">{{ po.currency }} {{ Number(po.total).toLocaleString() }}</p>
          </div>
          <StatusBadge :status="po.status" />
        </div>
        <ul class="mt-3 space-y-1 text-sm text-black/70">
          <li v-for="item in po.items" :key="item.id">
            {{ item.part_sku }} {{ item.description }} — ordered {{ item.quantity_ordered }}, received {{ item.quantity_received }}
          </li>
        </ul>
        <div class="mt-4 flex flex-wrap gap-2">
          <button
            v-if="po.status === 'ORDERED' || po.status === 'PARTIAL'"
            class="ab-btn ab-btn-primary"
            type="button"
            @click="receiveAll(po)"
          >
            Receive outstanding
          </button>
          <button class="ab-btn ab-btn-ghost" type="button" @click="selected = selected?.id === po.id ? null : po">
            {{ selected?.id === po.id ? 'Hide' : 'Details' }}
          </button>
        </div>
      </article>
      <p v-if="!orders.length" class="ab-panel py-10 text-center text-black/45">No purchase orders yet.</p>
    </section>
  </div>
</template>
