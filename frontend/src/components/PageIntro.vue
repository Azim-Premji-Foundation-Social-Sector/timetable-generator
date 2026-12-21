<template>
  <!-- page title in the app style (big heading, amber underline, actions on the right) -->
  <div class="tt-ph">
    <div class="min-w-0">
      <h1>{{ title }}</h1>
    </div>
    <div v-if="$slots.default" class="tt-actions items-center"><slot /></div>
  </div>
</template>
<script setup>
// `icon` and `description` are accepted for older pages but no longer drawn (no page intros)
defineProps({ title: { type: String, required: true }, description: String, icon: String })
</script>
