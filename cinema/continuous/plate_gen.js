// High-DPI embossed metallic license plate texture & 3D assembly generator.
// Supports authentic Japanese (JIS 330x165mm), European (DIN/FE-Schrift 520x110mm),
// and US/NASCAR (305x152mm) stamped plates with zero distorted non-uniform scaling,
// Sobel-derived embossed normal maps, and physically plausible roughness maps.
import * as T from 'three'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'

const PI = Math.PI

// ---------------------------------------------------------------------------
// Precision Stamped Plate Glyph Paths (normalized 0..100 x 0..160 glyph box)
// Authentic JIS / DIN-1451 rounded-industrial stamped character proportions
// rendered at 1:1 aspect ratio with zero canvas stretch distortion.
// ---------------------------------------------------------------------------
function drawStampedGlyph(ctx, ch, x, y, w, h, strokeRatio = 0.175) {
  const sw = w * strokeRatio
  const r = sw * 0.5
  const L = x + r
  const R = x + w - r
  const T0 = y + r
  const B = y + h - r
  const MX = x + w * 0.5
  const MY = y + h * 0.5
  const W = R - L
  const H = B - T0
  const cr = Math.min(W * 0.36, H * 0.22)

  ctx.save()
  ctx.lineWidth = sw
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'

  const roundedRect = (rx, ry, rw, rh, rad) => {
    const k = Math.min(rad, rw * 0.5, rh * 0.5)
    ctx.beginPath()
    ctx.moveTo(rx + k, ry)
    ctx.lineTo(rx + rw - k, ry)
    ctx.quadraticCurveTo(rx + rw, ry, rx + rw, ry + k)
    ctx.lineTo(rx + rw, ry + rh - k)
    ctx.quadraticCurveTo(rx + rw, ry + rh, rx + rw - k, ry + rh)
    ctx.lineTo(rx + k, ry + rh)
    ctx.quadraticCurveTo(rx, ry + rh, rx, ry + rh - k)
    ctx.lineTo(rx, ry + k)
    ctx.quadraticCurveTo(rx, ry, rx + k, ry)
    ctx.closePath()
    ctx.stroke()
  }

  switch (ch) {
    case '0':
      roundedRect(L, T0, W, H, W * 0.44)
      break
    case '1':
      ctx.beginPath()
      ctx.moveTo(L + W * 0.14, T0 + H * 0.2)
      ctx.lineTo(MX + W * 0.08, T0)
      ctx.lineTo(MX + W * 0.08, B)
      ctx.stroke()
      ctx.beginPath()
      ctx.moveTo(L + W * 0.12, B)
      ctx.lineTo(R - W * 0.06, B)
      ctx.stroke()
      break
    case '2':
      ctx.beginPath()
      ctx.moveTo(L + W * 0.03, T0 + H * 0.22)
      ctx.bezierCurveTo(L + W * 0.03, T0 - H * 0.03, R, T0 - H * 0.03, R, T0 + H * 0.24)
      ctx.bezierCurveTo(R, T0 + H * 0.46, L + W * 0.22, T0 + H * 0.65, L, B)
      ctx.lineTo(R, B)
      ctx.stroke()
      break
    case '3':
      ctx.beginPath()
      ctx.moveTo(L + W * 0.05, T0 + H * 0.16)
      ctx.bezierCurveTo(L + W * 0.12, T0 - H * 0.02, R, T0 - H * 0.02, R, T0 + H * 0.23)
      ctx.bezierCurveTo(R, T0 + H * 0.43, MX + W * 0.12, MY - H * 0.03, MX - W * 0.08, MY - H * 0.02)
      ctx.bezierCurveTo(MX + W * 0.16, MY - H * 0.01, R, MY + H * 0.08, R, B - H * 0.23)
      ctx.bezierCurveTo(R, B + H * 0.03, L + W * 0.08, B + H * 0.03, L + W * 0.02, B - H * 0.17)
      ctx.stroke()
      break
    case '4':
      ctx.beginPath()
      ctx.moveTo(R - W * 0.2, B)
      ctx.lineTo(R - W * 0.2, T0)
      ctx.lineTo(L, T0 + H * 0.64)
      ctx.lineTo(R + W * 0.03, T0 + H * 0.64)
      ctx.stroke()
      break
    case '5':
      ctx.beginPath()
      ctx.moveTo(R - W * 0.04, T0)
      ctx.lineTo(L + W * 0.06, T0)
      ctx.lineTo(L + W * 0.02, MY - H * 0.06)
      ctx.bezierCurveTo(L + W * 0.22, MY - H * 0.16, R, MY - H * 0.1, R, MY + H * 0.21)
      ctx.bezierCurveTo(R, B + H * 0.03, L + W * 0.08, B + H * 0.03, L + W * 0.01, B - H * 0.16)
      ctx.stroke()
      break
    case '6':
      ctx.beginPath()
      ctx.moveTo(R - W * 0.08, T0 + H * 0.13)
      ctx.bezierCurveTo(R - W * 0.18, T0 - H * 0.03, L, T0 - H * 0.02, L, T0 + H * 0.36)
      ctx.lineTo(L, B - H * 0.26)
      ctx.bezierCurveTo(L, B + H * 0.04, R, B + H * 0.04, R, B - H * 0.26)
      ctx.bezierCurveTo(R, MY - H * 0.12, L, MY - H * 0.12, L, MY + H * 0.08)
      ctx.stroke()
      break
    case '7':
      ctx.beginPath()
      ctx.moveTo(L, T0 + H * 0.08)
      ctx.lineTo(L, T0)
      ctx.lineTo(R, T0)
      ctx.bezierCurveTo(R - W * 0.18, T0 + H * 0.34, MX - W * 0.08, T0 + H * 0.64, L + W * 0.24, B)
      ctx.stroke()
      break
    case '8':
      ctx.beginPath()
      ctx.moveTo(MX, MY - H * 0.03)
      ctx.bezierCurveTo(L + W * 0.03, MY - H * 0.04, L + W * 0.03, T0, MX, T0)
      ctx.bezierCurveTo(R - W * 0.03, T0, R - W * 0.03, MY - H * 0.04, MX, MY - H * 0.03)
      ctx.bezierCurveTo(L - W * 0.02, MY - H * 0.02, L - W * 0.02, B, MX, B)
      ctx.bezierCurveTo(R + W * 0.02, B, R + W * 0.02, MY - H * 0.02, MX, MY - H * 0.03)
      ctx.stroke()
      break
    case '9':
      ctx.beginPath()
      ctx.moveTo(L + W * 0.08, B - H * 0.13)
      ctx.bezierCurveTo(L + W * 0.18, B + H * 0.03, R, B + H * 0.02, R, B - H * 0.36)
      ctx.lineTo(R, T0 + H * 0.26)
      ctx.bezierCurveTo(R, T0 - H * 0.04, L, T0 - H * 0.04, L, T0 + H * 0.26)
      ctx.bezierCurveTo(L, MY + H * 0.12, R, MY + H * 0.12, R, MY - H * 0.08)
      ctx.stroke()
      break
    case '-':
      ctx.beginPath()
      ctx.moveTo(L + W * 0.12, MY)
      ctx.lineTo(R - W * 0.12, MY)
      ctx.stroke()
      break
    case '·':
    case '.':
      ctx.beginPath()
      ctx.arc(MX, MY, sw * 0.52, 0, PI * 2)
      ctx.fill()
      break
    case 'A':
      ctx.beginPath()
      ctx.moveTo(L, B); ctx.lineTo(MX, T0); ctx.lineTo(R, B)
      ctx.moveTo(L + W * 0.18, MY + H * 0.14); ctx.lineTo(R - W * 0.18, MY + H * 0.14)
      ctx.stroke()
      break
    case 'B':
      ctx.beginPath()
      ctx.moveTo(L, T0); ctx.lineTo(L, B); ctx.lineTo(MX + W * 0.18, B)
      ctx.bezierCurveTo(R + W * 0.04, B, R + W * 0.04, MY, MX + W * 0.14, MY)
      ctx.lineTo(L, MY)
      ctx.moveTo(L, T0); ctx.lineTo(MX + W * 0.14, T0)
      ctx.bezierCurveTo(R, T0, R, MY, MX + W * 0.14, MY)
      ctx.stroke()
      break
    case 'C':
      ctx.beginPath()
      ctx.moveTo(R, T0 + H * 0.2)
      ctx.bezierCurveTo(R, T0 - H * 0.03, L, T0 - H * 0.03, L, T0 + H * 0.26)
      ctx.lineTo(L, B - H * 0.26)
      ctx.bezierCurveTo(L, B + H * 0.03, R, B + H * 0.03, R, B - H * 0.2)
      ctx.stroke()
      break
    case 'D':
      ctx.beginPath()
      ctx.moveTo(L, T0); ctx.lineTo(L, B); ctx.lineTo(MX, B)
      ctx.bezierCurveTo(R + W * 0.04, B, R + W * 0.04, T0, MX, T0)
      ctx.closePath(); ctx.stroke()
      break
    case 'E':
      ctx.beginPath()
      ctx.moveTo(R, T0); ctx.lineTo(L, T0); ctx.lineTo(L, B); ctx.lineTo(R, B)
      ctx.moveTo(L, MY); ctx.lineTo(R - W * 0.14, MY)
      ctx.stroke()
      break
    case 'F':
      ctx.beginPath()
      ctx.moveTo(R, T0); ctx.lineTo(L, T0); ctx.lineTo(L, B)
      ctx.moveTo(L, MY); ctx.lineTo(R - W * 0.16, MY)
      ctx.stroke()
      break
    case 'G':
      ctx.beginPath()
      ctx.moveTo(R, T0 + H * 0.18)
      ctx.bezierCurveTo(R, T0 - H * 0.03, L, T0 - H * 0.03, L, T0 + H * 0.26)
      ctx.lineTo(L, B - H * 0.26)
      ctx.bezierCurveTo(L, B + H * 0.03, R, B + H * 0.03, R, B - H * 0.22)
      ctx.lineTo(R, MY + H * 0.04); ctx.lineTo(MX + W * 0.02, MY + H * 0.04)
      ctx.stroke()
      break
    case 'H':
      ctx.beginPath()
      ctx.moveTo(L, T0); ctx.lineTo(L, B)
      ctx.moveTo(R, T0); ctx.lineTo(R, B)
      ctx.moveTo(L, MY); ctx.lineTo(R, MY)
      ctx.stroke()
      break
    case 'I':
      ctx.beginPath()
      ctx.moveTo(MX, T0); ctx.lineTo(MX, B)
      ctx.moveTo(L + W * 0.18, T0); ctx.lineTo(R - W * 0.18, T0)
      ctx.moveTo(L + W * 0.18, B); ctx.lineTo(R - W * 0.18, B)
      ctx.stroke()
      break
    case 'J':
      ctx.beginPath()
      ctx.moveTo(R - W * 0.08, T0); ctx.lineTo(R - W * 0.08, B - H * 0.26)
      ctx.bezierCurveTo(R - W * 0.08, B + H * 0.04, L, B + H * 0.04, L, B - H * 0.2)
      ctx.stroke()
      break
    case 'K':
      ctx.beginPath()
      ctx.moveTo(L, T0); ctx.lineTo(L, B)
      ctx.moveTo(R, T0); ctx.lineTo(L + W * 0.06, MY + H * 0.06)
      ctx.moveTo(L + W * 0.34, MY - H * 0.05); ctx.lineTo(R, B)
      ctx.stroke()
      break
    case 'L':
      ctx.beginPath()
      ctx.moveTo(L, T0); ctx.lineTo(L, B); ctx.lineTo(R, B)
      ctx.stroke()
      break
    case 'M':
      ctx.beginPath()
      ctx.moveTo(L, B); ctx.lineTo(L, T0); ctx.lineTo(MX, MY + H * 0.1); ctx.lineTo(R, T0); ctx.lineTo(R, B)
      ctx.stroke()
      break
    case 'N':
      ctx.beginPath()
      ctx.moveTo(L, B); ctx.lineTo(L, T0); ctx.lineTo(R, B); ctx.lineTo(R, T0)
      ctx.stroke()
      break
    case 'O':
      roundedRect(L, T0, W, H, W * 0.45)
      break
    case 'P':
      ctx.beginPath()
      ctx.moveTo(L, B); ctx.lineTo(L, T0); ctx.lineTo(MX + W * 0.14, T0)
      ctx.bezierCurveTo(R + W * 0.04, T0, R + W * 0.04, MY + H * 0.06, MX + W * 0.14, MY + H * 0.06)
      ctx.lineTo(L, MY + H * 0.06)
      ctx.stroke()
      break
    case 'Q':
      roundedRect(L, T0, W, H, W * 0.45)
      ctx.beginPath(); ctx.moveTo(MX + W * 0.08, B - H * 0.22); ctx.lineTo(R + W * 0.04, B + H * 0.02); ctx.stroke()
      break
    case 'R':
      ctx.beginPath()
      ctx.moveTo(L, B); ctx.lineTo(L, T0); ctx.lineTo(MX + W * 0.14, T0)
      ctx.bezierCurveTo(R + W * 0.04, T0, R + W * 0.04, MY + H * 0.04, MX + W * 0.14, MY + H * 0.04)
      ctx.lineTo(L, MY + H * 0.04)
      ctx.moveTo(MX + W * 0.08, MY + H * 0.05); ctx.lineTo(R, B)
      ctx.stroke()
      break
    case 'S':
      ctx.beginPath()
      ctx.moveTo(R - W * 0.04, T0 + H * 0.17)
      ctx.bezierCurveTo(R - W * 0.08, T0 - H * 0.03, L, T0 - H * 0.03, L, T0 + H * 0.22)
      ctx.bezierCurveTo(L, MY, R, MY - H * 0.02, R, B - H * 0.22)
      ctx.bezierCurveTo(R, B + H * 0.03, L + W * 0.04, B + H * 0.03, L + W * 0.02, B - H * 0.17)
      ctx.stroke()
      break
    case 'T':
      ctx.beginPath()
      ctx.moveTo(L, T0); ctx.lineTo(R, T0)
      ctx.moveTo(MX, T0); ctx.lineTo(MX, B)
      ctx.stroke()
      break
    case 'U':
      ctx.beginPath()
      ctx.moveTo(L, T0); ctx.lineTo(L, B - H * 0.26)
      ctx.bezierCurveTo(L, B + H * 0.04, R, B + H * 0.04, R, B - H * 0.26)
      ctx.lineTo(R, T0)
      ctx.stroke()
      break
    case 'V':
      ctx.beginPath()
      ctx.moveTo(L, T0); ctx.lineTo(MX, B); ctx.lineTo(R, T0)
      ctx.stroke()
      break
    case 'W':
      ctx.beginPath()
      ctx.moveTo(L, T0); ctx.lineTo(L + W * 0.22, B); ctx.lineTo(MX, MY - H * 0.06); ctx.lineTo(R - W * 0.22, B); ctx.lineTo(R, T0)
      ctx.stroke()
      break
    case 'X':
      ctx.beginPath()
      ctx.moveTo(L, T0); ctx.lineTo(R, B)
      ctx.moveTo(R, T0); ctx.lineTo(L, B)
      ctx.stroke()
      break
    case 'Y':
      ctx.beginPath()
      ctx.moveTo(L, T0); ctx.lineTo(MX, MY + H * 0.02); ctx.lineTo(R, T0)
      ctx.moveTo(MX, MY + H * 0.02); ctx.lineTo(MX, B)
      ctx.stroke()
      break
    case 'Z':
      ctx.beginPath()
      ctx.moveTo(L, T0); ctx.lineTo(R, T0); ctx.lineTo(L, B); ctx.lineTo(R, B)
      ctx.stroke()
      break
    default: {
      // Fallback for any punctuation/space
      if (ch && ch !== ' ') {
        ctx.font = `700 ${Math.round(h * 0.9)}px "DIN Condensed", "Helvetica Neue", sans-serif`
        ctx.textAlign = 'center'
        ctx.textBaseline = 'middle'
        ctx.fillText(ch, MX, MY + h * 0.04)
      }
      break
    }
  }
  ctx.restore()
}

