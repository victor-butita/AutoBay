<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'

import { useSiteStore } from '@/stores/site'

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>
}

const DISMISS_KEY = 'autobay_pwa_dismissed_at'
const DISMISS_DAYS = 14

const site = useSiteStore()
const deferred = ref<BeforeInstallPromptEvent | null>(null)
const visible = ref(false)
const installing = ref(false)
const isIos = ref(false)
const isStandalone = ref(false)
const showIosHelp = ref(false)

const brand = computed(() => site.brand || 'AutoBay')

function wasDismissedRecently() {
  const raw = localStorage.getItem(DISMISS_KEY)
  if (!raw) return false
  const ts = Number(raw)
  if (!Number.isFinite(ts)) return false
  return (Date.now() - ts) / (1000 * 60 * 60 * 24) < DISMISS_DAYS
}

function detectStandalone() {
  const mq = window.matchMedia('(display-mode: standalone)').matches
  const iosStandalone =
    'standalone' in navigator && Boolean((navigator as Navigator & { standalone?: boolean }).standalone)
  return mq || iosStandalone
}

function detectIos() {
  return /iphone|ipad|ipod/.test(window.navigator.userAgent.toLowerCase())
}

function maybeShow() {
  if (isStandalone.value || wasDismissedRecently()) {
    visible.value = false
    return
  }
  if (deferred.value || isIos.value) {
    window.setTimeout(() => {
      if (!isStandalone.value && !wasDismissedRecently()) visible.value = true
    }, 2200)
  }
}

function onBeforeInstall(e: Event) {
  e.preventDefault()
  deferred.value = e as BeforeInstallPromptEvent
  maybeShow()
}

function dismiss() {
  localStorage.setItem(DISMISS_KEY, String(Date.now()))
  visible.value = false
  showIosHelp.value = false
}

async function install() {
  if (isIos.value) {
    showIosHelp.value = true
    return
  }
  if (!deferred.value) return
  installing.value = true
  try {
    await deferred.value.prompt()
    const choice = await deferred.value.userChoice
    if (choice.outcome === 'accepted') visible.value = false
    else dismiss()
  } catch {
    dismiss()
  } finally {
    installing.value = false
    deferred.value = null
  }
}

onMounted(() => {
  isStandalone.value = detectStandalone()
  isIos.value = detectIos()
  window.addEventListener('beforeinstallprompt', onBeforeInstall)
  window.addEventListener('appinstalled', () => {
    visible.value = false
    deferred.value = null
  })
  if (isIos.value && !isStandalone.value) maybeShow()
})

onUnmounted(() => {
  window.removeEventListener('beforeinstallprompt', onBeforeInstall)
})
</script>

<template>
  <Teleport to="body">
    <Transition name="pwa">
      <div
        v-if="visible"
        class="fixed inset-x-3 bottom-3 z-[60] sm:inset-x-auto sm:bottom-5 sm:right-5 sm:w-[320px]"
        style="padding-bottom: env(safe-area-inset-bottom)"
      >
        <div class="rounded-2xl border border-[#e8dfc4] bg-white p-3 shadow-[0_16px_40px_-20px_rgba(10,10,10,0.45)]">
          <div class="flex items-start gap-3">
            <div
              class="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#d4af37] font-display text-sm font-bold text-black"
            >
              {{ brand.slice(0, 2).toUpperCase() }}
            </div>
            <div class="min-w-0 flex-1">
              <p class="text-sm font-semibold text-black">Install {{ brand }}</p>
              <p class="mt-0.5 text-xs text-black/50">Add to your home screen for quick access.</p>
              <p v-if="showIosHelp" class="mt-2 text-xs text-black/60">
                Safari → Share → Add to Home Screen
              </p>
            </div>
            <button
              class="flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-black/40 hover:bg-[#f7f3e8] hover:text-black"
              type="button"
              aria-label="Dismiss"
              @click="dismiss"
            >
              ×
            </button>
          </div>
          <div class="mt-3 flex gap-2">
            <button class="ab-btn ab-btn-ghost flex-1 !rounded-xl !py-2 text-xs" type="button" @click="dismiss">
              Not now
            </button>
            <button
              class="ab-btn ab-btn-primary flex-1 !rounded-xl !py-2 text-xs"
              type="button"
              :disabled="installing"
              @click="install"
            >
              {{ installing ? '…' : isIos ? 'How to' : 'Install' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.pwa-enter-active,
.pwa-leave-active {
  transition:
    opacity 220ms ease,
    transform 260ms cubic-bezier(0.22, 1, 0.36, 1);
}
.pwa-enter-from,
.pwa-leave-to {
  opacity: 0;
  transform: translateY(12px);
}
</style>
