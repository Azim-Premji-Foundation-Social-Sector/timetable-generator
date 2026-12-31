// Master Data lists: shown as a tree under Master Data in the side menu (MasterNavTree).
// `look` gives display names for linked records: look.school(name), look.programme(name).
const yesNo = (v) => (v ? 'Yes' : '')
const NONE = { label: '—', value: '' }

export const MASTER_GROUPS = [
  { group: 'Academic structure', icon: 'lucide-graduation-cap', lists: ['schools', 'programmes', 'cohorts'] },
  { group: 'Resources', icon: 'lucide-building-2', lists: ['rooms', 'faculty'] },
]
// Slots are not a Master Data list: they are kept in each semester plan (Semester plan setup).

// School is not asked (APU feedback): the server fills in the school of a school user who edits one school
// (school_scope._fill_school). Someone who edits several picks it; `opts.mySchools` lists those, else it is empty.
const pickSchool = (opts) => ({
  fieldname: 'school', label: 'School', type: 'select', options: opts.mySchools || [], depends: () => !!opts.mySchools?.length,
})

// `upload: false` hides Upload Excel and Copy from a semester plan while that list is open: these small lists are
// kept by hand (a one-time upload is done on the server). Only cohorts, rooms and faculty upload. No intro text (APU feedback).
export function masterLists(look, opts) {
  return {
    schools: {
      label: 'Schools', single: 'school', upload: false, icon: 'lucide-landmark', doctype: 'TT School', order: 'school_code asc',
      fields: ['school_code', 'school_name', 'disabled'],
      search: ['school_code', 'school_name'],
      columns: [
        { key: 'school_code', label: 'Code', width: 7, sticky: true, class: 'font-medium text-ink-gray-9' },
        { key: 'school_name', label: 'School name', width: 22 },
        { key: 'disabled', label: 'Disabled', width: 6, format: (r) => yesNo(r.disabled) },
      ],
      form: [
        { fieldname: 'school_code', label: 'School code', reqd: true, setOnly: true, placeholder: 'SOD', description: 'Cannot be changed later.' },
        { fieldname: 'school_name', label: 'School name', full: true, placeholder: 'School of Development' },
        { fieldname: 'disabled', label: 'Disabled', type: 'check' },
      ],
    },
    programmes: {
      label: 'Programmes', single: 'programme', upload: false, icon: 'lucide-book-marked', doctype: 'TT Programme Master', order: 'meeting_id asc',
      // Meeting ID is what the Course Plan's meeting_id and Meeting Slots use. School and Level
      // are not shown (APU feedback); values already stored are kept and still decide school-scoped editing.
      fields: ['meeting_id', 'program_name', 'disabled'],
      search: ['meeting_id', 'program_name'],
      columns: [
        { key: 'meeting_id', label: 'Meeting ID', width: 9, sticky: true, class: 'font-medium text-ink-gray-9' },
        { key: 'program_name', label: 'Programme name', width: 20 },
        { key: 'disabled', label: 'Disabled', width: 6, format: (r) => yesNo(r.disabled) },
      ],
      form: [
        { fieldname: 'meeting_id', label: 'Meeting ID', reqd: true, setOnly: true, placeholder: 'MADEV' },
        { fieldname: 'program_name', label: 'Programme name', placeholder: 'MA Development' },
        pickSchool(opts),
        { fieldname: 'disabled', label: 'Disabled', type: 'check' },
      ],
    },
    cohorts: {
      label: 'Cohorts', single: 'cohort', icon: 'lucide-users', doctype: 'TT Cohort', order: 'cohort_id asc',
      fields: ['cohort_id', 'programme', 'school', 'disabled'],
      search: ['cohort_id'],
      columns: [
        { key: 'cohort_id', label: 'Cohort ID', width: 9, sticky: true, class: 'font-medium text-ink-gray-9' },
        { key: 'programme', label: 'Programme', width: 14, format: (r) => look.programme(r.programme) },
        { key: 'school', label: 'School', width: 10, format: (r) => look.school(r.school) },
        { key: 'disabled', label: 'Disabled', width: 6, format: (r) => yesNo(r.disabled) },
      ],
      form: [
        { fieldname: 'cohort_id', label: 'Cohort ID', reqd: true, setOnly: true, placeholder: 'MADEV26' },
        { fieldname: 'programme', label: 'Programme', type: 'select', options: [NONE, ...opts.programmes] },
        { fieldname: 'disabled', label: 'Disabled', type: 'check' },
      ],
    },
    rooms: {
      label: 'Classrooms & labs', single: 'room', icon: 'lucide-door-open', doctype: 'TT Room Master', order: 'room_id asc',
      fields: ['room_id', 'room_name', 'building', 'room_type', 'capacity', 'lab_type', 'layouts', 'lab_layouts', 'disabled'],
      search: ['room_id', 'room_name', 'building', 'lab_type', 'layouts', 'lab_layouts'],
      columns: [
        { key: 'room_id', label: 'Room ID', width: 8, sticky: true, class: 'font-medium text-ink-gray-9' },
        { key: 'room_name', label: 'Room name', width: 16 },
        { key: 'building', label: 'Building', width: 10 },
        { key: 'room_type', label: 'Type', width: 7 },
        { key: 'capacity', label: 'Capacity', width: 6, align: 'right' },
        { key: 'lab_type', label: 'Lab type', width: 8 },
        // two layouts, as the Course Plan's preferred_theory_layouts / preferred_lab_layouts
        { key: 'layouts', label: 'Room layout', width: 10, type: 'chips' },
        { key: 'lab_layouts', label: 'Lab layout', width: 10, type: 'chips' },
        { key: 'disabled', label: 'Disabled', width: 6, format: (r) => yesNo(r.disabled) },
      ],
      form: [
        { fieldname: 'room_id', label: 'Room ID', reqd: true, setOnly: true, placeholder: 'B3-1-08' },
        { fieldname: 'room_name', label: 'Room name', placeholder: 'Hampi 108' },
        { fieldname: 'building', label: 'Building' },
        { fieldname: 'room_type', label: 'Type', type: 'select', options: [{ label: 'Classroom', value: 'CLASSROOM' }, { label: 'Lab', value: 'LAB' }] },
        { fieldname: 'capacity', label: 'Capacity', type: 'int', reqd: (f) => f.room_type === 'CLASSROOM' },
        { fieldname: 'lab_type', label: 'Lab type', reqd: true, depends: (f) => f.room_type !== 'CLASSROOM' },
        { fieldname: 'layouts', label: 'Room layout', type: 'tags', case: 'upper', options: opts.layouts, depends: (f) => f.room_type !== 'LAB' },
        { fieldname: 'lab_layouts', label: 'Lab layout', type: 'tags', case: 'upper', options: opts.layouts, depends: (f) => f.room_type !== 'CLASSROOM' },
        { fieldname: 'disabled', label: 'Disabled', type: 'check' },
      ],
    },
    faculty: {
      label: 'Faculty', single: 'faculty member', icon: 'lucide-user-round', doctype: 'TT Faculty Master', order: 'faculty_name asc',
      // Meeting ID instead of School (APU feedback); a school already stored is kept and still decides school-scoped editing
      fields: ['faculty_id', 'faculty_name', 'meeting_ids', 'disabled'],
      search: ['faculty_id', 'faculty_name', 'meeting_ids'],
      columns: [
        { key: 'faculty_name', label: 'Name', width: 14, sticky: true, class: 'font-medium text-ink-gray-9' },
        { key: 'faculty_id', label: 'Email (ID)', width: 18 },
        { key: 'meeting_ids', label: 'Meeting ID', width: 10, type: 'chips' },
        { key: 'disabled', label: 'Disabled', width: 6, format: (r) => yesNo(r.disabled) },
      ],
      form: [
        { fieldname: 'faculty_id', label: 'Email (faculty ID)', type: 'email', reqd: true, setOnly: true, placeholder: 'name@apu.edu.in' },
        { fieldname: 'faculty_name', label: 'Name' },
        { fieldname: 'meeting_ids', label: 'Meeting ID', type: 'tags', case: 'upper', options: opts.meetingIds },
        pickSchool(opts),
        { fieldname: 'disabled', label: 'Disabled', type: 'check' },
      ],
    },
  }
}
