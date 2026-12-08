<script setup lang="ts">
import { useToast, useToastState } from '@/composables/useToast'

const state = useToastState()
const { dismiss } = useToast()

const toneClass: Record<string, string> = {
  success: 'border-[#c6a227]/50 bg-[#fffdf6] text-black shadow-[0_12px_40px_rgba(184,150,45,0.18)]',
  error: 'border-rose-200 bg-rose-50 text-rose-950 shadow-[0_12px_40px_rgba(190,50,50,0.12)]',
  warning: 'border-amber-200 bg-amber-50 text-amber-950 shadow-[0_12px_40px_rgba(180,120,20,0.12)]',
  info: 'border-[#e8dfc4] bg-white text-black shadow-[0_12px_40px_rgba(0,0,0,0.08)]',
}

const barClass: Record<string, string> = {
  success: 'bg-[#d4af37]',
  error: 'bg-rose-500',
  warning: 'bg-amber-500',
  info: 'bg-black/25',
}
</script>

<template>
  <div
    class="pointer-events-none fixed inset-x-0 top-0 z-[80] flex flex-col items-center gap-2 px-3 pt-[max(0.75rem,env(safe-area-inset-top))] sm:items-end sm:px-5"
    aria-live="polite"
    aria-relevant="additions"
  >
    <TransitionGroup name="ab-toast">
      <div
        v-for="item in state.items"
        :key="item.id"
        class="pointer-events-auto flex w-full max-w-sm overflow-hidden rounded-2xl border backdrop-blur-md"
        :class="toneClass[item.tone]"
        role="status"
      >
        <div class="w-1.5 shrink-0" :class="barClass[item.tone]" />
        <div class="min-w-0 flex-1 px-3.5 py-3">
          <p v-if="item.title" class="text-[0.7rem] font-bold uppercase tracking-[0.14em] text-black/45">
            {{ item.title }}
          </p>
          <p class="mt-0.5 text-sm font-semibold leading-snug">{{ item.message }}</p>
        </div>
        <button
          type="button"
          class="shrink-0 px-3 text-lg leading-none text-black/30 transition hover:text-black/70"
          aria-label="Dismiss"
          @click="dismiss(item.id)"
        >
          ×
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.ab-toast-enter-active,
.ab-toast-leave-active {
  transition:
    opacity 0.22s ease,
    transform 0.22s ease;
}
.ab-toast-enter-from,
.ab-toast-leave-to {
  opacity: 0;
  transform: translateY(-8px) scale(0.98);
}
.ab-toast-move {
  transition: transform 0.22s ease;
}
</style>
