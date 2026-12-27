import {director} from './director.js'

const byId = id => document.getElementById(id)
const stage = byId('stage'), audio = byId('audio'), seek = byId('seek')
const track = byId('track'), fx = byId('fx'), size = byId('size')
const render = byId('render'), download = byId('download')
const wave = byId('wave'), ctx = wave.getContext('2d')
const accent = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()
const opts = () => ({look: document.querySelector('[name=look]:checked').value, fx: Number(fx.value)})
let grid, draw, lastFrame = -1, animation, busy = false, poll

function message(id, text = '') {
  const el = byId(id)
  el.textContent = text
  el.hidden = !text
}
function icon(id, symbol, label, key) {
  const el = byId(id)
  el.querySelector('use').setAttribute('href', '#' + symbol)
  el.setAttribute('aria-label', label)
  el.title = label + ' (' + key + ')'
}
function timecode(t) {
  const n = Math.round(t * 100), two = x => String(x).padStart(2,'0')
  return two(Math.floor(n / 6000)) + ':' + two(Math.floor(n / 100) % 60) + '.' + two(n % 100)
}

// Reduce the mix and drum envelopes to one bar per interval. Rebuild geometry only
// on track or viewport changes, then tint the played part on each frame.
let bars, markers
function buildWave() {
  if (!grid) return
  const w = wave.clientWidth, h = wave.clientHeight, dpr = window.devicePixelRatio || 1
  wave.width = Math.round(w * dpr)
  wave.height = Math.round(h * dpr)
  ctx.setTransform(dpr,0,0,dpr,0,0)
  bars = new Path2D()
  markers = new Path2D()
  const frames = grid.frames
  const count = Math.max(1,Math.floor(w / 3))
  for (let i = 0; i < count; i++) {
    const start = Math.floor(i * frames.length / count)
    const end = Math.max(start + 1,Math.floor((i + 1) * frames.length / count))
    let sum = 0
    for (let j = start; j < end; j++) {
      const f = frames[j]
      // Preserve transient contrast even on a heavily limited master.
      const level = .34 * f.rms + .42 * f.kick_energy + .24 * f.snare_energy + .13 * f.cowbell_energy
      sum += Math.min(level,1) ** 2
    }
    const energy = Math.sqrt(sum / (end - start))
    const height = Math.max(2,(h - 15) * energy)
    bars.rect(i * w / count, (h + 11 - height) / 2, 2, height)
  }
  for (const t of grid.drop_times_s) {
    const x = t / grid.duration_s * w
    markers.moveTo(x,0)
    markers.lineTo(x + 4.5,4.5)
    markers.lineTo(x,9)
    markers.lineTo(x - 4.5,4.5)
    markers.closePath()
  }
  paintWave()
}
function paintWave() {
  const pos = Math.min(audio.currentTime / grid.duration_s, 1)
  const w = wave.clientWidth, h = wave.clientHeight
  ctx.clearRect(0,0,w,h)
  ctx.fillStyle = '#757a80'
  ctx.fill(bars)
  ctx.fillStyle = accent
  ctx.fill(markers)
  ctx.save()
  ctx.beginPath()
  ctx.rect(0,0,w * pos,h)
  ctx.clip()
  ctx.fill(bars)
  ctx.restore()
  byId('head').style.left = pos * 100 + '%'
}
new ResizeObserver(buildWave).observe(wave)

