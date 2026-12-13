<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import { useToast } from '@/composables/useToast'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import type { AvailabilitySlot } from '@/types/api'

const toast = useToast()
const slots = ref<AvailabilitySlot[]>([])
const loading = ref(true)
const saving = ref(false)
const error = ref<string | null>(null)
const mode = ref<'bulk' | 'single'>('bulk')

const bulk = reactive({
  day: '',
  start_time: '08:00',
  end_time: '17:00',
  slot_minutes: 60,
  capacity: 2,
  service_category: 'General service',
  label_prefix: 'Bay queue',
})

const single = reactive({
  starts_at: '',
  ends_at: '',
  capacity: 2,
  service_category: 'General service',
  label: '',
  notes: '',
})

const openCount = computed(() => slots.value.filter((s) => s.status === 'OPEN' && s.remaining > 0).length)
const fullCount = computed(() => slots.value.filter((s) => s.remaining <= 0).length)

function tomorrowIsoDate() {
  const d = new Date()
  d.setDate(d.getDate() + 1)
  return d.toISOString().slice(0, 10)
}

async function load() {
  loading.value = true
  error.value = null
  try {
    const { data } = await http.get<{ items: AvailabilitySlot[]; total: number }>('/queues/slots', {
      params: { page: 1, page_size: 100 },
    })
    slots.value = data.items
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load queue slots')
  } finally {
    loading.value = false
  }
}

