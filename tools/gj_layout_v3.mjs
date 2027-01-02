// Read the production .gj parser without copying it or inferring order from pixel boxes.
// stdin contains the requested page numbers, stdout emits one frozen source projection per line.
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { once } from 'node:events'

const root = resolve(process.argv[2])
const load = file => import(pathToFileURL(resolve(root, file)).href)
const { readAnnotations } = await load('tools/dataset/annotation_source.mjs')
const { exportLayout } = await load('tools/dataset/export_ocr_layout.mjs')
const { planLayoutBand } = await load('apps/guji-preview-grid/src/ir/layout3.ts')
const manifest = resolve(root, 'datasets/kangxi-gold/manifest.json')

function project(record, config) {
  const { source, page } = record
  const p = exportLayout(source, page, config, record)
  const slots = new Map([...p.glyphs, ...p.gaps].map(g => [g.id, g]))
  for (const seam of p.seams ?? []) {
    const [begin, end] = seam.source_range_utf16
    const prefix = seam.start_row == null ? '' : seam.start_row + ':'
    if (source.slice(begin, end) !== '|' + prefix + seam.text + '$')
      throw Error('Seam source range mismatch on page ' + page)
  }
  const columns = [], groups = []
  for (const band of p.ir.pages[0].bands) {
    const sequence = []
    function add(id) {
      const cell = slots.get(id)
      if (!cell || cell.band_id !== band.id) throw Error('Unknown or repeated source slot ' + id)
      slots.delete(id)
      sequence.push([cell.text ? id : 'cell-' + id, cell.text ?? null, cell.grid_bbox, cell.composition ?? null])
    }
    for (const segment of planLayoutBand(band, p.ir.meta.profile, p.config).segments) {
      if (segment.kind === 'glyph') add(segment.elId + '-g0')
      if (segment.kind !== 'parallel') continue
      const ids = []
      for (const run of segment.runs) {
        const id = run.lineId + '-run-' + run.cpStart
        run.cells.forEach((_, index) => add(id + '-g' + index))
        if (run.cells.some(text => text.trim())) ids.push(id)
      }
      if (ids.length > 1) groups.push(ids)
    }
    columns.push(sequence)
  }
  if (slots.size) throw Error('Missing source slots on page ' + page)
  return {
    page, sha256: p.source_sha256, transcription: p.transcription, columns, groups,
    design: p.design, rhyme: p.rhyme, rules: p.inner_rules, seams: p.seams ?? [],
  }
}

const pages = JSON.parse(readFileSync(0, 'utf8'))
for (let i = 0; i < pages.length; i += 96) {
  const numbers = pages.slice(i, i + 96)
  const { records, config, assertUnchanged } = readAnnotations(manifest, numbers)
  if (records.length !== numbers.length) throw Error('Missing or ignored .gj in requested pages')
  for (const record of records) {
    const line = JSON.stringify(project(record, config)) + '\n'
    if (!process.stdout.write(line)) await once(process.stdout, 'drain')
  }
  assertUnchanged()
}
