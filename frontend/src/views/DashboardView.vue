<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { http } from '@/api/http'
import { useAuthStore } from '@/stores/auth'
import type { CustomerListResponse, VehicleListResponse } from '@/types/api'

const auth = useAuthStore()
const customerTotal = ref(0)
const vehicleTotal = ref(0)
const loading = ref(true)

onMounted(async () => {
  try {
    const [customers, vehicles] = await Promise.all([
      http.get<CustomerListResponse>('/customers', { params: { page: 1, page_size: 1 } }),
      http.get<VehicleListResponse>('/vehicles', { params: { page: 1, page_size: 1 } }),
    ])
    customerTotal.value = customers.data.total
    vehicleTotal.value = vehicles.data.total
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="space-y-6">
    <section>
      <p class="text-sm uppercase tracking-[0.2em] text-slate-500">Overview</p>
      <h2 class="mt-1 text-3xl font-semibold text-navy-900">Welcome back, {{ auth.user?.full_name?.split(' ')[0] }}</h2>
      <p class="mt-2 max-w-2xl text-ink-700">
        Phase 1 foundation is live: authentication, roles, customer CRM and vehicle registry on SQLite, ready for Host Africa deployment.
      </p>
    </section>

    <section class="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      <article class="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <p class="text-sm text-slate-500">Customers</p>
        <p class="mt-3 text-4xl font-semibold text-navy-900">{{ loading ? '—' : customerTotal }}</p>
      </article>
      <article class="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <p class="text-sm text-slate-500">Vehicles</p>
        <p class="mt-3 text-4xl font-semibold text-navy-900">{{ loading ? '—' : vehicleTotal }}</p>
      </article>
      <article class="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:col-span-2 xl:col-span-1">
        <p class="text-sm text-slate-500">Your roles</p>
        <div class="mt-3 flex flex-wrap gap-2">
          <span
            v-for="role in auth.user?.roles ?? []"
            :key="role"
            class="rounded-full bg-surface-100 px-3 py-1 text-xs font-medium uppercase tracking-wide text-navy-800"
          >
            {{ role.replaceAll('_', ' ') }}
          </span>
        </div>
      </article>
    </section>

    <section class="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <h3 class="text-lg font-semibold text-navy-900">Next build priorities</h3>
      <ul class="mt-3 list-disc space-y-2 pl-5 text-ink-700">
        <li>Vehicle reception and job cards</li>
        <li>Inspections and quotations with customer approval</li>
        <li>Customer portal and appointment booking</li>
      </ul>
    </section>
  </div>
</template>
