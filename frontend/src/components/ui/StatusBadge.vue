<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  status: string
}>()

const tone = computed(() => {
  const s = props.status.toUpperCase()
  if (['COLLECTED', 'COMPLETED', 'APPROVED', 'PAID', 'READY_FOR_COLLECTION'].includes(s)) {
    return 'bg-[#eef5ef] text-black ring-[#1a3a1f]/20'
  }
  if (['CANCELLED', 'REJECTED'].includes(s)) {
    return 'bg-rose-50 text-rose-700 ring-rose-200'
  }
  if (['ON_HOLD', 'AWAITING_PARTS', 'AWAITING_CUSTOMER_APPROVAL'].includes(s)) {
    return 'bg-neutral-100 text-black ring-neutral-200'
  }
  return 'bg-[#f7f3e8] text-black ring-[#d4af37]/35'
})

const label = computed(() => props.status.replaceAll('_', ' '))
</script>

<template>
  <span class="ab-status ring-1 ring-inset" :class="tone">
    <span class="h-1.5 w-1.5 rounded-full bg-current opacity-80" />
    {{ label }}
  </span>
</template>
