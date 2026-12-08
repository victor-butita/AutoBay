import { computed, reactive } from 'vue'

type LoaderState = {
  count: number
  message: string | null
  visible: boolean
}

const state = reactive<LoaderState>({
  count: 0,
  message: null,
  visible: false,
})

let showTimer: ReturnType<typeof setTimeout> | null = null
const SHOW_DELAY_MS = 140

function flushShow() {
  if (state.count > 0) state.visible = true
}

function show(message?: string | null) {
  state.count += 1
  if (message) state.message = message
  if (state.count === 1) {
    if (showTimer) clearTimeout(showTimer)
    showTimer = setTimeout(flushShow, SHOW_DELAY_MS)
  }
}

function hide() {
  state.count = Math.max(0, state.count - 1)
  if (state.count === 0) {
    if (showTimer) {
      clearTimeout(showTimer)
      showTimer = null
    }
    state.visible = false
    state.message = null
  }
}

async function wrap<T>(fn: () => Promise<T>, message?: string): Promise<T> {
  show(message)
  try {
    return await fn()
  } finally {
    hide()
  }
}

export function useLoaderState() {
  return state
}

export function useLoader() {
  return {
    show,
    hide,
    wrap,
    active: computed(() => state.visible),
    message: computed(() => state.message),
  }
}
