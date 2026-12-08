import { reactive } from 'vue'

export type ToastTone = 'success' | 'error' | 'info' | 'warning'

export type ToastOptions = {
  title?: string
  message: string
  tone?: ToastTone
  durationMs?: number
}

export type ToastItem = {
  id: number
  title: string | null
  message: string
  tone: ToastTone
}

const MAX_TOASTS = 4
const DEFAULT_DURATION: Record<ToastTone, number> = {
  success: 3500,
  info: 3500,
  warning: 4500,
  error: 5500,
}

const state = reactive({
  items: [] as ToastItem[],
})

let seq = 1
const timers = new Map<number, ReturnType<typeof setTimeout>>()

function dismiss(id: number) {
  const timer = timers.get(id)
  if (timer) {
    clearTimeout(timer)
    timers.delete(id)
  }
  const idx = state.items.findIndex((t) => t.id === id)
  if (idx >= 0) state.items.splice(idx, 1)
}

function push(options: ToastOptions) {
  const tone = options.tone ?? 'info'
  const id = seq++
  state.items.push({
    id,
    title: options.title ?? null,
    message: options.message,
    tone,
  })
  while (state.items.length > MAX_TOASTS) {
    const oldest = state.items[0]
    if (oldest) dismiss(oldest.id)
  }
  const duration = options.durationMs ?? DEFAULT_DURATION[tone]
  if (duration > 0) {
    timers.set(
      id,
      setTimeout(() => dismiss(id), duration),
    )
  }
  return id
}

export function useToastState() {
  return state
}

export function useToast() {
  return {
    success: (message: string, title = 'Done') => push({ message, title, tone: 'success' }),
    error: (message: string, title = 'Something went wrong') => push({ message, title, tone: 'error' }),
    info: (message: string, title?: string) => push({ message, title, tone: 'info' }),
    warning: (message: string, title = 'Check this') => push({ message, title, tone: 'warning' }),
    push,
    dismiss,
  }
}
