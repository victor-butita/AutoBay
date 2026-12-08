import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import { isPublicOfferVisible } from '@/lib/offers'
import type { PublicSiteConfig, SiteSettingsAdmin } from '@/types/site'

export const useSiteStore = defineStore('site', () => {
  const publicConfig = ref<PublicSiteConfig | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  const brand = computed(() => publicConfig.value?.brand || 'AutoBay')
  const logoUrl = computed(() => publicConfig.value?.logo_url || null)
  const activeOffers = computed(() =>
    (publicConfig.value?.offers || []).filter((o) => isPublicOfferVisible(o)),
  )

  async function fetchPublic() {
    loading.value = true
    error.value = null
    try {
      const { data } = await http.get<PublicSiteConfig>('/site/public', { skipLoader: true })
      publicConfig.value = data
      return data
    } catch (err) {
      error.value = getErrorMessage(err, 'Failed to load site settings')
      throw err
    } finally {
      loading.value = false
    }
  }

  async function fetchAdmin() {
    const { data } = await http.get<SiteSettingsAdmin>('/site/settings')
    publicConfig.value = data.public
    return data
  }

  return {
    publicConfig,
    loading,
    error,
    brand,
    logoUrl,
    activeOffers,
    fetchPublic,
    fetchAdmin,
  }
})
