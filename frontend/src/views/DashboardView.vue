<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { http } from '@/api/http'
import PageHero from '@/components/ui/PageHero.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import { useAuthStore } from '@/stores/auth'
import type { CustomerListResponse, VehicleListResponse, WorkOrder, WorkOrderListResponse } from '@/types/api'

const auth = useAuthStore()
const loading = ref(true)
const customerTotal = ref(0)
const vehicleTotal = ref(0)
const activeJobs = ref(0)
const recentJobs = ref<WorkOrder[]>([])

const greetingName = computed(() => {
  const parts = (auth.user?.full_name || '').trim().split(/\s+/).filter(Boolean)
  if (!parts.length) return 'there'
  if (parts.length > 1 && /autobay|garage|admin/i.test(parts[0])) return parts[1]
  return parts[0]
})

onMounted(async () => {
  try {
    const [customers, vehicles, jobs] = await Promise.all([
      http.get<CustomerListResponse>('/customers', { params: { page: 1, page_size: 1 } }),
      http.get<VehicleListResponse>('/vehicles', { params: { page: 1, page_size: 1 } }),
      http.get<WorkOrderListResponse>('/work-orders', { params: { page: 1, page_size: 6 } }),
    ])
    customerTotal.value = customers.data.total
    vehicleTotal.value = vehicles.data.total
    recentJobs.value = jobs.data.items
    activeJobs.value = jobs.data.items.filter((j) => !['COLLECTED', 'CANCELLED'].includes(j.status)).length
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="space-y-6">
    <PageHero
      title="Overview"
      :subtitle="`Welcome back, ${greetingName}. Here’s what’s moving on the floor today.`"
    >
      <template #actions>
        <RouterLink class="ab-btn ab-btn-primary" :to="{ name: 'reception' }">Open reception</RouterLink>
        <RouterLink class="ab-btn ab-btn-ghost" :to="{ name: 'workshop' }">Workshop board</RouterLink>
      </template>
    </PageHero>

    <section class="grid gap-4 md:grid-cols-3">
      <article class="ab-panel ab-fade-up p-5">
        <p class="text-xs font-semibold uppercase tracking-[0.12em] text-slate-400">Customers</p>
        <p class="font-display mt-3 text-4xl font-semibold text-slate-900">{{ loading ? '—' : customerTotal }}</p>
      </article>
      <article class="ab-panel ab-fade-up ab-fade-up-delay-1 p-5">
        <p class="text-xs font-semibold uppercase tracking-[0.12em] text-slate-400">Vehicles</p>
        <p class="font-display mt-3 text-4xl font-semibold text-slate-900">{{ loading ? '—' : vehicleTotal }}</p>
      </article>
      <article class="ab-panel ab-fade-up ab-fade-up-delay-2 p-5">
        <p class="text-xs font-semibold uppercase tracking-[0.12em] text-slate-400">Live jobs</p>
        <p class="font-display mt-3 text-4xl font-semibold text-slate-900">{{ loading ? '—' : activeJobs }}</p>
      </article>
    </section>

    <section class="ab-panel ab-fade-up ab-fade-up-delay-3 p-5">
      <div class="mb-4 flex items-center justify-between gap-3">
        <div>
          <h2 class="font-display text-xl font-semibold text-slate-900">Recent job cards</h2>
          <p class="text-sm text-slate-500">Latest reception and workshop movement</p>
        </div>
        <RouterLink class="ab-btn ab-btn-ghost" :to="{ name: 'jobs' }">View all</RouterLink>
      </div>

      <div class="ab-table-wrap">
        <table class="ab-table">
          <thead>
            <tr>
              <th>Job</th>
              <th>Vehicle</th>
              <th>Customer</th>
              <th>Issue</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="job in recentJobs"
              :key="job.id"
              class="clickable"
              @click="$router.push({ name: 'job-detail', params: { id: job.id } })"
            >
              <td class="font-medium text-slate-900">{{ job.job_card_number }}</td>
              <td class="font-medium tracking-wide text-slate-800">{{ job.vehicle_registration }}</td>
              <td>{{ job.customer_name }}</td>
              <td class="max-w-[18rem] truncate text-slate-600">{{ job.reported_issue }}</td>
              <td><StatusBadge :status="job.status" /></td>
            </tr>
          </tbody>
        </table>
        <p v-if="!loading && !recentJobs.length" class="py-10 text-center text-slate-500">
          No job cards yet — start with a reception.
        </p>
      </div>
    </section>
  </div>
</template>
