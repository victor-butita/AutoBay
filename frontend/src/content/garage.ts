/** Public garage profile used on the marketing landing page (demo content). */
export const garage = {
  brand: 'AutoBay',
  tagline: 'Premium garage OS',
  name: 'AutoBay Service Centre',
  city: 'Nairobi',
  area: 'Industrial Area',
  address: '12 Enterprise Road, Industrial Area, Nairobi',
  phoneDisplay: '+254 700 123 456',
  phoneTel: '+254700123456',
  whatsappDisplay: '+254 711 234 567',
  whatsappLink: 'https://wa.me/254711234567',
  email: 'service@autobay.co.ke',
  hours: [
    { day: 'Mon – Fri', time: '7:30 AM – 6:00 PM' },
    { day: 'Saturday', time: '8:00 AM – 3:00 PM' },
    { day: 'Sunday', time: 'Closed · emergency call-out' },
  ],
  services: [
    {
      title: 'Diagnostics & service',
      copy: 'Computer diagnostics, oil service, filters and scheduled maintenance.',
    },
    {
      title: 'Brakes & suspension',
      copy: 'Pads, discs, shocks and alignment with clear quotations before work starts.',
    },
    {
      title: 'Electrical & batteries',
      copy: 'Starting, charging, sensors and battery health checks.',
    },
    {
      title: 'Body & detailing',
      copy: 'Panel work, paint touch-ups and premium detail packages.',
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
} as const
