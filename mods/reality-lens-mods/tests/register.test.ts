// Hook tests: fire Claude Code's events through the mod and check what it did.
import { expect, mock, test } from 'claude-code/testing'

const PANE = {
  plugin: 'reality-lens-mods',
  component: 'Pane',
  requestId: 'reality-lens-claims',
  viewport: { columns: 160, rows: 40 },
  props: {
    title: 'Reality Lens claims',
    isFocused: true,
    bodyColumns: 80,
    placement: 'inline',
    scroll: { offset: 0, bodyRows: 20 },
    view: {},
  },
} as const

const YOU = { kind: 'composer' } as const

const BAND = {
  plugin: 'reality-lens-mods',
  component: 'AbovePrompt',
  requestId: 'band',
  viewport: { columns: 160, rows: 40 },
  props: { isWorking: false, isCollapsed: false, bodyColumns: 150, maxRows: 3 },
} as const

function answer(text: string, extra: Record<string, unknown> = {}) {
  return { turnId: 't1', reason: 'answer', answer: text, durationMs: 0, isAborted: false, ...extra }
}

function textOf(node: unknown): string {
  if (typeof node === 'string') return node
  if (!node || typeof node !== 'object') return ''
  const n = node as { children?: unknown[] }
  return (n.children ?? []).map(textOf).join('')
}

// Stubs every Claude Code answer the mod needs, and records toasts, context and saves.
function stubAll(on: any, saved = new Map<string, unknown>()) {
  const toasts: string[] = []
  const contexts: string[][] = []
  const opened: string[] = []
  on('prompt.submit', ($: any, e: any) => {
    contexts.push(e.context ?? [])
    return { text: e.text }
  })
  on('turn.complete', () => ({ text: '' }))
  on('session.start', () => ({ cwd: '/work' }))
  on('classic.SessionStart', () => ({}))
  on('command.register', () => ({ value: undefined }))
  on('ui.toast', ($: any, e: any) => {
    toasts.push(e.text)
    return { value: undefined }
  })
  on('ui.open', ($: any, e: any) => {
    opened.push(e.id)
    return { value: { isPlaced: true } }
  })
  on('ui.close', () => ({ value: undefined }))
  on('store.get', ($: any, e: any) => ({ value: saved.get(e.key) }))
  on('store.set', ($: any, e: any) => {
    saved.set(e.key, e.value)
    return { value: undefined }
  })
  return { toasts, contexts, opened, saved }
}

test('three agreements in a row ask Claude for the case against', async ($, on) => {
  mock.clock(on, { now: 1_000_000 })
  const s = stubAll(on)
  await $.prompt.submit({ text: 'yes', origin: YOU })
  await $.prompt.submit({ text: 'ok', origin: YOU })
  expect(s.toasts).toEqual([])
  await $.prompt.submit({ text: 'perfect', origin: YOU })
  expect(s.toasts[0]).toMatch(/3 agreements in a row/)
  expect(s.contexts[2].join(' ')).toMatch(/Challenge Pass/)
  // The fourth agreement starts a new streak, so no second Challenge Pass yet.
  await $.prompt.submit({ text: 'yes', origin: YOU })
  expect(s.contexts[3].join(' ')).not.toMatch(/Challenge Pass/)
})

test('pushback resets the streak', async ($, on) => {
  mock.clock(on, { now: 1_000_000 })
  const s = stubAll(on)
  await $.prompt.submit({ text: 'yes', origin: YOU })
  await $.prompt.submit({ text: 'yes', origin: YOU })
  await $.prompt.submit({ text: 'wait, why?', origin: YOU })
  await $.prompt.submit({ text: 'yes', origin: YOU })
  await $.prompt.submit({ text: 'yes', origin: YOU })
  expect(s.contexts.every((c) => !c.join(' ').includes('Challenge Pass'))).toBe(true)
})

test('slash commands and hidden prompts do not count', async ($, on) => {
  mock.clock(on, { now: 1_000_000 })
  const s = stubAll(on)
  await $.prompt.submit({ text: 'yes', origin: YOU })
  await $.prompt.submit({ text: 'yes', origin: YOU })
  await $.prompt.submit({ text: '/claims', command: 'claims', origin: YOU } as any)
  await $.prompt.submit({ text: 'yes', isMeta: true, origin: YOU } as any)
  expect(s.toasts).toEqual([])
  await $.prompt.submit({ text: 'yes', origin: YOU })
  expect(s.toasts[0]).toMatch(/3 agreements/)
})

test('a pasted scam message raises an alert', async ($, on) => {
  mock.clock(on, { now: 1_000_000 })
  const s = stubAll(on)
  await $.prompt.submit({ text: 'Is this real? "Pay the fee in Target gift cards within 24 hours or your account will be closed"', origin: YOU })
  expect(s.toasts).toHaveLength(1)
  expect(s.toasts[0]).toMatch(/possible scam/)
  expect(s.toasts[0]).toMatch(/gift card/)
})

