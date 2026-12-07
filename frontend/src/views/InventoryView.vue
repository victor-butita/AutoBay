<script setup lang="ts">
import { onMounted, reactive, ref, watch } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import ListLifecycleBar from '@/components/ui/ListLifecycleBar.vue'
import PageHero from '@/components/ui/PageHero.vue'
import { useLifecycleActions } from '@/composables/useLifecycleActions'
import { useListSelection } from '@/composables/useListSelection'
import type { Part, Supplier } from '@/types/api'

const parts = ref<Part[]>([])
const suppliers = ref<Supplier[]>([])
const search = ref('')
const loading = ref(false)
const error = ref<string | null>(null)
const showPartForm = ref(false)
const showSupplierForm = ref(false)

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
  buy_price: '',
  sell_price: '',
  opening_qty: '0',
  min_level: '2',
  preferred_supplier_id: '' as string | number,
})

const supplierForm = reactive({
  name: '',
  contact_name: '',
  phone: '',
  city: '',
})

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

async function createPart() {
  error.value = null
  try {
    await http.post('/parts', {
      sku: partForm.sku,
      name: partForm.name,
      brand: partForm.brand || null,
      category: partForm.category || null,
      buy_price: Number(partForm.buy_price || 0),
      sell_price: Number(partForm.sell_price || 0),
      opening_qty: Number(partForm.opening_qty || 0),
      min_level: Number(partForm.min_level || 0),
      preferred_supplier_id: partForm.preferred_supplier_id ? Number(partForm.preferred_supplier_id) : null,
    })
    showPartForm.value = false
    Object.assign(partForm, { sku: '', name: '', brand: '', category: '', buy_price: '', sell_price: '', opening_qty: '0', min_level: '2', preferred_supplier_id: '' })
    await load()
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to create part')
  }
}

async function createSupplier() {
  error.value = null
  try {
    await http.post('/suppliers', {
      name: supplierForm.name,
      contact_name: supplierForm.contact_name || null,
      phone: supplierForm.phone || null,
      city: supplierForm.city || null,
    })
    showSupplierForm.value = false
    Object.assign(supplierForm, { name: '', contact_name: '', phone: '', city: '' })
    await load()
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to create supplier')
  }
}

async function adjust(part: Part, delta: number) {
  error.value = null
  try {
    await http.post(`/parts/${part.id}/adjust`, { quantity: delta, notes: delta > 0 ? 'Manual stock in' : 'Manual stock out' })
    await load()
  } catch (err) {
    error.value = getErrorMessage(err, 'Stock adjustment failed')
  }
}

let timer: number | undefined
watch(search, () => {
  window.clearTimeout(timer)
  timer = window.setTimeout(() => void load(), 250)
})
watch(partsVisibility, () => void load())
watch(suppliersVisibility, () => void load())

onMounted(() => void load())
</script>

<template>
  <div class="space-y-6">
    <PageHero eyebrow="Inventory" title="Parts catalogue" subtitle="Stock on hand, reservations and reorder levels.">
      <template #actions>
        <button class="ab-btn ab-btn-ghost" type="button" @click="showSupplierForm = !showSupplierForm">Add supplier</button>
        <button class="ab-btn ab-btn-primary" type="button" @click="showPartForm = !showPartForm">Add part</button>
      </template>
    </PageHero>

    <p v-if="error" class="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>

    <section v-if="showSupplierForm" class="ab-panel grid gap-3 p-5 sm:grid-cols-2">
      <input v-model="supplierForm.name" class="ab-input" placeholder="Supplier name" required />
      <input v-model="supplierForm.contact_name" class="ab-input" placeholder="Contact" />
      <input v-model="supplierForm.phone" class="ab-input" placeholder="Phone" />
      <input v-model="supplierForm.city" class="ab-input" placeholder="City" />
      <button class="ab-btn ab-btn-primary sm:col-span-2" type="button" @click="createSupplier">Save supplier</button>
    </section>

    <section v-if="showPartForm" class="ab-panel grid gap-3 p-5 sm:grid-cols-2">
      <input v-model="partForm.sku" class="ab-input" placeholder="SKU" required />
      <input v-model="partForm.name" class="ab-input" placeholder="Part name" required />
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
      <button class="ab-btn ab-btn-primary sm:col-span-2" type="button" @click="createPart">Save part</button>
    </section>

    <section class="ab-panel p-4 sm:p-5">
      <div class="space-y-3">
        <input v-model="search" class="ab-input" type="search" placeholder="Search SKU, name, brand…" />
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
      <div v-else class="ab-table-wrap mt-4">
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
              <th>Sell</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="part in parts" :key="part.id">
              <td>
                <input type="checkbox" :checked="isPartSelected(part.id)" @change="togglePart(part.id)" />
              </td>
              <td class="font-semibold">{{ part.sku }}</td>
              <td>
                <p class="font-medium">{{ part.name }}</p>
                <p class="text-xs text-black/45">{{ part.brand || '—' }} · {{ part.category || 'General' }}</p>
                <p v-if="part.is_low_stock" class="text-xs font-semibold text-rose-600">Low stock</p>
              </td>
              <td>{{ part.qty_on_hand }}</td>
              <td>{{ part.qty_reserved }}</td>
              <td class="font-semibold">{{ part.qty_available }}</td>
              <td>{{ Number(part.sell_price).toLocaleString() }}</td>
              <td class="space-x-2 whitespace-nowrap">
                <button class="text-sm font-semibold text-[#b8962d]" type="button" @click="adjust(part, 1)">+1</button>
                <button class="text-sm font-semibold text-black/50" type="button" @click="adjust(part, -1)">-1</button>
              </td>
            </tr>
          </tbody>
        </table>
        <p v-if="!parts.length" class="py-10 text-center text-black/45">No parts yet.</p>
      </div>
    </section>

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
            <span>
              <p class="font-semibold text-black">{{ s.name }}</p>
              <p class="mt-1 text-sm text-black/55">{{ s.contact_name || '—' }} · {{ s.city || 'No city' }}</p>
              <p class="mt-1 text-sm text-black/45">{{ s.phone || 'No phone' }}</p>
            </span>
          </label>
        </article>
      </div>
    </section>
  </div>
</template>