async function publishBulk() {
  saving.value = true
  error.value = null
  try {
    await http.post('/queues/slots/bulk', {
      day: bulk.day,
      start_time: bulk.start_time.length === 5 ? `${bulk.start_time}:00` : bulk.start_time,
      end_time: bulk.end_time.length === 5 ? `${bulk.end_time}:00` : bulk.end_time,
      slot_minutes: Number(bulk.slot_minutes),
      capacity: Number(bulk.capacity),
      service_category: bulk.service_category || null,
      label_prefix: bulk.label_prefix || 'Bay queue',
    })
    await load()
    toast.success('Day queue published')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to publish day queue')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

async function publishSingle() {
  saving.value = true
  error.value = null
  try {
    await http.post('/queues/slots', {
      starts_at: new Date(single.starts_at).toISOString(),
      ends_at: new Date(single.ends_at).toISOString(),
      capacity: Number(single.capacity),
      service_category: single.service_category || null,
      label: single.label || null,
      notes: single.notes || null,
    })
    single.starts_at = ''
    single.ends_at = ''
    single.label = ''
    single.notes = ''
    await load()
    toast.success('Slot created')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to create slot')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

async function setStatus(slot: AvailabilitySlot, status: 'OPEN' | 'CLOSED') {
  error.value = null
  try {
    await http.patch(`/queues/slots/${slot.id}`, { status })
    await load()
    toast.success(status === 'OPEN' ? 'Slot opened' : 'Slot closed')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to update slot')
    toast.error(error.value)
  }
}

onMounted(() => {
  bulk.day = tomorrowIsoDate()
  void load()
})
</script>

<template>
  <div class="space-y-6">
    <section class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#b8962d]">Capacity control</p>
        <h1 class="font-display mt-1 text-3xl font-semibold text-black sm:text-4xl">Bay queues</h1>
        <p class="mt-2 max-w-xl text-sm text-black/55">
          Publish bookable slots. Customers only see open windows with remaining capacity — no overbooking.
        </p>
      </div>
      <div class="flex gap-2">
        <button
          class="ab-btn !rounded-2xl"
          :class="mode === 'bulk' ? 'ab-btn-primary' : 'ab-btn-ghost'"
          type="button"
          @click="mode = 'bulk'"
        >
          Day grid
        </button>
        <button
          class="ab-btn !rounded-2xl"
          :class="mode === 'single' ? 'ab-btn-primary' : 'ab-btn-ghost'"
          type="button"
          @click="mode = 'single'"
        >
          Single slot
        </button>
      </div>
    </section>

    <section class="grid gap-3 sm:grid-cols-3">
      <div class="rounded-[1.25rem] border border-[#e8dfc4] bg-white px-4 py-4">
        <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Published</p>
        <p class="font-display mt-1 text-3xl font-semibold">{{ slots.length }}</p>
      </div>
      <div class="rounded-[1.25rem] border border-[#e8dfc4] bg-white px-4 py-4">
        <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Bookable</p>
        <p class="font-display mt-1 text-3xl font-semibold text-[#1a3a1f]">{{ openCount }}</p>
      </div>
      <div class="rounded-[1.25rem] border border-[#e8dfc4] bg-white px-4 py-4">
        <p class="text-xs font-semibold uppercase tracking-wide text-black/45">Full</p>
        <p class="font-display mt-1 text-3xl font-semibold text-[#8a4b12]">{{ fullCount }}</p>
      </div>
    </section>

    <form
      v-if="mode === 'bulk'"
      class="grid gap-4 rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 sm:grid-cols-3"
      @submit.prevent="publishBulk"
    >
      <div>
        <label class="ab-label">Day</label>
        <input v-model="bulk.day" class="ab-input" type="date" required />
      </div>
      <div>
        <label class="ab-label">From</label>
        <input v-model="bulk.start_time" class="ab-input" type="time" required />
      </div>
      <div>
        <label class="ab-label">To</label>
        <input v-model="bulk.end_time" class="ab-input" type="time" required />
      </div>
      <div>
        <label class="ab-label">Slot length (min)</label>
        <input v-model.number="bulk.slot_minutes" class="ab-input" type="number" min="30" max="240" step="30" required />
      </div>
      <div>
        <label class="ab-label">Capacity per slot</label>
        <input v-model.number="bulk.capacity" class="ab-input" type="number" min="1" max="20" required />
      </div>
      <div>
        <label class="ab-label">Service</label>
        <input v-model="bulk.service_category" class="ab-input" />
      </div>
      <div class="sm:col-span-2">
        <label class="ab-label">Label prefix</label>
        <input v-model="bulk.label_prefix" class="ab-input" placeholder="Bay queue" />
      </div>
      <div class="flex items-end">
        <button class="ab-btn ab-btn-primary w-full !rounded-2xl" type="submit" :disabled="saving">
          {{ saving ? 'Publishing…' : 'Publish day queue' }}
        </button>
      </div>
    </form>

    <form
      v-else
      class="grid gap-4 rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 sm:grid-cols-2"
      @submit.prevent="publishSingle"
    >
      <div>
        <label class="ab-label">Starts</label>
        <input v-model="single.starts_at" class="ab-input" type="datetime-local" required />
      </div>
      <div>
        <label class="ab-label">Ends</label>
        <input v-model="single.ends_at" class="ab-input" type="datetime-local" required />
      </div>
      <div>
        <label class="ab-label">Capacity</label>
        <input v-model.number="single.capacity" class="ab-input" type="number" min="1" max="20" required />
      </div>
      <div>
        <label class="ab-label">Service</label>
        <input v-model="single.service_category" class="ab-input" />
      </div>
      <div>
        <label class="ab-label">Label</label>
        <input v-model="single.label" class="ab-input" placeholder="Morning express bay" />
      </div>
      <div>
        <label class="ab-label">Notes</label>
        <input v-model="single.notes" class="ab-input" placeholder="Optional staff note" />
      </div>
      <button class="ab-btn ab-btn-primary !rounded-2xl sm:col-span-2" type="submit" :disabled="saving">
        {{ saving ? 'Saving…' : 'Add slot' }}
      </button>
    </form>

    <p v-if="error" class="rounded-2xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{{ error }}</p>
    <p v-if="loading" class="text-sm text-black/50">Loading queues…</p>

    <section v-else class="space-y-3">
      <h2 class="font-display text-xl font-semibold">Published slots</h2>
      <div v-if="slots.length" class="space-y-3 md:hidden">
        <article v-for="slot in slots" :key="`m-${slot.id}`" class="rounded-2xl border border-[#e8dfc4] bg-white p-4">
          <p class="font-semibold text-black">{{ new Date(slot.starts_at).toLocaleString() }}</p>
          <p class="text-xs text-black/45">→ {{ new Date(slot.ends_at).toLocaleTimeString() }}</p>
          <p class="mt-2 font-medium">{{ slot.label || '—' }}</p>
          <p class="text-xs text-black/45">{{ slot.service_category || 'Any service' }}</p>
          <div class="mt-2 flex flex-wrap items-center justify-between gap-2">
            <p class="text-sm font-semibold">{{ slot.booked_count }} / {{ slot.capacity }} · {{ slot.remaining }} left</p>
            <StatusBadge :status="slot.status" />
          </div>
          <button
            v-if="slot.status === 'OPEN'"
            class="ab-btn ab-btn-ghost mt-3 w-full !rounded-xl !px-3 !py-2 text-xs"
            type="button"
            @click="setStatus(slot, 'CLOSED')"
          >
            Close
          </button>
          <button
            v-else
            class="ab-btn ab-btn-ghost mt-3 w-full !rounded-xl !px-3 !py-2 text-xs"
            type="button"
            @click="setStatus(slot, 'OPEN')"
          >
            Reopen
          </button>
        </article>
      </div>
      <div v-if="slots.length" class="hidden overflow-x-auto rounded-[1.25rem] border border-[#e8dfc4] bg-white md:block">
        <table class="w-full text-left text-sm">
          <thead class="border-b border-[#efe6cf] bg-[#faf7f0] text-xs uppercase tracking-wide text-black/45">
            <tr>
              <th class="px-4 py-3 font-semibold">When</th>
              <th class="px-4 py-3 font-semibold">Label</th>
              <th class="px-4 py-3 font-semibold">Capacity</th>
              <th class="px-4 py-3 font-semibold">Status</th>
              <th class="px-4 py-3 font-semibold" />
            </tr>
          </thead>
          <tbody class="divide-y divide-[#efe6cf]">
            <tr v-for="slot in slots" :key="slot.id" class="align-top">
              <td class="px-4 py-3">
                <p class="font-semibold text-black">{{ new Date(slot.starts_at).toLocaleString() }}</p>
                <p class="text-xs text-black/45">→ {{ new Date(slot.ends_at).toLocaleTimeString() }}</p>
              </td>
              <td class="px-4 py-3">
                <p class="font-medium">{{ slot.label || '—' }}</p>
                <p class="text-xs text-black/45">{{ slot.service_category || 'Any service' }}</p>
              </td>
              <td class="px-4 py-3">
                <p class="font-semibold">{{ slot.booked_count }} / {{ slot.capacity }}</p>
                <p class="text-xs" :class="slot.remaining > 0 ? 'text-[#1a3a1f]' : 'text-[#8a4b12]'">
                  {{ slot.remaining }} remaining
                </p>
              </td>
              <td class="px-4 py-3">
                <StatusBadge :status="slot.status" />
              </td>
              <td class="px-4 py-3 text-right">
                <button
                  v-if="slot.status === 'OPEN'"
                  class="ab-btn ab-btn-ghost !rounded-xl !px-3 !py-1.5 text-xs"
                  type="button"
                  @click="setStatus(slot, 'CLOSED')"
                >
                  Close
                </button>
                <button
                  v-else
                  class="ab-btn ab-btn-ghost !rounded-xl !px-3 !py-1.5 text-xs"
                  type="button"
                  @click="setStatus(slot, 'OPEN')"
                >
                  Reopen
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-else class="rounded-[1.25rem] border border-dashed border-[#e8dfc4] bg-white px-5 py-12 text-center text-black/45">
        No queue slots yet. Publish a day grid so customers can book.
      </p>
    </section>
  </div>
</template>
