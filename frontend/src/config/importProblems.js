// Course_Plan import: a plain title and "how to fix" for each kind of problem the preview reports
// (row codes from course_plan._plan_items / _school_note, issue codes from master_checks).

const MD = 'Master Data'

export const PROBLEMS = {
  // rows that are skipped
  duplicate: {
    title: 'Listed more than once',
    fix: 'Keep one row for each Course_ID and section_number. Only the first row is imported.',
  },
  bad_section_number: {
    title: 'Section number is not a number',
    fix: 'Enter a whole number in section_number, for example 1.',
  },
  not_your_school: {
    title: "School you can't upload",
    fix: 'Upload only courses of your own schools, or ask the Programme Office to upload this row.',
  },
  // checks on the Course Plan after the import: the import goes ahead, fix these before generating
  unknown_school: { title: `School not in ${MD}`, fix: `Use a school code from ${MD} → Schools, or add the school there.` },
  unknown_programme_master: {
    title: `Meeting ID not in ${MD}`,
    fix: `Use a Meeting ID from ${MD} → Programmes in the meeting_id column, or add it there.`,
  },
  unknown_cohort: {
    title: `Cohort not in ${MD}`,
    fix: `Use cohort IDs from ${MD} → Cohorts in required_cohorts and optional_cohorts, or add the cohort there.`,
  },
  room_capacity_master: {
    title: 'No classroom big enough',
    fix: `Lower required_room_capacity, or add a bigger classroom in ${MD} → Classrooms & labs.`,
  },
  lab_capacity_master: {
    title: 'No lab big enough',
    fix: `Lower required_room_capacity, or add a bigger lab of that lab type in ${MD} → Classrooms & labs.`,
  },
  room_attr_master: {
    title: 'Building or room layout not found',
    fix: `Use buildings and room layouts that exist in ${MD} → Classrooms & labs (preferred_theory_buildings, preferred_theory_layouts).`,
  },
  lab_attr_master: {
    title: 'Lab type, building or lab layout not found',
    fix: `Use a lab type, buildings and lab layouts that exist in ${MD} → Classrooms & labs (required_lab_type, preferred_lab_buildings, preferred_lab_layouts).`,
  },
  room_not_in_master: { title: `Room not in ${MD}`, fix: `Add the room in ${MD} → Classrooms & labs.` },
  category_multi_school: {
    title: 'Category used by more than one school',
    fix: 'Give each school its own category, or mark the category as cross-school on the Categories page.',
  },
  category_unused: {
    title: 'Category not used by any course',
    fix: 'Use the category on a course, or leave it out of the Categories sheet.',
  },
  no_master_data: {
    title: `${MD} not checked`,
    fix: `Set the campus in Semester plan setup and fill in its ${MD}.`,
  },
}

export function problemInfo(code, fallback = '') {
  return PROBLEMS[code] || { title: fallback || 'Problem', fix: '' }
}

// one CSV line per problem, for the "Download problems" button
export function problemsCsv(skipped, issues) {
  // a cell starting with = + - @ (or tab / CR) would run as a formula in Excel: a leading ' keeps it as text
  const q = (v) => {
    const t = String(v ?? '')
    return `"${(/^[=+\-@\t\r]/.test(t) ? `'${t}` : t).replace(/"/g, '""')}"`
  }
  const lines = [['What happens', 'Sheet', 'Row', 'Course or item', 'Problem', 'Details', 'How to fix']]
  for (const r of skipped) {
    const p = problemInfo(r.code)
    lines.push(['Row skipped', r.sheet, r.row, r.key, p.title, r.message, p.fix])
  }
  for (const i of issues) {
    const p = problemInfo(i.code)
    lines.push([i.level === 'error' ? 'Fix before generating' : 'Note', i.sheet, '', i.ref, p.title, i.message, p.fix])
  }
  return lines.map((l) => l.map(q).join(',')).join('\r\n')
}