function update(force = true) {
  if (!grid) return
  const t = Math.min(audio.currentTime, grid.duration_s)
  const frame = Math.floor(t * grid.fps)
  if (!force && frame === lastFrame) return
  lastFrame = frame
  draw(t,grid,opts())
  seek.value = t
  seek.setAttribute('aria-valuetext', timecode(t))
  byId('now').textContent = timecode(t)
  paintWave()
}
function tick() {
  update(false)
  if (!audio.paused) animation = requestAnimationFrame(tick)
}
async function toggle() {
  if (!grid) return
  if (!audio.paused) return audio.pause()
  if (audio.ended || audio.currentTime >= grid.duration_s) audio.currentTime = 0
  try {
    await audio.play()
    message('notice')
  } catch (e) {
    if (e.name !== 'AbortError') message('notice', 'Could not play this audio. Try another soundtrack.')
  }
}
audio.onplay = () => {
  icon('toggle','pause','Pause','Space')
  cancelAnimationFrame(animation)
  tick()
}
audio.onpause = () => {
  icon('toggle','play','Play','Space')
  cancelAnimationFrame(animation)
  update()
}
function jump(t) {
  if (!grid) return
  audio.currentTime = Math.max(0,Math.min(grid.duration_s,t))
  update()
}
function drop(dir) {
  if (!grid) return
  const t = audio.currentTime, drops = grid.drop_times_s
  jump(dir < 0 ? drops.findLast(s => s < t - .15) ?? 0
               : drops.find(s => s > t + .05) ?? grid.duration_s)
}
seek.oninput = () => jump(Number(seek.value))
byId('toggle').onclick = stage.onclick = toggle
byId('previous').onclick = () => drop(-1)
byId('next').onclick = () => drop(1)
byId('mute').onclick = () => {
  audio.muted = !audio.muted
  icon('mute',audio.muted ? 'silent' : 'sound',audio.muted ? 'Unmute' : 'Mute','M')
}
byId('fullscreen').hidden = !document.fullscreenEnabled
byId('fullscreen').onclick = async () => {
  if (document.fullscreenElement) await document.exitFullscreen()
  else if (document.fullscreenEnabled) await byId('player').requestFullscreen()
}
document.onfullscreenchange = () => {
  const full = !!document.fullscreenElement
  icon('fullscreen',full ? 'shrink' : 'expand',full ? 'Exit full screen' : 'Full screen','F')
}
document.addEventListener('keydown', e => {
  if (e.metaKey || e.ctrlKey || e.altKey || document.querySelector('dialog[open]')) return
  if (e.target.matches('select, input') && (e.key.startsWith('Arrow') || e.key === ' ')) return
  if (e.target.matches('button') && e.key === ' ') return
  switch (e.key.toLowerCase()) {
    case ' ': toggle(); break
    case 'j': drop(-1); break
    case 'l': drop(1); break
    case 'm': byId('mute').click(); break
    case 'f': byId('fullscreen').click(); break
    case 'arrowleft':
    case 'arrowright':
      audio.pause()
      if (grid) jump((Math.round(audio.currentTime * grid.fps) + (e.key === 'ArrowLeft' ? -1 : 1)) / grid.fps)
      break
    default: return
  }
  e.preventDefault()
})

function setFx() {
  byId('amount').value = Math.round(Number(fx.value) * 100) + '%'
  fx.style.setProperty('--fill', Number(fx.value) / Number(fx.max) * 100 + '%')
  update()
}
fx.oninput = setFx
for (const radio of document.querySelectorAll('[name=look]')) radio.onchange = () => update()
size.onchange = () => { byId('reframe').hidden = size.value !== 'vertical' }
byId('reset').onclick = () => {
  document.querySelector('[value=story]').checked = true
  fx.value = '1'
  size.value = '1080p'
  size.onchange()
  setFx()
  if (track.value !== 'relay') {
    track.value = 'relay'
    loadTrack()
  } else { audio.pause(); jump(0) }
}
for (const [id,dialogId] of [['references','study'],['shortcuts','keys']]) {
  const dialog = byId(dialogId)
  byId(id).onclick = () => { audio.pause(); dialog.showModal() }
  dialog.querySelector('button').onclick = () => dialog.close()
}

async function getJson(url) {
  const response = await fetch(url)
  if (!response.ok) throw Error('Local server returned ' + response.status)
  return response.json()
}
async function loadTrack() {
  audio.pause()
  grid = null
  track.disabled = byId('reset').disabled = seek.disabled = byId('toggle').disabled = render.disabled = true
  message('notice','Loading soundtrack…')
  try {
    const path = '/media/' + encodeURIComponent(track.value)
    // The bundled local HTTP server sends whole files. A blob allows
    // immediate seeking even without a server-side Range handler.
    const [data, response] = await Promise.all([getJson(path + '.json'),fetch(path + '.wav')])
    if (!response.ok) throw Error('Missing WAV file.')
    const source = URL.createObjectURL(await response.blob())
    if (audio.src.startsWith('blob:')) URL.revokeObjectURL(audio.src)
    await new Promise((resolve,reject) => {
      audio.onloadedmetadata = resolve
      audio.onerror = () => reject(Error('Could not decode the WAV file.'))
      audio.src = source
      audio.load()
    })
    grid = data
    const fixed=grid.preset==='signal'
    if(fixed)document.querySelector('[value=story]').checked=true
    for(const input of document.querySelectorAll('[name=look]'))input.disabled=fixed
    const vertical=size.querySelector('option[value=vertical]')
    vertical.disabled=fixed
    if(fixed&&size.value==='vertical'){size.value='1080p';size.onchange()}
    document.querySelector('h1').textContent = track.value==='signal'?'Signal':track.value==='afterlight'?'Afterlight':track.selectedOptions[0].text
    seek.max = grid.duration_s
    byId('duration').textContent = timecode(grid.duration_s)
    byId('tempo').textContent = grid.bpm + ' BPM'
    buildWave()
    update()
    seek.disabled = byId('toggle').disabled = false
    render.disabled = busy
    message('notice')
  } catch (e) {
    grid = null
    message('notice','Could not load this scene. ' + e.message)
  } finally {
    track.disabled = byId('reset').disabled = false
  }
}
track.onchange = loadTrack

