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
  heroImage:
    'https://images.unsplash.com/photo-1486262715619-67b85e0b08d3?auto=format&fit=crop&w=1800&q=80',
} as const
