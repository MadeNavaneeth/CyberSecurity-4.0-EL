<template>
  <div class="sso-error-container auth-state">
    <div class="sso-error-card auth-state-card">
      <div class="auth-state-icon error-icon" aria-hidden="true">
        <i class="pi pi-times-circle"></i>
      </div>
      <h1>{{ $t('sso.error.title') }}</h1>
      <p>{{ errorMessage || $t('sso.error.message') }}</p>
      <router-link to="/login" class="workspace-action">{{ $t('sso.error.backToLogin') }}</router-link>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

const errorMessage = ref('')

onMounted(() => {
  const error = route.query.error
  if (error) {
    errorMessage.value = Array.isArray(error) ? error[0] : error
  }
})
</script>

<style scoped>
.sso-error-card { text-align: center; }
.error-icon { color: var(--color-text-red); }
</style>
