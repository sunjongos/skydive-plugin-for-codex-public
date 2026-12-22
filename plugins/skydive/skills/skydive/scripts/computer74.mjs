// CUA REPL helpers. Define the needed function directly in the host session.
// No imports, networking, prompts, file access, or UI actions on load.

// Resolve only an exact, already observed app. Never guess a window by order.
function skyWindow(apps, appId, title) {
  const same = apps.filter(a => a.id === appId)
  if (!appId || same.length !== 1) return { status: "check-app" }
  const windows = same[0].windows || []
  if (!windows.length) return { status: title == null ? "not-open" : "check-title" }
  const matches = windows.filter(w => title == null || w.title === title)
  if (matches.length !== 1 || !Number.isSafeInteger(matches[0].id))
    return { status: "check-window", count: matches.length }
  return { status: "unique", windowId: matches[0].id }
}

// Use on the selected tab only. A successful navigation call alone proves nothing.
function skyPage(tabInfo, expectedHost, ax, landmark) {
  if (!tabInfo?.url || !expectedHost || !landmark || typeof ax !== "string") return "unverified"
  let url
  try { url = new URL(tabInfo.url) } catch { return "unverified" }
  if (url.protocol !== "https:" || url.username || url.password ||
      url.port || url.hostname !== expectedHost.toLowerCase()) return "check-address"
  return ax.includes(landmark) ? "matched" : "check-page"
}

// Filter only the latest authorized observation. Never use excerpts as browser selectors.
function skyBrief(ax, match = "", offset = 0) {
  if (typeof ax !== "string" || typeof match !== "string" ||
      !Number.isSafeInteger(offset) || offset < 0) throw Error("check-filter")
  const rows = []
  let hits = 0, size = 0, skipped = 0, next = null
  for (const raw of ax.split(/\r?\n/)) {
    if (!raw.trim() || !raw.includes(match)) continue
    const i = hits++
    if (i < offset || next !== null) continue
    const line = raw.trim().replace(/https?:\/\/[^\s]+/gi, url => {
      try {
        const u = new URL(url)
        return u.origin + (/^\/main\/products\/\d+$/.test(u.pathname) &&
          u.hostname === "smartstore.naver.com" ? u.pathname : "")
      } catch { return "[link]" }
    }).replace(/\S+@\S+/g, "[email]").replace(/01[016789][- ]?\d{3,4}[- ]?\d{4}/g,"[phone]")
    if (line.length > 640) { skipped++; continue }
    if (rows.length === 6 || size + line.length + Number(rows.length > 0) > 640) {
      next = i
      continue
    }
    size += line.length + Number(rows.length > 0)
    rows.push(line)
  }
  return { excerpt: rows.join("\n"), hits, next, skipped }
}

