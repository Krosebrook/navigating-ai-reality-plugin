// Reality Lens mods: a status band, alerts and a claims panel for Claude Code.
// Everything stays on this computer. Nothing here calls a model or the network.
// Claim text lives only in this session; only the daily time total is saved.

import { atom, read, update } from 'claude-code'
import {
  STREAK_THRESHOLD,
  DAILY_LIMIT_MS,
  classifyReply,
  scamSigns,
  extractClaims,
  addClaims,
  activeDelta,
  dayKey,
  formatDuration,
} from './lens.js'

const PANE = 'reality-lens-claims'

const streak = atom({ plugin: 'reality-lens-mods', key: 'streak' }, 0)
const claims = atom({ plugin: 'reality-lens-mods', key: 'claims' }, [])
const todayMs = atom({ plugin: 'reality-lens-mods', key: 'todayMs' }, 0)

// The last moment the person or Claude did something, for counting active time.
let lastActive = 0

const CHALLENGE_PASS =
  'Reality Lens Challenge Pass: the person has agreed with the last ' +
  STREAK_THRESHOLD +
  ' answers in a row without pushback. Before continuing, give the strongest honest case ' +
  'against the current direction, name what would prove it wrong, and say plainly where ' +
  'you are unsure. Then continue with what they asked.'

// Copies today's saved total into the session, or starts at zero on a new day.
async function loadToday($) {
  const now = await $.clock.now()
  const saved = (await $.store.get('time')) ?? {}
  const ms = saved.day === dayKey(now) ? Number(saved.ms) || 0 : 0
  await update($, todayMs, () => ms)
}

// Adds the time since the last activity, saves it, and warns once a day past the limit.
// `worked` is how long Claude's turn ran, so a long answer still counts as time spent.
// Two sessions open at once each add their own time, so the total can run high.
async function countActive($, worked) {
  const now = await $.clock.now()
  const delta = activeDelta(lastActive, now, worked)
  lastActive = now
  const today = dayKey(now)
  const saved = (await $.store.get('time')) ?? {}
  const sameDay = saved.day === today
  const before = sameDay ? Number(saved.ms) || 0 : 0
  if (delta === 0) {
    // Nothing to add, but a new day still resets what the band shows.
    await update($, todayMs, () => before)
    return
  }
  const ms = before + delta
  const warned = sameDay && saved.warned === true
  const crossed = ms >= DAILY_LIMIT_MS && !warned
  await $.store.set('time', { day: today, ms, warned: warned || crossed })
  await update($, todayMs, () => ms)
  if (crossed) {
    await $.ui.toast(
      'Reality Lens: about ' + formatDuration(ms) + ' of AI work today. A break helps your judgment.',
      { timeoutMs: 8000 },
    )
  }
}

// Only what the person typed, at the terminal or from their phone or web client,
// counts. Relayed channel posts, task notices and scheduled prompts do not.
function typedByPerson(e) {
  const kind = e.origin && e.origin.kind
  return kind === 'composer' || kind === 'bridge'
}