function drawStampedString(ctx, str, cx, y, charW, charH, gap, strokeRatio = 0.175) {
  const chars = [...String(str)]
  const widths = chars.map(c => (c === ' ' ? charW * 0.45 : c === '-' ? charW * 0.56 : c === '·' ? charW * 0.34 : charW))
  const totalW = widths.reduce((a, b) => a + b, 0) + gap * Math.max(0, chars.length - 1)
  let x = cx - totalW * 0.5
  for (let i = 0; i < chars.length; i++) {
    const ch = chars[i]
    const w = widths[i]
    if (ch !== ' ') drawStampedGlyph(ctx, ch, x, y, w, charH, strokeRatio)
    x += w + gap
  }
}

function drawRoundedRectPath(ctx, x, y, w, h, r) {
  ctx.beginPath()
  ctx.moveTo(x + r, y)
  ctx.lineTo(x + w - r, y)
  ctx.quadraticCurveTo(x + w, y, x + w, y + r)
  ctx.lineTo(x + w, y + h - r)
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h)
  ctx.lineTo(x + r, y + h)
  ctx.quadraticCurveTo(x, y + h, x, y + h - r)
  ctx.lineTo(x, y + r)
  ctx.quadraticCurveTo(x, y, x + r, y)
  ctx.closePath()
}