// Bind to one Windows CUA App. Host and skill checks must precede every action.
// Use a new session for a different window. Read observations before selecting input.
function skyDesk(app, { office = false, mode = "read", monitor = null } = {}) {
  if (office !== true || monitor != null || !["read", "act", "step"].includes(mode))
    throw Error("check-scope")
  let version = 0, busy = false, stopped = false, current, uncertain = false, used = false
  async function exclusive(fn) {
    if (stopped || busy) throw Error(stopped ? "stopped" : "busy")
    busy = true
    try { return await fn() } finally { busy = false }
  }
  async function observe(match = "", picture = false) {
    current = null
    const ax = await app.getAXState({ emit: false, disableDiffing: true })
    if (stopped) throw Error("stopped")
    if (typeof ax !== "string") throw Error("no-state")
    const summary = skyBrief(ax, match)
    const { excerpt } = summary
    let regions = []
    if (picture) {
      const view = await app.getScreenshot()
      if (stopped) throw Error("stopped")
      regions = Array.isArray(view) ? view.map(({id,width,height}) => ({id,width,height})) : [{id:null}]
    }
    current = { token: ++version, ax, regions: regions.map(r => ({ ...r })), excerpt, picture }
    return { token: version, ...summary, regions, uncertain }
  }
  function point(p, region) {
    if (!Array.isArray(p) || p.length !== 2 ||
        p.some(n => !Number.isSafeInteger(n) || n < 0) ||
        p[0] >= (region.width ?? Infinity) || p[1] >= (region.height ?? Infinity))
      throw Error("check-point")
    return p
  }
  async function perform(token, op, match = "") {
    if (mode === "read" || uncertain || (mode === "step" && used)) throw Error("read-only")
    if (!current || token !== current.token) throw Error("observe-again")
    const { regions, excerpt, picture, ax } = current
    current = null
    let send
    if (op.kind === "click" || op.kind === "expand") {
      const pattern = /^\s*(?:\[(\d+)\]|(\d+)(?:[:.)]|\s))/
      const candidates = ax.split(/\r?\n/).filter(row => {
        const m = row.match(pattern)
        return m && Number(m[1] ?? m[2]) === op.index
      })
      const marker = typeof op.line === "string" && op.line.match(pattern)
      if (picture || !Number.isSafeInteger(op.index) || op.index < 0 ||
          !op.line || !excerpt.split("\n").includes(op.line) ||
          candidates.length !== 1 || candidates[0].trim() !== op.line ||
          !marker || Number(marker[1] ?? marker[2]) !== op.index)
        throw Error("check-element")
      if (op.kind === "expand" && !op.line.includes("Expand")) throw Error("check-action")
      send = op.kind === "click" ? () => app.click(op.index) :
        () => app.performSecondaryAction(op.index, "Expand")
    } else if (op.kind === "type") {
      if (picture || !op.focus || !ax.split(/\r?\n/).some(row => row.trim() === op.focus) || !excerpt.split("\n").includes(op.focus) ||
          !/(?:\[focused\]|\bfocused=true\b|포커스됨)/i.test(op.focus) ||
          typeof op.text !== "string" || !op.text || /[\x00-\x1f\x7f]/.test(op.text))
        throw Error("check-focus")
      send = () => app.typeText(op.text)
    } else if (op.kind === "key") {
      if (typeof op.key !== "string" || !op.key ||
          /(?:^|\+)(?:win(?:dows)?|meta|cmd|command|super|os)(?:_[lr])?(?:\+|$)|\s/i.test(op.key))
        throw Error("check-key")
      send = () => app.pressKey(op.key)
    } else {
      const region = regions.find(r => r.id === (op.region ?? null))
      if (!region || (regions.length > 1 && !op.region)) throw Error("check-region")
      const options = region.id == null ? {} : { screenshotId: region.id }
      const at = point(op.at, region)
      if (op.kind === "drag") {
        const to = point(op.to, region)
        send = () => app.drag(at, to, options)
      } else if (op.kind === "scroll" && ["up","down","left","right"].includes(op.direction)
                 && Number.isSafeInteger(op.pixels) && op.pixels > 0) {
        send = () => app.scroll(at, op.direction, { ...options, pixels: op.pixels })
      } else if (op.kind === "point") {
        send = () => app.click(at, options)
      } else throw Error("check-action")
    }
    used = true
    uncertain = true
    await send()
    if (stopped) throw Error("stopped")
    const next = await observe(match)
    uncertain = false
    return { ...next, uncertain, status: "verify" }
  }
  return {
    see: (match, picture) => exclusive(() => observe(match, picture)),
    filter: (token, match, offset = 0) => {
      if (stopped || busy || !current || current.picture || token !== current.token)
        throw Error("observe-again")
      const summary = skyBrief(current.ax, match, offset)
      current.excerpt = summary.excerpt
      current.token = ++version
      return { token: version, ...summary, uncertain }
    },
    act: (token, op, match) => exclusive(() => perform(token, op, match)),
    stop: () => { stopped = true; current = null }
  }
}

export { skyWindow, skyPage, skyDesk, skyBrief }
