<script setup lang="ts">
defineProps<{
  eyebrow?: string
  title: string
  subtitle?: string
}>()
</script>

<template>
  <section class="ab-fade-up flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
    <div class="max-w-3xl">
      <p v-if="eyebrow" class="text-[0.72rem] font-extrabold uppercase tracking-[0.22em] text-ink-500">
        {{ eyebrow }}
      </p>
      <h1 class="font-display mt-2 text-4xl font-extrabold tracking-tight text-ink-950 sm:text-5xl">
        {{ title }}
      </h1>
      <p v-if="subtitle" class="mt-3 max-w-2xl text-base leading-relaxed text-ink-500">
        {{ subtitle }}
      </p>
    </div>
    <div v-if="$slots.actions" class="flex flex-wrap gap-2">
      <slot name="actions" />
    </div>
  </section>
</template>
