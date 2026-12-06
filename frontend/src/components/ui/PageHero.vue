<script setup lang="ts">
defineProps<{
  eyebrow?: string
  title: string
  subtitle?: string
}>()
</script>

<template>
  <section class="ab-fade-up flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
    <div class="max-w-2xl">
      <p v-if="eyebrow" class="text-xs font-semibold uppercase tracking-[0.14em] text-slate-400">
        {{ eyebrow }}
      </p>
      <h1 class="font-display mt-1.5 text-3xl font-semibold tracking-tight text-slate-900 sm:text-4xl">
        {{ title }}
      </h1>
      <p v-if="subtitle" class="mt-2 max-w-xl text-sm leading-relaxed text-slate-500 sm:text-base">
        {{ subtitle }}
      </p>
    </div>
    <div v-if="$slots.actions" class="flex flex-wrap gap-2">
      <slot name="actions" />
    </div>
  </section>
</template>
