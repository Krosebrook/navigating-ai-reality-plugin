// Pure helpers for the Reality Lens mods. Nothing here calls the mods API,
// so the tests can check every rule directly.

// The Reality Lens skill fires its Challenge Pass at three agreements in a row
// (skills/navigating-ai-reality/assets/config.md, agreement_streak_threshold: 3).
export const STREAK_THRESHOLD = 3

// The skill's Brain Fry line: under 4.0 hours a day of AI supervision.
export const DAILY_LIMIT_MS = 4 * 60 * 60 * 1000

// A gap longer than this between two prompts or answers counts as a break,
// not as time spent supervising.
export const IDLE_GAP_MS = 5 * 60 * 1000

// How many labeled claims the panel keeps for one session.
export const MAX_CLAIMS = 40

// Words that mean the person is questioning or redirecting, checked first so
// "yes, but why" counts as pushback and not as agreement.
const PUSHBACK = /\b(no|nope|nah|wait|but|why|how come|disagree|wrong|not sure|unsure|are you sure|hold on|actually|hmm+|instead|stop|prove|source|sources|evidence|citation|doubt)\b/

// The whole reply must be an agreement, optionally followed by a courtesy word.
// "ok now add tests" or "go ahead and delete the branch" is new direction, not agreement.
const AGREE_WORDS =
  "yes|yeah|yep|yup|ya|sure|ok|okay|k|great|perfect|exactly|agreed|agree|right|correct|true|nice|awesome|" +
  "brilliant|amazing|love it|sounds good|sounds great|looks good|lgtm|do it|go ahead|go for it|ship it|" +
  "let's do it|lets do it|let's go|lets go|makes sense|you're right|youre right|absolutely|totally|definitely|" +
  "that's right|thats right|that works|works for me|good idea|great idea|100%|si|sí|oui|ja|da|claro|vale|d'accord"
const AGREE = new RegExp('^(' + AGREE_WORDS + ')( (please|thanks|thank you|then|yes|ok|okay))*$')
const AGREE_EMOJI = /^(\u{1F44D}|\u{1F44C}|✅|\u{1F64C}|\u{1F525})+$/u

/**
 * Sorts one prompt into 'agree', 'pushback' or 'other'.
 * Only 'agree' extends the streak; anything else ends it.
 */
export function classifyReply(text) {
  if (typeof text !== 'string') return 'other'
  const raw = text.trim().replace(/[‘’]/g, "'")
  if (raw === '') return 'other'
  // A question is never agreement: "right?" and "correct?" ask, they don't agree.
  if (raw.endsWith('?')) return 'pushback'
  const clean = raw.toLowerCase().replace(/[!.,]+/g, ' ').replace(/\s+/g, ' ').trim()
  if (PUSHBACK.test(clean)) return 'pushback'
  if (AGREE.test(clean) || AGREE_EMOJI.test(clean.replace(/\s/g, ''))) return 'agree'
  return 'other'
}

/** The streak after one more prompt. */
export function nextStreak(streak, text) {
  return classifyReply(text) === 'agree' ? streak + 1 : 0
}