export function register(on) {
  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'claims', description: 'Show the sourced and generated claims from this session' })
    await loadToday($)
    return next(e)
  })

  // /clear, /resume and /branch reset session state, so load the saved total again.
  on('classic.SessionStart', { source: ['clear', 'resume', 'fork'] }, async ($, e, next) => {
    await loadToday($)
    return next(e)
  }).catch(($, e, next) => next(e))

  // If anything here fails, the prompt goes through unchanged: a mod must never block typing.
  on('prompt.submit', async ($, e, next) => {
    // Slash commands and hidden prompts are not the person answering Claude.
    if (e.command || e.isMeta || !typedByPerson(e)) return next(e)
    await countActive($, 0)

    let context = e.context ?? []
    if (classifyReply(e.text) === 'agree') {
      const n = (await read($, streak)) + 1
      if (n >= STREAK_THRESHOLD) {
        await update($, streak, () => 0)
        await $.ui.toast('Reality Lens: ' + n + ' agreements in a row. Asking Claude for the case against.', {
          timeoutMs: 6000,
        })
        context = [...context, CHALLENGE_PASS]
      } else {
        await update($, streak, () => n)
      }
    } else {
      await update($, streak, () => 0)
    }

    const signs = scamSigns(e.text)
    if (signs.length > 0) {
      await $.ui.toast('Reality Lens: this looks like a possible scam (' + signs.slice(0, 3).join(', ') + '). Try /scam-radar.', {
        timeoutMs: 10000,
      })
    }

    return next(context === (e.context ?? []) ? e : { ...e, context })
  }).catch(($, e, next) => next(e))

  on('turn.complete', async ($, e, next) => {
    // Only the main conversation's finished answers, not subagents or stopped turns.
    if (e.agentId || e.reason !== 'answer') return next(e)
    await countActive($, e.durationMs)
    const found = extractClaims(e.answer)
    if (found.length > 0) await update($, claims, (list) => addClaims(list, found))
    return next(e)
  })

  on('command.run', { command: 'claims' }, async ($) => {
    await $.ui.open({ id: PANE, title: 'Reality Lens claims', focus: true, closeOnEscape: true })
    return {}
  })

  on('ui.render', { component: 'Pane' }, async ($, e, next) => {
    if (e.requestId !== PANE) return next(e)
    const { Box, Text, Button, Link } = $.ui.resolve(e)
    const list = await read($, claims)
    const sourced = list.filter((c) => c.label === 'SOURCED').length
    const generated = list.length - sourced

    const rows =
      list.length === 0
        ? [Text({ dimColor: true, children: ['No labeled claims yet. Answers that use [SOURCED] or [GENERATED] show up here.'] })]
        : list
            .slice()
            .reverse()
            .map((c, i) =>
              Box({
                key: 'claim-' + i,
                flexDirection: 'column',
                children: [
                  Text({
                    wrap: 'wrap',
                    children: [
                      Text({ bold: true, color: c.label === 'SOURCED' ? 'green' : 'yellow', children: [c.label + ' '] }),
                      c.text,
                    ],
                  }),
                  ...(c.url ? [Link({ href: c.url, label: 'source: ' + (c.host || c.url) })] : []),
                ],
              }),
            )

    return Box({
      flexDirection: 'column',
      rowGap: 1,
      children: [
        Text({ bold: true, children: [sourced + ' sourced, ' + generated + ' generated'] }),
        Text({ dimColor: true, children: ['Generated claims are the model talking. Check them before you rely on them.'] }),
        ...rows,
        Box({
          flexDirection: 'row',
          columnGap: 2,
          children: [
            Button({ key: 'clear', label: 'Clear', hotkey: 'c', onPress: () => update($, claims, () => []) }),
            Button({ key: 'close', label: 'Close', hotkey: 'q', onPress: () => $.ui.close({ id: PANE }) }),
          ],
        }),
      ],
    })
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e) => {
    const { Text } = $.ui.resolve(e)
    const n = await read($, streak)
    const ms = await read($, todayMs)
    const list = await read($, claims)
    const sourced = list.filter((c) => c.label === 'SOURCED').length
    const over = ms >= DAILY_LIMIT_MS
    return Text({
      wrap: 'truncate-end',
      children: [
        Text({ dimColor: true, children: ['Reality Lens · '] }),
        Text({ ...(n >= STREAK_THRESHOLD - 1 ? { color: 'yellow' } : {}), children: ['agreements in a row ' + n + ' of ' + STREAK_THRESHOLD] }),
        Text({ dimColor: true, children: [' · '] }),
        Text({ ...(over ? { color: 'red' } : {}), children: ['AI time today ' + formatDuration(ms) + ' of 4h'] }),
        Text({ dimColor: true, children: [' · '] }),
        Text({ children: ['claims ' + sourced + ' sourced, ' + (list.length - sourced) + ' generated (/claims)'] }),
      ],
    })
  })
}
