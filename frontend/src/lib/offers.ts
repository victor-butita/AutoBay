import type { OfferLifecycle, OfferRow } from '@/types/site'

function parseWhen(value?: string | null): Date | null {
  if (!value) return null
  const raw = value.trim()
  if (!raw) return null
  // Date-only → end/start of local day
  if (/^\d{4}-\d{2}-\d{2}$/.test(raw)) {
    return new Date(`${raw}T00:00:00`)
  }
  const d = new Date(raw)
  return Number.isNaN(d.getTime()) ? null : d
}

function endOfDay(d: Date) {
  const x = new Date(d)
  x.setHours(23, 59, 59, 999)
  return x
}

export function offerWindow(offer: OfferRow) {
  const start = parseWhen(offer.starts_at)
  let end = parseWhen(offer.ends_at)
  if (end && offer.ends_at && /^\d{4}-\d{2}-\d{2}$/.test(offer.ends_at.trim())) {
    end = endOfDay(end)
  }
  const hideDays = offer.hide_days_after_end ?? 2
  const hideAfter = end ? new Date(end.getTime() + hideDays * 24 * 60 * 60 * 1000) : null
  return { start, end, hideAfter, hideDays }
}

export function offerLifecycle(offer: OfferRow, now = new Date()): OfferLifecycle {
  if (!offer.active) return 'draft'
  const { start, end, hideAfter } = offerWindow(offer)
  if (start && now < start) return 'upcoming'
  if (end && now > end) {
    if (hideAfter && now > hideAfter) return 'hidden'
    return 'closed'
  }
  return 'live'
}

export function offerSecondsRemaining(offer: OfferRow, now = new Date()): number | null {
  const { end } = offerWindow(offer)
  if (!end) return null
  const ms = end.getTime() - now.getTime()
  return ms > 0 ? Math.floor(ms / 1000) : 0
}

export function formatCountdown(totalSeconds: number | null): string {
  if (totalSeconds == null) return ''
  if (totalSeconds <= 0) return 'Expired'
  const days = Math.floor(totalSeconds / 86400)
  const hours = Math.floor((totalSeconds % 86400) / 3600)
  const mins = Math.floor((totalSeconds % 3600) / 60)
  const secs = totalSeconds % 60
  if (days > 0) return `${days}d ${hours}h ${mins}m`
  if (hours > 0) return `${hours}h ${mins}m ${secs}s`
  return `${mins}m ${secs}s`
}

export function countdownParts(totalSeconds: number | null) {
  if (totalSeconds == null || totalSeconds < 0) {
    return { days: 0, hours: 0, mins: 0, secs: 0 }
  }
  return {
    days: Math.floor(totalSeconds / 86400),
    hours: Math.floor((totalSeconds % 86400) / 3600),
    mins: Math.floor((totalSeconds % 3600) / 60),
    secs: totalSeconds % 60,
  }
}

export function pad2(n: number) {
  return String(n).padStart(2, '0')
}

/** Staff-visible line attached when a customer books with a deal */
export function offerBookingNote(offer: OfferRow): string {
  const code = offer.code?.trim()
  const label = offer.discount_label?.trim()
  const parts = [
    code ? `Promo ${code}` : 'Promo offer',
    offer.title,
    label || null,
  ].filter(Boolean)
  return parts.join(' · ')
}

export function findOfferByQuery(
  offers: OfferRow[],
  query: { offer?: string | null; code?: string | null },
  now = new Date(),
): OfferRow | null {
  const byId = query.offer?.trim()
  if (byId) {
    const match = offers.find((o) => o.id === byId)
    if (match && offerLifecycle(match, now) !== 'hidden' && offerLifecycle(match, now) !== 'draft') {
      return match
    }
  }
  const byCode = query.code?.trim().toLowerCase()
  if (byCode) {
    const match = offers.find((o) => (o.code || '').trim().toLowerCase() === byCode)
    if (match && offerLifecycle(match, now) !== 'hidden' && offerLifecycle(match, now) !== 'draft') {
      return match
    }
  }
  return null
}

/** Public landing: live + closed (grace), not draft/upcoming/hidden */
export function isPublicOfferVisible(offer: OfferRow, now = new Date()) {
  const state = offerLifecycle(offer, now)
  return state === 'live' || state === 'closed' || state === 'upcoming'
}

export function lifecycleLabel(state: OfferLifecycle) {
  if (state === 'live') return 'Live'
  if (state === 'upcoming') return 'Starts soon'
  if (state === 'closed') return 'Closed'
  if (state === 'draft') return 'Off'
  return 'Hidden'
}
