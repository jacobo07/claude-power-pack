import { expect, test } from 'claude-code/testing'
import {
  COMPAT, CERT_SCHEMA, DEFAULT_MODES, SURFACES, compatStatus, effectiveModes, parseCompatCert, surfaceCompat,
} from './policy'

// AutoCompat (2026-11-29): compatibility per surface, from the COMPAT seed or a certificate bound to host AND loaded release.
// Holdout hosts are generated here, never listed in COMPAT, so no static allowlist can make these pass.
const fresh = () => `9.${100 + Math.floor(Math.random() * 800)}.${1000 + Math.floor(Math.random() * 8000)}`
const REL = '0.1.0-testrel'
const cert = (host: string, surfaces: Record<string, string>, extra: Record<string, unknown> = {}) =>
  JSON.stringify({ schema: CERT_SCHEMA, host, release: REL, surfaces, ...extra })
const ALLC = { main: 'certified', subagent: 'certified', unit: 'certified', project: 'certified' }

test('the COMPAT seed still certifies every surface of a listed build, with no certificate read', () => {
  const v = surfaceCompat(COMPAT[COMPAT.length - 1], null, REL)
  expect(v.basis).toBe('compat-seed')
  expect(SURFACES.every(s => v.ok[s])).toBe(true)
})

test('fresh-host holdout: an unseen host with no certificate observes on every surface and says why', () => {
  const h = fresh()
  expect(COMPAT.includes(h)).toBe(false)
  const v = surfaceCompat(h, null, REL)
  expect(v.basis).toBe('unknown')
  expect(SURFACES.some(s => v.ok[s])).toBe(false)
  expect(v.why).toBe('no certificate for this host')
})

test('fresh-host holdout: a valid certificate for that exact host and loaded release enforces, with no COMPAT edit', () => {
  const h = fresh()
  const v = surfaceCompat(h, cert(h, ALLC), REL)
  expect(v.basis).toBe('certificate')
  const eff = effectiveModes(DEFAULT_MODES, v.ok, true)
  expect(eff.subagent).toBe('enforce')
  expect(eff.unit).toBe('enforce')
  expect(eff.project).toBe('enforce')
  expect(compatStatus(h, v.ok, DEFAULT_MODES, true).status).toBe(null)
})

test('partial-incompatibility holdout: one quarantined surface observes, every certified surface keeps enforcing', () => {
  const h = fresh()
  const v = surfaceCompat(h, cert(h, { ...ALLC, project: 'quarantined' }), REL)
  const eff = effectiveModes(DEFAULT_MODES, v.ok, true)
  expect(eff.project).toBe('shadow')
  expect(eff.subagent).toBe('enforce')
  expect(eff.unit).toBe('enforce')
  const cs = compatStatus(h, v.ok, DEFAULT_MODES, true)
  expect(cs.degraded).toEqual(['project'])
  expect(Math.abs((cs.radius ?? -1) - 1 / 3) < 1e-9).toBe(true)
  expect(cs.status).toContain('PARTIAL')
  expect(cs.status).toContain('project')
})

test('false-compatibility holdout: a certificate that is not for this host, this release, or is invalidated certifies nothing', () => {
  const h = fresh()
  const other = `${h}1`
  const cases = [
    surfaceCompat(h, cert(other, ALLC), REL),                                // another host build
    surfaceCompat(h, cert(h, ALLC), '0.1.0-otherrel'),                       // another CCR release
    surfaceCompat(h, cert(h, ALLC), null),                                   // a dev load has no release id: never certified
    surfaceCompat(h, cert(h, ALLC, { invalidated: 'S3 FAIL on replay' }), REL),
    surfaceCompat(h, JSON.stringify({ schema: 'ccr-compat-cert/0', host: h, release: REL, surfaces: ALLC }), REL),
    surfaceCompat(h, '{not json', REL),
  ]
  for (const v of cases) {
    expect(v.basis).toBe('unknown')
    expect(SURFACES.some(s => v.ok[s])).toBe(false)
    expect(effectiveModes(DEFAULT_MODES, v.ok, true).subagent).toBe('shadow')
  }
})

test('only the state "certified" enforces: provisional, shadow, unknown and a missing surface all observe', () => {
  const h = fresh()
  const v = parseCompatCert(cert(h, { main: 'provisional', subagent: 'shadow', unit: 'certified' }), h, REL)!
  expect(v.ok).toEqual({ main: false, subagent: false, unit: true, project: false })
  expect(v.states.project).toBe('unknown')
})

test('the pre-AutoCompat boolean form is unchanged: false shadows every enforce and keeps the old status line', () => {
  const eff = effectiveModes(DEFAULT_MODES, false, true)
  expect(eff.subagent).toBe('shadow')
  expect(eff.unit).toBe('shadow')
  const cs = compatStatus('2.1.999', false, DEFAULT_MODES)
  expect(cs.status).toBe('CCR SHADOW: host 2.1.999 not in COMPAT')
  expect(compatStatus('2.1.999', true, DEFAULT_MODES).status).toBe(null)
})

test('an uncertified host with every surface off has nothing to degrade: no status, radius null', () => {
  const off = { subagent: 'off', main: 'off', unit: 'off' } as const
  const cs = compatStatus(fresh(), surfaceCompat(fresh(), null, REL).ok, off, true)
  expect(cs.status).toBe(null)
  expect(cs.radius).toBe(null)
})
