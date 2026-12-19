// Run with Node 22 using node --experimental-strip-types web/src/lib/router.test.mjs
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import catalog from '../data/catalog.json' with { type: 'json' }
import { normalize, presets, recommendAgent, routeCommand, routeQuery, searchSkills } from './router.ts'

test('the verified atlas and the pack lists reference the same skill slugs', () => {
  const { metrics, categories, skills, packs, subagentGroups } = catalog
  assert.equal(skills.length, 155)
  assert.equal(categories.length, 16)
  assert.equal(metrics.quarantinedStubs, 184)
  assert.equal(metrics.cliSubcommandsCount, 21)
  assert.equal(subagentGroups.flatMap(g => g.agents).length, 16)
  assert.equal(packs.length, 7)
  assert.equal(new Set(packs.flatMap(p => p.skills)).size, 95)
  assert.deepEqual(packs.map(p => p.skills.length), [12, 22, 22, 10, 14, 7, 8])
  for (const category of categories) {
    assert.equal(skills.filter(s => s.category === category.id).length, category.count)
  }
  skills.forEach((s, i) => {
    assert.equal(s.code, String(i + 1).padStart(3, '0'))
    assert.equal(s.index, i + 1)
    assert.deepEqual(s.packs, packs.filter(p => p.skills.includes(s.slug)).map(p => p.slug))
    assert.doesNotMatch(s.path, /_incubator/)
    assert.equal(routeQuery(s.slug).results[0]?.skill.slug, s.slug)
  })
})

test('each bilingual preset routes to the relevant sources and role', () => {
  const expected = [
    ['frontend_architect', 'dashboard-tables-charts-architecture', 'nextjs-app-router-deep-dive'],
    ['appsec_diff_reviewer', 'mcp-streamable-http-oauth-security', 'external-content-sanitizer', 'fastapi-async-sqlalchemy2-production'],
    ['database_architect', 'drizzle-orm-postgres-performance', 'database-design'],
    ['architecture_challenger', 'context-engineering-and-subagents'],
    ['devops_engineer', 'observability-and-instrumentation', 'terraform-modular-iac'],
  ]
  expected.forEach(([role, ...slugs], i) => {
    const query = presets[i][1]
    const result = routeQuery(query)
    assert.equal(result.bypassed, false)
    assert.equal(result.results.length, 3)
    assert.equal(recommendAgent(query, result.results[0].skill).id, role)
    for (const slug of slugs) assert.ok(result.results.some(r => r.skill.slug === slug), slug)
    for (const hit of result.results) {
      assert.ok(hit.score > 0 && hit.score <= 100)
      assert.ok(hit.matchedReasons.length > 0)
    }
  })
})

test('bypass respects engineering terms and distinguishes empty input', () => {
  for (const query of [presets[5][1], 'hi', 'thanks a lot', 'thank you', 'lgtm', 'looks good to me',
    'OK', 'bạn khỏe không?', 'Xin chào', 'cảm ơn', 'Fix a typo in the help text', 'Đổi tên biến trong vòng lặp']) {
    const result = routeQuery(query)
    assert.equal(result.bypassed, true, query)
    assert.ok(result.bypassReason)
    assert.deepEqual(result.results, [])
  }
  for (const query of ['hello, fix FastAPI', 'cảm ơn, kiểm thử React', 'ok, audit OAuth']) {
    const result = routeQuery(query)
    assert.equal(result.bypassed, false)
    assert.ok(result.results.length)
  }
  assert.deepEqual(routeQuery('   '), { bypassed: false, bypassReason: '', results: [] })
  assert.deepEqual(routeQuery('zzzzzzzzzz').results, [])
})

test('atlas and routing fold accents, handle plurals and intersect concepts', () => {
  assert.equal(normalize('ĐIỀU PHỐI'), 'dieu phoi')
  for (const query of ['bảo mật', 'giao diện', 'cơ sở dữ liệu', 'điều phối', 'kiểm thử', 'xác thực']) {
    assert.ok(searchSkills(query).length > 0)
    assert.deepEqual(searchSkills(query), searchSkills(normalize(query)))
  }
  for (const [singular, plural] of [['query', 'queries'], ['table', 'tables'], ['endpoint', 'endpoints'],
    ['migration', 'migrations'], ['subagent', 'subagents'], ['database', 'databases'], ['skill', 'skills']]) {
    assert.deepEqual(routeQuery(plural), routeQuery(singular))
  }
  assert.ok(searchSkills('bảo mật OAuth').some(s => s.slug === 'mcp-streamable-http-oauth-security'))
  assert.ok(searchSkills('brutalist-skill').some(s => s.slug === 'industrial-brutalist-ui'))
  assert.equal(searchSkills(' ').length, 155)
})

test('CLI snippets keep punctuation and shell metacharacters in one literal argument', () => {
  for (const query of ['plain text', "it's ready!", '$HOME $(echo wrong) `echo wrong` "quoted" \\end', '--help']) {
    const args = routeCommand(query).slice('./bin/agents-kit route '.length)
    const check = query.startsWith('-')
      ? '[ "$#" -eq 2 ] && [ "$1" = -- ] && [ "$2" = "$expected" ]'
      : '[ "$#" -eq 1 ] && [ "$1" = "$expected" ]'
    execFileSync('/bin/sh', ['-c', 'set -- ' + args + '\n' + check], {
      env: { expected: query }, stdio: 'inherit',
    })
  }
})
