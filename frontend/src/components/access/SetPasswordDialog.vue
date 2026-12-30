<template>
  <Dialog v-model:open="open" :title="`Set password for ${person?.full_name || person?.email || person?.name || ''}`" size="sm">
    <form class="flex flex-col gap-4" @submit.prevent="save">
      <Password v-model="password" label="New password" description="They are signed out everywhere. Share the new password with them yourself; the app does not send it." autocomplete="new-password" required />
      <ErrorMessage :message="error" />
      <div class="flex justify-end gap-2">
        <Button label="Cancel" @click="open = false" />
        <Button type="submit" variant="solid" label="Set password" :loading="saving" :disabled="!password" />
      </div>
    </form>
  </Dialog>
</template>

<script setup>
import { ref, watch } from 'vue'
import { Button, Dialog, ErrorMessage, Password, toast } from 'frappe-ui'
import { api, errorMessage } from '@/utils/api'

const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({ person: { type: Object, default: null } }) // get_people row

const password = ref('')
const error = ref('')
const saving = ref(false)
// on close too, so a typed password is not kept
watch(open, () => {
  password.value = ''
  error.value = ''
})

async function save() {
  saving.value = true
  error.value = ''
  try {
    await api('timetable_app.api.roles.set_user_password', { user: props.person.name, password: password.value }, { silent: true })
    toast.success('Password changed')
    open.value = false
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    saving.value = false
  }
}
</script>