// Deterministic fast PRNG for subtle micro-metallic grain & enamel patina
function makeRng(seed = 1337) {
  let s = seed >>> 0
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0
    return s / 4294967296
  }
}

function drawMetallicBackground(ctx, w, h, baseTop, baseBot, rng, microGrain = 0.026) {
  const grad = ctx.createLinearGradient(0, 0, 0, h)
  grad.addColorStop(0, baseTop)
  grad.addColorStop(0.55, baseBot)
  grad.addColorStop(1, baseTop)
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, w, h)

  // Subtle retroreflective honeycomb / brushed aluminum texture
  ctx.save()
  ctx.globalAlpha = microGrain
  for (let y = 0; y < h; y += 3) {
    ctx.fillStyle = rng() > 0.5 ? '#ffffff' : '#000000'
    ctx.fillRect(0, y, w, 1)
  }
  ctx.globalAlpha = microGrain * 0.75
  for (let i = 0; i < 650; i++) {
    const px = rng() * w
    const py = rng() * h
    ctx.fillStyle = rng() > 0.5 ? '#ffffff' : '#6c726d'
    ctx.fillRect(px, py, 2 + rng() * 3, 2)
  }
  // Soft top shadow under trunk overhang & slight perimeter vignette
  const topShade = ctx.createLinearGradient(0, 0, 0, h * 0.24)
  topShade.addColorStop(0, 'rgba(12,18,16,0.16)')
  topShade.addColorStop(1, 'rgba(12,18,16,0)')
  ctx.globalAlpha = 1
  ctx.fillStyle = topShade
  ctx.fillRect(0, 0, w, h * 0.24)
  ctx.restore()
}

