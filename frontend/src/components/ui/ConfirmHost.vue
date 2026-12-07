<script setup lang="ts">
import ConfirmDialog from '@/components/ui/ConfirmDialog.vue'
import { useConfirm } from '@/composables/useConfirm'

const { state, settle } = useConfirm()
</script>

<template>
  <ConfirmDialog
    :open="state.open"
    :title="state.title"
    :message="state.message"
    :detail="state.detail"
    :confirm-label="state.confirmLabel"
    :cancel-label="state.cancelLabel"
    :tone="state.tone"
    :busy="state.busy"
    @confirm="settle(true)"
    @cancel="settle(false)"
  />
</template>
