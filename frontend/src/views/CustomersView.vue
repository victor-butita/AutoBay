<script setup lang="ts">
import { onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { getErrorMessage, http } from '@/api/http'
import PageHero from '@/components/ui/PageHero.vue'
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
      params: { page: 1, page_size: 50, search: search.value || undefined },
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
    Object.assign(form, { first_name: '', last_name: '', phone: '', email: '', city: '', notes: '' })
    await router.push({ name: 'customer-detail', params: { id: data.id } })
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to create customer')
  }
}

let searchTimer: number | undefined
watch(search, () => {
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(() => void loadCustomers(), 250)
})

onMounted(() => void loadCustomers())
</script>

<template>
  <div class="space-y-6">
    <PageHero
      eyebrow="Customer relationship"
      title="Customers"
      :subtitle="`${total} people in your garage book — searchable by name, phone or email.`"
    >
      <template #actions>
        <button class="ab-btn ab-btn-primary" type="button" @click="showForm = !showForm">
          {{ showForm ? 'Close' : 'Add customer' }}
        </button>
      </template>
    </PageHero>

    <section v-if="showForm" class="ab-panel ab-fade-up p-5">
      <h3 class="font-display text-xl font-bold">New customer</h3>
      <form class="mt-4 grid gap-3 md:grid-cols-2" @submit.prevent="createCustomer">
        <div>
          <label class="ab-label">First name</label>
          <input v-model="form.first_name" class="ab-input" required />
        </div>
        <div>
          <label class="ab-label">Last name</label>
          <input v-model="form.last_name" class="ab-input" required />
        </div>
        <div>
          <label class="ab-label">Phone</label>
          <input v-model="form.phone" class="ab-input" placeholder="+2547..." required />
        </div>
        <div>
          <label class="ab-label">Email</label>
          <input v-model="form.email" class="ab-input" type="email" />
        </div>
        <div>
          <label class="ab-label">City</label>
          <input v-model="form.city" class="ab-input" />
        </div>
        <div>
          <label class="ab-label">Notes</label>
          <input v-model="form.notes" class="ab-input" />
        </div>
        <button class="ab-btn ab-btn-primary md:col-span-2" type="submit">Save customer</button>
      </form>
    </section>

    <section class="ab-panel p-4 sm:p-5">
      <input v-model="search" class="ab-input" type="search" placeholder="Search customers…" />
      <p v-if="error" class="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{{ error }}</p>
      <p v-if="loading" class="mt-4 text-sm text-ink-500">Loading…</p>
      <div v-else class="ab-table-wrap mt-4">
        <table class="ab-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Phone</th>
              <th>City</th>
              <th>Vehicles</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="customer in items"
              :key="customer.id"
              class="clickable"
              @click="router.push({ name: 'customer-detail', params: { id: customer.id } })"
            >
              <td class="font-semibold text-ink-950">{{ customer.full_name }}</td>
              <td>{{ customer.phone }}</td>
              <td>{{ customer.city || '—' }}</td>
              <td>{{ customer.vehicle_count }}</td>
            </tr>
          </tbody>
        </table>
        <p v-if="!items.length" class="py-10 text-center text-ink-500">No customers found.</p>
      </div>
    </section>
  </div>
</template>
