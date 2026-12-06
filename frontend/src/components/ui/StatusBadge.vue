<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  status: string
}>()

const tone = computed(() => {
  const s = props.status.toUpperCase()
  if (['COLLECTED', 'COMPLETED', 'APPROVED', 'PAID', 'READY_FOR_COLLECTION'].includes(s)) {
    return 'bg-[#e8f0e9] text-[#1a3a1f] ring-[#1a3a1f]/15'
  }
  if (['CANCELLED', 'REJECTED'].includes(s)) {
    return 'bg-rose-500/12 text-rose-700 ring-rose-500/20'
  }
  if (['ON_HOLD', 'AWAITING_PARTS', 'AWAITING_CUSTOMER_APPROVAL'].includes(s)) {
    return 'bg-neutral-100 text-neutral-700 ring-neutral-300/60'
  }
  if (['IN_PROGRESS', 'DIAGNOSIS_IN_PROGRESS', 'QUALITY_CHECK'].includes(s)) {
    return 'bg-[#f8f1d8] text-[#8a7020] ring-[#d4af37]/35'
  }
  return 'bg-[#e8f0e9] text-[#2d5a34] ring-[#2d5a34]/15'
})

const label = computed(() => props.status.replaceAll('_', ' '))
</script>

<template>
  <span class="ab-status ring-1 ring-inset" :class="tone">
    <span class="h-1.5 w-1.5 rounded-full bg-current opacity-80" />
    {{ label }}
  </span>
</template>
