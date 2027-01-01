import test from 'node:test'
import assert from 'node:assert/strict'
import { phases, route, link, practice, focusLine } from '../src/jobPrep.ts'
import { coverage, planFor } from '../src/skillPlan.ts'

const role = {
  title: 'C++ Software Engineer Intern (Control)', company: 'Demo', job_id: 158,
  skills: ['C++','Deep Learning','Linux'], location: 'Singapore', status: 'Active', url: null
}
test('every stage has a reloadable URL for its listing', () => {
  assert.equal(new Set(phases).size,4)
  phases.forEach((_,i) => assert.deepEqual(route(link(158,i)),{id:158,stage:i}))
  assert.deepEqual(route(link()), {id:0,stage:0})
  assert.deepEqual(route('#/jobmaxxing/38'), {id:38,stage:0})
  for (const url of ['','#/internships','#/jobmaxxing/-1','#/jobmaxxing/123/5','#/jobmaxxing/bad']) {
    assert.equal(route(url),null)
  }
})
test('a missing required skill guides the project and the interview', () => {
  const {have,gaps,score} = coverage(role.skills,['C++'])
  assert.equal(score,33)
  const plan = planFor(gaps,'Deep Learning is optional. Linux is required.')
  const prep = practice(role,'',have,plan.map(row => row.skill))
  assert.deepEqual(prep.use, ['Linux','C++'])
  assert.match(prep.name,/sensor/)
  assert.equal(prep.project.length,3)
  assert.equal(prep.questions.length,4)
  assert.ok(prep.questions[0][1].includes(role.title))
  assert.match(prep.questions[0][1],/Demo/)
  assert.match(prep.questions[2][1],/Linux/)
  assert.ok(prep.questions[3][1].includes('C++'))
})
test('changing role changes the scenario', () => {
  const a = practice(role,'',[],[])
  const b = practice({...role,title:'Data Engineer Intern'},'',[],[])
  assert.notEqual(a.questions[1][1],b.questions[1][1])
  assert.match(b.name,/pipeline/)
})
test('generic titles can use the description', () => {
  const focus = focusLine('Our mission is to build products.\n• Develop machine learning models for traffic cameras.')
  assert.equal(focus,'Develop machine learning models for traffic cameras.')
  const prep = practice({...role,title:'Intern'},focus,['Python'],[])
  assert.match(prep.name,/model/)
  assert.deepEqual(prep.use,['Python'])
})
test('missing text and skills still allow practice without an invented score', () => {
  assert.equal(focusLine(''), '')
  assert.equal(coverage([],[]).score,null)
  const fallback = practice({...role,title:'Intern',skills:[]},'',[],[])
  assert.deepEqual(fallback.use,[])
  assert.doesNotMatch(JSON.stringify(fallback), /undefined|null/)
  assert.match(fallback.name,/Prototype/)
})
test('a role with a generic title and no description can still use specialised tags', () => {
  const prep = practice({...role,title:'Intern',skills:['Machine Learning']},'',[],['Machine Learning'])
  assert.match(prep.name,/model/)
})
