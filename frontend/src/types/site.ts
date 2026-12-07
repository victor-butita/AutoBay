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
}

export interface IntentRow {
  title: string
  summary: string
  cta: string
  intent: string
  redirect: string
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

export interface SiteSettingsAdmin {
  public: PublicSiteConfig
  email: EmailSettings
}
