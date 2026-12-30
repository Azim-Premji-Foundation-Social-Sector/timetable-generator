<template>
  <Dialog v-model:open="open" title="New staff account" size="lg">
    <form class="flex flex-col gap-4" @submit.prevent="create">
      <p class="text-sm text-ink-gray-5">Creates a sign-in for someone who isn’t in the system yet. They start as a Timetable Viewer; set their campuses, schools and other roles next.</p>
      <div class="grid gap-4 sm:grid-cols-2">
        <FormControl v-model="form.first_name" label="First name" required />
        <FormControl v-model="form.last_name" label="Last name" />
      </div>
      <FormControl v-model="form.email" type="email" label="Work email" placeholder="name@apu.edu.in" required />
      <Password v-model="form.password" label="Password" description="Optional. Leave empty if they will set their own from the email." autocomplete="new-password" />
      <FormControl v-model="form.welcome" type="checkbox" label="Email them a link to set their password" />
      <ErrorMessage :message="error" />
      <div class="flex justify-end gap-2">
        <Button label="Cancel" @click="open = false" />
        <Button type="submit" variant="solid" label="Create and continue" :loading="saving" :disabled="!form.email || !form.first_name" />
      </div>
    </form>
  </Dialog>
</template>

<script setup>
import { reactive, ref, watch } from 'vue'
import { Button, Dialog, ErrorMessage, FormControl, Password } from 'frappe-ui'
import { api, errorMessage } from '@/utils/api'

const open = defineModel('open', { type: Boolean, default: false })
// an Admin's new accounts start on their campuses (they can narrow it in the access panel next)
const props = defineProps({
  campuses: { type: Array, default: () => [] },
  viewRole: { type: String, default: '' }, // the role the server gives every new account
})
const emit = defineEmits(['created'])
const BLANK = { first_name: '', last_name: '', email: '', password: '', welcome: true }
const form = reactive({ ...BLANK })
const error = ref('')
const saving = ref(false)

watch(open, (o) => {
  Object.assign(form, BLANK) // on close too, so a typed password is not kept
  if (!o) return
  error.value = ''
})

async function create() {
  saving.value = true
  error.value = ''
  try {
    const user = await api('timetable_app.api.roles.create_staff_user', {
      email: form.email, first_name: form.first_name, last_name: form.last_name, password: form.password || null, send_welcome_email: form.welcome ? 1 : 0, campuses: props.campuses,
    }, { silent: true })
    emit('created', { name: user, email: form.email, full_name: [form.first_name, form.last_name].filter(Boolean).join(' '), enabled: 1, campuses: [...props.campuses], roles: [{ role: props.viewRole, school_role: false, schools: [] }], editable: true })
    open.value = false
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    saving.value = false
  }
}
</script>
