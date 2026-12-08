export interface HourRow {
  day: string
  time: string
}

export interface ServiceRow {
  title: string
  summary: string
}

export interface ProofRow {
  label: string
  value: string
}

export interface SlideRow {
  src: string
  alt: string
  caption: string
}

export interface OfferRow {
  id: string
  title: string
  description: string
  discount_label: string
  code?: string | null
  active: boolean
  highlight: boolean
  /** ISO date/datetime — offer goes live */
  starts_at?: string | null
  /** ISO date/datetime — offer expires */
  ends_at?: string | null
  /** Keep showing as Closed for N days after ends_at, then hide */
  hide_days_after_end?: number
}

export type OfferLifecycle = 'draft' | 'upcoming' | 'live' | 'closed' | 'hidden'

export interface IntentRow {
  title: string
  summary: string
  cta: string
  intent: string
  redirect: string
}

export type LoaderStyle = 'bay' | 'ring' | 'bars'

export interface LoaderSettings {
  style: LoaderStyle
  message: string
  accent: string
  show_brand: boolean
}

export interface PublicSiteConfig {
  brand: string
  tagline: string
  name: string
  city: string
  area: string
  address: string
  phone_display: string
  phone_tel: string
  whatsapp_display: string
  whatsapp_link: string
  email: string
  logo_url?: string | null
  hero_headline: string
  hero_primary_cta: string
  hero_secondary_cta: string
  section_start_title: string
  section_start_copy: string
  section_services_title: string
  section_contact_note: string
  hours: HourRow[]
  services: ServiceRow[]
  proof: ProofRow[]
  slides: SlideRow[]
  offers: OfferRow[]
  intents: IntentRow[]
  payment_info?: PublicPaymentInfo
  loader?: LoaderSettings
}

export interface EmailSettings {
  enabled: boolean
  host?: string | null
  port?: number | null
  username?: string | null
  from_name?: string | null
  from_address?: string | null
  use_tls: boolean
  password_set: boolean
}

export interface PublicPaymentInfo {
  currency: string
  cash_enabled: boolean
  bank_enabled: boolean
  bank_name?: string | null
  bank_account_name?: string | null
  bank_account_number?: string | null
  bank_branch?: string | null
  bank_instructions?: string | null
  mpesa_enabled: boolean
  mpesa_short_code?: string | null
  mpesa_transaction_type?: string | null
  show_paybill_on_portal: boolean
}

export interface PaymentSettings {
  currency: string
  cash_enabled: boolean
  bank_enabled: boolean
  bank_name?: string | null
  bank_account_name?: string | null
  bank_account_number?: string | null
  bank_branch?: string | null
  bank_instructions?: string | null
  mpesa_enabled: boolean
  mpesa_environment: string
  mpesa_consumer_key?: string | null
  mpesa_short_code?: string | null
  mpesa_callback_url?: string | null
  mpesa_transaction_type: string
  mpesa_account_reference_label: string
  show_paybill_on_portal: boolean
  consumer_secret_set: boolean
  passkey_set: boolean
  live_ready: boolean
}

export interface SiteSettingsAdmin {
  public: PublicSiteConfig
  email: EmailSettings
  payments: PaymentSettings
}
