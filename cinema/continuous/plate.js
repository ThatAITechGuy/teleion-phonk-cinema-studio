// Authentic embossed Japanese (JIS 330x165mm) & US/Motorsport license plate generator.
// Produces crisp unstretched vector glyphs, Sobel tangent-space embossed normal maps,
// roughness/metalness maps, anisotropic mipmapping, and 3D bezel/bolt/seal housing.
import * as THREE from 'three'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'

const W = 1024
const H = 512

// Authentic geometric JIS / DIN-style license plate digit strokes (normalized 0..1 box).
// Drawn with rounded caps/joins and uniform stroke weight — zero ugly canvas scaling!
const GLYPHS = {
  '0': [['rr', 0.14, 0.08, 0.72, 0.84, 0.24]],
  '1': [['p', 0.28, 0.22, 0.54, 0.08, 0.54, 0.92], ['p', 0.26, 0.92, 0.80, 0.92]],
  '2': [['p', 0.16, 0.26, 0.24, 0.12, 0.50, 0.08, 0.76, 0.12, 0.86, 0.26, 0.82, 0.44, 0.16, 0.90, 0.86, 0.90]],
  '3': [['p', 0.16, 0.16, 0.36, 0.08, 0.68, 0.08, 0.84, 0.20, 0.84, 0.36, 0.68, 0.47, 0.42, 0.48],
        ['p', 0.68, 0.48, 0.86, 0.59, 0.86, 0.78, 0.70, 0.92, 0.34, 0.92, 0.14, 0.82]],
  '4': [['p', 0.68, 0.92, 0.68, 0.08, 0.14, 0.64, 0.88, 0.64]],
  '5': [['p', 0.82, 0.08, 0.22, 0.08, 0.18, 0.45, 0.62, 0.42, 0.84, 0.54, 0.86, 0.76, 0.70, 0.92, 0.30, 0.92, 0.14, 0.82]],
  '6': [['p', 0.76, 0.12, 0.48, 0.08, 0.22, 0.20, 0.14, 0.48, 0.14, 0.76, 0.30, 0.92, 0.68, 0.92, 0.86, 0.76, 0.86, 0.56, 0.68, 0.44, 0.28, 0.44, 0.15, 0.54]],
  '7': [['p', 0.14, 0.10, 0.86, 0.10, 0.42, 0.92]],
  '8': [['rr', 0.18, 0.08, 0.64, 0.38, 0.18], ['rr', 0.14, 0.47, 0.72, 0.45, 0.20]],
  '9': [['p', 0.24, 0.88, 0.54, 0.92, 0.78, 0.80, 0.86, 0.52, 0.86, 0.24, 0.70, 0.08, 0.32, 0.08, 0.14, 0.24, 0.14, 0.42, 0.32, 0.54, 0.72, 0.54, 0.85, 0.44]],
  '-': [['p', 0.18, 0.50, 0.82, 0.50]],
  '·': [['dot', 0.50, 0.50, 0.11]],
  'A': [['p', 0.12, 0.92, 0.48, 0.08, 0.52, 0.08, 0.88, 0.92], ['p', 0.26, 0.62, 0.74, 0.62]],
  'B': [['p', 0.18, 0.92, 0.18, 0.08, 0.66, 0.08, 0.82, 0.18, 0.82, 0.36, 0.66, 0.47, 0.18, 0.47],
        ['p', 0.66, 0.47, 0.86, 0.58, 0.86, 0.80, 0.68, 0.92, 0.18, 0.92]],
  'C': [['p', 0.84, 0.22, 0.68, 0.08, 0.34, 0.08, 0.16, 0.24, 0.16, 0.76, 0.34, 0.92, 0.68, 0.92, 0.84, 0.78]],
  'D': [['p', 0.18, 0.92, 0.18, 0.08, 0.62, 0.08, 0.84, 0.24, 0.84, 0.76, 0.62, 0.92, 0.18, 0.92]],
  'E': [['p', 0.82, 0.08, 0.18, 0.08, 0.18, 0.92, 0.82, 0.92], ['p', 0.18, 0.48, 0.70, 0.48]],
  'F': [['p', 0.82, 0.08, 0.18, 0.08, 0.18, 0.92], ['p', 0.18, 0.48, 0.70, 0.48]],
  'G': [['p', 0.84, 0.22, 0.68, 0.08, 0.34, 0.08, 0.16, 0.24, 0.16, 0.76, 0.34, 0.92, 0.70, 0.92, 0.84, 0.76, 0.84, 0.52, 0.54, 0.52]],
  'H': [['p', 0.18, 0.08, 0.18, 0.92], ['p', 0.82, 0.08, 0.82, 0.92], ['p', 0.18, 0.48, 0.82, 0.48]],
  'I': [['p', 0.50, 0.08, 0.50, 0.92], ['p', 0.28, 0.08, 0.72, 0.08], ['p', 0.28, 0.92, 0.72, 0.92]],
  'J': [['p', 0.76, 0.08, 0.76, 0.74, 0.60, 0.92, 0.30, 0.92, 0.16, 0.78]],
  'K': [['p', 0.18, 0.08, 0.18, 0.92], ['p', 0.82, 0.08, 0.20, 0.52, 0.84, 0.92]],
  'L': [['p', 0.18, 0.08, 0.18, 0.92, 0.82, 0.92]],
  'M': [['p', 0.14, 0.92, 0.14, 0.08, 0.50, 0.58, 0.86, 0.08, 0.86, 0.92]],
  'N': [['p', 0.18, 0.92, 0.18, 0.08, 0.82, 0.92, 0.82, 0.08]],
  'O': [['rr', 0.14, 0.08, 0.72, 0.84, 0.24]],
  'P': [['p', 0.18, 0.92, 0.18, 0.08, 0.68, 0.08, 0.84, 0.20, 0.84, 0.42, 0.68, 0.54, 0.18, 0.54]],
  'Q': [['rr', 0.14, 0.08, 0.72, 0.84, 0.24], ['p', 0.56, 0.68, 0.88, 0.94]],
  'R': [['p', 0.18, 0.92, 0.18, 0.08, 0.68, 0.08, 0.84, 0.20, 0.84, 0.40, 0.68, 0.52, 0.18, 0.52], ['p', 0.54, 0.52, 0.84, 0.92]],
  'S': [['p', 0.82, 0.18, 0.66, 0.08, 0.32, 0.08, 0.16, 0.20, 0.16, 0.36, 0.32, 0.46, 0.68, 0.52, 0.84, 0.64, 0.84, 0.80, 0.68, 0.92, 0.30, 0.92, 0.14, 0.80]],
  'T': [['p', 0.12, 0.08, 0.88, 0.08], ['p', 0.50, 0.08, 0.50, 0.92]],
  'U': [['p', 0.16, 0.08, 0.16, 0.74, 0.34, 0.92, 0.66, 0.92, 0.84, 0.74, 0.84, 0.08]],
  'V': [['p', 0.14, 0.08, 0.50, 0.92, 0.86, 0.08]],
  'W': [['p', 0.10, 0.08, 0.28, 0.92, 0.50, 0.36, 0.72, 0.92, 0.90, 0.08]],
  'X': [['p', 0.16, 0.08, 0.84, 0.92], ['p', 0.84, 0.08, 0.16, 0.92]],
  'Y': [['p', 0.14, 0.08, 0.50, 0.50, 0.86, 0.08], ['p', 0.50, 0.50, 0.50, 0.92]],
  'Z': [['p', 0.16, 0.08, 0.84, 0.08, 0.16, 0.92, 0.84, 0.92]],
}

