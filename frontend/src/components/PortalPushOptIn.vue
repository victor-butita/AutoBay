<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { getErrorMessage, http } from '@/api/http'

const visible = ref(false)
const busy = ref(false)
const error = ref<string | null>(null)
const enabled = ref(false)

function urlBase64ToUint8Array(base64String: string) {
  const padding = '='.repeat((4 - (base64String.length % 4)) % 4)
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/')
  const raw = atob(base64)
  const output = new Uint8Array(raw.length)
  for (let i = 0; i < raw.length; i += 1) output[i] = raw.charCodeAt(i)
  return output
}

async function currentSubscription() {
  if (!('serviceWorker' in navigator) || !('PushManager' in window)) return null
  const reg = await navigator.serviceWorker.ready
  return reg.pushManager.getSubscription()
}

async function refreshState() {
  if (!('Notification' in window) || !('serviceWorker' in navigator) || !('PushManager' in window)) {
    visible.value = false
    return
  }
  const sub = await currentSubscription()
  enabled.value = Boolean(sub) && Notification.permission === 'granted'
  visible.value = !enabled.value && Notification.permission !== 'denied'
}

async function enablePush() {
  busy.value = true
  error.value = null
  try {
    const permission = await Notification.requestPermission()
    if (permission !== 'granted') {
      error.value = 'Notifications were blocked. Enable them in browser settings.'
      return
    }
    const { data } = await http.get<{ public_key: string }>('/push/vapid-public-key')
    const reg = await navigator.serviceWorker.ready
    const sub = await reg.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: urlBase64ToUint8Array(data.public_key),
    })
    const json = sub.toJSON()
    await http.post('/portal/push-subscribe', {
      endpoint: json.endpoint,
      p256dh: json.keys?.p256dh,
      auth: json.keys?.auth,
    })
    enabled.value = true
    visible.value = false
    try {
      localStorage.setItem('autobay_push_opted', '1')
    } catch {
      /* ignore */
    }
  } catch (err) {
    error.value = getErrorMessage(err, 'Could not enable alerts')
  } finally {
    busy.value = false
  }
}

function dismiss() {
  visible.value = false
  try {
    sessionStorage.setItem('autobay_push_dismissed', '1')
  } catch {
    /* ignore */
  }
}

onMounted(async () => {
  try {
    if (sessionStorage.getItem('autobay_push_dismissed') === '1') return
    if (localStorage.getItem('autobay_push_opted') === '1') {
      await refreshState()
      return
    }
  } catch {
    /* ignore */
  }
  window.setTimeout(() => {
    void refreshState()
  }, 1200)
})
</script>

<template>
  <Teleport to="body">
    <Transition name="push">
      <div
        v-if="visible"
        class="fixed inset-x-3 z-[55] sm:inset-x-auto sm:right-4 sm:w-[340px]"
        style="bottom: max(5.5rem, calc(4.75rem + env(safe-area-inset-bottom)))"
      >
        <div class="overflow-hidden rounded-2xl border border-[#e8dfc4] bg-white shadow-[0_18px_40px_-22px_rgba(10,10,10,0.45)]">
          <div class="bg-black px-4 py-3 text-[#f7f3e8]">
            <p class="text-[0.65rem] font-bold uppercase tracking-[0.16em] text-[#e8c547]">Bay alerts</p>
            <p class="mt-1 text-sm font-semibold">Get a ping when your car is ready</p>
          </div>
          <div class="space-y-3 px-4 py-3">
            <p class="text-sm text-black/55">
              We’ll send: <span class="font-semibold text-black">“Your car is Ready for collection”</span>
            </p>
            <p v-if="error" class="text-xs text-rose-700">{{ error }}</p>
            <div class="flex gap-2">
              <button class="ab-btn ab-btn-ghost flex-1 !rounded-xl !py-2 text-xs" type="button" @click="dismiss">
                Not now
              </button>
              <button
                class="ab-btn ab-btn-primary flex-[1.3] !rounded-xl !py-2 text-xs"
                type="button"
                :disabled="busy"
                @click="enablePush"
              >
                {{ busy ? 'Enabling…' : 'Enable alerts' }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.push-enter-active,
.push-leave-active {
  transition:
    opacity 240ms ease,
    transform 280ms cubic-bezier(0.22, 1, 0.36, 1);
}
.push-enter-from,
.push-leave-to {
  opacity: 0;
  transform: translateY(12px);
}
</style>
