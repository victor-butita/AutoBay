<script setup lang="ts">
import { onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import type { Customer, CustomerListResponse } from '@/types/api'

const router = useRouter()
const items = ref<Customer[]>([])
const total = ref(0)
const search = ref('')
const loading = ref(false)
const error = ref<string | null>(null)
const showForm = ref(false)

const form = reactive({
  first_name: '',
  last_name: '',
  phone: '',
  email: '',
  city: '',
  notes: '',
})

async function loadCustomers() {
  loading.value = true
  error.value = null
  try {
    const { data } = await http.get<CustomerListResponse>('/customers', {
      params: {
        page: 1,
        page_size: 50,
        search: search.value || undefined,
      },
    })
    items.value = data.items
    total.value = data.total
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load customers')
  } finally {
    loading.value = false
  }
}

async function createCustomer() {
  error.value = null
  try {
    const { data } = await http.post<Customer>('/customers', {
      first_name: form.first_name,
      last_name: form.last_name,
      phone: form.phone,
      email: form.email || null,
      city: form.city || null,
      notes: form.notes || null,
    })
    showForm.value = false
    Object.assign(form, {
      first_name: '',
      last_name: '',
      phone: '',
      email: '',
      city: '',
      notes: '',
    })
    await loadCustomers()
    await router.push({ name: 'customer-detail', params: { id: data.id } })
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to create customer')
  }
}

let searchTimer: number | undefined
watch(search, () => {
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(() => {
    void loadCustomers()
  }, 250)
})

onMounted(() => {
  void loadCustomers()
})
</script>

<template>
  <div class="space-y-5">
    <div class="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <p class="text-sm uppercase tracking-[0.2em] text-slate-500">CRM</p>
        <h2 class="mt-1 text-3xl font-semibold text-navy-900">Customers</h2>
        <p class="mt-1 text-ink-700">{{ total }} customer{{ total === 1 ? '' : 's' }} in the registry</p>
      </div>
      <button
        class="rounded-lg bg-navy-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-navy-800"
        type="button"
        @click="showForm = !showForm"
      >
        {{ showForm ? 'Close form' : 'Add customer' }}
      </button>
    </div>

    <div v-if="showForm" class="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <h3 class="text-lg font-semibold text-navy-900">New customer</h3>
      <form class="mt-4 grid gap-3 md:grid-cols-2" @submit.prevent="createCustomer">
        <input v-model="form.first_name" class="rounded-lg border border-slate-300 px-3 py-2" placeholder="First name" required />
        <input v-model="form.last_name" class="rounded-lg border border-slate-300 px-3 py-2" placeholder="Last name" required />
        <input v-model="form.phone" class="rounded-lg border border-slate-300 px-3 py-2" placeholder="Phone e.g. +2547..." required />
        <input v-model="form.email" class="rounded-lg border border-slate-300 px-3 py-2" type="email" placeholder="Email" />
        <input v-model="form.city" class="rounded-lg border border-slate-300 px-3 py-2" placeholder="City" />
        <input v-model="form.notes" class="rounded-lg border border-slate-300 px-3 py-2 md:col-span-2" placeholder="Notes" />
        <button class="rounded-lg bg-accent-500 px-4 py-2.5 font-semibold text-white hover:bg-accent-600 md:col-span-2" type="submit">
          Save customer
        </button>
      </form>
    </div>

    <div class="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <input
        v-model="search"
        class="w-full rounded-lg border border-slate-300 px-3 py-2"
        placeholder="Search by name, phone or email"
        type="search"
      />
      <p v-if="error" class="mt-3 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{{ error }}</p>
      <p v-if="loading" class="mt-4 text-sm text-slate-500">Loading customers…</p>

      <div v-else class="mt-4 overflow-x-auto">
        <table class="min-w-full text-left text-sm">
          <thead class="border-b border-slate-200 text-slate-500">
            <tr>
              <th class="px-2 py-2 font-medium">Name</th>
              <th class="px-2 py-2 font-medium">Phone</th>
              <th class="px-2 py-2 font-medium">City</th>
              <th class="px-2 py-2 font-medium">Vehicles</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="customer in items"
              :key="customer.id"
              class="cursor-pointer border-b border-slate-100 hover:bg-surface-50"
              @click="router.push({ name: 'customer-detail', params: { id: customer.id } })"
            >
              <td class="px-2 py-3 font-medium text-navy-900">{{ customer.full_name }}</td>
              <td class="px-2 py-3">{{ customer.phone }}</td>
              <td class="px-2 py-3">{{ customer.city || '—' }}</td>
              <td class="px-2 py-3">{{ customer.vehicle_count }}</td>
            </tr>
          </tbody>
        </table>
        <p v-if="!items.length" class="py-8 text-center text-slate-500">No customers found.</p>
      </div>
    </div>
  </div>
</template>
