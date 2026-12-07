<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

export type ConfirmTone = 'default' | 'danger' | 'warning'

const props = withDefaults(
  defineProps<{
    open: boolean
    title: string
    message: string
    detail?: string | null
    confirmLabel?: string
    cancelLabel?: string
    tone?: ConfirmTone
    busy?: boolean
  }>(),
  {
    detail: null,
    confirmLabel: 'Confirm',
    cancelLabel: 'Cancel',
    tone: 'default',
    busy: false,
  },
)

const emit = defineEmits<{
  confirm: []
  cancel: []
}>()

const panelRef = ref<HTMLElement | null>(null)

const confirmClass = computed(() => {
  if (props.tone === 'danger') return 'bg-rose-700 text-white hover:bg-rose-800'
  if (props.tone === 'warning') return 'bg-[#d4af37] text-black hover:brightness-105'
  return 'bg-black text-white hover:bg-black/90'
})

function onKey(e: KeyboardEvent) {
  if (!props.open || props.busy) return
  if (e.key === 'Escape') emit('cancel')
}

onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))

watch(
  () => props.open,
  (open) => {
    if (open) {
      requestAnimationFrame(() => panelRef.value?.focus())
    }
  },
)
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      class="fixed inset-0 z-[80] flex items-end justify-center bg-black/40 p-4 sm:items-center"
      role="presentation"
      @click.self="!busy && emit('cancel')"
    >
      <div
        ref="panelRef"
        role="dialog"
        aria-modal="true"
        :aria-labelledby="'confirm-title'"
        tabindex="-1"
        class="w-full max-w-md overflow-hidden rounded-[1.5rem] border border-[#e8dfc4] bg-white shadow-[0_30px_60px_-28px_rgba(0,0,0,0.45)] outline-none"
      >
        <div class="border-b border-[#efe6cf] px-5 py-4">
          <p id="confirm-title" class="font-display text-xl font-semibold text-black">{{ title }}</p>
          <p class="mt-2 text-sm leading-relaxed text-black/60">{{ message }}</p>
          <p v-if="detail" class="mt-2 rounded-xl bg-[#faf7f0] px-3 py-2 text-xs font-semibold text-black/55">
            {{ detail }}
          </p>
        </div>
        <div class="flex flex-wrap justify-end gap-2 px-5 py-4">
          <button
            type="button"
            class="ab-btn ab-btn-ghost !rounded-2xl"
            :disabled="busy"
            @click="emit('cancel')"
          >
            {{ cancelLabel }}
          </button>
          <button
            type="button"
            class="ab-btn !rounded-2xl !border-0"
            :class="confirmClass"
            :disabled="busy"
            @click="emit('confirm')"
          >
            {{ busy ? 'Working…' : confirmLabel }}
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>
