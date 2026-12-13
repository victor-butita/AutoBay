<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import ListLifecycleBar from '@/components/ui/ListLifecycleBar.vue'
import PageHero from '@/components/ui/PageHero.vue'
import { useLifecycleActions } from '@/composables/useLifecycleActions'
import { useToast } from '@/composables/useToast'
import { useListSelection } from '@/composables/useListSelection'
import type { Part, StockMovement, Supplier } from '@/types/api'

type Tab = 'catalogue' | 'movements' | 'suppliers'

const router = useRouter()
const toast = useToast()
const tab = ref<Tab>('catalogue')
const parts = ref<Part[]>([])
const suppliers = ref<Supplier[]>([])
const movements = ref<StockMovement[]>([])
const search = ref('')
const lowStockOnly = ref(false)
const loading = ref(false)
const movementsLoading = ref(false)
const error = ref<string | null>(null)
const showPartForm = ref(false)
const showSupplierForm = ref(false)

const editingPart = ref<Part | null>(null)
const adjustingPart = ref<Part | null>(null)
const historyPart = ref<Part | null>(null)
const historyRows = ref<StockMovement[]>([])
const historyLoading = ref(false)
const editingSupplier = ref<Supplier | null>(null)
const actionBusy = ref(false)

const {
  selected: selectedParts,
  selectedCount: selectedPartsCount,
  allSelected: allPartsSelected,
  isSelected: isPartSelected,
  toggle: togglePart,
  toggleAll: toggleAllParts,
  clear: clearParts,
} = useListSelection(parts)

const {
  selected: selectedSuppliers,
  selectedCount: selectedSuppliersCount,
  isSelected: isSupplierSelected,
  toggle: toggleSupplier,
  clear: clearSuppliers,
} = useListSelection(suppliers)

const {
  visibility: partsVisibility,
  busy: partsBusy,
  archiveSelected: archiveParts,
  unarchiveSelected: unarchiveParts,
  deleteSelected: deleteParts,
} = useLifecycleActions({
  resourceLabel: 'part',
  archivePath: '/parts/bulk-archive',
  unarchivePath: '/parts/bulk-unarchive',
  deletePath: '/parts/bulk-delete',
  onDone: async () => {
    clearParts()
    await load()
  },
  errorRef: error,
})

const {
  visibility: suppliersVisibility,
  busy: suppliersBusy,
  archiveSelected: archiveSuppliers,
  unarchiveSelected: unarchiveSuppliers,
  deleteSelected: deleteSuppliers,
} = useLifecycleActions({
  resourceLabel: 'supplier',
  archivePath: '/suppliers/bulk-archive',
  unarchivePath: '/suppliers/bulk-unarchive',
  deletePath: '/suppliers/bulk-delete',
  onDone: async () => {
    clearSuppliers()
    await load()
  },
  errorRef: error,
})

const partForm = reactive({
  sku: '',
  name: '',
  brand: '',
  category: '',
  item_kind: 'PART',
  operational_status: 'IN_SERVICE',
  buy_price: '',
  sell_price: '',
  opening_qty: '0',
  min_level: '2',
  preferred_supplier_id: '' as string | number,
})

const editForm = reactive({
  name: '',
  brand: '',
  category: '',
  item_kind: 'PART',
  operational_status: '' as string,
  buy_price: '',
  sell_price: '',
  min_level: '',
  preferred_supplier_id: '' as string | number,
})

const adjustForm = reactive({
  quantity: '1',
  notes: '',
})

const supplierForm = reactive({
  name: '',
  contact_name: '',
  phone: '',
  email: '',
  city: '',
  notes: '',
})

const supplierEditForm = reactive({
  name: '',
  contact_name: '',
  phone: '',
  email: '',
  city: '',
  notes: '',
})

const kpis = computed(() => {
  const list = parts.value
  const valuation = list.reduce((sum, p) => sum + Number(p.qty_on_hand || 0) * Number(p.buy_price || 0), 0)
  const reserved = list.reduce((sum, p) => sum + Number(p.qty_reserved || 0), 0)
  const low = list.filter((p) => p.is_low_stock).length
  return {
    skus: list.length,
    valuation,
    reserved,
    low,
  }
})

