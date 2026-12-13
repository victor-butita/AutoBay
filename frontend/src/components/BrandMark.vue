<script setup lang="ts">
import { computed } from 'vue'

import { useSiteStore } from '@/stores/site'

const props = withDefaults(
  defineProps<{
    size?: 'sm' | 'md' | 'lg'
    showText?: boolean
    subtitle?: string | null
    tone?: 'dark' | 'light'
  }>(),
  { size: 'md', showText: true, subtitle: null, tone: 'dark' },
)

const site = useSiteStore()

const box = computed(() => {
  if (props.size === 'lg') return 'h-12 w-12 text-base'
  if (props.size === 'sm') return 'h-8 w-8 text-xs'
  return 'h-10 w-10 text-sm'
})

const initials = computed(() => {
  const brand = site.brand || 'AB'
  const parts = brand.trim().split(/\s+/)
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase()
  return brand.slice(0, 2).toUpperCase()
})
</script>

<template>
  <div class="flex min-w-0 items-center gap-2.5 sm:gap-3">
    <div
      class="flex shrink-0 items-center justify-center overflow-hidden rounded-2xl bg-[#d4af37] font-display font-bold text-black shadow-sm"
      :class="box"
    >
      <img v-if="site.logoUrl" :src="site.logoUrl" :alt="site.brand" class="h-full w-full object-cover" />
      <span v-else>{{ initials }}</span>
    </div>
    <div v-if="showText" class="min-w-0">
      <p
        class="font-display truncate text-base font-semibold leading-tight tracking-tight sm:text-lg"
        :class="tone === 'light' ? 'text-[#f7f3e8]' : 'text-black'"
      >
        {{ site.brand }}
      </p>
      <p
        v-if="subtitle !== null"
        class="truncate text-xs font-medium"
        :class="tone === 'light' ? 'text-[#e8c547]/85' : 'text-[#b8962d]'"
      >
        {{ subtitle }}
      </p>
      <p
        v-else-if="site.publicConfig?.tagline"
        class="text-xs font-medium"
        :class="tone === 'light' ? 'text-[#e8c547]/85' : 'text-[#b8962d]'"
      >
        {{ site.publicConfig.tagline }}
      </p>
    </div>
  </div>
</template>
