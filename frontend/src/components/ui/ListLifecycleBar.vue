<script setup lang="ts">
const visibility = defineModel<'active' | 'archived' | 'all'>('visibility', { required: true })

withDefaults(
  defineProps<{
    selectedCount: number
    archiving?: boolean
  }>(),
  { archiving: false },
)

const emit = defineEmits<{
  archive: []
  unarchive: []
  remove: []
}>()
</script>

<template>
  <div class="flex flex-wrap items-center justify-between gap-3">
    <div class="flex flex-wrap gap-1 rounded-full border border-[#e8dfc4] bg-[#faf7f0] p-1">
      <button
        v-for="opt in [
          { id: 'active', label: 'Active' },
          { id: 'archived', label: 'Archived' },
          { id: 'all', label: 'All' },
        ] as const"
        :key="opt.id"
        type="button"
        class="rounded-full px-3 py-1.5 text-xs font-semibold transition"
        :class="visibility === opt.id ? 'bg-[#d4af37] text-black' : 'text-black/50 hover:text-black'"
        @click="visibility = opt.id"
      >
        {{ opt.label }}
      </button>
    </div>

    <div v-if="selectedCount" class="flex flex-wrap items-center gap-2">
      <span class="text-xs font-semibold text-black/45">{{ selectedCount }} selected</span>
      <button
        v-if="visibility !== 'archived'"
        type="button"
        class="ab-btn ab-btn-ghost !rounded-full !px-3 !py-1.5 text-xs"
        :disabled="archiving"
        @click="emit('archive')"
      >
        Archive
      </button>
      <button
        v-if="visibility !== 'active'"
        type="button"
        class="ab-btn ab-btn-ghost !rounded-full !px-3 !py-1.5 text-xs"
        :disabled="archiving"
        @click="emit('unarchive')"
      >
        Unarchive
      </button>
      <button
        type="button"
        class="rounded-full bg-rose-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-800 disabled:opacity-50"
        :disabled="archiving"
        @click="emit('remove')"
      >
        Delete
      </button>
    </div>
  </div>
</template>