function drawBolt(ctx, hCtx, rCtx, cx, cy, radius, sealed = false, sealKanji = '東') {
  // Recessed washer halo on albedo
  ctx.save()
  const shadowGrad = ctx.createRadialGradient(cx, cy + radius * 0.18, radius * 0.35, cx, cy + radius * 0.18, radius * 1.48)
  shadowGrad.addColorStop(0, 'rgba(0,0,0,0.45)')
  shadowGrad.addColorStop(1, 'rgba(0,0,0,0)')
  ctx.fillStyle = shadowGrad
  ctx.beginPath()
  ctx.arc(cx, cy + radius * 0.18, radius * 1.48, 0, PI * 2)
  ctx.fill()

  if (sealed) {
    // Japanese rear-plate aluminum prefecture tamper seal cap (封印)
    const capR = radius * 1.38
    const capGrad = ctx.createLinearGradient(cx - capR, cy - capR, cx + capR, cy + capR)
    capGrad.addColorStop(0, '#dfe5e6')
    capGrad.addColorStop(0.5, '#adb6b9')
    capGrad.addColorStop(1, '#798387')
    ctx.fillStyle = capGrad
    ctx.beginPath(); ctx.arc(cx, cy, capR, 0, PI * 2); ctx.fill()
    ctx.strokeStyle = '#5e666a'; ctx.lineWidth = Math.max(2, radius * 0.16); ctx.stroke()
    ctx.strokeStyle = 'rgba(255,255,255,0.55)'; ctx.lineWidth = Math.max(1.5, radius * 0.1)
    ctx.beginPath(); ctx.arc(cx, cy, capR * 0.78, 0, PI * 2); ctx.stroke()
    ctx.fillStyle = '#475053'
    ctx.font = `700 ${Math.round(capR * 0.95)}px "Hiragino Kaku Gothic ProN","Hiragino Sans","Yu Gothic",sans-serif`
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
    ctx.fillText(sealKanji, cx, cy + 1)

    // Height & roughness for seal cap
    hCtx.fillStyle = '#f8f8f8'
    hCtx.beginPath(); hCtx.arc(cx, cy, capR, 0, PI * 2); hCtx.fill()
    rCtx.fillStyle = '#383838' // shiny brushed aluminum
    rCtx.beginPath(); rCtx.arc(cx, cy, capR, 0, PI * 2); rCtx.fill()
  } else {
    // Washer + machined hex bolt head
    ctx.fillStyle = '#7e868a'
    ctx.beginPath(); ctx.arc(cx, cy, radius * 1.16, 0, PI * 2); ctx.fill()
    const headGrad = ctx.createLinearGradient(cx - radius, cy - radius, cx + radius, cy + radius)
    headGrad.addColorStop(0, '#eef3f5')
    headGrad.addColorStop(0.55, '#b6bfc3')
    headGrad.addColorStop(1, '#687175')
    ctx.fillStyle = headGrad
    ctx.beginPath()
    for (let i = 0; i < 6; i++) {
      const a = (i * PI) / 3 + PI / 6
      const px = cx + Math.cos(a) * radius * 0.92
      const py = cy + Math.sin(a) * radius * 0.92
      if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py)
    }
    ctx.closePath(); ctx.fill()
    ctx.strokeStyle = '#535b5f'; ctx.lineWidth = Math.max(1.5, radius * 0.12); ctx.stroke()
    // Machined center indent
    ctx.strokeStyle = 'rgba(40,48,52,0.45)'; ctx.lineWidth = Math.max(1.5, radius * 0.12)
    ctx.beginPath(); ctx.arc(cx, cy, radius * 0.42, 0, PI * 2); ctx.stroke()

    hCtx.fillStyle = '#f2f2f2'
    hCtx.beginPath(); hCtx.arc(cx, cy, radius * 1.05, 0, PI * 2); hCtx.fill()
    rCtx.fillStyle = '#323232'
    rCtx.beginPath(); rCtx.arc(cx, cy, radius * 1.15, 0, PI * 2); rCtx.fill()
  }
  ctx.restore()
}

