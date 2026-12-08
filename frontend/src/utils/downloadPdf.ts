/** Minimal text PDF builder — no third-party dependency. */

function escapePdfText(value: string) {
  return value.replace(/\\/g, '\\\\').replace(/\(/g, '\\(').replace(/\)/g, '\\)')
}

function wrapLine(text: string, maxChars: number): string[] {
  const raw = text || ' '
  if (raw.length <= maxChars) return [raw]
  const out: string[] = []
  let rest = raw
  while (rest.length > maxChars) {
    let cut = rest.lastIndexOf(' ', maxChars)
    if (cut < 40) cut = maxChars
    out.push(rest.slice(0, cut))
    rest = rest.slice(cut).trimStart()
  }
  if (rest) out.push(rest)
  return out
}

function buildSimplePdf(title: string, lines: string[]): Uint8Array {
  const pageWidth = 612
  const pageHeight = 792
  const margin = 48
  const lineHeight = 14
  const maxChars = 92
  const encoder = new TextEncoder()

  const wrapped = lines.flatMap((line) => wrapLine(line, maxChars))
  const usable = pageHeight - margin * 2 - 36
  const perPage = Math.max(1, Math.floor(usable / lineHeight))
  const pages: string[][] = []
  for (let i = 0; i < wrapped.length; i += perPage) {
    pages.push(wrapped.slice(i, i + perPage))
  }
  if (!pages.length) pages.push(['(empty report)'])

  const fontObjNum = 3 + pages.length * 2
  const objects: string[] = []
  objects.push('<< /Type /Catalog /Pages 2 0 R >>')
  objects.push(
    `<< /Type /Pages /Kids [${pages.map((_, i) => `${3 + i * 2} 0 R`).join(' ')}] /Count ${pages.length} >>`,
  )

  pages.forEach((pageLines, pageIndex) => {
    const pageObj = 3 + pageIndex * 2
    const contentObj = pageObj + 1
    objects.push(
      `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${pageWidth} ${pageHeight}] /Contents ${contentObj} 0 R /Resources << /Font << /F1 ${fontObjNum} 0 R >> >> >> >>`,
    )

    const ops = [
      'BT',
      '/F1 14 Tf',
      `1 0 0 1 ${margin} ${pageHeight - margin} Tm`,
      `(${escapePdfText(title)}) Tj`,
      '0 -20 Td',
      '/F1 10 Tf',
    ]
    for (const line of pageLines) {
      ops.push(`(${escapePdfText(line)}) Tj`)
      ops.push(`0 -${lineHeight} Td`)
    }
    ops.push('ET')
    const stream = ops.join('\n')
    objects.push(`<< /Length ${encoder.encode(stream).length} >>\nstream\n${stream}\nendstream`)
  })

  objects.push('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')

  let pdf = '%PDF-1.4\n'
  const offsets: number[] = [0]
  for (let i = 0; i < objects.length; i++) {
    offsets.push(encoder.encode(pdf).length)
    pdf += `${i + 1} 0 obj\n${objects[i]}\nendobj\n`
  }
  const xrefStart = encoder.encode(pdf).length
  pdf += `xref\n0 ${objects.length + 1}\n`
  pdf += '0000000000 65535 f \n'
  for (let i = 1; i <= objects.length; i++) {
    pdf += `${String(offsets[i]).padStart(10, '0')} 00000 n \n`
  }
  pdf += `trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\n`
  pdf += `startxref\n${xrefStart}\n%%EOF`
  return encoder.encode(pdf)
}

export function downloadTextPdf(filename: string, title: string, lines: string[]) {
  const bytes = buildSimplePdf(title, lines)
  const copy = Uint8Array.from(bytes)
  const blob = new Blob([copy], { type: 'application/pdf' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename.endsWith('.pdf') ? filename : `${filename}.pdf`
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}
