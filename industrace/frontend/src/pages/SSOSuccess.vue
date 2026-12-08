<template>
  <div class="sso-success-container auth-state">
    <div class="sso-success-card auth-state-card">
      <div v-if="!error" class="auth-state-icon success-icon" aria-hidden="true">
        <i class="pi pi-check-circle"></i>
      </div>
      <h1>{{ $t(error ? 'sso.error.title' : 'sso.success.title') }}</h1>
      <p v-if="!error">{{ $t('sso.success.message') }}</p>
      <div v-if="loading" class="loading-spinner">
        <ProgressSpinner />
      </div>
      <div v-if="error" class="error-message">
        <Message severity="error" :closable="false">
          {{ error }}
        </Message>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../store/auth'
import { useI18n } from 'vue-i18n'
import ProgressSpinner from 'primevue/progressspinner'
import Message from 'primevue/message'
import api from '../api/api'

const router = useRouter()
const authStore = useAuthStore()
const { t } = useI18n()

const loading = ref(true)
const error = ref(null)

onMounted(async () => {
  try {
    // Session is established via httponly cookie from backend redirect.
    await api.refresh()
    authStore.isAuthenticated = true

    try {
      await authStore.fetchUser(true)
      if (!authStore.user) {
        throw new Error('User data not available after fetch')
      }
      authStore.startTokenRefresh()
      router.push('/risk-register')
    } catch (fetchErr) {
      console.error('Failed to fetch user on SSO success:', fetchErr)
      authStore.startTokenRefresh()
      router.push('/risk-register')
    }
  } catch (err) {
    console.error('SSO success error:', err)
    error.value = err.response?.data?.detail || err.message || t('sso.success.error')
    loading.value = false
    authStore.isAuthenticated = false
    setTimeout(() => {
      router.push('/login')
    }, 3000)
  }
})
</script>

<style scoped>
.sso-success-card { text-align: center; }
.success-icon { color: var(--color-text-green); }
</style>