function roundRectPath(ctx, x, y, w, h, r) {
  const rr = Math.min(r, w * 0.5, h * 0.5)
  ctx.beginPath()
  ctx.moveTo(x + rr, y)
  ctx.lineTo(x + w - rr, y)
  ctx.quadraticCurveTo(x + w, y, x + w, y + rr)
  ctx.lineTo(x + w, y + h - rr)
  ctx.quadraticCurveTo(x + w, y + h, x + w - rr, y + h)
  ctx.lineTo(x + rr, y + h)
  ctx.quadraticCurveTo(x, y + h, x, y + h - rr)
  ctx.lineTo(x, y + rr)
  ctx.quadraticCurveTo(x, y, x + rr, y)
  ctx.closePath()
}

function drawGlyph(ctx, ch, x, y, gw, gh, strokeW) {
  const spec = GLYPHS[ch]
  if (!spec) return
  ctx.lineWidth = strokeW
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
  for (const cmd of spec) {
    if (cmd[0] === 'rr') {
      const [, rx, ry, rw, rh, rad] = cmd
      roundRectPath(ctx, x + rx * gw, y + ry * gh, rw * gw, rh * gh, rad * Math.min(gw, gh))
      ctx.stroke()
    } else if (cmd[0] === 'dot') {
      const [, cx, cy, cr] = cmd
      ctx.beginPath()
      ctx.arc(x + cx * gw, y + cy * gh, cr * gw, 0, Math.PI * 2)
      ctx.fill()
    } else if (cmd[0] === 'p') {
      ctx.beginPath()
      ctx.moveTo(x + cmd[1] * gw, y + cmd[2] * gh)
      for (let i = 3; i < cmd.length; i += 2) {
        ctx.lineTo(x + cmd[i] * gw, y + cmd[i + 1] * gh)
      }
      ctx.stroke()
    }
  }
}

