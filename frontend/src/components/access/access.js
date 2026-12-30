// Helpers shared by the People access screens.

// MultiSelect options for schools, limited to the person's campuses (none chosen: every campus)
export function schoolOptionsFor(schools, campuses = []) {
  const limit = new Set(campuses)
  const multiCampus = new Set(schools.map((s) => s.campus)).size > 1
  return schools
    .filter((s) => !limit.size || limit.has(s.campus))
    .map((s) => ({
      label: multiCampus ? `${s.school_code} · ${s.campus}` : s.school_code,
      value: s.name,
      description: s.school_name && s.school_name !== s.school_code ? s.school_name : undefined,
    }))
}

// short label for a tagged school (its code, plus campus when there are several campuses)
export function schoolLabeller(schools) {
  const by = Object.fromEntries(schools.map((s) => [s.name, s]))
  const multiCampus = new Set(schools.map((s) => s.campus)).size > 1
  return (name) => {
    const s = by[name]
    if (!s) return name
    return multiCampus ? `${s.school_code} · ${s.campus}` : s.school_code
  }
}

// the states a person can be in, in the order the status filter lists them
export const STATUS = {
  active: { key: 'active', label: 'Active', theme: 'green' },
  attention: { key: 'attention', label: 'Needs school level access', theme: 'amber' },
  none: { key: 'none', label: 'No access', theme: 'gray' },
  disabled: { key: 'disabled', label: 'Disabled', theme: 'gray' },
}

// accounts whose access was removed stay on the list, with no roles
export const hasAccess = (p) => p.roles.length > 0

// one person's state, worked out once for the table and its filter
export function personStatus(p) {
  if (!p.enabled) return STATUS.disabled
  if (!hasAccess(p)) return STATUS.none
  if (p.roles.some((r) => r.school_role && !r.schools.length)) return STATUS.attention
  return STATUS.active
}

export const KIND_LABEL = { app: 'Timetable roles', school: 'Programme office and Programme Co-ordinator roles', other: 'Custom roles' }