const tabs: Array<{ id: Tab; label: string }> = [
  { id: 'catalogue', label: 'Catalogue' },
  { id: 'movements', label: 'Movements' },
  { id: 'suppliers', label: 'Suppliers' },
]

function money(v: number) {
  return v.toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 0 })
}

function when(iso: string) {
  try {
    return new Date(iso).toLocaleString()
  } catch {
    return iso
  }
}

async function load() {
  loading.value = true
  error.value = null
  try {
    const [partsRes, suppliersRes] = await Promise.all([
      http.get<{ items: Part[]; total: number }>('/parts', {
        params: {
          search: search.value || undefined,
          page_size: 100,
          visibility: partsVisibility.value,
          low_stock_only: lowStockOnly.value || undefined,
        },
      }),
      http.get<{ items: Supplier[] }>('/suppliers', {
        params: { visibility: suppliersVisibility.value },
      }),
    ])
    parts.value = partsRes.data.items
    suppliers.value = suppliersRes.data.items
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load inventory')
  } finally {
    loading.value = false
  }
}

async function loadMovements() {
  movementsLoading.value = true
  error.value = null
  try {
    const { data } = await http.get<StockMovement[]>('/stock-movements', { params: { limit: 100 } })
    movements.value = data
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load movements')
  } finally {
    movementsLoading.value = false
  }
}

async function createPart() {
  error.value = null
  try {
    await http.post('/parts', {
      sku: partForm.sku,
      name: partForm.name,
      brand: partForm.brand || null,
      category: partForm.category || null,
      item_kind: partForm.item_kind,
      operational_status: partForm.item_kind === 'PART' ? null : partForm.operational_status || 'IN_SERVICE',
      buy_price: Number(partForm.buy_price || 0),
      sell_price: Number(partForm.sell_price || 0),
      opening_qty: Number(partForm.opening_qty || 0),
      min_level: Number(partForm.min_level || 0),
      preferred_supplier_id: partForm.preferred_supplier_id ? Number(partForm.preferred_supplier_id) : null,
    })
    showPartForm.value = false
    Object.assign(partForm, {
      sku: '',
      name: '',
      brand: '',
      category: '',
      item_kind: 'PART',
      operational_status: 'IN_SERVICE',
      buy_price: '',
      sell_price: '',
      opening_qty: '0',
      min_level: '2',
      preferred_supplier_id: '',
    })
    await load()
    toast.success('Catalogue item created')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to create part')
    toast.error(error.value)
  }
}

async function createSupplier() {
  error.value = null
  try {
    await http.post('/suppliers', {
      name: supplierForm.name,
      contact_name: supplierForm.contact_name || null,
      phone: supplierForm.phone || null,
      email: supplierForm.email || null,
      city: supplierForm.city || null,
      notes: supplierForm.notes || null,
    })
    showSupplierForm.value = false
    Object.assign(supplierForm, { name: '', contact_name: '', phone: '', email: '', city: '', notes: '' })
    await load()
    toast.success('Supplier created')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to create supplier')
    toast.error(error.value)
  }
}

function openEdit(part: Part) {
  editingPart.value = part
  Object.assign(editForm, {
    name: part.name,
    brand: part.brand || '',
    category: part.category || '',
    item_kind: part.item_kind || 'PART',
    operational_status: part.operational_status || '',
    buy_price: String(part.buy_price),
    sell_price: String(part.sell_price),
    min_level: String(part.min_level),
    preferred_supplier_id: part.preferred_supplier_id || '',
  })
}