function drawGlyphString(ctx, str, cx, y, gw, gh, gap, strokeW, color) {
  const chars = [...str]
  const widths = chars.map(c => (c === '-' ? gw * 0.48 : c === ' ' ? gw * 0.42 : gw))
  const totalW = widths.reduce((a, b) => a + b, 0) + gap * Math.max(0, chars.length - 1)
  let x = cx - totalW * 0.5
  ctx.strokeStyle = color
  ctx.fillStyle = color
  for (let i = 0; i < chars.length; i++) {
    const c = chars[i]
    const w = widths[i]
    if (c !== ' ') drawGlyph(ctx, c, x, y, w, gh, strokeW)
    x += w + gap
  }
}

function buildNormalAndRoughness(heightCanvas, inkMaskCanvas, opts) {
  const hCtx = heightCanvas.getContext('2d')
  const iCtx = inkMaskCanvas.getContext('2d')
  const hImg = hCtx.getImageData(0, 0, W, H).data
  const iImg = iCtx.getImageData(0, 0, W, H).data

  // Smooth heightfield slightly for realistic rounded aluminum die-stamping bevels
  const hFloat = new Float32Array(W * H)
  for (let i = 0; i < W * H; i++) hFloat[i] = hImg[i * 4] / 255
  const smooth = new Float32Array(W * H)
  for (let y = 1; y < H - 1; y++) {
    const row = y * W
    for (let x = 1; x < W - 1; x++) {
      const idx = row + x
      smooth[idx] = (
        hFloat[idx] * 4 +
        hFloat[idx - 1] + hFloat[idx + 1] + hFloat[idx - W] + hFloat[idx + W] * 1 +
        0.5 * (hFloat[idx - W - 1] + hFloat[idx - W + 1] + hFloat[idx + W - 1] + hFloat[idx + W + 1])
      ) / 10
    }
  }

  const nCanvas = document.createElement('canvas')
  nCanvas.width = W; nCanvas.height = H
  const nCtx = nCanvas.getContext('2d')
  const nData = nCtx.createImageData(W, H)

  const rCanvas = document.createElement('canvas')
  rCanvas.width = W; rCanvas.height = H
  const rCtx = rCanvas.getContext('2d')
  const rData = rCtx.createImageData(W, H)

  const mCanvas = document.createElement('canvas')
  mCanvas.width = W; mCanvas.height = H
  const mCtx = mCanvas.getContext('2d')
  const mData = mCtx.createImageData(W, H)

  const strength = opts.embossStrength ?? 6.2
  const baseRough = opts.baseRoughness ?? 0.34
  const inkRough = opts.inkRoughness ?? 0.21

  for (let y = 0; y < H; y++) {
    const ym = Math.max(0, y - 1) * W
    const y0 = y * W
    const yp = Math.min(H - 1, y + 1) * W
    for (let x = 0; x < W; x++) {
      const xm = Math.max(0, x - 1)
      const xp = Math.min(W - 1, x + 1)
      // 3x3 Sobel gradient
      const tl = smooth[ym + xm], t = smooth[ym + x], tr = smooth[ym + xp]
      const l = smooth[y0 + xm], r = smooth[y0 + xp]
      const bl = smooth[yp + xm], b = smooth[yp + x], br = smooth[yp + xp]
      const dx = (tr + 2 * r + br) - (tl + 2 * l + bl)
      const dy = (bl + 2 * b + br) - (tl + 2 * t + tr)

      let nx = -dx * strength
      let ny = dy * strength
      let nz = 1.0
      const inv = 1 / Math.hypot(nx, ny, nz)
      nx *= inv; ny *= inv; nz *= inv

      const p = (y0 + x) * 4
      nData.data[p] = Math.round((nx * 0.5 + 0.5) * 255)
      nData.data[p + 1] = Math.round((ny * 0.5 + 0.5) * 255)
      nData.data[p + 2] = Math.round((nz * 0.5 + 0.5) * 255)
      nData.data[p + 3] = 255

      const ink = iImg[p] / 255
      const edgeRim = smooth[y0 + x] > 0.72 && ink < 0.1 ? 1 : 0
      const micro = (((x * 1664525 + y * 1013904223) >>> 24) / 255 - 0.5) * 0.03
      const rough = Math.max(0.08, Math.min(0.95, baseRough * (1 - ink) + inkRough * ink - edgeRim * 0.06 + micro))
      const rByte = Math.round(rough * 255)
      rData.data[p] = rData.data[p + 1] = rData.data[p + 2] = rByte
      rData.data[p + 3] = 255

      const metal = edgeRim ? 0.65 : (1 - ink) * 0.24 + ink * 0.06
      const mByte = Math.round(metal * 255)
      mData.data[p] = mData.data[p + 1] = mData.data[p + 2] = mByte
      mData.data[p + 3] = 255
    }
  }
  nCtx.putImageData(nData, 0, 0)
  rCtx.putImageData(rData, 0, 0)
  mCtx.putImageData(mData, 0, 0)
  return { nCanvas, rCanvas, mCanvas }
}