// Convert heightfield canvas to tangent-space normal map via Sobel operator
function heightToNormalCanvas(heightCanvas, strength = 2.6) {
  const w = heightCanvas.width
  const h = heightCanvas.height
  // Slight 3x3 box pre-blur creates crisp beveled metal slopes around stamped characters
  const tmp = document.createElement('canvas')
  tmp.width = w; tmp.height = h
  const tCtx = tmp.getContext('2d')
  tCtx.filter = 'blur(2.4px)'
  tCtx.drawImage(heightCanvas, 0, 0)
  const src = tCtx.getImageData(0, 0, w, h).data

  const outCanvas = document.createElement('canvas')
  outCanvas.width = w; outCanvas.height = h
  const oCtx = outCanvas.getContext('2d')
  const outImg = oCtx.createImageData(w, h)
  const dst = outImg.data

  const sample = (x, y) => {
    const cx = x < 0 ? 0 : x >= w ? w - 1 : x
    const cy = y < 0 ? 0 : y >= h ? h - 1 : y
    return src[(cy * w + cx) * 4] / 255.0
  }

  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const tl = sample(x - 1, y - 1), tc = sample(x, y - 1), tr = sample(x + 1, y - 1)
      const ml = sample(x - 1, y),                           mr = sample(x + 1, y)
      const bl = sample(x - 1, y + 1), bc = sample(x, y + 1), br = sample(x + 1, y + 1)
      const dx = (tr + 2 * mr + br) - (tl + 2 * ml + bl)
      const dy = (bl + 2 * bc + br) - (tl + 2 * tc + tr)
      let nx = -dx * strength
      let ny = dy * strength // OpenGL +Y up normal map convention for Three.js
      let nz = 1.0
      const invLen = 1.0 / Math.hypot(nx, ny, nz)
      nx *= invLen; ny *= invLen; nz *= invLen
      const idx = (y * w + x) * 4
      dst[idx] = Math.round((nx * 0.5 + 0.5) * 255)
      dst[idx + 1] = Math.round((ny * 0.5 + 0.5) * 255)
      dst[idx + 2] = Math.round((nz * 0.5 + 0.5) * 255)
      dst[idx + 3] = 255
    }
  }
  oCtx.putImageData(outImg, 0, 0)
  return outCanvas
}

function drawEmbossedRim(ctx, hCtx, rCtx, w, h, inkColor, rimInset, cornerR, lineW) {
  // Subtle recessed outer lip + raised stamped perimeter bezel
  ctx.save()
  ctx.strokeStyle = 'rgba(20,28,24,0.34)'
  ctx.lineWidth = lineW * 1.45
  drawRoundedRectPath(ctx, rimInset, rimInset, w - rimInset * 2, h - rimInset * 2, cornerR)
  ctx.stroke()

  ctx.strokeStyle = 'rgba(255,255,255,0.65)'
  ctx.lineWidth = lineW * 0.75
  drawRoundedRectPath(ctx, rimInset + lineW * 0.45, rimInset + lineW * 0.45, w - (rimInset + lineW * 0.45) * 2, h - (rimInset + lineW * 0.45) * 2, Math.max(4, cornerR - 4))
  ctx.stroke()

  if (inkColor) {
    ctx.strokeStyle = inkColor
    ctx.lineWidth = lineW * 0.62
    drawRoundedRectPath(ctx, rimInset + lineW * 0.15, rimInset + lineW * 0.15, w - (rimInset + lineW * 0.15) * 2, h - (rimInset + lineW * 0.15) * 2, cornerR)
    ctx.stroke()
  }
  ctx.restore()

  hCtx.save()
  hCtx.strokeStyle = '#d4d4d4'
  hCtx.lineWidth = lineW * 1.8
  drawRoundedRectPath(hCtx, rimInset, rimInset, w - rimInset * 2, h - rimInset * 2, cornerR)
  hCtx.stroke()
  hCtx.restore()

  rCtx.save()
  rCtx.strokeStyle = '#484848'
  rCtx.lineWidth = lineW * 1.5
  drawRoundedRectPath(rCtx, rimInset, rimInset, w - rimInset * 2, h - rimInset * 2, cornerR)
  rCtx.stroke()
  rCtx.restore()
}

