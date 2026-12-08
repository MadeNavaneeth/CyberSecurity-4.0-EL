<template>
  <div class="app-container">
    <Toast />
    <SetupDetector />
    <a v-if="auth.isAuthenticated" class="skip-link" href="#main-content">{{ t('common.skipToContent') }}</a>

    <template v-if="auth.isAuthenticated">
      <div class="layout">
        <SidebarMenu @search="spotlight?.openSearch()" />
        <main class="main-content">
          <div id="main-content" class="page-content" tabindex="-1">
            <router-view />
          </div>
        </main>
      </div>
    </template>
    <div v-else class="public-shell">
      <router-view />
    </div>

    <GlobalSearchSpotlight v-if="auth.isAuthenticated && canRead('utility')" ref="spotlight" />
    <BaseFooter v-if="auth.isAuthenticated" />
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { usePermissions } from './composables/usePermissions'
import { useI18n } from 'vue-i18n'
import { useAuthStore } from './store/auth'

import Toast from 'primevue/toast'
import SidebarMenu from './components/common/SidebarMenu.vue'
import GlobalSearchSpotlight from './components/common/GlobalSearchSpotlight.vue'
import BaseFooter from './components/common/BaseFooter.vue'
import SetupDetector from './components/SetupDetector.vue'

const auth = useAuthStore()
const { canRead } = usePermissions()
const spotlight = ref(null)
const { t } = useI18n()

onMounted(async () => {
  if (!auth.isAuthenticated) {
    await auth.fetchUser()
  }
  if (auth.isAuthenticated) {
    auth.startTokenRefresh()
  }
})
</script>

<style scoped>
.app-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--paper);
  color: var(--ink);
}

.public-shell {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.skip-link {
  position: fixed;
  left: var(--s-4);
  top: -72px;
  z-index: 400;
  padding: 8px 14px;
  background: var(--ink);
  border: 1px solid var(--ink);
  border-radius: 0;
  color: var(--paper);
  font-family: var(--font-sans);
  font-size: var(--t-label);
  font-weight: 500;
  letter-spacing: 0;
  text-transform: none;
  text-decoration: none;
  box-shadow: none;
  transition: top var(--d-1) var(--ease-std);
}
.skip-link:focus {
  top: var(--s-3);
  color: var(--paper);
  text-decoration: none;
  outline: 2px solid var(--violet-ink);
  outline-offset: 2px;
}

.layout {
  display: flex;
  flex: 1;
  min-height: 100vh;
}

.main-content {
  flex: 1;
  padding: 0;
  overflow: visible;
  min-width: 0;
}

.page-content {
  width: 100%;
  max-width: var(--container-max);
  margin: 0 auto;
  padding: 32px var(--outer-margin) 56px;
  min-height: 100%;
}
.page-content:focus {
  outline: none;
}

@media (max-width: 800px) {
  .layout { flex-direction: column; }
  .page-content {
    padding: var(--s-4) 20px var(--s-6);
  }
}
</style>