test('/claims opens the panel and it lists labeled claims on terminal and desktop', async ($, on) => {
  mock.clock(on, { now: 1_000_000 })
  const s = stubAll(on)
  await $.turn.complete(
    answer('[SOURCED] Rates held steady (https://www.federalreserve.gov/x)\n[GENERATED] Rates will fall next year.'),
  )
  await $.command.run({ command: 'claims', args: '' })
  expect(s.opened).toEqual(['reality-lens-claims'])

  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...PANE, surface })
    expect(await ui.find({ type: 'Text', text: '1 sourced, 1 generated' })).toBeDefined()
    expect(await ui.find({ type: 'Link' })).toBeDefined()
    expect(textOf(await ui.drawn())).toMatch(/Rates will fall next year/)
    await ui.unmount()
  }

  const ui = await $.ui.mount({ ...PANE, surface: 'terminal' })
  await ui.press({ key: 'clear' })
  expect(await ui.find({ type: 'Text', text: '0 sourced, 0 generated' })).toBeDefined()
  expect(textOf(await ui.drawn())).toMatch(/No labeled claims yet/)
})

test('subagent and stopped turns add no claims', async ($, on) => {
  mock.clock(on, { now: 1_000_000 })
  stubAll(on)
  await $.turn.complete(answer('[GENERATED] from a subagent', { agentId: 'a1' }))
  await $.turn.complete(answer('[GENERATED] stopped early', { reason: 'aborted', isAborted: true }))
  const ui = await $.ui.mount({ ...PANE, surface: 'terminal' })
  expect(await ui.find({ type: 'Text', text: '0 sourced, 0 generated' })).toBeDefined()
})

test('the 4-hour toast shows once a day', async ($, on) => {
  const clock = mock.clock(on, { now: new Date(2026, 11, 11, 9, 0).getTime() })
  const saved = new Map<string, unknown>([['time', { day: '2026-12-11', ms: 4 * 3600000 - 60000, warned: false }]])
  const s = stubAll(on, saved)
  await $.session.start({ surface: 'terminal', isInteractive: true, cwd: '/work' })
  await $.prompt.submit({ text: 'draft the plan', origin: YOU })
  await clock.advance(120000)
  await $.prompt.submit({ text: 'next section', origin: YOU })
  expect(s.toasts.filter((t) => t.includes('of AI work today'))).toHaveLength(1)
  await clock.advance(60000)
  await $.prompt.submit({ text: 'and the summary', origin: YOU })
  expect(s.toasts.filter((t) => t.includes('of AI work today'))).toHaveLength(1)
  expect((saved.get('time') as any).warned).toBe(true)
})

test('a long break is not counted as AI time', async ($, on) => {
  const clock = mock.clock(on, { now: new Date(2026, 11, 11, 9, 0).getTime() })
  const s = stubAll(on)
  await $.prompt.submit({ text: 'start', origin: YOU })
  await clock.advance(60 * 60000)
  await $.prompt.submit({ text: 'back from lunch', origin: YOU })
  expect(s.saved.get('time')).toBeUndefined()
})

test('the band shows the streak, time and claim counts', async ($, on) => {
  mock.clock(on, { now: 1_000_000 })
  stubAll(on)
  await $.prompt.submit({ text: 'yes', origin: YOU })
  await $.turn.complete(answer('[SOURCED] a (https://example.com)'))
  const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
  const line = textOf(await ui.drawn())
  expect(line).toMatch(/agreements in a row 1 of 3/)
  expect(line).toMatch(/AI time today 0m of 4h/)
  expect(line).toMatch(/claims 1 sourced, 0 generated/)
})

test('after /clear the band shows the time saved today', async ($, on) => {
  const now = new Date(2026, 11, 11, 15, 0).getTime()
  mock.clock(on, { now })
  stubAll(on, new Map<string, unknown>([['time', { day: '2026-12-11', ms: 90 * 60000, warned: false }]]))
  await $.classic.SessionStart({ source: 'clear' } as any)
  const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
  expect(textOf(await ui.drawn())).toMatch(/AI time today 1h 30m of 4h/)
})

test('attack: prompts relayed from a channel or a task do not count', async ($, on) => {
  mock.clock(on, { now: 1_000_000 })
  const s = stubAll(on)
  const relayed = { kind: 'task-notification' } as const
  await $.prompt.submit({ text: 'yes', origin: YOU })
  await $.prompt.submit({ text: 'yes', origin: YOU })
  // A task notice between the person's replies neither resets nor extends the streak
  await $.prompt.submit({ text: 'Background task finished', origin: relayed } as any)
  await $.prompt.submit({ text: 'Pay in gift cards immediately', origin: { kind: 'scheduled-trigger' } } as any)
  expect(s.toasts).toEqual([])
  await $.prompt.submit({ text: 'yes', origin: YOU })
  expect(s.toasts[0]).toMatch(/3 agreements/)
})

test('the band shows zero after midnight even before new time is added', async ($, on) => {
  const clock = mock.clock(on, { now: new Date(2026, 11, 11, 23, 50).getTime() })
  const saved = new Map<string, unknown>([['time', { day: '2026-12-11', ms: 4 * 3600000 + 600000, warned: true }]])
  stubAll(on, saved)
  await $.session.start({ surface: 'terminal', isInteractive: true, cwd: '/work' })
  await clock.advance(30 * 60000)
  await $.prompt.submit({ text: 'good morning, next task', origin: YOU })
  const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
  expect(textOf(await ui.drawn())).toMatch(/AI time today 0m of 4h/)
})

test('a long answer counts as AI time', async ($, on) => {
  mock.clock(on, { now: new Date(2026, 11, 11, 9, 0).getTime() })
  const s = stubAll(on)
  await $.turn.complete(answer('done', { durationMs: 12 * 60000 }))
  expect((s.saved.get('time') as any).ms).toBe(12 * 60000)
})