/**
 * Generate high-DPI embossed license plate albedo, normal, and roughness maps.
 * @param {object} opts
 * @param {'jp'|'eu'|'us'} [opts.style='jp']
 * @param {string} [opts.prefecture='品川'] Japanese prefecture kanji
 * @param {string} [opts.classCode='361'] Japanese 3-digit vehicle class
 * @param {string} [opts.hiragana='せ'] Japanese hiragana registration character
 * @param {string} [opts.number='27-86'] Main registration characters
 * @param {string} [opts.country='D'] EU country code
 * @param {string} [opts.header='CALIFORNIA'] US/NASCAR header label
 * @param {string} [opts.footer='NIGHT RELAY'] US/NASCAR footer label
 * @param {boolean} [opts.rearSeal=true] Include Japanese rear prefecture seal cap
 * @param {string} [opts.inkColor] Override ink color
 * @param {string} [opts.bgTop] Override top metallic plate color
 * @param {string} [opts.bgBottom] Override bottom metallic plate color
 * @param {number} [opts.seed=2786] Deterministic grain seed
 */
export function generatePlateTextures(opts = {}) {
  const style = opts.style || 'jp'
  const rng = makeRng(opts.seed ?? 2786)

  // Authentic physical proportions:
  // JP: 330 x 165 mm (2.00:1) -> 1536 x 768
  // EU: 520 x 110 mm (4.73:1) -> 1560 x 330
  // US: 305 x 152 mm (2.00:1) -> 1536 x 768
  const w = style === 'eu' ? 1560 : 1536
  const h = style === 'eu' ? 330 : 768

  const albedoCanvas = document.createElement('canvas')
  albedoCanvas.width = w; albedoCanvas.height = h
  const ctx = albedoCanvas.getContext('2d')

  const heightCanvas = document.createElement('canvas')
  heightCanvas.width = w; heightCanvas.height = h
  const hCtx = heightCanvas.getContext('2d')
  hCtx.fillStyle = '#404040'
  hCtx.fillRect(0, 0, w, h)

  const roughnessCanvas = document.createElement('canvas')
  roughnessCanvas.width = w; roughnessCanvas.height = h
  const rCtx = roughnessCanvas.getContext('2d')
  // Default satin reflective enamel plate (~0.36 roughness -> 92/255)
  rCtx.fillStyle = '#5c5c5c'
  rCtx.fillRect(0, 0, w, h)

  // Helper that stamps a painted + embossed stroke onto albedo, height, and roughness
  const stampDraw = (fn, ink, embossColor = '#ececec', inkRough = '#9e9e9e') => {
    // Subtle dark metallic drop shadow below stamped edge on albedo
    ctx.save()
    ctx.translate(0, 4)
    ctx.strokeStyle = 'rgba(0,0,0,0.22)'
    ctx.fillStyle = 'rgba(0,0,0,0.22)'
    fn(ctx)
    ctx.restore()

    // Crisp top bevel specular edge
    ctx.save()
    ctx.translate(0, -2)
    ctx.strokeStyle = 'rgba(255,255,255,0.34)'
    ctx.fillStyle = 'rgba(255,255,255,0.34)'
    fn(ctx)
    ctx.restore()

    // Main baked enamel ink
    ctx.save()
    ctx.strokeStyle = ink
    ctx.fillStyle = ink
    fn(ctx)
    ctx.restore()

    // Raised metal heightfield
    hCtx.save()
    hCtx.strokeStyle = embossColor
    hCtx.fillStyle = embossColor
    fn(hCtx)
    hCtx.restore()

    // Matte-satin painted ink roughness
    rCtx.save()
    rCtx.strokeStyle = inkRough
    rCtx.fillStyle = inkRough
    fn(rCtx)
    rCtx.restore()
  }

  if (style === 'jp') {
    const prefecture = opts.prefecture ?? '品川'
    const classCode = String(opts.classCode ?? '361')
    const hiragana = opts.hiragana ?? 'せ'
    const number = String(opts.number ?? '27-86')
    const ink = opts.inkColor ?? '#0d4c31' // Authentic JIS deep forest green enamel
    const bgTop = opts.bgTop ?? '#ecefe6'
    const bgBot = opts.bgBottom ?? '#dde1d6'
    const cjkFont = '"Hiragino Kaku Gothic ProN","Hiragino Sans","Yu Gothic","Noto Sans CJK JP",sans-serif'

    drawMetallicBackground(ctx, w, h, bgTop, bgBot, rng, 0.022)
    drawEmbossedRim(ctx, hCtx, rCtx, w, h, null, 20, 32, 12)

    // Top row: Prefecture Kanji (left of center) + 3-digit class number (right of center)
    // Authentic JIS spacing strictly between bolts (x: 340..1196), zero horizontal or vertical squash!
    stampDraw(g => {
      g.font = `700 132px ${cjkFont}`
      g.textAlign = 'right'
      g.textBaseline = 'alphabetic'
      g.fillText(prefecture, 738, 224)
    }, ink)

    stampDraw(g => {
      drawStampedString(g, classCode, 962, 108, 72, 122, 20, 0.185)
    }, ink)

    // Bottom-left Hiragana registration character (exact JIS lower-left placement)
    stampDraw(g => {
      g.font = `700 152px ${cjkFont}`
      g.textAlign = 'center'
      g.textBaseline = 'middle'
      g.fillText(hiragana, 188, 520)
    }, ink)

    // Main 4-digit stamped JIS registration number — 1:1 true proportions, crisp bevels!
    stampDraw(g => {
      drawStampedString(g, number, 868, 304, 210, 362, 42, 0.18)
    }, ink)

    // Authentic Japanese upper bolt positions (left rear tamper seal + right hex bolt)
    drawBolt(ctx, hCtx, rCtx, 250, 152, 29, opts.rearSeal !== false, opts.sealKanji ?? '東')
    drawBolt(ctx, hCtx, rCtx, 1286, 152, 29, false)
  } else if (style === 'eu') {
    const country = String(opts.country ?? 'D')
    const region = String(opts.region ?? 'M')
    const number = String(opts.number ?? 'NR 209')
    const ink = opts.inkColor ?? '#111418'
    const bgTop = opts.bgTop ?? '#f1f3f2'
    const bgBot = opts.bgBottom ?? '#e2e6e5'

    drawMetallicBackground(ctx, w, h, bgTop, bgBot, rng, 0.02)

    // Left EU Euroband (#003399)
    const bandW = 152
    ctx.save()
    drawRoundedRectPath(ctx, 14, 14, w - 28, h - 28, 24)
    ctx.clip()
    const blueGrad = ctx.createLinearGradient(0, 0, 0, h)
    blueGrad.addColorStop(0, '#003da5')
    blueGrad.addColorStop(1, '#002776')
    ctx.fillStyle = blueGrad
    ctx.fillRect(0, 0, bandW, h)

    // 12 EU gold stars circle
    const scx = bandW * 0.52, scy = 108, sr = 42
    ctx.fillStyle = '#ffd500'
    for (let i = 0; i < 12; i++) {
      const a = (i * PI * 2) / 12 - PI / 2
      const sx = scx + Math.cos(a) * sr
      const sy = scy + Math.sin(a) * sr
      ctx.beginPath()
      for (let k = 0; k < 5; k++) {
        const oa = a + (k * PI * 2) / 5
        const ia = oa + PI / 5
        const x1 = sx + Math.cos(oa) * 8.2, y1 = sy + Math.sin(oa) * 8.2
        const x2 = sx + Math.cos(ia) * 3.4, y2 = sy + Math.sin(ia) * 3.4
        if (k === 0) ctx.moveTo(x1, y1); else ctx.lineTo(x1, y1)
        ctx.lineTo(x2, y2)
      }
      ctx.closePath(); ctx.fill()
    }

    // Country code in white at bottom of blue band
    ctx.strokeStyle = '#ffffff'; ctx.fillStyle = '#ffffff'
    drawStampedString(ctx, country, bandW * 0.52, 206, 52, 82, 8, 0.19)
    ctx.restore()

    drawEmbossedRim(ctx, hCtx, rCtx, w, h, ink, 14, 24, 10)

    // Region prefix + inspection seals + main FE-Schrift registration
    stampDraw(g => {
      drawStampedString(g, region, 286, 62, 118, 206, 22, 0.18)
    }, ink)

    // TÜV & regional emblem seals between prefix and code
    const drawSeal = (sx, sy, col, inner) => {
      ctx.save()
      ctx.fillStyle = col
      ctx.beginPath(); ctx.arc(sx, sy, 31, 0, PI * 2); ctx.fill()
      ctx.strokeStyle = 'rgba(0,0,0,0.4)'; ctx.lineWidth = 3; ctx.stroke()
      ctx.fillStyle = inner
      ctx.beginPath(); ctx.arc(sx, sy, 17, 0, PI * 2); ctx.fill()
      ctx.restore()
      hCtx.fillStyle = '#999999'; hCtx.beginPath(); hCtx.arc(sx, sy, 31, 0, PI * 2); hCtx.fill()
    }
    drawSeal(442, 112, '#d87e22', '#20262a')
    drawSeal(442, 214, '#e5edf4', '#1d69b8')

    stampDraw(g => {
      drawStampedString(g, number, 998, 62, 116, 206, 24, 0.18)
    }, ink)

    drawBolt(ctx, hCtx, rCtx, 198, 165, 16, false)
    drawBolt(ctx, hCtx, rCtx, 1498, 165, 16, false)
  } else {
    // US / Touring / NASCAR Stamped Metal Plate (305 x 152 mm -> 1536 x 768)
    const header = String(opts.header ?? 'TOURING')
    const footer = String(opts.footer ?? 'NIGHT RELAY • 09')
    const number = String(opts.number ?? '09-01')
    const ink = opts.inkColor ?? '#122940'
    const accent = opts.accentColor ?? '#c1272d'
    const bgTop = opts.bgTop ?? '#f2f1e8'
    const bgBot = opts.bgBottom ?? '#e0dfd3'

    drawMetallicBackground(ctx, w, h, bgTop, bgBot, rng, 0.025)

    // Top racing/state accent band
    ctx.save()
    drawRoundedRectPath(ctx, 20, 20, w - 40, h - 40, 34)
    ctx.clip()
    const hdrGrad = ctx.createLinearGradient(0, 0, w, 0)
    hdrGrad.addColorStop(0, ink)
    hdrGrad.addColorStop(0.5, '#1b3b5c')
    hdrGrad.addColorStop(1, ink)
    ctx.fillStyle = hdrGrad
    ctx.fillRect(0, 0, w, 176)
    ctx.fillStyle = accent
    ctx.fillRect(0, 176, w, 18)
    ctx.restore()

    drawEmbossedRim(ctx, hCtx, rCtx, w, h, ink, 22, 34, 12)

    // Header text in crisp letter-spaced white sans
    ctx.save()
    ctx.fillStyle = '#f5f4ec'
    ctx.font = '800 84px "Helvetica Neue", "Arial Narrow", Arial, sans-serif'
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
    const spacedHeader = header.split('').join(' ')
    ctx.fillText(spacedHeader, w * 0.5, 102)
    ctx.restore()

    // Registration year/month corner decals
    const drawSticker = (sx, sy, sw, sh, bg, label) => {
      ctx.save()
      drawRoundedRectPath(ctx, sx, sy, sw, sh, 10)
      ctx.fillStyle = bg; ctx.fill()
      ctx.strokeStyle = 'rgba(0,0,0,0.35)'; ctx.lineWidth = 4; ctx.stroke()
      ctx.fillStyle = '#ffffff'
      ctx.font = '800 44px "Helvetica Neue", Arial, sans-serif'
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
      ctx.fillText(label, sx + sw * 0.5, sy + sh * 0.54)
      ctx.restore()
    }
    drawSticker(78, 52, 138, 86, '#b82428', opts.monthTag ?? 'DEC')
    drawSticker(w - 216, 52, 138, 86, '#d98c1c', opts.yearTag ?? '26')

    // Main stamped registration — true 1:1 proportions, zero stretch
    stampDraw(g => {
      drawStampedString(g, number, w * 0.5, 250, 206, 342, 38, 0.185)
    }, ink)

    // Embossed subtle footer slogan
    stampDraw(g => {
      g.font = '700 46px "Helvetica Neue", Arial, sans-serif'
      g.textAlign = 'center'; g.textBaseline = 'middle'
      g.fillText(footer, w * 0.5, 672)
    }, '#4c545b', '#a8a8a8', '#8a8a8a')

    // 4-corner US mounting bolts
    for (const [bx, by] of [[318, 104], [w - 318, 104], [318, h - 88], [w - 318, h - 88]]) {
      drawBolt(ctx, hCtx, rCtx, bx, by, 22, false)
    }
  }

  // Convert heightfield into tangent-space normal map
  const normalCanvas = heightToNormalCanvas(heightCanvas, opts.embossStrength ?? 2.8)

  const map = new T.CanvasTexture(albedoCanvas)
  map.colorSpace = T.SRGBColorSpace
  map.anisotropy = 8
  map.needsUpdate = true

  const normalMap = new T.CanvasTexture(normalCanvas)
  normalMap.anisotropy = 8
  normalMap.needsUpdate = true

  const roughnessMap = new T.CanvasTexture(roughnessCanvas)
  roughnessMap.anisotropy = 8
  roughnessMap.needsUpdate = true

  return {
    albedoCanvas,
    normalCanvas,
    roughnessCanvas,
    heightCanvas,
    map,
    normalMap,
    roughnessMap,
    width: w,
    height: h,
    aspect: w / h,
  }
}

