export interface ReceiptLine {
  description: string
  quantity: number
  unit_price: number
  line_total: number
  line_type: string
}

export interface ReceiptPayload {
  kind: 'invoice' | 'receipt'
  docNumber: string
  jobCard: string
  customerName: string
  customerPhone?: string | null
  vehicleRegistration?: string | null
  vehicleLabel?: string | null
  issuedAt?: string | null
  lines: ReceiptLine[]
  subtotal: number
  tax: number
  discount: number
  total: number
  paid: number
  balance: number
  paymentMethod?: string | null
  paymentRef?: string | null
  paymentPhone?: string | null
  tendered?: number | null
  change?: number | null
}

function money(v: number) {
  return Number(v || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function esc(value: string | number | null | undefined) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

function formatWhen(iso?: string | null) {
  if (!iso) return new Date().toLocaleString()
  try {
    return new Date(iso).toLocaleString()
  } catch {
    return iso
  }
}

export function buildReceiptHtml(payload: ReceiptPayload): string {
  const isPaid = payload.kind === 'receipt' || payload.balance <= 0
  const lineRows = payload.lines
    .map(
      (line) => `<tr>
        <td>
          <div>${esc(line.description)}</div>
          <div class="muted">${esc(line.line_type)} · ${esc(line.quantity)} × ${money(line.unit_price)}</div>
        </td>
        <td class="num">${money(line.line_total)}</td>
      </tr>`,
    )
    .join('')

  const paymentBits: string[] = []
  if (payload.paymentMethod) {
    paymentBits.push(`<div class="row"><span>Method</span><strong>${esc(payload.paymentMethod)}</strong></div>`)
  }
  if (payload.paid > 0) {
    paymentBits.push(`<div class="row"><span>Paid</span><strong>KES ${money(payload.paid)}</strong></div>`)
  }
  if (payload.paymentRef) {
    paymentBits.push(`<div class="row"><span>Ref</span><strong>${esc(payload.paymentRef)}</strong></div>`)
  }
  if (payload.paymentPhone) {
    paymentBits.push(`<div class="row"><span>Phone</span><strong>${esc(payload.paymentPhone)}</strong></div>`)
  }
  if (payload.tendered != null) {
    paymentBits.push(`<div class="row"><span>Tendered</span><strong>KES ${money(payload.tendered)}</strong></div>`)
  }
  if (payload.change != null && payload.change > 0) {
    paymentBits.push(`<div class="row"><span>Change</span><strong>KES ${money(payload.change)}</strong></div>`)
  }

  return `<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>${esc(isPaid ? 'Receipt' : 'Invoice')} ${esc(payload.docNumber)}</title>
  <style>
    @page { size: 80mm auto; margin: 4mm; }
    * { box-sizing: border-box; }
    body { margin: 0; color: #111; font-family: "Courier New", Courier, monospace; font-size: 12px; line-height: 1.35; background: #fff; }
    .ticket { width: 72mm; max-width: 100%; margin: 0 auto; padding: 4mm 2mm 8mm; }
    .brand { text-align: center; margin-bottom: 10px; }
    .brand h1 { margin: 0; font-size: 18px; letter-spacing: 0.08em; }
    .brand p { margin: 2px 0 0; font-size: 11px; }
    .muted { color: #444; }
    .row { display: flex; justify-content: space-between; gap: 8px; }
    .sep { border: 0; border-top: 1px dashed #222; margin: 8px 0; }
    .sep-thick { border-top-style: solid; }
    table { width: 100%; border-collapse: collapse; }
    th, td { padding: 3px 0; vertical-align: top; }
    th { font-size: 10px; text-transform: uppercase; text-align: left; }
    .num { text-align: right; white-space: nowrap; }
    .totals .grand { font-size: 14px; font-weight: 700; }
    .badge { display: inline-block; margin-top: 6px; padding: 2px 8px; border: 1px solid #111; font-weight: 700; letter-spacing: 0.08em; font-size: 11px; }
    .footer { margin-top: 12px; text-align: center; font-size: 11px; }
  </style>
</head>
<body>
  <div class="ticket">
    <div class="brand">
      <h1>AUTOBAY</h1>
      <p>Premium garage · Kenya</p>
      <p class="muted">${esc(formatWhen(payload.issuedAt))}</p>
      <div class="badge">${isPaid ? 'PAID RECEIPT' : 'INVOICE'}</div>
    </div>
    <div class="row"><span>Doc</span><strong>${esc(payload.docNumber || 'DRAFT')}</strong></div>
    <div class="row"><span>Job</span><strong>${esc(payload.jobCard)}</strong></div>
    <div class="row"><span>Customer</span><strong>${esc(payload.customerName)}</strong></div>
    ${payload.customerPhone ? `<div class="row"><span>Phone</span><strong>${esc(payload.customerPhone)}</strong></div>` : ''}
    <div class="row"><span>Vehicle</span><strong>${esc(payload.vehicleRegistration || '—')}</strong></div>
    ${payload.vehicleLabel ? `<div class="row"><span>Model</span><strong>${esc(payload.vehicleLabel)}</strong></div>` : ''}
    <hr class="sep" />
    <table>
      <thead><tr><th>Item</th><th class="num">KES</th></tr></thead>
      <tbody>${lineRows}</tbody>
    </table>
    <hr class="sep" />
    <table class="totals">
      <tr><td>Subtotal</td><td class="num">${money(payload.subtotal)}</td></tr>
      <tr><td>VAT</td><td class="num">${money(payload.tax)}</td></tr>
      <tr><td>Discount</td><td class="num">${money(payload.discount)}</td></tr>
      <tr><td class="grand">Total</td><td class="num grand">KES ${money(payload.total)}</td></tr>
      <tr><td>Paid</td><td class="num">KES ${money(payload.paid)}</td></tr>
      <tr><td>Balance</td><td class="num">KES ${money(payload.balance)}</td></tr>
    </table>
    ${paymentBits.length ? `<hr class="sep" /><div>${paymentBits.join('')}</div>` : ''}
    <hr class="sep sep-thick" />
    <div class="footer">
      <p>${isPaid ? 'Thank you for choosing AutoBay.' : 'Pay at reception / POS.'}</p>
      <p class="muted">Prices include applicable VAT where shown.</p>
    </div>
  </div>
</body>
</html>`
}

function pdfEscape(text: string) {
  return text.replace(/\\/g, '\\\\').replace(/\(/g, '\\(').replace(/\)/g, '\\)')
}

/** Minimal single-page text PDF (receipt-sized) — no extra deps. */
export function buildReceiptPdf(payload: ReceiptPayload): Blob {
  const isPaid = payload.kind === 'receipt' || payload.balance <= 0
  const rows: string[] = [
    'AUTOBAY',
    'Premium garage - Kenya',
    formatWhen(payload.issuedAt),
    isPaid ? '*** PAID RECEIPT ***' : '*** INVOICE ***',
    '',
    `Doc: ${payload.docNumber || 'DRAFT'}`,
    `Job: ${payload.jobCard}`,
    `Customer: ${payload.customerName}`,
  ]
  if (payload.customerPhone) rows.push(`Phone: ${payload.customerPhone}`)
  rows.push(`Vehicle: ${payload.vehicleRegistration || '—'}`)
  if (payload.vehicleLabel) rows.push(`Model: ${payload.vehicleLabel}`)
  rows.push('--------------------------------')
  for (const line of payload.lines) {
    rows.push(line.description.slice(0, 42))
    rows.push(`  ${line.quantity} x ${money(line.unit_price)} = ${money(line.line_total)}`)
  }
  rows.push('--------------------------------')
  rows.push(`Subtotal: ${money(payload.subtotal)}`)
  rows.push(`VAT: ${money(payload.tax)}`)
  rows.push(`Discount: ${money(payload.discount)}`)
  rows.push(`TOTAL: KES ${money(payload.total)}`)
  rows.push(`Paid: KES ${money(payload.paid)}`)
  rows.push(`Balance: KES ${money(payload.balance)}`)
  if (payload.paymentMethod) rows.push(`Method: ${payload.paymentMethod}`)
  if (payload.paymentRef) rows.push(`Ref: ${payload.paymentRef}`)
  if (payload.tendered != null) rows.push(`Tendered: KES ${money(payload.tendered)}`)
  if (payload.change != null && payload.change > 0) rows.push(`Change: KES ${money(payload.change)}`)
  rows.push('')
  rows.push(isPaid ? 'Thank you for choosing AutoBay.' : 'Pay at reception / POS.')

  const leading = 14
  const contentLines = rows
    .map((line, idx) => {
      const y = 820 - idx * leading
      return `BT /F1 10 Tf 36 ${y} Td (${pdfEscape(line)}) Tj ET`
    })
    .join('\n')

  const objects: string[] = []
  objects.push('1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj')
  objects.push('2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj')
  objects.push('3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>endobj')
  objects.push(`4 0 obj<< /Length ${contentLines.length} >>stream\n${contentLines}\nendstream endobj`)
  objects.push('5 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>endobj')

  let pdf = '%PDF-1.4\n'
  const offsets = [0]
  for (const obj of objects) {
    offsets.push(pdf.length)
    pdf += `${obj}\n`
  }
  const xrefStart = pdf.length
  pdf += `xref\n0 ${objects.length + 1}\n`
  pdf += '0000000000 65535 f \n'
  for (let i = 1; i < offsets.length; i += 1) {
    pdf += `${String(offsets[i]).padStart(10, '0')} 00000 n \n`
  }
  pdf += `trailer<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xrefStart}\n%%EOF`
  return new Blob([pdf], { type: 'application/pdf' })
}

function triggerDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  anchor.rel = 'noopener'
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1500)
}

export function downloadReceiptHtml(payload: ReceiptPayload) {
  const html = buildReceiptHtml(payload)
  const blob = new Blob([html], { type: 'text/html;charset=utf-8' })
  const base = `${payload.kind === 'receipt' ? 'receipt' : 'invoice'}-${payload.docNumber || 'draft'}`
  triggerDownload(blob, `${base}.html`)
}

export function downloadReceiptPdf(payload: ReceiptPayload) {
  const blob = buildReceiptPdf(payload)
  const base = `${payload.kind === 'receipt' ? 'receipt' : 'invoice'}-${payload.docNumber || 'draft'}`
  triggerDownload(blob, `${base}.pdf`)
}

export function printReceiptHtml(payload: ReceiptPayload) {
  const html = buildReceiptHtml(payload)
  const win = window.open('', '_blank', 'noopener,noreferrer,width=420,height=720')
  if (!win) return false
  win.document.write(
    html.replace(
      '</body>',
      `<script>window.onload=function(){setTimeout(function(){window.focus();window.print();},120);};<\/script></body>`,
    ),
  )
  win.document.close()
  return true
}
