<template>
  <div class="mfa-enroll-page auth-state">
    <div class="mfa-card auth-state-card">
      <h1>{{ t('mfa.setupTitle') }}</h1>
      <p>{{ t('mfa.setupRequired') }}</p>
      <MfaSetupWizard @done="onDone" @cancel="onCancel" />
    </div>
    <Toast position="top-right" />
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import Toast from 'primevue/toast'
import MfaSetupWizard from '@/components/mfa/MfaSetupWizard.vue'

const { t } = useI18n()
const router = useRouter()

onMounted(() => {
  if (!sessionStorage.getItem('mfa_setup_token')) {
    router.replace('/login')
  }
})

function onDone() {
  sessionStorage.removeItem('mfa_setup_token')
  router.push('/login')
}

function onCancel() {
  sessionStorage.removeItem('mfa_setup_token')
  router.push('/login')
}
</script>
