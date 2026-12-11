import type { PublicSiteConfig } from '@/types/site'

/** Public garage profile used when `/site/public` is unavailable. */
export const garage: PublicSiteConfig = {
  brand: 'AutoBay',
  tagline: 'Premium garage OS',
  name: 'AutoBay Service Centre',
  city: 'Nairobi',
  area: 'Industrial Area',
  address: '12 Enterprise Road, Industrial Area, Nairobi',
  phone_display: '+254 700 123 456',
  phone_tel: '+254700123456',
  whatsapp_display: '+254 711 234 567',
  whatsapp_link: 'https://wa.me/254711234567',
  email: 'service@autobay.co.ke',
  logo_url: null,
  hero_headline: 'Book in. Track the bay. Drive out informed.',
  hero_primary_cta: 'Book a service',
  hero_secondary_cta: 'Track my vehicle',
  section_start_title: 'Choose what you need to do',
  section_start_copy:
    'Every path continues after a quick sign-in so your bookings, jobs and payments stay private.',
  section_services_title: 'What we handle in the bay',
  section_contact_note:
    'After-hours drop-off: call the workshop line. Keys go in the secure box at reception.',
  hours: [
    { day: 'Mon – Fri', time: '7:30 AM – 6:00 PM' },
    { day: 'Saturday', time: '8:00 AM – 3:00 PM' },
    { day: 'Sunday', time: 'Closed · emergency call-out' },
  ],
  services: [
    {
      title: 'Diagnostics & service',
      summary: 'Computer diagnostics, oil service, filters and scheduled maintenance.',
    },
    {
      title: 'Brakes & suspension',
      summary: 'Pads, discs, shocks and alignment with clear quotations before work starts.',
    },
    {
      title: 'Electrical & batteries',
      summary: 'Starting, charging, sensors and battery health checks.',
    },
    {
      title: 'Body & detailing',
      summary: 'Panel work, paint touch-ups and premium detail packages.',
    },
  ],
  proof: [
    { label: 'Bay capacity', value: '8 bays' },
    { label: 'Typical turnaround', value: 'Same day*' },
    { label: 'Warranty', value: '90-day parts' },
  ],
  slides: [
    {
      src: 'https://images.unsplash.com/photo-1492144534655-ae79c964c9d7?auto=format&fit=crop&w=1800&q=80',
      alt: 'Vehicle ready for service',
      caption: 'Drop off. Track online. Collect with confidence.',
    },
    {
      src: 'https://images.unsplash.com/photo-1619642751034-765dfdf7c58e?auto=format&fit=crop&w=1800&q=80',
      alt: 'Technician working in a bright garage bay',
      caption: 'Eight bright bays — labour and parts quoted before work starts.',
    },
    {
      src: 'https://images.unsplash.com/photo-1487754180451-c456f719a1fc?auto=format&fit=crop&w=1800&q=80',
      alt: 'Service tools and workshop floor',
      caption: 'Approve quotations and pay M-Pesa from your portal.',
    },
    {
      src: 'https://images.unsplash.com/photo-1558618666-fcd25c85cd64?auto=format&fit=crop&w=1800&q=80',
      alt: 'Car detailing finish',
      caption: 'From diagnostics to detailing — one AutoBay visit.',
    },
  ],
  offers: [],
  loader: {
    style: 'bay',
    message: 'Opening the bay…',
    accent: '#d4af37',
    show_brand: true,
  },
  intents: [
    {
      title: 'Book a service',
      summary: 'Pick an open bay slot with your name, email and phone — no account needed.',
      cta: 'See available slots',
      intent: 'book',
      redirect: '/book',
    },
    {
      title: 'Track my vehicle',
      summary: 'Job progress is sent to the email and phone you gave at booking or reception.',
      cta: 'Contact the bay',
      intent: 'track',
      redirect: '/#contact',
    },
    {
      title: 'Approve a quotation',
      summary: 'We email quotation links when labour and parts are ready for your decision.',
      cta: 'Ask reception',
      intent: 'quote',
      redirect: '/#contact',
    },
    {
      title: 'Pay an invoice',
      summary: 'Pay at the cashier desk or follow the M-Pesa / bank details on your invoice SMS.',
      cta: 'Ask cashier',
      intent: 'pay',
      redirect: '/#contact',
    },
  ],
}