function drawMicroSheeting(ctx, tintA, tintB) {
  const grad = ctx.createLinearGradient(0, 0, 0, H)
  grad.addColorStop(0, tintA)
  grad.addColorStop(0.55, tintB)
  grad.addColorStop(1, tintA)
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, W, H)

  // Subtle retroreflective aluminum bead texture (micro-prism grain)
  ctx.save()
  ctx.globalAlpha = 0.032
  for (let y = 0; y < H; y += 6) {
    ctx.fillStyle = (y % 12 === 0) ? '#ffffff' : '#6f777a'
    ctx.fillRect(0, y, W, 2)
  }
  ctx.restore()

  // Soft edge ambient occlusion under the raised bezel frame
  const edge = ctx.createRadialGradient(W * 0.5, H * 0.5, H * 0.34, W * 0.5, H * 0.5, W * 0.62)
  edge.addColorStop(0, 'rgba(0,0,0,0)')
  edge.addColorStop(0.82, 'rgba(0,0,0,0.03)')
  edge.addColorStop(1, 'rgba(15,20,22,0.16)')
  ctx.fillStyle = edge
  ctx.fillRect(0, 0, W, H)
}

function drawPlateMaps(config) {
  const style = config.style || 'jp'
  const cCanvas = document.createElement('canvas')
  cCanvas.width = W; cCanvas.height = H
  const c = cCanvas.getContext('2d')

  const hCanvas = document.createElement('canvas')
  hCanvas.width = W; hCanvas.height = H
  const h = hCanvas.getContext('2d')
  h.fillStyle = '#555555'
  h.fillRect(0, 0, W, H)

  const iCanvas = document.createElement('canvas')
  iCanvas.width = W; iCanvas.height = H
  const ink = iCanvas.getContext('2d')
  ink.fillStyle = '#000000'
  ink.fillRect(0, 0, W, H)

  // Stamped outer raised border bead on all plates
  const drawBorder = (strokeCol, lineW = 14, inset = 18) => {
    roundRectPath(c, inset, inset, W - inset * 2, H - inset * 2, 26)
    c.strokeStyle = strokeCol
    c.lineWidth = lineW
    c.stroke()
    roundRectPath(c, inset + 4, inset + 4, W - (inset + 4) * 2, H - (inset + 4) * 2, 22)
    c.strokeStyle = 'rgba(255,255,255,0.45)'
    c.lineWidth = 3
    c.stroke()

    roundRectPath(h, inset, inset, W - inset * 2, H - inset * 2, 26)
    h.strokeStyle = '#ececec'
    h.lineWidth = lineW + 6
    h.stroke()
  }

  // Mounting bolt recesses (2 top holes for JP, 4 corners for US/Touring)
  const drawBoltHole = (bx, by, radius = 19, sealed = false) => {
    // Embossed flat boss around bolt
    h.beginPath(); h.arc(bx, by, radius + 12, 0, Math.PI * 2); h.fillStyle = '#383838'; h.fill()
    c.beginPath(); c.arc(bx, by, radius + 5, 0, Math.PI * 2); c.fillStyle = 'rgba(20,25,28,0.28)'; c.fill()
    if (sealed) {
      // Japanese prefecture aluminum seal (封印)
      const sg = c.createRadialGradient(bx - 6, by - 7, 2, bx, by, radius + 8)
      sg.addColorStop(0, '#eef3f5'); sg.addColorStop(0.55, '#aeb8bc'); sg.addColorStop(1, '#586266')
      c.beginPath(); c.arc(bx, by, radius + 7, 0, Math.PI * 2); c.fillStyle = sg; c.fill()
      c.strokeStyle = '#3d4548'; c.lineWidth = 2.5; c.stroke()
      c.fillStyle = 'rgba(40,48,52,0.72)'; c.textAlign = 'center'; c.textBaseline = 'middle'
      c.font = '600 22px "Hiragino Sans","Hiragino Kaku Gothic ProN",sans-serif'
      c.fillText('東', bx, by + 1)
      h.beginPath(); h.arc(bx, by, radius + 7, 0, Math.PI * 2); h.fillStyle = '#ffffff'; h.fill()
    } else {
      const bg = c.createRadialGradient(bx - 4, by - 4, 1, bx, by, radius)
      bg.addColorStop(0, '#eef2f3'); bg.addColorStop(0.65, '#9ea7aa'); bg.addColorStop(1, '#555d60')
      c.beginPath(); c.arc(bx, by, radius, 0, Math.PI * 2); c.fillStyle = bg; c.fill()
      c.strokeStyle = '#40484c'; c.lineWidth = 2.2; c.stroke()
      // Phillips/Hex slot
      c.strokeStyle = '#3e464a'; c.lineWidth = 3.2
      c.beginPath(); c.moveTo(bx - 8, by); c.lineTo(bx + 8, by); c.moveTo(bx, by - 8); c.lineTo(bx, by + 8); c.stroke()
      h.beginPath(); h.arc(bx, by, radius, 0, Math.PI * 2); h.fillStyle = '#dadada'; h.fill()
    }
  }

  if (style === 'jp') {
    const bgTop = config.bgTop || '#e5e8df'
    const bgBot = config.bgBot || '#d5d9ce'
    const enamel = config.enamel || '#083b21' // Deep authentic JIS dark green enamel
    drawMicroSheeting(c, bgTop, bgBot)
    drawBorder('#aeb6ac', 12, 16)

    const prefecture = config.prefecture || '品川'
    const klass = config.klass || '361'
    const kana = config.kana || 'せ'
    const number = config.number || '27-86'

    // Top row: Prefecture kanji + 3-digit class — crisp unstretched Japanese Gothic
    c.save()
    const jpFont = '800 96px "Hiragino Kaku Gothic StdN","Hiragino Sans","YuGothic",sans-serif'
    const clsFont = '700 104px "DIN Alternate","Avenir Next Condensed","Hiragino Sans",sans-serif'
    for (const [ctx, col, blur, dy] of [[c, 'rgba(0,0,0,0.22)', 4, 3], [c, enamel, 0, 0], [h, '#f5f5f5', 4, 0], [ink, '#ffffff', 0, 0]]) {
      ctx.save()
      ctx.font = jpFont
      ctx.textAlign = 'right'
      ctx.textBaseline = 'alphabetic'
      ctx.fillStyle = col
      if (blur) { ctx.shadowColor = col; ctx.shadowBlur = blur }
      ctx.fillText(prefecture, 512, 146 + dy)
      ctx.font = clsFont
      ctx.textAlign = 'left'
      ctx.fillText(klass, 542, 146 + dy)
      ctx.restore()
    }

    // Left-middle Hiragana character ('せ')
    const kanaFont = '800 112px "Hiragino Kaku Gothic StdN","Hiragino Sans","YuGothic",sans-serif'
    for (const [ctx, col, blur, dy] of [[c, 'rgba(0,0,0,0.22)', 4, 3], [c, enamel, 0, 0], [h, '#f5f5f5', 4, 0], [ink, '#ffffff', 0, 0]]) {
      ctx.save()
      ctx.font = kanaFont
      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillStyle = col
      if (blur) { ctx.shadowColor = col; ctx.shadowBlur = blur }
      ctx.fillText(kana, 134, 330 + dy)
      ctx.restore()
    }

    // Main 4-digit registration ('27-86') — solid unstretched bold JIS/DIN proportions, zero scale() distortion!
    const numFont = '700 288px "DIN Alternate","Arial Rounded MT Bold","Avenir Next",sans-serif'
    for (const [ctx, col, blur, dy] of [[c, 'rgba(0,0,0,0.26)', 6, 4], [c, enamel, 0, 0], [h, '#ffffff', 5, 0], [ink, '#ffffff', 0, 0]]) {
      ctx.save()
      ctx.font = numFont
      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillStyle = col
      if (blur) { ctx.shadowColor = col; ctx.shadowBlur = blur }
      ctx.fillText(number, 566, 332 + dy)
      ctx.restore()
    }

    // Bolts: Left bolt has authentic prefecture seal (封印), right bolt is exposed hex/phillips
    drawBoltHole(182, 92, 20, true)
    drawBoltHole(842, 92, 18, false)
    c.restore()
  } else {
    // US / Motorsport / Touring customizable plate (California Black/Gold, Racing White/Navy, or Touring)
    const theme = config.theme || 'us-cali'
    const presets = {
      'us-cali': { bgTop: '#f5f6f1', bgBot: '#e7e9e1', headerCol: '#b81d24', textCol: '#132752', borderCol: '#183063', subCol: '#4a5568', tagA: '#1d4ed8', tagB: '#dc2626' },
      'us-black': { bgTop: '#16181d', bgBot: '#0f1115', headerCol: '#eab308', textCol: '#f5c518', borderCol: '#d4a017', subCol: '#9ca3af', tagA: '#1d4ed8', tagB: '#b91c1c' },
      'touring': { bgTop: '#eef0ea', bgBot: '#dfe3da', headerCol: '#b51226', textCol: '#10242c', borderCol: '#20323a', subCol: '#4b5563', tagA: '#b51226', tagB: '#10242c' },
      'race': { bgTop: '#f8fafc', bgBot: '#e2e8f0', headerCol: '#dc2626', textCol: '#0f172a', borderCol: '#dc2626', subCol: '#475569', tagA: '#0f172a', tagB: '#dc2626' },
    }
    const pal = presets[theme] || presets['us-cali']
    drawMicroSheeting(c, pal.bgTop, pal.bgBot)

    // Subtle top racing/state header bar accent
    if (theme === 'touring' || theme === 'race') {
      c.fillStyle = pal.headerCol
      c.fillRect(22, 22, W - 44, 18)
      c.fillStyle = pal.borderCol
      c.fillRect(22, H - 38, W - 44, 16)
    }

    drawBorder(pal.borderCol, 13, 18)

    const region = config.region || (theme === 'touring' ? 'TOURING  •  CLASS 09' : 'CALIFORNIA')
    const number = config.number || (theme === 'touring' ? '09-01' : '7NRL286')
    const footer = config.footer || (theme === 'touring' ? 'NIGHT RELAY MOTORSPORT' : 'DMV • NIGHT RELAY')

    // Top state/series lettering (crisp geometric sans, zero distortion)
    const headerFont = theme === 'us-cali'
      ? 'italic 800 72px "Georgia","Times New Roman",serif'
      : '800 54px "Helvetica Neue","Avenir Next",system-ui,sans-serif'
    for (const [ctx, col, blur] of [[c, pal.headerCol, 0], [h, '#d8d8d8', 3], [ink, '#ffffff', 0]]) {
      ctx.save()
      ctx.font = headerFont
      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillStyle = col
      if (blur) { ctx.shadowColor = col; ctx.shadowBlur = blur }
      ctx.fillText(region, W * 0.5, 96)
      ctx.restore()
    }

    // Main stamped registration glyphs — dynamic sizing so 5..7 chars always fit cleanly without stretching!
    const len = number.replace(/\s+/g, '').length
    const gw = len <= 5 ? 128 : len === 6 ? 114 : 98
    const gap = len <= 5 ? 28 : len === 6 ? 22 : 18
    const strokeW = len <= 5 ? 28 : 24
    drawGlyphString(c, number, W * 0.5, 164, gw, 232, gap, strokeW, pal.textCol)
    drawGlyphString(h, number, W * 0.5, 164, gw, 232, gap, strokeW + 6, '#ffffff')
    drawGlyphString(ink, number, W * 0.5, 164, gw, 232, gap, strokeW, '#ffffff')

    // Footer tagline
    c.save()
    c.font = '700 32px "Helvetica Neue","Avenir Next",sans-serif'
    c.textAlign = 'center'
    c.textBaseline = 'middle'
    c.fillStyle = pal.subCol
    c.fillText(footer, W * 0.5, 444)
    c.restore()

    // Registration stickers (month/year) in upper corners for authentic US realism
    if (theme.startsWith('us')) {
      roundRectPath(c, 52, 54, 102, 56, 7)
      c.fillStyle = pal.tagA; c.fill()
      c.fillStyle = '#ffffff'; c.font = '800 32px "Helvetica Neue",sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'
      c.fillText('DEC', 103, 83)

      roundRectPath(c, W - 154, 54, 102, 56, 7)
      c.fillStyle = pal.tagB; c.fill()
      c.fillStyle = '#ffffff'; c.font = '800 34px "Helvetica Neue",sans-serif'
      c.fillText('26', W - 103, 83)
    }

    // Four US mounting bolts
    for (const [bx, by] of [[248, 66], [W - 248, 66], [248, H - 66], [W - 248, H - 66]]) {
      drawBoltHole(bx, by, 15, false)
    }
  }

  const { nCanvas, rCanvas, mCanvas } = buildNormalAndRoughness(hCanvas, iCanvas, config)

  const makeTex = (canvas, isSRGB) => {
    const t = new THREE.CanvasTexture(canvas)
    t.colorSpace = isSRGB ? THREE.SRGBColorSpace : THREE.NoColorSpace
    t.generateMipmaps = true
    t.minFilter = THREE.LinearMipmapLinearFilter
    t.magFilter = THREE.LinearFilter
    t.anisotropy = 16
    t.needsUpdate = true
    return t
  }

  return {
    map: makeTex(cCanvas, true),
    normalMap: makeTex(nCanvas, false),
    roughnessMap: makeTex(rCanvas, false),
    metalnessMap: makeTex(mCanvas, false),
    albedoCanvas: cCanvas,
  }
}