async function saveEdit() {
  if (!editingPart.value) return
  actionBusy.value = true
  error.value = null
  try {
    await http.patch(`/parts/${editingPart.value.id}`, {
      name: editForm.name,
      brand: editForm.brand || null,
      category: editForm.category || null,
      item_kind: editForm.item_kind,
      operational_status: editForm.item_kind === 'PART' ? null : editForm.operational_status || 'IN_SERVICE',
      buy_price: Number(editForm.buy_price || 0),
      sell_price: Number(editForm.sell_price || 0),
      min_level: Number(editForm.min_level || 0),
      preferred_supplier_id: editForm.preferred_supplier_id ? Number(editForm.preferred_supplier_id) : null,
    })
    editingPart.value = null
    await load()
    toast.success('Part updated')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to update part')
    toast.error(error.value)
  } finally {
    actionBusy.value = false
  }
}

function openAdjust(part: Part) {
  adjustingPart.value = part
  Object.assign(adjustForm, { quantity: '1', notes: '' })
}

async function saveAdjust() {
  if (!adjustingPart.value) return
  const qty = Number(adjustForm.quantity)
  if (!qty) {
    error.value = 'Adjustment quantity cannot be zero'
    return
  }
  actionBusy.value = true
  error.value = null
  try {
    await http.post(`/parts/${adjustingPart.value.id}/adjust`, {
      quantity: qty,
      notes: adjustForm.notes || (qty > 0 ? 'Manual stock in' : 'Manual stock out'),
    })
    adjustingPart.value = null
    await load()
    if (tab.value === 'movements') await loadMovements()
    toast.success('Stock adjusted')
  } catch (err) {
    error.value = getErrorMessage(err, 'Stock adjustment failed')
    toast.error(error.value)
  } finally {
    actionBusy.value = false
  }
}

async function openHistory(part: Part) {
  historyPart.value = part
  historyLoading.value = true
  historyRows.value = []
  error.value = null
  try {
    const { data } = await http.get<StockMovement[]>('/stock-movements', {
      params: { part_id: part.id, limit: 50 },
    })
    historyRows.value = data
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load part history')
  } finally {
    historyLoading.value = false
  }
}

function openSupplierEdit(s: Supplier) {
  editingSupplier.value = s
  Object.assign(supplierEditForm, {
    name: s.name,
    contact_name: s.contact_name || '',
    phone: s.phone || '',
    email: s.email || '',
    city: s.city || '',
    notes: s.notes || '',
  })
}

async function saveSupplierEdit() {
  if (!editingSupplier.value) return
  actionBusy.value = true
  error.value = null
  try {
    await http.patch(`/suppliers/${editingSupplier.value.id}`, {
      name: supplierEditForm.name,
      contact_name: supplierEditForm.contact_name || null,
      phone: supplierEditForm.phone || null,
      email: supplierEditForm.email || null,
      city: supplierEditForm.city || null,
      notes: supplierEditForm.notes || null,
    })
    editingSupplier.value = null
    await load()
    toast.success('Supplier updated')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to update supplier')
    toast.error(error.value)
  } finally {
    actionBusy.value = false
  }
}

function goReorder(partIds?: number[]) {
  const query: Record<string, string> = { reorder: '1' }
  if (partIds?.length) query.parts = partIds.join(',')
  void router.push({ name: 'procurement', query })
}

function setTab(next: Tab) {
  tab.value = next
  if (next === 'movements') void loadMovements()
}

let timer: number | undefined
watch([search, lowStockOnly], () => {
  window.clearTimeout(timer)
  timer = window.setTimeout(() => void load(), 250)
})
watch(partsVisibility, () => void load())
watch(suppliersVisibility, () => void load())

onMounted(() => void load())
</script>

