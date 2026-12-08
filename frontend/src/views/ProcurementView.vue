<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import PageHero from '@/components/ui/PageHero.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import { useConfirm } from '@/composables/useConfirm'
import { useToast } from '@/composables/useToast'
import type { Part, PurchaseOrder, Supplier } from '@/types/api'
import { downloadTextPdf } from '@/utils/downloadPdf'

type PoLineDraft = {
  key: string
  part_id: string
  quantity_ordered: string
  unit_cost: string
}

type ReceiveQtyMap = Record<number, string>

const route = useRoute()
const router = useRouter()
const { confirm } = useConfirm()
const toast = useToast()

const orders = ref<PurchaseOrder[]>([])
const parts = ref<Part[]>([])
const suppliers = ref<Supplier[]>([])
const loading = ref(true)
const error = ref<string | null>(null)
const showForm = ref(false)
const selectedId = ref<number | null>(null)
const statusFilter = ref('')
const busyId = ref<number | null>(null)
const receiveQty = ref<ReceiveQtyMap>({})

const form = reactive({
  supplier_id: '' as string | number,
  notes: '',
  expected_at: '',
  lines: [] as PoLineDraft[],
})

const statusChips = [
  { id: '', label: 'All' },
  { id: 'ORDERED', label: 'Ordered' },
  { id: 'PARTIAL', label: 'Partial' },
  { id: 'RECEIVED', label: 'Received' },
  { id: 'CANCELLED', label: 'Cancelled' },
]

const kpis = computed(() => {
  const open = orders.value.filter((o) => o.status === 'ORDERED' || o.status === 'PARTIAL')
  const received = orders.value.filter((o) => o.status === 'RECEIVED')
  const openValue = open.reduce((sum, o) => sum + Number(o.total || 0), 0)
  return {
    total: orders.value.length,
    open: open.length,
    received: received.length,
    openValue,
  }
})

const formSubtotal = computed(() =>
  form.lines.reduce((sum, line) => sum + Number(line.quantity_ordered || 0) * Number(line.unit_cost || 0), 0),
)

function money(v: number) {
  return v.toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 0 })
}

function when(iso?: string | null) {
  if (!iso) return '—'
  try {
    return new Date(iso).toLocaleString()
  } catch {
    return iso
  }
}

function remaining(item: PurchaseOrder['items'][number]) {
  return Math.max(0, Number(item.quantity_ordered) - Number(item.quantity_received))
}

function newLine(part?: Part): PoLineDraft {
  return {
    key: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    part_id: part ? String(part.id) : '',
    quantity_ordered: '1',
    unit_cost: part ? String(part.buy_price) : '',
  }
}

function addLine(part?: Part) {
  form.lines.push(newLine(part))
}

function removeLine(key: string) {
  if (form.lines.length <= 1) return
  form.lines = form.lines.filter((l) => l.key !== key)
}

function onPartChange(line: PoLineDraft) {
  const part = parts.value.find((p) => p.id === Number(line.part_id))
  if (part) line.unit_cost = String(part.buy_price)
}

function suggestReorderQty(part: Part) {
  const available = Number(part.qty_available)
  const min = Number(part.min_level)
  const gap = Math.max(1, min - available + min)
  return String(gap)
}

async function load() {
  loading.value = true
  error.value = null
  try {
    const [poRes, partsRes, suppliersRes] = await Promise.all([
      http.get<{ items: PurchaseOrder[] }>('/purchase-orders', {
        params: {
          page_size: 100,
          status: statusFilter.value || undefined,
        },
      }),
      http.get<{ items: Part[] }>('/parts', { params: { page_size: 100 } }),
      http.get<{ items: Supplier[] }>('/suppliers'),
    ])
    orders.value = poRes.data.items
    parts.value = partsRes.data.items
    suppliers.value = suppliersRes.data.items
    if (suppliers.value.length && !form.supplier_id) form.supplier_id = suppliers.value[0].id
    if (!form.lines.length) addLine(parts.value[0])
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load procurement')
  } finally {
    loading.value = false
  }
}