/**
 * Create a realistic 3D embossed license plate assembly with reflective aluminum backing,
 * recessed dark anodized bezel frame, 3D bolts / JP prefecture seal, and subtle LED accent.
 */
export function createLicensePlate(config = {}) {
  const style = config.style || 'jp'
  const plateW = config.width ?? (style === 'jp' ? 0.330 : 0.305)
  const plateH = config.height ?? (style === 'jp' ? 0.165 : 0.152)
  const maps = drawPlateMaps(config)

  const group = new THREE.Group()
  group.name = 'LicensePlateAssembly'

  // Dark anodized brushed aluminum housing frame
  const housingMat = new THREE.MeshStandardMaterial({
    color: config.frameColor ?? 0x16191e,
    metalness: 0.62,
    roughness: 0.34,
    envMapIntensity: 1.15,
  })
  const backPad = new THREE.Mesh(
    new RoundedBoxGeometry(plateW + 0.022, plateH + 0.022, 0.014, 3, 0.005),
    housingMat
  )
  group.add(backPad)

  // Raised perimeter bezel lips (creates genuine physical recess depth around the plate)
  const bezelT = 0.0085
  const bezelD = 0.007
  const topLip = new THREE.Mesh(new RoundedBoxGeometry(plateW + 0.022, bezelT, bezelD, 2, 0.002), housingMat)
  topLip.position.set(0, plateH * 0.5 + bezelT * 0.42, 0.0082)
  const botLip = topLip.clone()
  botLip.position.y = -(plateH * 0.5 + bezelT * 0.42)
  const leftLip = new THREE.Mesh(new RoundedBoxGeometry(bezelT, plateH + 0.018, bezelD, 2, 0.002), housingMat)
  leftLip.position.set(-(plateW * 0.5 + bezelT * 0.42), 0, 0.0082)
  const rightLip = leftLip.clone()
  rightLip.position.x = plateW * 0.5 + bezelT * 0.42
  group.add(topLip, botLip, leftLip, rightLip)

  // Embossed stamped aluminum face with clearcoat retroreflective response
  const plateMat = new THREE.MeshPhysicalMaterial({
    color: 0xffffff,
    map: maps.map,
    normalMap: maps.normalMap,
    normalScale: new THREE.Vector2(1.35, 1.35),
    roughnessMap: maps.roughnessMap,
    roughness: 1.0,
    metalnessMap: maps.metalnessMap,
    metalness: 1.0,
    clearcoat: 0.36,
    clearcoatRoughness: 0.28,
    emissive: new THREE.Color(config.emissiveColor ?? 0x444742),
    emissiveMap: maps.map,
    emissiveIntensity: config.emissiveIntensity ?? 0.10,
    envMapIntensity: 0.95,
  })

  const surface = new THREE.Mesh(new THREE.PlaneGeometry(plateW, plateH), plateMat)
  surface.position.z = 0.0076
  group.add(surface)

  // 3D mounting bolts + Japanese aluminum tamper seal (封印)
  const chromeMat = new THREE.MeshStandardMaterial({ color: 0xd0d8dc, metalness: 0.9, roughness: 0.22 })
  const boltGeo = new THREE.CylinderGeometry(0.0052, 0.0058, 0.0038, 16)
  boltGeo.rotateX(Math.PI * 0.5)
  if (style === 'jp') {
    const sealGeo = new THREE.CylinderGeometry(0.0072, 0.0082, 0.0055, 20)
    sealGeo.rotateX(Math.PI * 0.5)
    const seal = new THREE.Mesh(sealGeo, chromeMat)
    seal.position.set(-plateW * (0.5 - 182 / W), plateH * (0.5 - 92 / H), 0.0096)
    const boltR = new THREE.Mesh(boltGeo, chromeMat)
    boltR.position.set(plateW * (842 / W - 0.5), plateH * (0.5 - 92 / H), 0.0088)
    group.add(seal, boltR)
  } else {
    for (const sx of [-1, 1]) {
      for (const sy of [-1, 1]) {
        const bolt = new THREE.Mesh(boltGeo, chromeMat)
        bolt.position.set(sx * plateW * (0.5 - 248 / W), sy * plateH * (0.5 - 66 / H), 0.0088)
        group.add(bolt)
      }
    }
  }

  // Twin recessed overhead plate LED lenses on top bezel
  const ledMat = new THREE.MeshBasicMaterial({ color: 0xeef6ff })
  for (const sx of [-0.075, 0.075]) {
    const lamp = new THREE.Mesh(new THREE.BoxGeometry(0.024, 0.0028, 0.004), ledMat)
    lamp.position.set(sx, plateH * 0.5 + 0.001, 0.0112)
    group.add(lamp)
  }

  return { group, surface, material: plateMat, maps }
}
