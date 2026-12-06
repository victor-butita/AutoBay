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

const firstName = computed(() => auth.user?.full_name?.split(' ')[0] || 'there')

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
      eyebrow="Operations pulse"
      :title="`Good day, ${firstName}.`"
      subtitle="Track intake, workshop movement and customer readiness from one calm command surface."
    >
      <template #actions>
        <RouterLink class="ab-btn ab-btn-primary" :to="{ name: 'reception' }">Open reception</RouterLink>
        <RouterLink class="ab-btn ab-btn-dark" :to="{ name: 'workshop' }">Workshop board</RouterLink>
      </template>
    </PageHero>

    <section class="grid gap-4 md:grid-cols-3">
      <article class="ab-panel ab-fade-up overflow-hidden p-5">
        <p class="text-xs font-extrabold uppercase tracking-[0.16em] text-ink-500">Customers</p>
        <p class="font-display mt-4 text-5xl font-extrabold text-ink-950">{{ loading ? '—' : customerTotal }}</p>
        <p class="mt-2 text-sm text-ink-500">Active CRM registry</p>
      </article>
      <article class="ab-panel ab-fade-up ab-fade-up-delay-1 overflow-hidden p-5">
        <p class="text-xs font-extrabold uppercase tracking-[0.16em] text-ink-500">Vehicles</p>
        <p class="font-display mt-4 text-5xl font-extrabold text-ink-950">{{ loading ? '—' : vehicleTotal }}</p>
        <p class="mt-2 text-sm text-ink-500">In the fleet book</p>
      </article>
      <article class="ab-panel ab-fade-up ab-fade-up-delay-2 relative overflow-hidden p-5">
        <div class="pointer-events-none absolute -right-8 -top-8 h-28 w-28 rounded-full bg-signal/15 blur-2xl" />
        <p class="text-xs font-extrabold uppercase tracking-[0.16em] text-ink-500">Live jobs</p>
        <p class="font-display mt-4 text-5xl font-extrabold text-ink-950">{{ loading ? '—' : activeJobs }}</p>
        <p class="mt-2 text-sm text-ink-500">On the floor now</p>
      </article>
    </section>

    <section class="ab-panel ab-fade-up ab-fade-up-delay-3 p-5">
      <div class="mb-4 flex items-center justify-between gap-3">
        <div>
          <h2 class="font-display text-2xl font-bold text-ink-950">Recent job cards</h2>
          <p class="text-sm text-ink-500">Latest reception and workshop movement</p>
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
              <td class="font-semibold text-ink-950">{{ job.job_card_number }}</td>
              <td>{{ job.vehicle_registration }}</td>
              <td>{{ job.customer_name }}</td>
              <td class="max-w-[18rem] truncate">{{ job.reported_issue }}</td>
              <td><StatusBadge :status="job.status" /></td>
            </tr>
          </tbody>
        </table>
        <p v-if="!loading && !recentJobs.length" class="py-10 text-center text-ink-500">
          No job cards yet — start with a reception.
        </p>
      </div>
    </section>
  </div>
</template>
