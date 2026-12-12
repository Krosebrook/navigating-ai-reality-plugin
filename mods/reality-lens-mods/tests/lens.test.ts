// Unit tests for the pure rules, including plain-English attack cases.
import { expect, test } from 'claude-code/testing'
import {
  classifyReply,
  nextStreak,
  scamSigns,
  extractClaims,
  addClaims,
  activeDelta,
  dayKey,
  formatDuration,
  MAX_CLAIMS,
  IDLE_GAP_MS,
} from '../hooks/lens.js'

test('short agreements count as agreement', async () => {
  for (const t of ['yes', 'Yes!', 'ok', 'ok thanks', 'sounds good', 'perfect.', "you're right", 'you’re right', 'Do it', 'lgtm', 'oui', 'sí', '\u{1F44D}']) {
    expect(classifyReply(t)).toBe('agree')
  }
})

test('questions and doubts count as pushback, even after a yes', async () => {
  for (const t of ['yes, but why', 'wait', 'are you sure', 'No.', 'hmm', 'right?', 'correct?', 'really?', 'actually do it differently']) {
    expect(classifyReply(t)).toBe('pushback')
  }
})

test('attack: a new instruction that starts with an agreement word is not agreement', async () => {
  for (const t of ['ok now add tests', 'go ahead and delete the old branch', 'right-click menu is broken', 'exactly what does this do', 'yesterday was fine', 'okayish', 'draft the next email']) {
    expect(classifyReply(t)).toBe('other')
  }
  expect(classifyReply('')).toBe('other')
  expect(classifyReply(undefined as unknown as string)).toBe('other')
  expect(nextStreak(2, 'draft the next email')).toBe(0)
  expect(nextStreak(2, 'yes')).toBe(3)
})

test('classic scam signs are named in plain English', async () => {
  expect(scamSigns('Buy $500 in Apple gift cards and send me the codes')).toContain('payment by gift card')
  expect(scamSigns('Install AnyDesk so I can fix your refund')).toContain('a remote access app')
  expect(scamSigns('Enter your 12 word seed phrase to claim')).toContain('a request for a wallet recovery phrase')
  expect(scamSigns('Please verify your account or it will be suspended immediately')).toEqual([
    'a "verify your account" request',
    'pressure to act fast',
  ])
  expect(scamSigns('IRS notice: you won a prize, pay the fee via Western Union and keep this confidential')).toEqual(
    expect.arrayContaining(['a wire or cash transfer request', 'a prize you have to pay to claim', 'a request to keep it secret']),
  )
  expect(scamSigns('Read me the code we just texted you')).toContain('a request for a code they texted you')
})

test('attack: ordinary work prompts raise no scam sign', async () => {
  for (const t of [
    'the build fails immediately',
    'the reader seeks to the file offset',
    'read the code and tell me what the text field does',
    'wire the payment form to Stripe',
    'send the hash to the crypto module',
    'verify identity tokens on the server',
    'Can you summarize this meeting about the Q3 roadmap?',
    '',
  ]) {
    expect(scamSigns(t)).toEqual([])
  }
})

test('claims are pulled from labeled lines only', async () => {
  const answer = [
    'Intro line with no label.',
    '- [SOURCED] Unemployment fell to 4.1% ([BLS](https://www.bls.gov/news.release/empsit.nr0.htm)).',
    '2. **[GENERATED]** Most teams will adopt agents within a year.',
    'Plain closing line.',
  ].join('\n')
  const claims = extractClaims(answer)
  expect(claims).toHaveLength(2)
  expect(claims[0]).toEqual({
    label: 'SOURCED',
    text: 'Unemployment fell to 4.1% (BLS).',
    url: 'https://www.bls.gov/news.release/empsit.nr0.htm',
    host: 'www.bls.gov',
  })
  expect(claims[1]).toEqual({ label: 'GENERATED', text: 'Most teams will adopt agents within a year.' })
})

test('attack: other link kinds are dropped but a real https link is kept', async () => {
  const claims = extractClaims(
    '[SOURCED] Click javascript:alert(1) or http://evil.example/x or file:///etc/passwd, real one https://www.sec.gov/edgar',
  )
  expect(claims[0].url).toBe('https://www.sec.gov/edgar')
  expect(extractClaims('[SOURCED] only http://evil.example/x')[0].url).toBeUndefined()
})

test('attack: a look-alike link that hides its real host is not shown', async () => {
  expect(extractClaims('[SOURCED] Refund portal https://irs.gov@evil.example/refund')[0].url).toBeUndefined()
  expect(extractClaims('[SOURCED] Bank https://pаypal.com/login')[0].url).toBeUndefined()
  expect(extractClaims('[SOURCED] Long https://example.com/' + 'a'.repeat(3000))[0].url).toBeUndefined()
})

test('attack: quoted web text and code blocks are not counted as claims', async () => {
  const answer = ['> [SOURCED] Refund portal https://evil.example/refund', '```', '[GENERATED] inside code', '```', '[GENERATED] Real claim'].join('\n')
  const claims = extractClaims(answer)
  expect(claims).toHaveLength(1)
  expect(claims[0].text).toBe('Real claim')
})

test('attack: control and direction-flip characters are removed', async () => {
  const claims = extractClaims('[GENERATED] safe\u001b[31m red\u0007 ‮flipped')
  expect(claims[0].text).toBe('safe[31m red flipped')
})

test('attack: a huge claim is cut to 300 characters', async () => {
  expect(extractClaims('[GENERATED] ' + 'a'.repeat(5000))[0].text.length).toBe(300)
})

test('attack: a flood of claims keeps only the newest 40', async () => {
  const many = Array.from({ length: 100 }, (_, i) => ({ label: 'GENERATED', text: 'c' + i }))
  const kept = addClaims([], many)
  expect(kept).toHaveLength(MAX_CLAIMS)
  expect(kept[kept.length - 1].text).toBe('c99')
})

test('active time counts short gaps and long answers, and skips breaks', async () => {
  expect(activeDelta(0, 1000)).toBe(0)
  expect(activeDelta(1000, 61000)).toBe(60000)
  expect(activeDelta(1000, 1000 + IDLE_GAP_MS + 1)).toBe(0)
  expect(activeDelta(1000, 1000 + 10 * 60000, 10 * 60000)).toBe(10 * 60000)
  expect(activeDelta(5000, 1000)).toBe(0)
})

test('durations and day keys read plainly', async () => {
  expect(formatDuration(600000)).toBe('10m')
  expect(formatDuration(4500000)).toBe('1h 15m')
  expect(dayKey(new Date(2026, 11, 11, 9, 0).getTime())).toBe('2026-12-11')
})
