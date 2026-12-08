<script setup lang="ts">
import { onMounted } from 'vue'

import ConfirmHost from '@/components/ui/ConfirmHost.vue'
import LoaderHost from '@/components/ui/LoaderHost.vue'
import ToastHost from '@/components/ui/ToastHost.vue'
import PwaInstallPrompt from '@/components/PwaInstallPrompt.vue'
import { useSiteStore } from '@/stores/site'

const site = useSiteStore()

onMounted(() => {
  void site.fetchPublic().catch(() => {
    // Public site defaults remain until API is reachable.
  })
})
</script>

<template>
  <RouterView />
  <PwaInstallPrompt />
  <ConfirmHost />
  <ToastHost />
  <LoaderHost />
</template>
