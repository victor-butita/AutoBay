<script setup lang="ts">
import { computed } from 'vue'

import type { JobTracking } from '@/types/api'

const props = withDefaults(
  defineProps<{
    tracking: JobTracking
    compact?: boolean
  }>(),
  { compact: false },
)

const progressWidth = computed(() => `${Math.min(100, Math.max(0, props.tracking.percent_complete))}%`)

function formatWhen(value?: string | null) {
  if (!value) return null
  return new Date(value).toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}
</script>

<template>
  <section
    class="overflow-hidden rounded-[1.25rem] border border-[#e8dfc4] bg-white"
    :class="compact ? 'p-4' : 'p-5'"
  >
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <p class="text-xs font-bold uppercase tracking-[0.14em] text-[#b8962d]">Order progress</p>
        <p class="font-display mt-1 text-xl font-semibold text-black sm:text-2xl">
          {{ tracking.current_stage_label || 'In progress' }}
        </p>
        <p class="mt-1 text-sm text-black/55">{{ tracking.summary }}</p>
      </div>
      <div class="text-right">
        <p class="font-display text-2xl font-semibold text-black">{{ tracking.percent_complete }}%</p>
        <p v-if="tracking.is_on_hold" class="text-xs font-semibold text-[#8a4b12]">On hold</p>
        <p v-else-if="tracking.is_cancelled" class="text-xs font-semibold text-rose-700">Stopped</p>
      </div>
    </div>

    <div class="mt-4 h-2 overflow-hidden rounded-full bg-[#f0e8d4]">
      <div
        class="h-full rounded-full transition-all duration-500"
        :class="tracking.is_cancelled ? 'bg-rose-400' : 'bg-[#d4af37]'"
        :style="{ width: progressWidth }"
      />
    </div>

    <!-- Desktop / tablet stepper -->
    <ol class="mt-6 hidden gap-2 md:grid" :style="{ gridTemplateColumns: `repeat(${tracking.stages.length}, minmax(0, 1fr))` }">
      <li v-for="(stage, idx) in tracking.stages" :key="stage.code" class="relative min-w-0">
        <div
          v-if="idx < tracking.stages.length - 1"
          class="absolute left-1/2 top-3 h-0.5 w-full"
          :class="
            stage.state === 'completed' || tracking.stages[idx + 1]?.state === 'completed' || tracking.stages[idx + 1]?.state === 'current'
              ? 'bg-[#d4af37]'
              : 'bg-[#efe6cf]'
          "
        />
        <div class="relative flex flex-col items-center text-center">
          <span
            class="flex h-6 w-6 items-center justify-center rounded-full text-[11px] font-bold ring-2 ring-white"
            :class="{
              'bg-[#d4af37] text-black': stage.state === 'completed' || stage.state === 'current',
              'bg-[#f7f3e8] text-black/35': stage.state === 'upcoming' || stage.state === 'skipped',
            }"
          >
            <template v-if="stage.state === 'completed'">✓</template>
            <template v-else>{{ idx + 1 }}</template>
          </span>
          <p
            class="mt-2 text-xs font-semibold"
            :class="stage.state === 'current' ? 'text-black' : 'text-black/45'"
          >
            {{ stage.label }}
          </p>
          <p v-if="!compact && formatWhen(stage.reached_at)" class="mt-1 text-[10px] text-black/35">
            {{ formatWhen(stage.reached_at) }}
          </p>
        </div>
      </li>
    </ol>

    <!-- Mobile vertical timeline -->
    <ol class="mt-5 space-y-3 md:hidden">
      <li
        v-for="(stage, idx) in tracking.stages"
        :key="stage.code"
        class="flex gap-3"
      >
        <div class="flex flex-col items-center">
          <span
            class="flex h-6 w-6 items-center justify-center rounded-full text-[11px] font-bold"
            :class="{
              'bg-[#d4af37] text-black': stage.state === 'completed' || stage.state === 'current',
              'bg-[#f7f3e8] text-black/35': stage.state === 'upcoming' || stage.state === 'skipped',
            }"
          >
            <template v-if="stage.state === 'completed'">✓</template>
            <template v-else>{{ idx + 1 }}</template>
          </span>
          <span
            v-if="idx < tracking.stages.length - 1"
            class="mt-1 w-0.5 flex-1 min-h-4"
            :class="stage.state === 'completed' ? 'bg-[#d4af37]' : 'bg-[#efe6cf]'"
          />
        </div>
        <div class="pb-2">
          <p class="text-sm font-semibold" :class="stage.state === 'current' ? 'text-black' : 'text-black/50'">
            {{ stage.label }}
          </p>
          <p class="text-xs text-black/45">{{ stage.description }}</p>
          <p v-if="formatWhen(stage.reached_at)" class="mt-1 text-[11px] text-black/35">
            {{ formatWhen(stage.reached_at) }}
          </p>
        </div>
      </li>
    </ol>
  </section>
</template>
