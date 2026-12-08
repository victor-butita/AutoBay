<script setup lang="ts">
import { computed } from 'vue'

import { useLoaderState } from '@/composables/useLoader'
import { useSiteStore } from '@/stores/site'
import type { LoaderStyle } from '@/types/site'

const state = useLoaderState()
const site = useSiteStore()

const loader = computed(() => site.publicConfig?.loader)
const style = computed<LoaderStyle>(() => loader.value?.style || 'bay')
const accent = computed(() => loader.value?.accent || '#d4af37')
const showBrand = computed(() => loader.value?.show_brand !== false)
const label = computed(
  () => state.message || loader.value?.message || 'Opening the bay…',
)
const brand = computed(() => site.publicConfig?.brand || site.brand || 'AutoBay')
</script>

<template>
  <Teleport to="body">
    <Transition name="ab-loader">
      <div
        v-if="state.visible"
        class="fixed inset-0 z-[70] flex items-center justify-center bg-[#fcfbf8]/78 backdrop-blur-[3px]"
        role="progressbar"
        aria-busy="true"
        :aria-label="label"
      >
        <div
          class="relative mx-4 w-full max-w-[18rem] overflow-hidden rounded-[1.5rem] border border-[#e8dfc4] bg-white/95 px-6 py-7 text-center shadow-[0_24px_80px_rgba(40,30,10,0.12)]"
        >
          <div
            class="pointer-events-none absolute inset-0 opacity-70"
            :style="{
              background: `radial-gradient(circle at 50% 0%, ${accent}33, transparent 55%)`,
            }"
          />

          <p
            v-if="showBrand"
            class="relative font-display text-lg font-semibold tracking-tight text-black"
          >
            {{ brand }}
          </p>

          <!-- Style: bay — garage door / bay pulse -->
          <div v-if="style === 'bay'" class="relative mx-auto mt-5 h-16 w-40">
            <div class="absolute inset-x-2 top-1 h-2 rounded-full bg-black/10" />
            <div
              class="ab-bay-door absolute inset-x-4 top-3 h-10 overflow-hidden rounded-b-xl border border-black/10 bg-[#f7f3e8]"
            >
              <div
                class="ab-bay-beam absolute inset-x-0 top-0 h-full origin-top"
                :style="{ background: `linear-gradient(180deg, ${accent}, transparent)` }"
              />
            </div>
            <div
              class="ab-bay-car absolute bottom-0 left-1/2 h-3 w-10 -translate-x-1/2 rounded-full"
              :style="{ background: accent }"
            />
          </div>

          <!-- Style: ring -->
          <div v-else-if="style === 'ring'" class="relative mx-auto mt-5 flex h-16 w-16 items-center justify-center">
            <div
              class="ab-ring absolute inset-0 rounded-full border-[3px] border-transparent"
              :style="{ borderTopColor: accent, borderRightColor: `${accent}55` }"
            />
            <div class="h-2.5 w-2.5 rounded-full" :style="{ background: accent }" />
          </div>

          <!-- Style: bars -->
          <div v-else class="relative mx-auto mt-6 flex h-10 items-end justify-center gap-1.5">
            <span
              v-for="n in 5"
              :key="n"
              class="ab-bar w-2 rounded-full"
              :style="{ background: accent, animationDelay: `${(n - 1) * 0.12}s` }"
            />
          </div>

          <p class="relative mt-5 text-sm font-semibold text-black/65">{{ label }}</p>
          <p class="relative mt-1 text-[0.65rem] font-bold uppercase tracking-[0.16em] text-black/30">
            Please wait
          </p>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.ab-loader-enter-active,
.ab-loader-leave-active {
  transition: opacity 0.18s ease;
}
.ab-loader-enter-from,
.ab-loader-leave-to {
  opacity: 0;
}

.ab-bay-beam {
  animation: ab-bay-pulse 1.35s ease-in-out infinite;
}
.ab-bay-car {
  animation: ab-bay-roll 1.8s ease-in-out infinite;
}
.ab-ring {
  animation: ab-spin 0.9s linear infinite;
}
.ab-bar {
  height: 28%;
  animation: ab-bars 0.9s ease-in-out infinite;
}

@keyframes ab-bay-pulse {
  0%,
  100% {
    transform: scaleY(0.25);
    opacity: 0.45;
  }
  50% {
    transform: scaleY(1);
    opacity: 1;
  }
}
@keyframes ab-bay-roll {
  0%,
  100% {
    transform: translate(-50%, 0) scaleX(1);
    opacity: 0.55;
  }
  50% {
    transform: translate(-50%, -2px) scaleX(1.08);
    opacity: 1;
  }
}
@keyframes ab-spin {
  to {
    transform: rotate(360deg);
  }
}
@keyframes ab-bars {
  0%,
  100% {
    height: 28%;
    opacity: 0.45;
  }
  50% {
    height: 100%;
    opacity: 1;
  }
}
</style>
