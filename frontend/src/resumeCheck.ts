// Use the content, never a file name, a particular layout or a required heading order.
export function checkResume(input: string) {
  if (input.length > 100000) return "This document is too long. Choose just your resume."
  const clean = input.normalize("NFKC").replace(/[\u200b\u00ad\ufeff]/g,"").replace(/[’‘]/g,"'")
  const t = clean.replace(/\s+/g," ").trim()
  if (!t || !/\p{L}/u.test(t)) return "No readable text found. Use a text PDF, a Word document or paste your full resume."
  // Look for instructional context, not course codes or programming language names.
  const teaching = [
    /\b(?:lab(?:oratory)? (?:journal questions?|manual|worksheet|instructions?|handout|sheet|report)|lab session|lecture notes|tutorial sheet|problem set|assignment brief|course syllabus|marking scheme|grading rubric|exam paper|examination paper)\b/i,
    /\b(?:in this (?:lab|laboratory|exercise|tutorial|lecture|assignment|practical)|by the end of this (?:session|lecture|lab)|students (?:must|will|should)|you will (?:learn|implement|construct|assemble|write|submit))\b/i,
    /\b(?:learning (?:objectives|outcomes)|(?:lab |experiment )?objectives(?=\s*:)|equipment (?:needed|required)|materials (?:needed|required)|pre[- ]lab|post[- ]lab|submission instructions|answer (?:all|the following) questions)\b/i,
    /\b(?:exercise|studio|experiment|tutorial|lecture|question|problem|assignment|lab|practical)\s+(?:\d{1,3}|[a-f])\b/i,
    /\b(?:prepared by|consult your (?:TA|tutor)|ask your (?:TA|tutor)|submit your (?:answers|work|code)|show your working|write your answers|record your observations)\b/i
  ]
  const signals = teaching.filter(rule => rule.test(t)).length
  const handout = signals >= 3 || (signals >= 2 && (teaching[0].test(t) || teaching[1].test(t) || teaching[2].test(t)))
  if (handout) return "This looks like course material. Upload your resume instead. You can describe your lab projects in your resume."
  const letter = /\b(?:dear\s+(?:hiring|recruit(?:ing|er|ment)?|sir|madam|mr\b|mrs\b|ms\b|dr\b|team|selection|talent|human resources)|to whom it may concern|please (?:accept|consider|find attached) (?:my|this) (?:application|r[eé]sum[eé]|cv)|thank you for (?:considering my|your (?:time|consideration))|i (?:would )?welcome the opportunity to (?:discuss|interview)|i look forward to (?:hearing from|speaking with|discussing)|(?:i am|i'm|i was) (?:writing|excited|delighted|pleased|eager|thrilled|reaching out) (?:to |in order to )(?:apply|express|submit|be considered|join your)|i (?:wish|want|would like) to (?:apply for|apply to|express my interest)|i am interested in (?:the .{1,50} (?:position|role|internship)|joining your)|please consider me for|i(?: am|'m) applying for|my application for (?:the|a|an))\b/i
  const greeting = /(?:^|\n)\s*(?:dear|hello|hi)\s+[^,\n]{1,70}[,:]/i
  const signOff = /\b(?:yours (?:sincerely|faithfully)|sincerely|best regards|kind regards|warm regards)\s*[,.]?\s*.{0,100}$/i
  const letterHeading = /(?:^|\n)\s*(?:cover(?:ing)? letter|letter of (?:motivation|application)|re\s*:\s*application for)\b/i
  if (letterHeading.test(clean) || letter.test(t) || greeting.test(clean) || signOff.test(t)) {
    return "This looks like a cover letter. Upload or paste only your resume, without an introductory letter."
  }
  const jobHeading = /(?:^|\n)\s*(?:job description|job responsibilities|about the role|what we offer|job requirements|application instructions)\s*(?:$|\n|:)/i
  if (jobHeading.test(clean) || /\b(?:we(?:'re| are) (?:looking for|hiring|seeking)|what you(?:'ll| will) (?:do|bring|be working on)|how to apply|apply now|the ideal candidate|what we(?:'re| are) looking for|equal opportunity employer)\b/i.test(t) ||
      (/\b(?:requirements|qualifications)\b/i.test(t) && /\b(?:responsibilities|candidates must|preferred qualifications|you will)\b/i.test(t))) {
    return "This looks like a job posting. Use your own resume to create a skill profile."
  }
  const unclear = "Could not confirm this is a resume. Include your education, projects or work history, with dates and details of what you did. Try pasting the full text if the layout is unusual."
  if (t.length < 95 || (t.match(/\p{L}+/gu)?.length ?? 0) < 13) return unclear

  const degree = /\b(?:university|college|polytechnic|institute of technology|bachelor|master of|diploma|undergraduate|ph\.?d|b\.?\s?(?:sc|eng|tech|s)|m\.?\s?(?:sc|eng|tech)|nus|ntu|sutd|smu|gpa|cgpa|honours|a[- ]levels)\b/i.test(t)
  const role = /\b(?:intern(?:ship)?|trainee|engineer|developer|manager|assistant|officer|associate|analyst|designer|coordinator|technician|researcher|consultant|executive|specialist|scientist|tutor|volunteer|lead|founder|apprentice)\b/i.test(t)
  const contact = /@[\w.-]+\.\w{2,}|(?:linkedin\.com\/in|github\.com)\/[\w-]+|(?:\+?\d{1,3}[ -])?\b[3689]\d{3}[ -]?\d{4}\b/i.test(t)
  const years = t.match(/\b(?:19[6-9]\d|20[0-4]\d)\b/g) ?? []
  const dated = years.length > 0
  const history = years.length >= 2 || (dated && /\b(?:present|current|ongoing|expected|graduat(?:ed|ion|ing))\b/i.test(t))
  const achievement = /\b(?:built|wrote|led|created|developed|designed|deployed|automated|analysed|analyzed|implemented|tested|maintained|improved|reduced|delivered|organised|organized|managed|worked|collaborated|optimized|optimised|conducted|assisted|coordinated|contributed|supported|increased|integrated|programmed|engineered|trained|mentored|taught|presented|researched|prototyped|constructed|published|achieved|achieving|building|developing|managing|leading)\b/gi
  const actions = (t.match(achievement) ?? []).length
  const bullets = (clean.match(/[•▪●➢‣]|(?:^|\n)\s*[-*]\s+/g) ?? []).length
  const categories = [
    /education|academic (?:background|history|qualifications)|academic record|studies|qualifications|training/,
    /(?:professional |relevant |industry |work |employment |prior |internship |career )?experiences?|employment(?: history)?|work history|career history|internships?/,
    /(?:personal |academic |selected |technical |key |side |engineering |course )?projects?|portfolio|coursework|research(?: experience)?/,
    /(?:technical |key |core |professional |programming )?skills|technologies|tech stack|core competencies|programming languages|toolkit|tools (?:and|&) technologies|expertise/,
    /leadership|volunteering|co[- ]curricular activities|extracurricular(?: activities)?|certifications?|awards|achievements|publications|activities/
  ]
  // A PDF may give us columns in the wrong order or join headings to body text.
  const headings = clean.split(/[\r\n|•▪:]+/).map(line => line.trim().replace(/\s+/g," ").replace(/\b(?:[A-Z] ){3,}[A-Z]\b/g,word=>word.replace(/ /g,"")))
  const sections = categories.filter(re => {
    const header = new RegExp("^(?:" + re.source + ")(?:$|\\s+[-–—/&])","i")
    const caps = new RegExp("\\b(?:" + re.source + ")\\b","gi")
    return headings.some(line => header.test(line)) ||
      (t.match(caps) ?? []).some(word => word === word.toUpperCase())
  }).length
  const entry = actions > 0 || bullets >= 2
  const timeline = history && (role || degree || actions >= 2)
  const range = /\b(?:19|20)\d{2}\s*(?:-|–|—|to)\s*(?:[a-z]{3,9}\s+)?(?:(?:19|20)\d{2}|present|current|now)\b/i.test(t)
  const structured = (sections >= 2 && (degree || dated || role) && (entry || (degree && dated))) ||
    (sections >= 1 && (timeline || (degree && contact && entry))) ||
    (timeline && (contact || bullets > 0 || range) && (entry || degree)) ||
    (contact && dated && (role || degree) && actions > 0) ||
    (sections >= 2 && actions >= 2 && (contact || bullets >= 2))
  // Reject narrative applications even when they mention degrees, employers and dates.
  const prose = (t.match(/\b(?:I|I'm|I've|my)\b/gi) ?? []).length
  if ((prose >= 4 && sections < 2 && bullets < 2) || (prose >= 2 && !sections && !bullets)) return unclear
  return structured ? null : unclear
}

export function scanResume(text: string, options: string[], detect: (s:string, catalog:string[]) => string[]) {
  const error = checkResume(text)
  if (error) return {error,skills:[]}
  const skills = detect(text,options)
  return {error:skills.length ? null : "Resume recognised, but no supported skills were found. Check the text and include your technical skills.",skills}
}
