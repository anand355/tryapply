import test from 'node:test'
import assert from 'node:assert/strict'
import { detect, coverage, priority, planFor, lessons } from '../src/skillPlan.ts'
const skills = Object.keys(lessons)
test('separates similar languages and handles punctuation', () => {
  assert.deepEqual(detect('C++17, JavaScript, GitHub',skills).sort(),['C++','GitHub','JavaScript'])
  assert.deepEqual(detect('C#, C and C++',skills).sort(),['C','C#','C++'])
  assert.deepEqual(detect('React.js and TypeScript',skills).sort(),['React','TypeScript'])
})
test('recognises aliases and avoids fragments', () => {
  assert.deepEqual(detect('go to market with Django and MySQL',skills).sort(),['Django','SQL'])
  assert.deepEqual(detect('Golang, ML, PyTorch',skills).sort(),['Go','Machine Learning','PyTorch'])
})
test('unknown coverage is distinct from no matches', () => {
  assert.equal(coverage([],['Git']).score,null)
  assert.equal(coverage(['Git'],[]).score,0)
  assert.equal(coverage(['Git','Git','C#'],['Git']).score,50)
})
test('prioritises explicit requirements and omits matched skills', () => {
  const desc = 'Python preferred. SQL required. Familiarity with React.'
  const {gaps} = coverage(['Git','React','SQL','Python'],['Git'])
  const plan = planFor(gaps,desc)
  assert.deepEqual(plan.map(step => step.skill),['SQL','React','Python'])
  assert.equal(priority('SQL','SQL is not required.'),2)
  assert.equal(priority('Git','GitHub is required'),1)
  assert.equal(planFor(['New skill'], '')[0].tasks.length,2)
})