// Common signs of a scam in a message someone pastes in. Each entry is the
// plain-English name shown to the person and the pattern that finds it.
// Kept narrow on purpose: an alert that fires on ordinary work gets ignored.
const SCAM_SIGNS = [
  ['payment by gift card', /\b(pay|send|buy|purchase|get)\b[^.]{0,40}\bgift ?cards?\b|\bgift ?card (codes?|numbers?)\b/],
  ['a wire or cash transfer request', /\bwire (me |us )?(the )?(money|funds|cash)\b|\bwire transfer\b|\bwestern union\b|\bmoneygram\b/],
  ['a crypto payment demand', /\b(pay|deposit)\b[^.]{0,40}\b(in|with|via|using) (bitcoin|btc|crypto|usdt|tether|ethereum)\b|\bbitcoin (atm|machine)\b|\b(send|transfer)\b[^.]{0,20}\$?\d[\d,.]*\s*(in )?(bitcoin|btc|usdt|tether)\b/],
  ['a request for a wallet recovery phrase', /\b(seed|recovery|secret) phrase\b/],
  ['a remote access app', /\b(anydesk|teamviewer|rustdesk|ultraviewer|quick ?assist)\b/],
  ['a "verify your account" request', /\bverify your (account|identity|login|password)\b/],
  ['a promise of guaranteed returns', /\bguaranteed (returns?|profits?|income)\b|\brisk[- ]free (returns?|investment)\b/],
  ['a request to send money by app', /\b(send|pay)\b[^.]{0,30}\b(zelle|venmo|cash ?app|paypal friends)\b/],
  ['a request for a code they texted you', /\b(the |a )?(code|otp|passcode) (we|i|they) (just )?(sent|texted)\b|\b(read|tell|give) (me|us) the (code|otp|passcode)\b/],
  ['a prize you have to pay to claim', /\byou('ve| have)? won\b[^.]{0,60}\b(fee|pay|tax|claim)\b|\b(lottery|sweepstakes) (winner|prize)\b/],
  ['a request to keep it secret', /\bkeep (this|it) (confidential|secret|between us)\b|\bdon'?t tell (anyone|your bank)\b/],
]

// Pressure alone is ordinary ("fails immediately"), so it only counts beside another sign.
const PRESSURE = /\b(act now|immediately|within (24|48) hours|account (will be )?(suspended|locked|closed)|final notice)\b/

/** The plain-English names of every scam sign found in the text. */
export function scamSigns(text) {
  if (typeof text !== 'string' || text === '') return []
  const lowered = text.toLowerCase().replace(/[‘’]/g, "'")
  const found = SCAM_SIGNS.filter(([, pattern]) => pattern.test(lowered)).map(([name]) => name)
  if (found.length > 0 && PRESSURE.test(lowered)) found.push('pressure to act fast')
  return found
}

const TAG = /\[(SOURCED|GENERATED)\]/
// Control characters and text-direction overrides, which can garble or disguise text.
const UNSAFE_CHARS = /[\u0000-\u001f\u007f-\u009f​-‏‪-‮⁦-⁩]/g
const MAX_URL = 2048

/**
 * The first https link in a line, only when its host is plain ASCII and it
 * carries no user name, so "https://irs.gov@evil.example" is not shown as irs.gov.
 */
export function safeLink(line) {
  const match = line.match(/https:\/\/[^\s)\]>"'<]+/)
  if (!match) return undefined
  const url = match[0].replace(/[.,;:]+$/, '')
  if (url.length > MAX_URL) return undefined
  const authority = url.slice('https://'.length).split(/[/?#]/)[0]
  if (authority.includes('@')) return undefined
  const host = authority.replace(/:\d+$/, '').toLowerCase()
  if (!/^[a-z0-9-]+(\.[a-z0-9-]+)+$/.test(host)) return undefined
  return { url, host }
}

/**
 * The claims in one answer that carry the Reality Lens provenance labels,
 * [SOURCED] or [GENERATED], one per line. Quoted lines and code blocks are
 * skipped, because there the label is someone else's text, not Claude's claim.
 */
export function extractClaims(answer) {
  if (typeof answer !== 'string' || answer === '') return []
  const claims = []
  let inFence = false
  for (const original of answer.split('\n')) {
    const raw = original.replace(UNSAFE_CHARS, '')
    if (/^\s*(```|~~~)/.test(raw)) {
      inFence = !inFence
      continue
    }
    if (inFence || /^\s*>/.test(raw)) continue
    const match = raw.match(TAG)
    if (!match) continue
    const link = safeLink(raw)
    const text = raw
      .replace(/\[(SOURCED|GENERATED)\]/g, '')
      .replace(/\[([^\]]*)\]\(https?:\/\/[^)]*\)/g, '$1')
      .replace(/^[\s*#-]+|\d+\.\s+/, '')
      .replace(/\*\*/g, '')
      .replace(/\s+/g, ' ')
      .trim()
      .slice(0, 300)
    if (text === '') continue
    claims.push(link ? { label: match[1], text, url: link.url, host: link.host } : { label: match[1], text })
  }
  return claims
}

/** Adds new claims and keeps the newest MAX_CLAIMS. */
export function addClaims(existing, fresh) {
  return [...existing, ...fresh].slice(-MAX_CLAIMS)
}

/**
 * Time to add for one bit of activity, given the last activity time. A gap
 * longer than IDLE_GAP_MS is a break. `worked` is how long Claude's turn ran,
 * so a long answer the person waited on still counts.
 */
export function activeDelta(last, now, worked = 0) {
  const gap = !last || now <= last ? 0 : now - last
  const counted = gap > IDLE_GAP_MS ? 0 : gap
  const turn = Math.min(Math.max(Number(worked) || 0, 0), 60 * 60 * 1000)
  return Math.max(counted, turn)
}

/** A local date key such as 2026-12-11, for the per-day supervision total. */
export function dayKey(ms) {
  const d = new Date(ms)
  const pad = (n) => String(n).padStart(2, '0')
  return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate())
}

/** 4500000 -> "1h 15m"; 600000 -> "10m". */
export function formatDuration(ms) {
  const minutes = Math.floor(ms / 60000)
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  return h > 0 ? h + 'h ' + m + 'm' : m + 'm'
}
