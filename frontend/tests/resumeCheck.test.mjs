import test from 'node:test'
import assert from 'node:assert/strict'
import { checkResume, scanResume } from '../src/resumeCheck.ts'
import { detect } from '../src/skillPlan.ts'

const formats = {
  'student with no work history': 'Sam Tan\nEducation\nNational University of Singapore BEng 2025 – 2029\nProjects\nBuilt a Python task tracker with a React frontend and SQL database.',
  'skills first with table columns': 'Skills | C++17, SQL | Languages | English\nWork Experience | Embedded Engineer 2021–Present | Redesigned firmware\nEducation | Diploma in Computing 2018',
  'no conventional headings': 'J. Doe | jd@example.org\nAcme Software Developer May 2023 - now\nCreated a React booking calendar and managed releases for the team.',
  'redacted CV without dates': 'Personal Projects\n• Built a scheduling tool with React and TypeScript\n• Tested it on multiple devices\nTechnical Skills\nReact, TypeScript and Python',
  'compressed PDF layout': 'SAM LEE   EDUCATION National University of Singapore 2024-2028 BEng. PROJECTS Built a web application with React and Python and wrote tests.',
  'no years and no job history': 'Student\nEDUCATION\nSingapore Polytechnic, Diploma in Information Technology\nCOURSEWORK\nDesigned an interactive dashboard in Python for the class project.',
  'project before education': 'Portfolio:\nPrototyped a water meter with a microcontroller and C++.\nAcademic Background:\n2024 – 2028 Bachelor of Engineering, Singapore',
  'experienced career switcher': 'Professional experience\nStore manager 2019 to 2024\nManaged a team of six across two branches. Reduced delivery errors by 10%.\nTraining\nSQL and data visualisation',
  'degree and skills without internships': 'Alex Lee\nEducation\nNational University of Singapore, Computer Engineering (2026 – 2030)\nSkills\nPython, C++, SQL, Git and Linux',
  'resume referencing a job description': 'Education\nUniversity of Example 2024 - 2028 Bachelor of Computing\nProjects\nBuilt a Python tool that compares a resume with a job description and extracts relevant skills.'
}
for (const [kind,text] of Object.entries(formats)) {
  test('accepts ' + kind,()=>assert.equal(checkResume(text),null))
}
const letter = 'Dear Hiring Manager,\nI am writing to apply for the Python developer internship. My university projects from 2024 to 2026 used React, SQL and Python. I built dashboards and improved accuracy. Thank you for considering my application.\nYours sincerely,\nSam'
const invalid = {
  'a cover letter with many real skills':letter,
  'a letter without greeting': "I'm applying for the developer internship. I built a Python app at NUS in 2024 and managed a database in 2025. You can reach me at sam@example.org.",
  'a combined letter and resume':letter+'\n'+formats['student with no work history'],
  'a pasted job post': 'Job description\nSoftware Engineer Intern 2025 – 2026. Work experience required. Education: university degree. Skills: Python, React and SQL.',
  'a recruiting post': 'We are looking for a data engineer. Skills: Python and SQL. Education: University degree from 2024 or 2025. Projects: Built APIs.',
  'a skill list': 'Python, JavaScript, Java, Go, React, TypeScript, Rust, Git, C++, C#, AWS, Azure, SQL, Java, Kotlin, Docker, Linux and Pandas',
  'unstructured note': 'I really enjoy the Python programming language and would like to learn SQL and JavaScript for my future career in software engineering.',
  'empty sections': 'Education\nWork experience\nProjects\nSkills\nPython, SQL, Java, C++, C#, AWS, JavaScript, TypeScript, React, Git, Pandas',
  'an image-only document':'   \n ',
  'an oversized document':'a'.repeat(100001)
}
for (const [kind,text] of Object.entries(invalid)) {
  test('rejects '+kind+' before skill detection',()=>{
    const result = scanResume(text,['Python','React'],()=>assert.fail('skill detection called'))
    assert.ok(result.error)
    assert.deepEqual(result.skills,[])
  })
}
test('extracts only the skills present after checking the resume',()=>{
  const result = scanResume(formats['student with no work history'],['Python','SQL','React','C++'],detect)
  assert.deepEqual(result,{error:null,skills:['Python','SQL','React']})
})
test('never replaces a profile with an empty scan',()=>{
  assert.match(scanResume(formats['experienced career switcher'],['C++'],detect).error,/no supported skills/)
})
test('accepts designer headings with spaced letters',()=>{
  assert.equal(checkResume('E D U C A T I O N\nBachelor of Engineering, Singapore\nP R O J E C T S\nBuilt a Python controller that runs on simulated sensor data.'),null)
})
test('a narrative of dated achievements alone does not establish a resume',()=>{
  assert.ok(checkResume('In 2024 our team developed a Python app. In 2025 the developer improved performance and moved it to a new SQL database.'))
})
for (const [kind,heading] of [
  ['lab handout','Studio 1. Equipment needed. Lab journal questions. In this lab you will assemble a circuit.'],
  ['lecture notes','Lecture 2. Learning objectives. Students should explain C variables.'],
  ['course worksheet','Tutorial sheet. Answer the following questions. Exercise 3.'],
  ['assignment','Assignment brief. Submission instructions. Implement a Python function.']
]) {
  test('rejects '+kind+' even when it also contains dates and skills',()=>{
    const sample = heading + '\nPrepared by Example University 2024-2025\nProjects\nBuilt a sensor with embedded C.\nSkills\nC and Python'
    const result = scanResume(sample,['C','Python'],()=>assert.fail('detector called'))
    assert.match(result.error,/course material/)
    assert.deepEqual(result.skills,[])
  })
}
test('keeps C when described in an actual student resume',()=>{
  const cv = 'Alex Smith\nEducation\nNUS 2025 - 2029 Bachelor of Engineering\nProjects\nCG2111A Studio 1. Built an Arduino GPIO controller in Embedded C. Tested the timing with a logic analyser.'
  assert.deepEqual(scanResume(cv,['C','C++','Python'],detect),{error:null,skills:['C']})
})