<template>
  <div class="space-y-6">
    <PageHero eyebrow="Inventory" title="Parts & stock" subtitle="Catalogue, adjustments, movements and suppliers.">
      <template #actions>
        <button
          v-if="kpis.low > 0"
          class="ab-btn ab-btn-ghost"
          type="button"
          @click="goReorder()"
        >
          Reorder low stock ({{ kpis.low }})
        </button>
        <button class="ab-btn ab-btn-ghost" type="button" @click="showSupplierForm = !showSupplierForm; tab = 'suppliers'">
          Add supplier
        </button>
        <button class="ab-btn ab-btn-primary" type="button" @click="showPartForm = !showPartForm; tab = 'catalogue'">
          Add part
        </button>
      </template>
    </PageHero>

    <p v-if="error" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>

    <section class="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <article class="ab-panel p-4">
        <p class="text-xs font-semibold uppercase tracking-wide text-black/45">SKUs</p>
        <p class="font-display mt-2 text-2xl font-semibold">{{ kpis.skus }}</p>
      </article>
      <article class="ab-panel p-4">
        <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Stock value</p>
        <p class="font-display mt-2 text-2xl font-semibold">KES {{ money(kpis.valuation) }}</p>
      </article>
      <article class="ab-panel p-4">
        <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Reserved</p>
        <p class="font-display mt-2 text-2xl font-semibold">{{ kpis.reserved }}</p>
      </article>
      <article class="ab-panel p-4">
        <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Low stock</p>
        <p class="font-display mt-2 text-2xl font-semibold" :class="kpis.low ? 'text-rose-700' : ''">{{ kpis.low }}</p>
      </article>
    </section>

    <div class="flex flex-wrap gap-2">
      <button
        v-for="item in tabs"
        :key="item.id"
        class="rounded-full px-4 py-2 text-sm font-semibold transition"
        type="button"
        :class="tab === item.id ? 'bg-[#d4af37] text-black' : 'bg-[#f7f3e8] text-black/65'"
        @click="setTab(item.id)"
      >
        {{ item.label }}
      </button>
    </div>

    <section v-if="showPartForm && tab === 'catalogue'" class="ab-panel grid gap-3 p-5 sm:grid-cols-2">
      <input v-model="partForm.sku" class="ab-input" placeholder="SKU / asset code" required />
      <input v-model="partForm.name" class="ab-input" placeholder="Name (part, tool or machine)" required />
      <select v-model="partForm.item_kind" class="ab-input">
        <option value="PART">Spare part</option>
        <option value="TOOL">Tool</option>
        <option value="MACHINERY">Machinery / bay equipment</option>
      </select>
      <select v-if="partForm.item_kind !== 'PART'" v-model="partForm.operational_status" class="ab-input">
        <option value="IN_SERVICE">In service</option>
        <option value="MAINTENANCE">Maintenance</option>
        <option value="OUT_OF_SERVICE">Out of service</option>
        <option value="RETIRED">Retired</option>
      </select>
      <input v-model="partForm.brand" class="ab-input" placeholder="Brand" />
      <input v-model="partForm.category" class="ab-input" placeholder="Category" />
      <input v-model="partForm.buy_price" class="ab-input" type="number" placeholder="Buy price" />
      <input v-model="partForm.sell_price" class="ab-input" type="number" placeholder="Sell price" />
      <input v-model="partForm.opening_qty" class="ab-input" type="number" placeholder="Opening qty" />
      <input v-model="partForm.min_level" class="ab-input" type="number" placeholder="Min level" />
      <select v-model="partForm.preferred_supplier_id" class="ab-input sm:col-span-2">
        <option value="">Preferred supplier (optional)</option>
        <option v-for="s in suppliers" :key="s.id" :value="s.id">{{ s.name }}</option>
      </select>
      <button class="ab-btn ab-btn-primary sm:col-span-2" type="button" @click="createPart">Save item</button>
    </section>

    <section v-if="showSupplierForm && tab === 'suppliers'" class="ab-panel grid gap-3 p-5 sm:grid-cols-2">
      <input v-model="supplierForm.name" class="ab-input" placeholder="Supplier name" required />
      <input v-model="supplierForm.contact_name" class="ab-input" placeholder="Contact" />
      <input v-model="supplierForm.phone" class="ab-input" placeholder="Phone" />
      <input v-model="supplierForm.email" class="ab-input" placeholder="Email" />
      <input v-model="supplierForm.city" class="ab-input" placeholder="City" />
      <input v-model="supplierForm.notes" class="ab-input" placeholder="Notes" />
      <button class="ab-btn ab-btn-primary sm:col-span-2" type="button" @click="createSupplier">Save supplier</button>
    </section>

    <template v-if="tab === 'catalogue'">
      <section class="ab-panel p-4 sm:p-5">
        <div class="space-y-3">
          <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
            <input v-model="search" class="ab-input flex-1" type="search" placeholder="Search SKU, name, brand…" />
            <label class="flex items-center gap-2 text-sm font-semibold text-black/70">
              <input v-model="lowStockOnly" type="checkbox" />
              Low stock only
            </label>
          </div>
          <ListLifecycleBar
            v-model:visibility="partsVisibility"
            :selected-count="selectedPartsCount"
            :archiving="partsBusy"
            @archive="archiveParts(selectedParts)"
            @unarchive="unarchiveParts(selectedParts)"
            @remove="deleteParts(selectedParts)"
          />
        </div>
        <p v-if="loading" class="mt-4 text-sm text-black/50">Loading…</p>
        <div v-else class="mt-4 space-y-3 md:hidden">
          <article
            v-for="part in parts"
            :key="`m-${part.id}`"
            class="rounded-2xl border border-[#e8dfc4] p-3"
            :class="part.is_low_stock ? 'bg-rose-50/40' : 'bg-white'"
          >
            <div class="flex items-start gap-3">
              <input class="mt-1" type="checkbox" :checked="isPartSelected(part.id)" @change="togglePart(part.id)" />
              <div class="min-w-0 flex-1">
                <p class="font-semibold">{{ part.name }}</p>
                <p class="text-xs text-black/45">{{ part.sku }} · {{ part.item_kind || 'PART' }}</p>
                <p class="mt-1 text-sm text-black/60">
                  On hand {{ part.qty_on_hand }} · Available {{ part.qty_available }} · Min {{ part.min_level }}
                </p>
                <p class="mt-0.5 text-sm font-semibold">Sell {{ Number(part.sell_price).toLocaleString() }}</p>
                <p v-if="part.is_low_stock" class="text-xs font-semibold text-rose-600">Low stock</p>
                <div class="mt-2 flex flex-wrap gap-1.5">
                  <button class="rounded-full bg-[#d4af37] px-2.5 py-1.5 text-[0.7rem] font-bold" type="button" @click="openEdit(part)">Edit</button>
                  <button class="rounded-full border border-[#e8dfc4] bg-white px-2.5 py-1.5 text-[0.7rem] font-bold text-black/70" type="button" @click="openAdjust(part)">Adjust</button>
                  <button class="rounded-full border border-[#e8dfc4] bg-white px-2.5 py-1.5 text-[0.7rem] font-bold text-black/70" type="button" @click="openHistory(part)">History</button>
                  <button
                    v-if="part.is_low_stock"
                    class="rounded-full bg-rose-700 px-2.5 py-1.5 text-[0.7rem] font-bold text-white"
                    type="button"
                    @click="goReorder([part.id])"
                  >
                    Reorder
                  </button>
                </div>
              </div>
            </div>
          </article>
          <p v-if="!parts.length" class="py-10 text-center text-black/45">No parts match.</p>
        </div>
        <div v-if="!loading" class="ab-table-wrap mt-4 hidden md:block">
          <table class="ab-table">
            <thead>
              <tr>
                <th class="w-10">
                  <input type="checkbox" :checked="allPartsSelected" @change="toggleAllParts()" />
                </th>
                <th>SKU</th>
                <th>Part</th>
                <th>On hand</th>
                <th>Reserved</th>
                <th>Available</th>
                <th>Min</th>
                <th>Sell</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="part in parts" :key="part.id" :class="part.is_low_stock ? 'bg-rose-50/40' : ''">
                <td>
                  <input type="checkbox" :checked="isPartSelected(part.id)" @change="togglePart(part.id)" />
                </td>
                <td class="font-semibold">{{ part.sku }}</td>
                <td>
                  <p class="font-medium">{{ part.name }}</p>
                  <p class="text-xs text-black/45">
                    <span class="font-semibold text-[#b8962d]">{{ part.item_kind || 'PART' }}</span>
                    <span v-if="part.operational_status"> · {{ part.operational_status.replaceAll('_', ' ') }}</span>
                    · {{ part.brand || '—' }} · {{ part.category || 'General' }}
                    <span v-if="part.preferred_supplier_name"> · {{ part.preferred_supplier_name }}</span>
                  </p>
                  <p v-if="part.is_low_stock" class="text-xs font-semibold text-rose-600">Low stock</p>
                </td>
                <td>{{ part.qty_on_hand }}</td>
                <td>{{ part.qty_reserved }}</td>
                <td class="font-semibold">{{ part.qty_available }}</td>
                <td>{{ part.min_level }}</td>
                <td>{{ Number(part.sell_price).toLocaleString() }}</td>
                <td class="whitespace-nowrap">
                  <div class="flex flex-wrap gap-1.5">
                    <button class="rounded-full bg-[#d4af37] px-2.5 py-1 text-[0.7rem] font-bold" type="button" @click="openEdit(part)">
                      Edit
                    </button>
                    <button
                      class="rounded-full border border-[#e8dfc4] bg-white px-2.5 py-1 text-[0.7rem] font-bold text-black/70"
                      type="button"
                      @click="openAdjust(part)"
                    >
                      Adjust
                    </button>
                    <button
                      class="rounded-full border border-[#e8dfc4] bg-white px-2.5 py-1 text-[0.7rem] font-bold text-black/70"
                      type="button"
                      @click="openHistory(part)"
                    >
                      History
                    </button>
                    <button
                      v-if="part.is_low_stock"
                      class="rounded-full bg-rose-700 px-2.5 py-1 text-[0.7rem] font-bold text-white"
                      type="button"
                      @click="goReorder([part.id])"
                    >
                      Reorder
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
          <p v-if="!parts.length" class="py-10 text-center text-black/45">No parts match.</p>
        </div>
      </section>
    </template>

    <template v-else-if="tab === 'movements'">
      <section class="ab-panel overflow-hidden">
        <div class="flex items-center justify-between border-b border-[#efe6cf] px-5 py-4">
          <h2 class="font-display text-lg font-semibold">Stock ledger</h2>
          <button class="ab-btn ab-btn-ghost !px-3 !py-2" type="button" @click="loadMovements">Refresh</button>
        </div>
        <p v-if="movementsLoading" class="px-5 py-6 text-sm text-black/50">Loading movements…</p>
        <div v-else class="ab-table-wrap">
          <table class="ab-table">
            <thead>
              <tr>
                <th>When</th>
                <th>Part</th>
                <th>Type</th>
                <th>Qty</th>
                <th>Notes</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in movements" :key="row.id">
                <td class="whitespace-nowrap text-sm text-black/55">{{ when(row.created_at) }}</td>
                <td>
                  <p class="font-semibold">{{ row.part_sku }}</p>
                  <p class="text-xs text-black/45">{{ row.part_name }}</p>
                </td>
                <td class="text-sm font-semibold">{{ row.movement_type }}</td>
                <td class="font-semibold" :class="Number(row.quantity) < 0 ? 'text-rose-700' : 'text-[#1a3a1f]'">
                  {{ Number(row.quantity) > 0 ? '+' : '' }}{{ row.quantity }}
                </td>
                <td class="text-sm text-black/55">{{ row.notes || '—' }}</td>
              </tr>
            </tbody>
          </table>
          <p v-if="!movements.length" class="py-10 text-center text-black/45">No movements yet.</p>
        </div>
      </section>
    </template>

    <template v-else>
      <section class="ab-panel p-5">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <h2 class="font-display text-xl font-semibold text-black">Suppliers</h2>
          <ListLifecycleBar
            v-model:visibility="suppliersVisibility"
            :selected-count="selectedSuppliersCount"
            :archiving="suppliersBusy"
            @archive="archiveSuppliers(selectedSuppliers)"
            @unarchive="unarchiveSuppliers(selectedSuppliers)"
            @remove="deleteSuppliers(selectedSuppliers)"
          />
        </div>
        <div class="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <article
            v-for="s in suppliers"
            :key="s.id"
            class="rounded-2xl border border-[#e8dfc4] p-4"
            :class="isSupplierSelected(s.id) ? 'ring-1 ring-[#d4af37]' : ''"
          >
            <label class="flex items-start gap-2">
              <input
                type="checkbox"
                class="mt-1"
                :checked="isSupplierSelected(s.id)"
                @change="toggleSupplier(s.id)"
              />
              <span class="min-w-0 flex-1">
                <p class="font-semibold text-black">{{ s.name }}</p>
                <p class="mt-1 text-sm text-black/55">{{ s.contact_name || '—' }} · {{ s.city || 'No city' }}</p>
                <p class="mt-1 text-sm text-black/45">{{ s.phone || 'No phone' }}</p>
                <p v-if="s.email" class="mt-1 text-sm text-black/45">{{ s.email }}</p>
                <button
                  class="mt-3 rounded-full border border-[#e8dfc4] bg-white px-2.5 py-1 text-[0.7rem] font-bold text-black/70"
                  type="button"
                  @click.prevent="openSupplierEdit(s)"
                >
                  Edit
                </button>
              </span>
            </label>
          </article>
        </div>
        <p v-if="!suppliers.length" class="py-10 text-center text-black/45">No suppliers yet.</p>
      </section>
    </template>

    <!-- Edit part modal -->
    <div
      v-if="editingPart"
      class="fixed inset-0 z-40 flex items-end justify-center bg-black/40 p-4 sm:items-center"
      @click.self="editingPart = null"
    >
      <form class="ab-panel w-full max-w-lg space-y-3 p-5" @submit.prevent="saveEdit">
        <h3 class="font-display text-xl font-semibold">Edit {{ editingPart.sku }}</h3>
        <input v-model="editForm.name" class="ab-input" placeholder="Name" required />
        <div class="grid gap-3 sm:grid-cols-2">
          <select v-model="editForm.item_kind" class="ab-input">
            <option value="PART">Spare part</option>
            <option value="TOOL">Tool</option>
            <option value="MACHINERY">Machinery</option>
          </select>
          <select v-if="editForm.item_kind !== 'PART'" v-model="editForm.operational_status" class="ab-input">
            <option value="IN_SERVICE">In service</option>
            <option value="UNDER_MAINTENANCE">Under maintenance</option>
            <option value="OUT_OF_SERVICE">Out of service</option>
            <option value="RETIRED">Retired</option>
          </select>
          <input v-model="editForm.brand" class="ab-input" placeholder="Brand" />
          <input v-model="editForm.category" class="ab-input" placeholder="Category" />
          <input v-model="editForm.buy_price" class="ab-input" type="number" min="0" step="0.01" placeholder="Buy" />
          <input v-model="editForm.sell_price" class="ab-input" type="number" min="0" step="0.01" placeholder="Sell" />
          <input v-model="editForm.min_level" class="ab-input" type="number" min="0" step="0.01" placeholder="Min level" />
          <select v-model="editForm.preferred_supplier_id" class="ab-input">
            <option value="">No preferred supplier</option>
            <option v-for="s in suppliers" :key="s.id" :value="s.id">{{ s.name }}</option>
          </select>
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <button class="ab-btn ab-btn-ghost" type="button" @click="editingPart = null">Cancel</button>
          <button class="ab-btn ab-btn-primary" type="submit" :disabled="actionBusy">Save</button>
        </div>
      </form>
    </div>

    <!-- Adjust stock modal -->
    <div
      v-if="adjustingPart"
      class="fixed inset-0 z-40 flex items-end justify-center bg-black/40 p-4 sm:items-center"
      @click.self="adjustingPart = null"
    >
      <form class="ab-panel w-full max-w-md space-y-3 p-5" @submit.prevent="saveAdjust">
        <h3 class="font-display text-xl font-semibold">Adjust {{ adjustingPart.sku }}</h3>
        <p class="text-sm text-black/55">
          On hand {{ adjustingPart.qty_on_hand }} · reserved {{ adjustingPart.qty_reserved }} · available
          {{ adjustingPart.qty_available }}
        </p>
        <input v-model="adjustForm.quantity" class="ab-input" type="number" step="0.01" placeholder="Qty (+ in / − out)" required />
        <input v-model="adjustForm.notes" class="ab-input" placeholder="Notes" />
        <div class="flex justify-end gap-2 pt-2">
          <button class="ab-btn ab-btn-ghost" type="button" @click="adjustingPart = null">Cancel</button>
          <button class="ab-btn ab-btn-primary" type="submit" :disabled="actionBusy">Apply</button>
        </div>
      </form>
    </div>

    <!-- History drawer -->
    <div
      v-if="historyPart"
      class="fixed inset-0 z-40 flex items-end justify-center bg-black/40 p-4 sm:items-center"
      @click.self="historyPart = null"
    >
      <div class="ab-panel flex max-h-[80vh] w-full max-w-2xl flex-col overflow-hidden">
        <div class="flex items-center justify-between border-b border-[#efe6cf] px-5 py-4">
          <div>
            <h3 class="font-display text-xl font-semibold">{{ historyPart.sku }} history</h3>
            <p class="text-sm text-black/55">{{ historyPart.name }}</p>
          </div>
          <button class="ab-btn ab-btn-ghost !px-3 !py-2" type="button" @click="historyPart = null">Close</button>
        </div>
        <div class="overflow-y-auto p-4">
          <p v-if="historyLoading" class="text-sm text-black/50">Loading…</p>
          <ul v-else class="space-y-2">
            <li
              v-for="row in historyRows"
              :key="row.id"
              class="rounded-xl border border-[#efe6cf] px-3 py-2 text-sm"
            >
              <div class="flex flex-wrap items-center justify-between gap-2">
                <span class="font-semibold">{{ row.movement_type }}</span>
                <span :class="Number(row.quantity) < 0 ? 'text-rose-700' : 'text-[#1a3a1f]'">
                  {{ Number(row.quantity) > 0 ? '+' : '' }}{{ row.quantity }}
                </span>
              </div>
              <p class="mt-1 text-xs text-black/45">{{ when(row.created_at) }} · {{ row.notes || '—' }}</p>
            </li>
          </ul>
          <p v-if="!historyLoading && !historyRows.length" class="py-8 text-center text-black/45">No movements for this part.</p>
        </div>
      </div>
    </div>

    <!-- Edit supplier modal -->
    <div
      v-if="editingSupplier"
      class="fixed inset-0 z-40 flex items-end justify-center bg-black/40 p-4 sm:items-center"
      @click.self="editingSupplier = null"
    >
      <form class="ab-panel w-full max-w-lg space-y-3 p-5" @submit.prevent="saveSupplierEdit">
        <h3 class="font-display text-xl font-semibold">Edit supplier</h3>
        <input v-model="supplierEditForm.name" class="ab-input" placeholder="Name" required />
        <div class="grid gap-3 sm:grid-cols-2">
          <input v-model="supplierEditForm.contact_name" class="ab-input" placeholder="Contact" />
          <input v-model="supplierEditForm.phone" class="ab-input" placeholder="Phone" />
          <input v-model="supplierEditForm.email" class="ab-input" placeholder="Email" />
          <input v-model="supplierEditForm.city" class="ab-input" placeholder="City" />
        </div>
        <input v-model="supplierEditForm.notes" class="ab-input" placeholder="Notes" />
        <div class="flex justify-end gap-2 pt-2">
          <button class="ab-btn ab-btn-ghost" type="button" @click="editingSupplier = null">Cancel</button>
          <button class="ab-btn ab-btn-primary" type="submit" :disabled="actionBusy">Save</button>
        </div>
      </form>
    </div>
  </div>
</template>