function pickSupplierForParts(selectedParts: Part[]) {
  const supplierIds = [...new Set(selectedParts.map((p) => p.preferred_supplier_id).filter(Boolean))] as number[]
  if (supplierIds.length === 1) {
    form.supplier_id = supplierIds[0]
  } else if (supplierIds.length > 1) {
    form.supplier_id = supplierIds[0]
    error.value = 'Parts span multiple suppliers — review the supplier before creating the PO'
  } else if (suppliers.value.length) {
    form.supplier_id = suppliers.value[0].id
  }
}

function clearPrefillQuery() {
  const nextQuery = { ...route.query }
  delete nextQuery.reorder
  delete nextQuery.parts
  delete nextQuery.lines
  delete nextQuery.job
  delete nextQuery.job_card
  void router.replace({ name: 'procurement', query: nextQuery })
}

async function applyJobLinesPrefill() {
  const rawLines = String(route.query.lines || '').trim()
  if (!rawLines) return false
  showForm.value = true
  const drafts: PoLineDraft[] = []
  const selectedParts: Part[] = []
  for (const chunk of rawLines.split(',')) {
    const [idRaw, qtyRaw] = chunk.split(':')
    const partId = Number(idRaw)
    const qty = Number(qtyRaw || 1)
    const part = parts.value.find((p) => p.id === partId)
    if (!part || !Number.isFinite(qty) || qty <= 0) continue
    selectedParts.push(part)
    drafts.push({
      key: `job-${part.id}-${qty}`,
      part_id: String(part.id),
      quantity_ordered: String(qty),
      unit_cost: String(part.buy_price),
    })
  }
  if (!drafts.length) {
    error.value = 'Could not map job shortfall lines to parts'
    return true
  }
  pickSupplierForParts(selectedParts)
  form.lines = drafts
  const jobCard = String(route.query.job_card || '').trim()
  const jobId = String(route.query.job || '').trim()
  form.notes = jobCard
    ? `Job shortfall for ${jobCard}${jobId ? ` (#${jobId})` : ''}`
    : 'Job shortfall reorder'
  return true
}

async function applyReorderPrefill() {
  const fromJob = await applyJobLinesPrefill()
  if (fromJob) {
    clearPrefillQuery()
    return
  }
  if (route.query.reorder !== '1') return
  showForm.value = true
  error.value = null
  try {
    const partIds = String(route.query.parts || '')
      .split(',')
      .map((v) => Number(v))
      .filter((n) => Number.isFinite(n) && n > 0)

    let lowParts: Part[] = []
    if (partIds.length) {
      lowParts = parts.value.filter((p) => partIds.includes(p.id))
    } else {
      const { data } = await http.get<{ items: Part[] }>('/parts', {
        params: { page_size: 100, low_stock_only: true },
      })
      lowParts = data.items
    }

    if (!lowParts.length) {
      error.value = 'No low-stock parts to reorder'
      return
    }

    pickSupplierForParts(lowParts)
    form.lines = lowParts.map((p) => ({
      key: `reorder-${p.id}`,
      part_id: String(p.id),
      quantity_ordered: suggestReorderQty(p),
      unit_cost: String(p.buy_price),
    }))
    form.notes = 'Reorder from low stock'
  } finally {
    clearPrefillQuery()
  }
}

function supplierEmail(po: PurchaseOrder) {
  return suppliers.value.find((s) => s.id === po.supplier_id)?.email || null
}

function downloadPoPdf(po: PurchaseOrder) {
  const lines = [
    `Supplier: ${po.supplier_name || po.supplier_id}`,
    `Status: ${po.status}`,
    `Ordered: ${when(po.ordered_at)}`,
    `Expected: ${when(po.expected_at)}`,
    po.notes ? `Notes: ${po.notes}` : '',
    '',
    'Lines',
    ...po.items.map(
      (item) =>
        `  ${item.part_sku || item.part_id} · ${item.description} · qty ${item.quantity_ordered} · recv ${item.quantity_received} · @ ${item.unit_cost} · ${item.line_total}`,
    ),
    '',
    `Subtotal ${po.currency} ${Number(po.subtotal).toLocaleString()}`,
    `Total ${po.currency} ${Number(po.total).toLocaleString()}`,
  ].filter((line) => line !== undefined)
  downloadTextPdf(`${po.po_number}.pdf`, `Purchase order ${po.po_number}`, lines)
}

async function emailPo(po: PurchaseOrder) {
  const email = supplierEmail(po)
  if (!email) {
    error.value = 'Supplier has no email — add one under Inventory → Suppliers'
    return
  }
  const ok = await confirm({
    title: `Email ${po.po_number}?`,
    message: `Send this purchase order to ${po.supplier_name || 'supplier'}.`,
    detail: email,
    confirmLabel: 'Send email',
  })
  if (!ok) return
  busyId.value = po.id
  error.value = null
  try {
    await http.post(`/purchase-orders/${po.id}/email`)
    toast.success(`Purchase order emailed to ${email}`)
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to email purchase order')
    toast.error(error.value)
  } finally {
    busyId.value = null
  }
}

async function createPo() {
  error.value = null
  const items = form.lines
    .filter((l) => l.part_id && Number(l.quantity_ordered) > 0)
    .map((l) => ({
      part_id: Number(l.part_id),
      quantity_ordered: Number(l.quantity_ordered),
      unit_cost: Number(l.unit_cost || 0),
    }))
  if (!items.length) {
    error.value = 'Add at least one line'
    return
  }
  try {
    await http.post('/purchase-orders', {
      supplier_id: Number(form.supplier_id),
      notes: form.notes || null,
      expected_at: form.expected_at ? new Date(form.expected_at).toISOString() : null,
      items,
    })
    showForm.value = false
    form.notes = ''
    form.expected_at = ''
    form.lines = [newLine(parts.value[0])]
    await load()
    toast.success('Purchase order created')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to create purchase order')
    toast.error(error.value)
  }
}

function toggleDetails(po: PurchaseOrder) {
  if (selectedId.value === po.id) {
    selectedId.value = null
    return
  }
  selectedId.value = po.id
  const map: ReceiveQtyMap = {}
  for (const item of po.items) {
    const rem = remaining(item)
    map[item.id] = rem > 0 ? String(rem) : '0'
  }
  receiveQty.value = map
}

async function receivePartial(po: PurchaseOrder) {
  error.value = null
  const items = po.items
    .map((item) => ({
      purchase_order_item_id: item.id,
      quantity_received: Number(receiveQty.value[item.id] || 0),
    }))
    .filter((i) => i.quantity_received > 0)
  if (!items.length) {
    error.value = 'Enter a receive quantity on at least one line'
    return
  }
  busyId.value = po.id
  try {
    await http.post(`/purchase-orders/${po.id}/receive`, { items })
    await load()
    const refreshed = orders.value.find((o) => o.id === po.id)
    if (refreshed) toggleDetails(refreshed)
    toast.success('Goods received')
  } catch (err) {
    error.value = getErrorMessage(err, 'GRN failed')
    toast.error(error.value)
  } finally {
    busyId.value = null
  }
}

async function receiveAll(po: PurchaseOrder) {
  error.value = null
  busyId.value = po.id
  try {
    await http.post(`/purchase-orders/${po.id}/receive`, {
      items: po.items
        .filter((i) => remaining(i) > 0)
        .map((i) => ({
          purchase_order_item_id: i.id,
          quantity_received: remaining(i),
        })),
    })
    await load()
    toast.success('All outstanding lines received')
  } catch (err) {
    error.value = getErrorMessage(err, 'GRN failed')
    toast.error(error.value)
  } finally {
    busyId.value = null
  }
}

async function cancelPo(po: PurchaseOrder) {
  const ok = await confirm({
    title: `Cancel ${po.po_number}?`,
    message: 'This marks the purchase order as cancelled. Stock is unchanged.',
    detail: po.supplier_name || null,
    confirmLabel: 'Cancel PO',
    tone: 'danger',
  })
  if (!ok) return
  busyId.value = po.id
  error.value = null
  try {
    await http.post(`/purchase-orders/${po.id}/cancel`)
    await load()
    if (selectedId.value === po.id) selectedId.value = null
    toast.success(`${po.po_number} cancelled`)
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to cancel purchase order')
    toast.error(error.value)
  } finally {
    busyId.value = null
  }
}

watch(statusFilter, () => void load())

onMounted(async () => {
  await load()
  await applyReorderPrefill()
})
</script>

<template>
  <div class="space-y-6">
    <PageHero eyebrow="Procurement" title="Purchase orders" subtitle="Multi-line orders, partial GRNs and supplier reorders.">
      <template #actions>
        <button class="ab-btn ab-btn-primary" type="button" @click="showForm = !showForm">
          {{ showForm ? 'Close form' : 'New PO' }}
        </button>
      </template>
    </PageHero>

    <p v-if="error" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>

    <section class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <article class="ab-panel p-4">
        <p class="text-xs font-semibold uppercase tracking-wide text-black/45">POs</p>
        <p class="font-display mt-2 text-2xl font-semibold">{{ kpis.total }}</p>
      </article>
      <article class="ab-panel p-4">
        <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Open</p>
        <p class="font-display mt-2 text-2xl font-semibold">{{ kpis.open }}</p>
      </article>
      <article class="ab-panel p-4">
        <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Received</p>
        <p class="font-display mt-2 text-2xl font-semibold">{{ kpis.received }}</p>
      </article>
      <article class="ab-panel p-4">
        <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Open value</p>
        <p class="font-display mt-2 text-2xl font-semibold">KES {{ money(kpis.openValue) }}</p>
      </article>
    </section>

    <form v-if="showForm" class="ab-panel space-y-4 p-5" @submit.prevent="createPo">
      <div class="grid gap-3 sm:grid-cols-2">
        <div>
          <label class="ab-label">Supplier</label>
          <select v-model="form.supplier_id" class="ab-input" required>
            <option v-for="s in suppliers" :key="s.id" :value="s.id">{{ s.name }}</option>
          </select>
        </div>
        <div>
          <label class="ab-label">Expected date</label>
          <input v-model="form.expected_at" class="ab-input" type="date" />
        </div>
        <div class="sm:col-span-2">
          <label class="ab-label">Notes</label>
          <input v-model="form.notes" class="ab-input" placeholder="Delivery notes, job refs…" />
        </div>
      </div>

      <div class="space-y-3">
        <div class="flex items-center justify-between gap-3">
          <h3 class="font-display text-lg font-semibold">Lines</h3>
          <button class="ab-btn ab-btn-ghost !px-3 !py-2" type="button" @click="addLine()">+ Add line</button>
        </div>
        <div
          v-for="line in form.lines"
          :key="line.key"
          class="grid gap-2 rounded-2xl border border-[#efe6cf] p-3 sm:grid-cols-[1.6fr_0.7fr_0.7fr_auto]"
        >
          <select v-model="line.part_id" class="ab-input" required @change="onPartChange(line)">
            <option value="" disabled>Select part</option>
            <option v-for="p in parts" :key="p.id" :value="String(p.id)">
              {{ p.sku }} — {{ p.name }}
            </option>
          </select>
          <input v-model="line.quantity_ordered" class="ab-input" type="number" min="0.01" step="0.01" placeholder="Qty" required />
          <input v-model="line.unit_cost" class="ab-input" type="number" min="0" step="0.01" placeholder="Unit cost" required />
          <button
            class="rounded-full border border-[#e8dfc4] px-3 py-2 text-xs font-bold text-black/55 disabled:opacity-40"
            type="button"
            :disabled="form.lines.length <= 1"
            @click="removeLine(line.key)"
          >
            Remove
          </button>
        </div>
        <p class="text-sm font-semibold text-black/60">Subtotal KES {{ money(formSubtotal) }}</p>
      </div>

      <button class="ab-btn ab-btn-primary" type="submit">Create purchase order</button>
    </form>

    <div class="flex flex-wrap gap-2">
      <button
        v-for="chip in statusChips"
        :key="chip.id || 'all'"
        class="rounded-full px-4 py-2 text-sm font-semibold transition"
        type="button"
        :class="statusFilter === chip.id ? 'bg-[#d4af37] text-black' : 'bg-[#f7f3e8] text-black/65'"
        @click="statusFilter = chip.id"
      >
        {{ chip.label }}
      </button>
    </div>

    <p v-if="loading" class="text-sm text-black/50">Loading…</p>
    <section v-else class="space-y-3">
      <article v-for="po in orders" :key="po.id" class="ab-panel p-5">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p class="font-semibold text-black">{{ po.po_number }} · {{ po.supplier_name }}</p>
            <p class="mt-1 text-sm text-black/55">
              {{ po.currency }} {{ Number(po.total).toLocaleString() }}
              <span v-if="po.expected_at"> · due {{ when(po.expected_at) }}</span>
            </p>
            <p v-if="po.notes" class="mt-1 text-sm text-black/45">{{ po.notes }}</p>
          </div>
          <StatusBadge :status="po.status" />
        </div>

        <ul class="mt-3 space-y-1 text-sm text-black/70">
          <li v-for="item in po.items" :key="item.id">
            {{ item.part_sku }} {{ item.description }} — ordered {{ item.quantity_ordered }}, received
            {{ item.quantity_received }}
            <span v-if="remaining(item) > 0" class="text-[#b8962d]"> · remaining {{ remaining(item) }}</span>
          </li>
        </ul>

        <div class="mt-4 flex flex-wrap gap-2">
          <button
            v-if="po.status === 'ORDERED' || po.status === 'PARTIAL'"
            class="ab-btn ab-btn-primary"
            type="button"
            :disabled="busyId === po.id"
            @click="receiveAll(po)"
          >
            Receive all outstanding
          </button>
          <button
            class="ab-btn ab-btn-ghost"
            type="button"
            @click="toggleDetails(po)"
          >
            {{ selectedId === po.id ? 'Hide details' : 'Details / partial GRN' }}
          </button>
          <button class="ab-btn ab-btn-ghost" type="button" @click="downloadPoPdf(po)">
            Download PDF
          </button>
          <button
            v-if="po.status !== 'CANCELLED'"
            class="ab-btn ab-btn-ghost"
            type="button"
            :disabled="busyId === po.id || !supplierEmail(po)"
            :title="supplierEmail(po) || 'Supplier has no email'"
            @click="emailPo(po)"
          >
            Email supplier
          </button>
          <button
            v-if="po.status === 'ORDERED'"
            class="rounded-full bg-rose-700 px-3 py-2 text-sm font-bold text-white hover:bg-rose-800 disabled:opacity-50"
            type="button"
            :disabled="busyId === po.id"
            @click="cancelPo(po)"
          >
            Cancel PO
          </button>
        </div>

        <div v-if="selectedId === po.id" class="mt-4 space-y-3 rounded-2xl border border-[#efe6cf] bg-[#faf7ef] p-4">
          <div class="flex flex-wrap items-center justify-between gap-2 text-sm text-black/55">
            <span>Ordered {{ when(po.ordered_at) }}</span>
            <span>Expected {{ when(po.expected_at) }}</span>
          </div>
          <div
            v-for="item in po.items"
            :key="`recv-${item.id}`"
            class="grid gap-2 sm:grid-cols-[1.4fr_0.6fr_0.6fr]"
          >
            <div>
              <p class="font-semibold text-black">{{ item.part_sku }} · {{ item.description }}</p>
              <p class="text-xs text-black/45">
                Ordered {{ item.quantity_ordered }} · received {{ item.quantity_received }} · remaining
                {{ remaining(item) }}
              </p>
            </div>
            <p class="text-sm text-black/55 self-center">@ {{ Number(item.unit_cost).toLocaleString() }}</p>
            <input
              v-if="po.status === 'ORDERED' || po.status === 'PARTIAL'"
              v-model="receiveQty[item.id]"
              class="ab-input"
              type="number"
              min="0"
              :max="remaining(item)"
              step="0.01"
              :disabled="remaining(item) <= 0"
              placeholder="Receive qty"
            />
            <p v-else class="self-center text-sm text-black/45">—</p>
          </div>
          <button
            v-if="po.status === 'ORDERED' || po.status === 'PARTIAL'"
            class="ab-btn ab-btn-primary"
            type="button"
            :disabled="busyId === po.id"
            @click="receivePartial(po)"
          >
            Receive entered quantities
          </button>
        </div>
      </article>
      <p v-if="!orders.length" class="ab-panel py-10 text-center text-black/45">No purchase orders in this filter.</p>
    </section>
  </div>
</template>
