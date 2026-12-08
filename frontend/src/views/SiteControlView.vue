<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'

import { getErrorMessage, http } from '@/api/http'
import { useLoader } from '@/composables/useLoader'
import { useToast } from '@/composables/useToast'
import type { EmailSettings, PaymentSettings, PublicSiteConfig, SiteSettingsAdmin } from '@/types/site'
import { useSiteStore } from '@/stores/site'

const site = useSiteStore()
const toast = useToast()
const loaderApi = useLoader()
const tab = ref<'branding' | 'copy' | 'offers' | 'loader' | 'email' | 'payments'>('branding')
const loading = ref(true)
const saving = ref(false)
const uploading = ref(false)
const error = ref<string | null>(null)
const notice = ref<string | null>(null)

const publicForm = reactive<PublicSiteConfig>({
  brand: 'AutoBay',
  tagline: '',
  name: '',
  city: '',
  area: '',
  address: '',
  phone_display: '',
  phone_tel: '',
  whatsapp_display: '',
  whatsapp_link: '',
  email: '',
  logo_url: null,
  hero_headline: '',
  hero_primary_cta: '',
  hero_secondary_cta: '',
  section_start_title: '',
  section_start_copy: '',
  section_services_title: '',
  section_contact_note: '',
  hours: [],
  services: [],
  proof: [],
  slides: [],
  offers: [],
  intents: [],
  loader: {
    style: 'bay',
    message: 'Opening the bay…',
    accent: '#d4af37',
    show_brand: true,
  },
})

const emailForm = reactive<EmailSettings & { password: string; clear_password: boolean }>({
  enabled: false,
  host: '',
  port: 587,
  username: '',
  from_name: '',
  from_address: '',
  use_tls: true,
  password_set: false,
  password: '',
  clear_password: false,
})

const paymentForm = reactive<
  PaymentSettings & { mpesa_consumer_secret: string; mpesa_passkey: string; clear_consumer_secret: boolean; clear_passkey: boolean }
>({
  currency: 'KES',
  cash_enabled: true,
  bank_enabled: false,
  bank_name: '',
  bank_account_name: '',
  bank_account_number: '',
  bank_branch: '',
  bank_instructions: '',
  mpesa_enabled: false,
  mpesa_environment: 'sandbox',
  mpesa_consumer_key: '',
  mpesa_short_code: '',
  mpesa_callback_url: '',
  mpesa_transaction_type: 'CustomerPayBillOnline',
  mpesa_account_reference_label: 'Invoice',
  show_paybill_on_portal: true,
  consumer_secret_set: false,
  passkey_set: false,
  live_ready: false,
  mpesa_consumer_secret: '',
  mpesa_passkey: '',
  clear_consumer_secret: false,
  clear_passkey: false,
})

function applyAdmin(data: SiteSettingsAdmin) {
  Object.assign(publicForm, structuredClone(data.public))
  if (!publicForm.loader) {
    publicForm.loader = {
      style: 'bay',
      message: 'Opening the bay…',
      accent: '#d4af37',
      show_brand: true,
    }
  }
  Object.assign(emailForm, {
    ...data.email,
    password: '',
    clear_password: false,
    host: data.email.host || '',
    username: data.email.username || '',
    from_name: data.email.from_name || '',
    from_address: data.email.from_address || '',
    port: data.email.port || 587,
  })
  Object.assign(paymentForm, {
    ...data.payments,
    bank_name: data.payments.bank_name || '',
    bank_account_name: data.payments.bank_account_name || '',
    bank_account_number: data.payments.bank_account_number || '',
    bank_branch: data.payments.bank_branch || '',
    bank_instructions: data.payments.bank_instructions || '',
    mpesa_consumer_key: data.payments.mpesa_consumer_key || '',
    mpesa_short_code: data.payments.mpesa_short_code || '',
    mpesa_callback_url: data.payments.mpesa_callback_url || '',
    mpesa_consumer_secret: '',
    mpesa_passkey: '',
    clear_consumer_secret: false,
    clear_passkey: false,
  })
  site.publicConfig = data.public
}

async function load() {
  loading.value = true
  error.value = null
  try {
    const data = await site.fetchAdmin()
    applyAdmin(data)
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to load site settings')
  } finally {
    loading.value = false
  }
}