function setBusy(active, progress = 0) {
  busy = active
  render.disabled = active || !grid
  render.classList.toggle('busy', active)
  const pct = Math.floor(progress * 100)
  render.style.setProperty('--progress', pct + '%')
  render.querySelector('span').textContent = active
    ? pct === 100 ? 'Finishing…' : 'Rendering · ' + pct + '%'
    : 'Render video'
}
async function status() {
  try {
    const data = await getJson('/status')
    setBusy(data.state === 'rendering',data.progress)
    if (busy) poll = setTimeout(status,1000)
    if (data.state === 'ready') {
      download.href = '/' + data.file
      download.hidden = false
    }
    message('error',data.state === 'error' ? data.message : '')
  } catch {
    message('error','Cannot reach the studio. Reconnecting…')
    poll = setTimeout(status,2500)
  }
}
render.onclick = async () => {
  clearTimeout(poll)
  audio.pause()
  setBusy(true)
  download.hidden = true
  message('error')
  try {
    const response = await fetch('/render', {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({track:track.value,size:size.value,...opts()})
    })
    if (!response.ok && response.status !== 409) throw Error('Render request failed (' + response.status + ').')
    await status()
  } catch (e) {
    setBusy(false)
    message('error',e.message)
  }
}

try {
  const tracks = await getJson('/tracks')
  for (const id of tracks) {
    if (id === 'relay') continue
    const label = id==='signal'?'Signal · 5 min':id==='afterlight'?'Afterlight · 5 min':id.replace(/^\d+_/,'').replaceAll('_',' ').replace(/\b\w/g,c => c.toUpperCase())
    track.add(new Option(label,id))
  }
  draw = director(stage,1280,720)
  await loadTrack()
  await status()
} catch (e) {
  message('notice','Could not start the studio. Open it in a WebGL 2 browser using the local server. ' + e.message)
}

const music=byId('music'), source=byId('source'), clip=byId('clip'), bpm=byId('bpm')
byId('add').onclick=()=>{audio.pause();music.showModal()}
music.querySelector('button').onclick=()=>music.close()
source.onchange=()=>{
  const local=source.value==='import'
  byId('fromDisk').hidden=!local
  clip.required=local
  byId('length').hidden=byId('seconds').disabled=local
  bpm.required=!local
  bpm.value=({drift_tokyo:142,brazilian_chrome:130,memphis_night:126,velocity_learnings:148})[source.value]??''
  bpm.placeholder='Estimate from audio'
  byId('tip').textContent=local?'The studio saves up to the first 45 seconds locally. Tempo and drop detection are approximate. Enter a known tempo for tighter cuts.':'Each take uses a fresh seed and a preset arrangement. Tracks stay in the studio on this Mac.'
  byId('make').textContent=local?'Import track':'Create track'
  message('trackError')
}
async function pcm(file){
  const ctx=new OfflineAudioContext(2,1,48000)
  const buf=await ctx.decodeAudioData(await file.arrayBuffer())
  if(buf.duration<4)throw Error('Choose at least four seconds of audio.')
  const n=Math.min(45*48000,buf.length)
  const result=new Int16Array(2*n)
  for(let ch=0;ch<2;ch++){
    const data=buf.getChannelData(Math.min(ch,buf.numberOfChannels-1))
    for(let i=0;i<n;i++)result[2*i+ch]=Math.min(1,Math.max(-1,data[i]))*32767
  }
  return result
}
byId('newTrack').onsubmit=async e=>{
  e.preventDefault()
  const local=source.value==='import'
  const make=byId('make'), label=make.textContent
  make.disabled=true;make.textContent='Preparing track…'
  message('trackError')
  try{
    const body=local?await pcm(clip.files[0]):JSON.stringify({style:source.value,seconds:+byId('seconds').value})
    const response=await fetch('/track',{method:'POST',body,headers:{
      'Content-Type':local?'application/octet-stream':'application/json','X-Tempo':bpm.value
    }})
    if(!response.ok)throw Error(response.status===409?'Wait for the current render to finish.':'Could not prepare this track. Check the source and settings.')
    const {name}=await response.json()
    track.add(new Option(name.replaceAll('_',' '),name))
    track.value=name
    music.close()
    await loadTrack()
  }catch(err){message('trackError',err.message)}
  finally{make.disabled=false;make.textContent=label}
}
