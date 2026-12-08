<template>
  <div class="sign-in-page">
    <header class="public-bar">
      <router-link to="/" class="public-brand">
        <span class="public-mark" aria-hidden="true"><i class="pi pi-shield"></i></span>Industrace
      </router-link>
      <div class="public-actions">
        <ThemeSwitch />
        <router-link to="/" class="public-back"><i class="pi pi-arrow-left" aria-hidden="true"></i> {{ $t('login.strings.backToHome') }}</router-link>
      </div>
    </header>

    <main class="sign-in-main">
      <section class="workspace-panel sign-in-card" aria-labelledby="sign-in-title">
        <h1 id="sign-in-title">{{ $t('login.strings.signIn') }}</h1>
        <p class="sign-in-description">{{ $t('login.strings.workspaceSignIn') }}</p>
        <form @submit.prevent="handleSubmit" class="login-form" novalidate>
          <div class="form-group">
            <label for="email" class="form-label">
              {{ $t('login.strings.email') }}
            </label>
            <InputText
              id="email"
              v-model="email"
              type="email"
              required
              class="form-input"
              :placeholder="$t('login.strings.emailPlaceholder')"
              :class="{ 'p-invalid': emailError }"
              autocomplete="email"
            />
            <small v-if="emailError" class="error-message" role="alert">
              <i class="pi pi-exclamation-circle" aria-hidden="true"></i>{{ emailError }}
            </small>
          </div>

          <div class="form-group">
            <label for="password_input" class="form-label">
              {{ $t('login.strings.password') }}
            </label>
            <Password
              id="password"
              v-model="password"
              :feedback="false"
              required
              toggleMask
              class="form-input"
              :placeholder="$t('login.strings.passwordPlaceholder')"
              :class="{ 'p-invalid': passwordError }"
              inputId="password_input"
              autocomplete="current-password"
            />
            <small v-if="passwordError" class="error-message" role="alert">
              <i class="pi pi-exclamation-circle" aria-hidden="true"></i>{{ passwordError }}
            </small>
          </div>

          <div class="form-options">
            <div class="remember-me">
              <Checkbox
                v-model="rememberMe"
                :binary="true"
                inputId="remember"
                aria-describedby="remember-help"
              />
              <label for="remember" class="checkbox-label">{{ $t('login.strings.rememberMe') }}</label>
            </div>
            <small id="remember-help" class="remember-help">{{ $t('login.strings.rememberHelp') }}</small>
          </div>

          <Button
            type="submit"
            :label="$t('login.strings.submit')"
            :loading="loading"
            class="login-button"
            :disabled="!isFormValid"
          />

          <div v-if="ssoEnabled" class="sso-section">
            <div class="divider">
              <span>{{ $t('login.strings.or') }}</span>
            </div>
            <Button
              :label="ssoButtonLabel"
              :icon="ssoProvider === 'google' ? 'pi pi-google' : ssoProvider === 'okta' ? 'pi pi-key' : 'pi pi-microsoft'"
              @click="handleSSOLogin"
              class="sso-button"
              severity="secondary"
              :loading="ssoLoading"
            />
          </div>
        </form>
      </section>
    </main>

    <footer class="public-footer">Industrace · AGPL-3.0</footer>
    <Toast position="top-right" />
  </div>
</template>

<script setup>
import ThemeSwitch from '@/components/common/ThemeSwitch.vue'
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useToast } from 'primevue/usetoast'
import { useAuthStore } from '../store/auth'
import { useI18n } from 'vue-i18n'
import api from '../api/api'

import InputText from 'primevue/inputtext'
import Password from 'primevue/password'
import Button from 'primevue/button'
import Checkbox from 'primevue/checkbox'
import Toast from 'primevue/toast'

const email = ref('')
const password = ref('')
const rememberMe = ref(false)
const loading = ref(false)

const emailError = ref('')
const passwordError = ref('')

const ssoEnabled = ref(false)
const ssoProvider = ref(null)
const ssoLoading = ref(false)

const toast = useToast()
const authStore = useAuthStore()
const router = useRouter()
const { t } = useI18n()

// Check SSO availability on mount
onMounted(async () => {
  try {
    const response = await api.checkSSOEnabled()
    ssoEnabled.value = response.data.enabled || false
    ssoProvider.value = response.data.provider || null
  } catch (error) {
    console.error('Error checking SSO availability:', error)
    ssoEnabled.value = false
  }
})

const ssoButtonLabel = computed(() => {
  if (ssoProvider.value === 'azure_ad') {
    return t('login.strings.loginWithMicrosoft')
  } else if (ssoProvider.value === 'google') {
    return t('login.strings.loginWithGoogle')
  } else if (ssoProvider.value === 'okta') {
    return t('login.strings.loginWithOkta')
  }
  return t('login.strings.loginWithSSO')
})

