<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  status: string
}>()

const tone = computed(() => {
  const s = props.status.toUpperCase()
  if (['COLLECTED', 'COMPLETED', 'APPROVED', 'PAID', 'READY_FOR_COLLECTION'].includes(s)) {
    return 'bg-emerald-500/12 text-emerald-800 ring-emerald-600/20'
  }
  if (['CANCELLED', 'REJECTED'].includes(s)) {
    return 'bg-rose-500/12 text-rose-700 ring-rose-500/20'
  }
  if (['ON_HOLD', 'AWAITING_PARTS', 'AWAITING_CUSTOMER_APPROVAL'].includes(s)) {
    return 'bg-amber-500/15 text-amber-900 ring-amber-600/25'
  }
  if (['IN_PROGRESS', 'DIAGNOSIS_IN_PROGRESS', 'QUALITY_CHECK'].includes(s)) {
    return 'bg-[#1f7a4d]/12 text-[#145c39] ring-[#1f7a4d]/20'
  }
  return 'bg-neutral-500/10 text-neutral-700 ring-neutral-500/15'
})

const label = computed(() => props.status.replaceAll('_', ' '))
</script>

<template>
  <span class="ab-status ring-1 ring-inset" :class="tone">
    <span class="h-1.5 w-1.5 rounded-full bg-current opacity-80" />
    {{ label }}
  </span>
</template>