/**
 * Create a physically based embossed license plate MeshStandardMaterial.
 */
export function createPlateMaterial(opts = {}) {
  const textures = generatePlateTextures(opts)
  const material = new T.MeshStandardMaterial({
    map: textures.map,
    normalMap: textures.normalMap,
    normalScale: new T.Vector2(opts.normalScale ?? 0.95, opts.normalScale ?? 0.95),
    roughnessMap: textures.roughnessMap,
    roughness: opts.roughness ?? 0.85, // modulated by roughnessMap (~0.32 plate / ~0.58 ink / ~0.18 bolts)
    metalness: opts.metalness ?? 0.28,
    emissive: new T.Color(opts.emissive ?? 0x524f44),
    emissiveMap: textures.map,
    emissiveIntensity: opts.emissiveIntensity ?? 0.42,
  })
  return { material, textures }
}

/**
 * Create a complete 3D license plate assembly (anodized holder + embossed plate face).
 */
export function createPlateAssembly(opts = {}) {
  const style = opts.style || 'jp'
  const widthM = opts.widthM ?? (style === 'eu' ? 0.52 : style === 'us' ? 0.305 : 0.332)
  const heightM = opts.heightM ?? (style === 'eu' ? 0.11 : style === 'us' ? 0.152 : 0.166)
  const { material, textures } = createPlateMaterial(opts)

  const frame = new T.Group()
  frame.name = `LicensePlate_${style.toUpperCase()}`

  const pad = new T.Mesh(
    new RoundedBoxGeometry(widthM + 0.018, heightM + 0.018, 0.015, 2, 0.009),
    new T.MeshStandardMaterial({ color: 0x15181b, roughness: 0.48, metalness: 0.35 })
  )
  const surface = new T.Mesh(new T.PlaneGeometry(widthM, heightM), material)
  surface.position.z = 0.0082
  frame.add(pad, surface)

  return { frame, surface, pad, material, textures, group: frame }
}

/**
 * Compatibility alias accepting either plate_gen.js or plate.js option keys.
 */
export function createLicensePlate(opts = {}) {
  return createPlateAssembly({
    ...opts,
    classCode: opts.classCode ?? opts.klass,
    hiragana: opts.hiragana ?? opts.kana,
    header: opts.header ?? opts.region,
    widthM: opts.widthM ?? opts.width,
    heightM: opts.heightM ?? opts.height,
    emissive: opts.emissive ?? opts.emissiveColor,
  })
}

