import { computed, ref, watch, type Ref } from 'vue'

export function useListSelection<T extends { id: number }>(items: Ref<T[]>) {
  const selected = ref<number[]>([])

  const selectedSet = computed(() => new Set(selected.value))
  const allSelected = computed(
    () => items.value.length > 0 && items.value.every((row) => selectedSet.value.has(row.id)),
  )
  const selectedCount = computed(() => selected.value.length)

  function isSelected(id: number) {
    return selectedSet.value.has(id)
  }

  function toggle(id: number) {
    if (selectedSet.value.has(id)) {
      selected.value = selected.value.filter((x) => x !== id)
    } else {
      selected.value = [...selected.value, id]
    }
  }

  function toggleAll() {
    if (allSelected.value) {
      selected.value = []
    } else {
      selected.value = items.value.map((row) => row.id)
    }
  }

  function clear() {
    selected.value = []
  }

  watch(
    items,
    (rows) => {
      const ids = new Set(rows.map((r) => r.id))
      selected.value = selected.value.filter((id) => ids.has(id))
    },
    { deep: false },
  )

  return {
    selected,
    selectedCount,
    allSelected,
    isSelected,
    toggle,
    toggleAll,
    clear,
  }
}
