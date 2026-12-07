import { reactive } from 'vue'

import type { ConfirmTone } from '@/components/ui/ConfirmDialog.vue'

export type ConfirmOptions = {
  title: string
  message: string
  detail?: string | null
  confirmLabel?: string
  cancelLabel?: string
  tone?: ConfirmTone
}

type ConfirmState = ConfirmOptions & {
  open: boolean
  busy: boolean
  resolve: ((value: boolean) => void) | null
}

const state = reactive<ConfirmState>({
  open: false,
  busy: false,
  title: '',
  message: '',
  detail: null,
  confirmLabel: 'Confirm',
  cancelLabel: 'Cancel',
  tone: 'default',
  resolve: null,
})

export function useConfirmState() {
  return state
}

export function useConfirm() {
  function confirm(options: ConfirmOptions): Promise<boolean> {
    if (state.open && state.resolve) {
      state.resolve(false)
    }
    state.title = options.title
    state.message = options.message
    state.detail = options.detail ?? null
    state.confirmLabel = options.confirmLabel ?? 'Confirm'
    state.cancelLabel = options.cancelLabel ?? 'Cancel'
    state.tone = options.tone ?? 'default'
    state.busy = false
    state.open = true
    return new Promise<boolean>((resolve) => {
      state.resolve = resolve
    })
  }

  function settle(value: boolean) {
    const resolver = state.resolve
    state.open = false
    state.busy = false
    state.resolve = null
    resolver?.(value)
  }

  function setBusy(busy: boolean) {
    state.busy = busy
  }

  return { confirm, settle, setBusy, state }
}