const handleSSOLogin = () => {
  ssoLoading.value = true
  try {
    // Redirect directly to SSO authorization endpoint
    // The backend will handle tenant detection and redirect to provider
    const provider = ssoProvider.value || 'azure_ad'
    window.location.href = `/api/auth/sso/${provider}/authorize`
  } catch (error) {
    console.error('SSO login error:', error)
    toast.add({
      severity: 'error',
      summary: t('common.messages.error'),
      detail: error.response?.data?.detail || t('login.messages.ssoError'),
      life: 5000
    })
    ssoLoading.value = false
  }
}


// Validazione form
const isFormValid = computed(() => {
  return email.value.trim() !== '' && password.value.trim() !== ''
})

// Validazione email
const validateEmail = (email) => {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  return emailRegex.test(email)
}

const handleSubmit = async () => {
  // Reset errori
  emailError.value = ''
  passwordError.value = ''

  // Validazione
  if (!email.value.trim()) {
    emailError.value = t('login.messages.emailRequired')
    return
  }

  if (!validateEmail(email.value)) {
    emailError.value = t('login.messages.emailInvalid')
    return
  }

  if (!password.value.trim()) {
    passwordError.value = t('login.messages.passwordRequired')
    return
  }

  loading.value = true
  try {
    const result = await authStore.login(email.value.trim(), password.value, rememberMe.value)
    if (result?.mfaRequired) {
      router.push('/mfa/verify')
      return
    }
    if (result?.mfaSetupRequired) {
      toast.add({
        severity: 'warn',
        summary: t('mfa.setupRequired'),
        detail: t('mfa.setupRequired'),
        life: 6000
      })
      router.push('/mfa/setup')
      return
    }
    toast.add({
      severity: 'success',
      summary: t('common.messages.success'),
      detail: t('login.messages.success'),
      life: 3000
    })
    router.push('/risk-register')
  } catch (error) {
    const errorCode = error.response?.data?.error_code
    const errorDetail = error.response?.data?.detail
    let message = t('login.messages.error')

    // Gestione specifica per SSO_REQUIRED
    if (errorCode === 'SSO_REQUIRED') {
      message = errorDetail || t('login.messages.ssoRequired')
      toast.add({
        severity: 'warn',
        summary: t('login.messages.ssoRequiredTitle'),
        detail: message,
        life: 7000
      })
      // Opzionalmente, potresti reindirizzare al login SSO qui
      // router.push('/auth/sso/azure_ad/authorize')
      return
    }

    if (errorCode === 'MFA_SETUP_REQUIRED' || error.response?.data?.mfa_setup_required) {
      if (error.response?.data?.mfa_setup_token) {
        sessionStorage.setItem('mfa_setup_token', error.response.data.mfa_setup_token)
      }
      toast.add({
        severity: 'warn',
        summary: t('mfa.setupRequired'),
        detail: t('mfa.setupRequired'),
        life: 6000
      })
      router.push('/mfa/setup')
      return
    }

    // Prova a ottenere la traduzione specifica per il codice di errore
    if (errorCode) {
      const translatedError = t(`core.${errorCode}`)
      // Se la traduzione esiste e non è uguale alla chiave, usala
      if (translatedError && translatedError !== `core.${errorCode}`) {
        message = translatedError
      } else if (errorDetail) {
        message = errorDetail
      }
    }

    toast.add({
      severity: 'error',
      summary: t('common.messages.error'),
      detail: message,
      life: 5000
    })
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.sign-in-page { display: flex; flex: 1; flex-direction: column; min-height: 100dvh; background: var(--paper); }
.sign-in-main { display: grid; align-items: center; justify-items: center; flex: 1; padding: 28px 16px; }
.sign-in-card { width: min(100%, 440px); padding: clamp(22px, 4vw, 36px); }
.sign-in-card h1 { margin: 0; font-size: 32px; letter-spacing: -0.03em; font-weight: 600; }
.sign-in-description { color: var(--ink-3); margin: 8px 0 24px; }
.login-form, .form-group { display: grid; }
.login-form { gap: 18px; }
.form-group { gap: 6px; }
.form-label { color: var(--ink); font-weight: 600; }
.form-input { width: 100%; }
.form-input :deep(.p-inputtext) { width: 100%; }
.remember-me { display: flex; align-items: center; gap: 8px; min-height: 32px; }
.checkbox-label { cursor: pointer; }
.remember-help { display: block; padding-left: 30px; color: var(--ink-3); font-size: 13px; }
.error-message { display: flex; align-items: baseline; gap: 6px; color: var(--color-text-red); font-size: 14px; }
.login-button, .sso-button { width: 100%; }
.divider { display: flex; align-items: center; gap: 12px; margin: 0 0 12px; color: var(--ink-3); }
.divider::before, .divider::after { content: ''; height: 1px; background: var(--rule); flex: 1; }
.public-back { min-height: 44px; display: inline-flex; align-items: center; gap: 7px; color: var(--ink); }
</style>