async function savePublic() {
  saving.value = true
  error.value = null
  notice.value = null
  try {
    const { data } = await http.put<SiteSettingsAdmin>('/site/settings', {
      public: publicForm,
    })
    applyAdmin(data)
    notice.value = 'Site content saved'
    toast.success('Site content saved')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to save site settings')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

async function previewLoader() {
  site.publicConfig = {
    ...(site.publicConfig || publicForm),
    ...publicForm,
    loader: { ...publicForm.loader! },
  }
  await loaderApi.wrap(
    () => new Promise((resolve) => setTimeout(resolve, 1600)),
    publicForm.loader?.message || 'Opening the bay…',
  )
  toast.info('Loader preview finished', 'Preview')
}

async function saveEmail() {
  saving.value = true
  error.value = null
  notice.value = null
  try {
    const { data } = await http.put<SiteSettingsAdmin>('/site/settings', {
      email: {
        enabled: emailForm.enabled,
        host: emailForm.host || null,
        port: emailForm.port ? Number(emailForm.port) : null,
        username: emailForm.username || null,
        from_name: emailForm.from_name || null,
        from_address: emailForm.from_address || null,
        use_tls: emailForm.use_tls,
        password: emailForm.password || null,
        clear_password: emailForm.clear_password,
      },
    })
    applyAdmin(data)
    notice.value = 'Email settings saved'
    toast.success('Email settings saved')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to save email settings')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

async function savePayments() {
  saving.value = true
  error.value = null
  notice.value = null
  try {
    const { data } = await http.put<SiteSettingsAdmin>('/site/settings', {
      payments: {
        currency: paymentForm.currency || 'KES',
        cash_enabled: paymentForm.cash_enabled,
        bank_enabled: paymentForm.bank_enabled,
        bank_name: paymentForm.bank_name || null,
        bank_account_name: paymentForm.bank_account_name || null,
        bank_account_number: paymentForm.bank_account_number || null,
        bank_branch: paymentForm.bank_branch || null,
        bank_instructions: paymentForm.bank_instructions || null,
        mpesa_enabled: paymentForm.mpesa_enabled,
        mpesa_environment: paymentForm.mpesa_environment,
        mpesa_consumer_key: paymentForm.mpesa_consumer_key || null,
        mpesa_consumer_secret: paymentForm.mpesa_consumer_secret || null,
        mpesa_short_code: paymentForm.mpesa_short_code || null,
        mpesa_passkey: paymentForm.mpesa_passkey || null,
        mpesa_callback_url: paymentForm.mpesa_callback_url || null,
        mpesa_transaction_type: paymentForm.mpesa_transaction_type,
        mpesa_account_reference_label: paymentForm.mpesa_account_reference_label,
        show_paybill_on_portal: paymentForm.show_paybill_on_portal,
        clear_consumer_secret: paymentForm.clear_consumer_secret,
        clear_passkey: paymentForm.clear_passkey,
      },
    })
    applyAdmin(data)
    notice.value = 'Payment settings saved'
    toast.success('Payment settings saved')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to save payment settings')
    toast.error(error.value)
  } finally {
    saving.value = false
  }
}

async function onLogoSelected(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  uploading.value = true
  error.value = null
  notice.value = null
  try {
    const body = new FormData()
    body.append('file', file)
    const { data } = await http.post<{ logo_url: string; public: PublicSiteConfig }>('/site/logo', body)
    publicForm.logo_url = data.logo_url
    site.publicConfig = data.public
    notice.value = 'Logo updated'
    toast.success('Logo updated')
  } catch (err) {
    error.value = getErrorMessage(err, 'Failed to upload logo')
    toast.error(error.value)
  } finally {
    uploading.value = false
    input.value = ''
  }
}

function addOffer() {
  const start = new Date()
  const end = new Date()
  end.setDate(end.getDate() + 14)
  publicForm.offers.push({
    id: `offer-${Date.now()}`,
    title: 'New offer',
    description: '',
    discount_label: '10% off',
    code: '',
    active: true,
    highlight: false,
    starts_at: start.toISOString().slice(0, 10),
    ends_at: end.toISOString().slice(0, 10),
    hide_days_after_end: 2,
  })
}

function removeOffer(index: number) {
  publicForm.offers.splice(index, 1)
}

function addHour() {
  publicForm.hours.push({ day: 'Day', time: 'Hours' })
}

function addService() {
  publicForm.services.push({ title: 'Service', summary: 'Description' })
}

function addSlide() {
  publicForm.slides.push({ src: '', alt: '', caption: '' })
}

function addProof() {
  publicForm.proof.push({ label: 'Label', value: 'Value' })
}

onMounted(() => void load())
</script>

<template>
  <div class="space-y-6">
    <section class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <p class="text-xs font-semibold uppercase tracking-[0.16em] text-[#b8962d]">Website control</p>
        <h1 class="font-display mt-1 text-3xl font-semibold text-black sm:text-4xl">Site settings</h1>
        <p class="mt-2 max-w-2xl text-sm text-black/55">
          Branding, landing copy, offers, email, and payment (Daraja / cash / bank) — changes apply live.
        </p>
      </div>
      <div class="flex flex-wrap gap-2">
        <button
          v-for="item in [
            ['branding', 'Branding'],
            ['copy', 'Copy & media'],
            ['offers', 'Offers'],
            ['loader', 'Loader'],
            ['email', 'Email'],
            ['payments', 'Payments'],
          ] as const"
          :key="item[0]"
          class="ab-btn !rounded-2xl"
          :class="tab === item[0] ? 'ab-btn-primary' : 'ab-btn-ghost'"
          type="button"
          @click="tab = item[0]"
        >
          {{ item[1] }}
        </button>
      </div>
    </section>

    <p v-if="error" class="rounded-2xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{{ error }}</p>
    <p v-if="notice" class="rounded-2xl bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{{ notice }}</p>
    <p v-if="loading" class="text-sm text-black/50">Loading site settings…</p>

    <template v-else>
      <form
        v-if="tab === 'branding'"
        class="grid gap-4 rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 sm:grid-cols-2"
        @submit.prevent="savePublic"
      >
        <div class="sm:col-span-2 flex flex-wrap items-center gap-4 rounded-2xl bg-[#faf7f0] p-4">
          <div class="flex h-16 w-16 items-center justify-center overflow-hidden rounded-2xl bg-[#d4af37] font-display text-lg font-bold">
            <img v-if="publicForm.logo_url" :src="publicForm.logo_url" alt="Logo" class="h-full w-full object-cover" />
            <span v-else>AB</span>
          </div>
          <div class="min-w-0 flex-1">
            <p class="font-semibold">Garage logo</p>
            <p class="text-xs text-black/45">PNG, JPG, WEBP or SVG · shown on landing and portal.</p>
            <label class="ab-btn ab-btn-ghost mt-2 inline-flex !rounded-xl !px-3 !py-1.5 text-xs">
              {{ uploading ? 'Uploading…' : 'Upload logo' }}
              <input class="hidden" type="file" accept="image/png,image/jpeg,image/webp,image/svg+xml" @change="onLogoSelected" />
            </label>
          </div>
        </div>
        <div>
          <label class="ab-label">Brand name</label>
          <input v-model="publicForm.brand" class="ab-input" required />
        </div>
        <div>
          <label class="ab-label">Tagline</label>
          <input v-model="publicForm.tagline" class="ab-input" />
        </div>
        <div>
          <label class="ab-label">Garage trading name</label>
          <input v-model="publicForm.name" class="ab-input" />
        </div>
        <div>
          <label class="ab-label">Public email</label>
          <input v-model="publicForm.email" class="ab-input" type="email" />
        </div>
        <div>
          <label class="ab-label">City</label>
          <input v-model="publicForm.city" class="ab-input" />
        </div>
        <div>
          <label class="ab-label">Area</label>
          <input v-model="publicForm.area" class="ab-input" />
        </div>
        <div class="sm:col-span-2">
          <label class="ab-label">Address</label>
          <input v-model="publicForm.address" class="ab-input" />
        </div>
        <div>
          <label class="ab-label">Phone display</label>
          <input v-model="publicForm.phone_display" class="ab-input" />
        </div>
        <div>
          <label class="ab-label">Phone tel link</label>
          <input v-model="publicForm.phone_tel" class="ab-input" placeholder="+2547…" />
        </div>
        <div>
          <label class="ab-label">WhatsApp display</label>
          <input v-model="publicForm.whatsapp_display" class="ab-input" />
        </div>
        <div>
          <label class="ab-label">WhatsApp link</label>
          <input v-model="publicForm.whatsapp_link" class="ab-input" />
        </div>
        <button class="ab-btn ab-btn-primary !rounded-2xl sm:col-span-2" type="submit" :disabled="saving">
          {{ saving ? 'Saving…' : 'Save branding & contact' }}
        </button>
      </form>

      <form
        v-else-if="tab === 'loader' && publicForm.loader"
        class="grid gap-4 rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 sm:grid-cols-2"
        @submit.prevent="savePublic"
      >
        <div class="sm:col-span-2">
          <p class="font-display text-xl font-semibold">Global loading screen</p>
          <p class="mt-1 text-sm text-black/50">
            Shown on every API load for staff and customers. Pick a style that matches your garage.
          </p>
        </div>
        <div>
          <label class="ab-label">Animation style</label>
          <select v-model="publicForm.loader.style" class="ab-input">
            <option value="bay">Bay pulse (garage door)</option>
            <option value="ring">Gold ring</option>
            <option value="bars">Service bars</option>
          </select>
        </div>
        <div>
          <label class="ab-label">Accent colour</label>
          <div class="flex gap-2">
            <input v-model="publicForm.loader.accent" class="ab-input" type="color" />
            <input v-model="publicForm.loader.accent" class="ab-input" placeholder="#d4af37" />
          </div>
        </div>
        <div class="sm:col-span-2">
          <label class="ab-label">Loading message</label>
          <input v-model="publicForm.loader.message" class="ab-input" maxlength="120" />
        </div>
        <label class="flex items-center gap-2 text-sm font-semibold sm:col-span-2">
          <input v-model="publicForm.loader.show_brand" type="checkbox" class="rounded border-[#e8dfc4]" />
          Show brand name on the loader
        </label>
        <div class="flex flex-wrap gap-2 sm:col-span-2">
          <button class="ab-btn ab-btn-ghost !rounded-2xl" type="button" @click="previewLoader">
            Preview loader
          </button>
          <button class="ab-btn ab-btn-primary !rounded-2xl" type="submit" :disabled="saving">
            {{ saving ? 'Saving…' : 'Save loader' }}
          </button>
        </div>
      </form>

      <form
        v-else-if="tab === 'copy'"
        class="space-y-5"
        @submit.prevent="savePublic"
      >
        <div class="grid gap-4 rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 sm:grid-cols-2">
          <div class="sm:col-span-2">
            <label class="ab-label">Hero headline</label>
            <input v-model="publicForm.hero_headline" class="ab-input" />
          </div>
          <div>
            <label class="ab-label">Primary CTA</label>
            <input v-model="publicForm.hero_primary_cta" class="ab-input" />
          </div>
          <div>
            <label class="ab-label">Secondary CTA</label>
            <input v-model="publicForm.hero_secondary_cta" class="ab-input" />
          </div>
          <div>
            <label class="ab-label">Start section title</label>
            <input v-model="publicForm.section_start_title" class="ab-input" />
          </div>
          <div>
            <label class="ab-label">Services section title</label>
            <input v-model="publicForm.section_services_title" class="ab-input" />
          </div>
          <div class="sm:col-span-2">
            <label class="ab-label">Start section copy</label>
            <textarea v-model="publicForm.section_start_copy" class="ab-input min-h-20" />
          </div>
          <div class="sm:col-span-2">
            <label class="ab-label">Contact note</label>
            <textarea v-model="publicForm.section_contact_note" class="ab-input min-h-20" />
          </div>
        </div>

        <section class="rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5">
          <div class="flex items-center justify-between gap-2">
            <h2 class="font-display text-xl font-semibold">Hours</h2>
            <button class="ab-btn ab-btn-ghost !rounded-xl text-xs" type="button" @click="addHour">Add row</button>
          </div>
          <div v-for="(row, idx) in publicForm.hours" :key="idx" class="mt-3 grid gap-2 sm:grid-cols-[1fr_1fr_auto]">
            <input v-model="row.day" class="ab-input" placeholder="Day" />
            <input v-model="row.time" class="ab-input" placeholder="Time" />
            <button class="ab-btn ab-btn-ghost !rounded-xl" type="button" @click="publicForm.hours.splice(idx, 1)">Remove</button>
          </div>
        </section>

        <section class="rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5">
          <div class="flex items-center justify-between gap-2">
            <h2 class="font-display text-xl font-semibold">Services</h2>
            <button class="ab-btn ab-btn-ghost !rounded-xl text-xs" type="button" @click="addService">Add service</button>
          </div>
          <div v-for="(row, idx) in publicForm.services" :key="idx" class="mt-3 grid gap-2">
            <input v-model="row.title" class="ab-input" placeholder="Title" />
            <textarea v-model="row.summary" class="ab-input min-h-16" placeholder="Summary" />
            <button class="ab-btn ab-btn-ghost !rounded-xl justify-self-start" type="button" @click="publicForm.services.splice(idx, 1)">
              Remove
            </button>
          </div>
        </section>

        <section class="rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5">
          <div class="flex items-center justify-between gap-2">
            <h2 class="font-display text-xl font-semibold">Proof stats</h2>
            <button class="ab-btn ab-btn-ghost !rounded-xl text-xs" type="button" @click="addProof">Add</button>
          </div>
          <div v-for="(row, idx) in publicForm.proof" :key="idx" class="mt-3 grid gap-2 sm:grid-cols-[1fr_1fr_auto]">
            <input v-model="row.label" class="ab-input" />
            <input v-model="row.value" class="ab-input" />
            <button class="ab-btn ab-btn-ghost !rounded-xl" type="button" @click="publicForm.proof.splice(idx, 1)">Remove</button>
          </div>
        </section>

        <section class="rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5">
          <div class="flex items-center justify-between gap-2">
            <h2 class="font-display text-xl font-semibold">Hero slides</h2>
            <button class="ab-btn ab-btn-ghost !rounded-xl text-xs" type="button" @click="addSlide">Add slide</button>
          </div>
          <div v-for="(row, idx) in publicForm.slides" :key="idx" class="mt-3 grid gap-2">
            <input v-model="row.src" class="ab-input" placeholder="Image URL" />
            <input v-model="row.alt" class="ab-input" placeholder="Alt text" />
            <input v-model="row.caption" class="ab-input" placeholder="Caption under headline" />
            <button class="ab-btn ab-btn-ghost !rounded-xl justify-self-start" type="button" @click="publicForm.slides.splice(idx, 1)">
              Remove
            </button>
          </div>
        </section>

        <button class="ab-btn ab-btn-primary !rounded-2xl" type="submit" :disabled="saving">
          {{ saving ? 'Saving…' : 'Save copy & media' }}
        </button>
      </form>

      <form v-else-if="tab === 'offers'" class="space-y-4" @submit.prevent="savePublic">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <p class="text-sm text-black/55">
            Set start/end dates for a live countdown. After expiry the offer shows as Closed, then hides after the grace days.
          </p>
          <button class="ab-btn ab-btn-primary !rounded-2xl" type="button" @click="addOffer">Add offer</button>
        </div>
        <article
          v-for="(offer, idx) in publicForm.offers"
          :key="offer.id"
          class="grid gap-3 rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 sm:grid-cols-2"
        >
          <div>
            <label class="ab-label">Title</label>
            <input v-model="offer.title" class="ab-input" />
          </div>
          <div>
            <label class="ab-label">Discount label</label>
            <input v-model="offer.discount_label" class="ab-input" placeholder="15% labour" />
          </div>
          <div class="sm:col-span-2">
            <label class="ab-label">Description</label>
            <textarea v-model="offer.description" class="ab-input min-h-16" />
          </div>
          <div>
            <label class="ab-label">Promo code</label>
            <input v-model="offer.code" class="ab-input" />
          </div>
          <div class="flex items-end gap-4 pb-2">
            <label class="flex items-center gap-2 text-sm"><input v-model="offer.active" type="checkbox" /> Active</label>
            <label class="flex items-center gap-2 text-sm"><input v-model="offer.highlight" type="checkbox" /> Highlight</label>
          </div>
          <div>
            <label class="ab-label">Starts</label>
            <input v-model="offer.starts_at" class="ab-input" type="date" />
          </div>
          <div>
            <label class="ab-label">Expires</label>
            <input v-model="offer.ends_at" class="ab-input" type="date" />
          </div>
          <div>
            <label class="ab-label">Hide days after expiry</label>
            <input
              v-model.number="offer.hide_days_after_end"
              class="ab-input"
              type="number"
              min="0"
              max="30"
              placeholder="2"
            />
            <p class="mt-1 text-xs text-black/40">Shows as Closed during this window, then disappears from the landing page.</p>
          </div>
          <button class="ab-btn ab-btn-ghost !rounded-xl justify-self-start sm:self-end" type="button" @click="removeOffer(idx)">
            Remove offer
          </button>
        </article>
        <button class="ab-btn ab-btn-primary !rounded-2xl" type="submit" :disabled="saving">
          {{ saving ? 'Saving…' : 'Save offers' }}
        </button>
      </form>

      <form
        v-else-if="tab === 'email'"
        class="grid gap-4 rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 sm:grid-cols-2"
        @submit.prevent="saveEmail"
      >
        <label class="flex items-center gap-2 text-sm sm:col-span-2">
          <input v-model="emailForm.enabled" type="checkbox" />
          Enable outbound email (SMTP)
        </label>
        <div>
          <label class="ab-label">SMTP host</label>
          <input v-model="emailForm.host" class="ab-input" placeholder="smtp.mailprovider.com" />
        </div>
        <div>
          <label class="ab-label">Port</label>
          <input v-model.number="emailForm.port" class="ab-input" type="number" />
        </div>
        <div>
          <label class="ab-label">Username</label>
          <input v-model="emailForm.username" class="ab-input" />
        </div>
        <div>
          <label class="ab-label">Password</label>
          <input
            v-model="emailForm.password"
            class="ab-input"
            type="password"
            :placeholder="emailForm.password_set ? 'Leave blank to keep current' : 'SMTP password'"
          />
        </div>
        <div>
          <label class="ab-label">From name</label>
          <input v-model="emailForm.from_name" class="ab-input" />
        </div>
        <div>
          <label class="ab-label">From address</label>
          <input v-model="emailForm.from_address" class="ab-input" type="email" />
        </div>
        <label class="flex items-center gap-2 text-sm">
          <input v-model="emailForm.use_tls" type="checkbox" />
          Use TLS
        </label>
        <label class="flex items-center gap-2 text-sm">
          <input v-model="emailForm.clear_password" type="checkbox" />
          Clear stored password
        </label>
        <p class="text-xs text-black/45 sm:col-span-2">
          Password is never shown after save. When email is enabled, forgot-password and notifications can use this SMTP.
        </p>
        <button class="ab-btn ab-btn-primary !rounded-2xl sm:col-span-2" type="submit" :disabled="saving">
          {{ saving ? 'Saving…' : 'Save email config' }}
        </button>
      </form>

      <form
        v-else
        class="space-y-5"
        @submit.prevent="savePayments"
      >
        <div class="grid gap-4 rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 sm:grid-cols-2">
          <div>
            <label class="ab-label">Currency</label>
            <input v-model="paymentForm.currency" class="ab-input" />
          </div>
          <div class="flex items-end gap-4 pb-2">
            <label class="flex items-center gap-2 text-sm"><input v-model="paymentForm.cash_enabled" type="checkbox" /> Cash</label>
            <label class="flex items-center gap-2 text-sm"><input v-model="paymentForm.bank_enabled" type="checkbox" /> Bank transfer</label>
          </div>
        </div>

        <div class="grid gap-4 rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 sm:grid-cols-2">
          <h2 class="font-display text-xl font-semibold sm:col-span-2">Bank details</h2>
          <div>
            <label class="ab-label">Bank name</label>
            <input v-model="paymentForm.bank_name" class="ab-input" :disabled="!paymentForm.bank_enabled" />
          </div>
          <div>
            <label class="ab-label">Branch</label>
            <input v-model="paymentForm.bank_branch" class="ab-input" :disabled="!paymentForm.bank_enabled" />
          </div>
          <div>
            <label class="ab-label">Account name</label>
            <input v-model="paymentForm.bank_account_name" class="ab-input" :disabled="!paymentForm.bank_enabled" />
          </div>
          <div>
            <label class="ab-label">Account number</label>
            <input v-model="paymentForm.bank_account_number" class="ab-input" :disabled="!paymentForm.bank_enabled" />
          </div>
          <div class="sm:col-span-2">
            <label class="ab-label">Customer instructions</label>
            <textarea
              v-model="paymentForm.bank_instructions"
              class="ab-input min-h-20"
              :disabled="!paymentForm.bank_enabled"
              placeholder="Use invoice number as narration…"
            />
          </div>
        </div>

        <div class="grid gap-4 rounded-[1.25rem] border border-[#e8dfc4] bg-white p-5 sm:grid-cols-2">
          <div class="sm:col-span-2 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 class="font-display text-xl font-semibold">M-Pesa Daraja</h2>
              <p class="text-xs text-black/45">STK Push credentials from Safaricom Daraja portal.</p>
            </div>
            <span
              class="rounded-full px-3 py-1 text-xs font-semibold"
              :class="paymentForm.live_ready ? 'bg-emerald-50 text-emerald-800' : 'bg-[#f7f3e8] text-black/55'"
            >
              {{ paymentForm.live_ready ? 'Live ready' : 'Mock / incomplete' }}
            </span>
          </div>
          <label class="flex items-center gap-2 text-sm sm:col-span-2">
            <input v-model="paymentForm.mpesa_enabled" type="checkbox" />
            Enable M-Pesa STK
          </label>
          <div>
            <label class="ab-label">Environment</label>
            <select v-model="paymentForm.mpesa_environment" class="ab-input">
              <option value="sandbox">Sandbox</option>
              <option value="production">Production</option>
            </select>
          </div>
          <div>
            <label class="ab-label">Transaction type</label>
            <select v-model="paymentForm.mpesa_transaction_type" class="ab-input">
              <option value="CustomerPayBillOnline">PayBill</option>
              <option value="CustomerBuyGoodsOnline">Till / Buy Goods</option>
            </select>
          </div>
          <div>
            <label class="ab-label">Business short code</label>
            <input v-model="paymentForm.mpesa_short_code" class="ab-input" placeholder="Paybill / Till" />
          </div>
          <div>
            <label class="ab-label">Consumer key</label>
            <input v-model="paymentForm.mpesa_consumer_key" class="ab-input" />
          </div>
          <div>
            <label class="ab-label">Consumer secret</label>
            <input
              v-model="paymentForm.mpesa_consumer_secret"
              class="ab-input"
              type="password"
              :placeholder="paymentForm.consumer_secret_set ? 'Leave blank to keep current' : 'Consumer secret'"
            />
          </div>
          <div>
            <label class="ab-label">Passkey</label>
            <input
              v-model="paymentForm.mpesa_passkey"
              class="ab-input"
              type="password"
              :placeholder="paymentForm.passkey_set ? 'Leave blank to keep current' : 'Lipa Na M-Pesa passkey'"
            />
          </div>
          <div class="sm:col-span-2">
            <label class="ab-label">Callback URL</label>
            <input v-model="paymentForm.mpesa_callback_url" class="ab-input" placeholder="https://your-domain/api/v1/payments/mpesa/callback" />
          </div>
          <div>
            <label class="ab-label">Account reference label</label>
            <input v-model="paymentForm.mpesa_account_reference_label" class="ab-input" />
          </div>
          <div class="flex flex-col gap-2 pb-1">
            <label class="flex items-center gap-2 text-sm">
              <input v-model="paymentForm.show_paybill_on_portal" type="checkbox" />
              Show short code on customer portal
            </label>
            <label class="flex items-center gap-2 text-sm">
              <input v-model="paymentForm.clear_consumer_secret" type="checkbox" />
              Clear stored consumer secret
            </label>
            <label class="flex items-center gap-2 text-sm">
              <input v-model="paymentForm.clear_passkey" type="checkbox" />
              Clear stored passkey
            </label>
          </div>
        </div>

        <button class="ab-btn ab-btn-primary !rounded-2xl" type="submit" :disabled="saving">
          {{ saving ? 'Saving…' : 'Save payment config' }}
        </button>
      </form>
    </template>
  </div>
</template>
