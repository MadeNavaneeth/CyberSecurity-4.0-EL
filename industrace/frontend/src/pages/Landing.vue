<template>
  <div class="landing-page">
    <header class="public-bar">
      <router-link to="/" class="public-brand">
        <span class="public-mark" aria-hidden="true"><i class="pi pi-shield"></i></span>Industrace
      </router-link>
      <div class="public-actions">
        <ThemeSwitch />
        <router-link class="workspace-action workspace-action--secondary" to="/login">{{ t('login.strings.signIn') }}</router-link>
      </div>
    </header>

    <main class="landing-main">
      <div class="landing-heading">
        <h1>{{ t('login.landing.title') }}</h1>
        <p>{{ t('login.landing.description') }}</p>
        <router-link class="workspace-action" to="/login">
          {{ t('login.landing.openWorkspace') }} <i class="pi pi-arrow-right" aria-hidden="true"></i>
        </router-link>
      </div>
      <section class="workspace-panel landing-workflow" :aria-label="t('login.landing.title')">
        <div>
          <i class="pi pi-server" aria-hidden="true"></i>
          <h2>{{ t('login.landing.assetsTitle') }}</h2>
          <p>{{ t('login.landing.assetsDescription') }}</p>
        </div>
        <div>
          <i class="pi pi-chart-bar" aria-hidden="true"></i>
          <h2>{{ t('login.landing.prioritiesTitle') }}</h2>
          <p>{{ t('login.landing.prioritiesDescription') }}</p>
        </div>
        <div>
          <i class="pi pi-check-circle" aria-hidden="true"></i>
          <h2>{{ t('login.landing.followUpTitle') }}</h2>
          <p>{{ t('login.landing.followUpDescription') }}</p>
        </div>
      </section>
    </main>

    <footer class="public-footer">Industrace · AGPL-3.0</footer>
  </div>
</template>

<script setup>
import ThemeSwitch from '@/components/common/ThemeSwitch.vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()
</script>

<style scoped>
.landing-page { display: flex; flex: 1; flex-direction: column; min-height: 100dvh; }
.landing-main { width: min(100%, 1120px); margin: auto; padding: 44px var(--outer-margin); }
.landing-heading { max-width: 740px; padding: 8px 0 34px; }
.landing-heading h1 { margin: 0; font-size: clamp(36px, 5vw, 60px); font-weight: 550; line-height: 1.12; letter-spacing: -0.04em; }
.landing-heading p { max-width: 54ch; margin: 16px 0 24px; font-size: 18px; color: var(--ink-2); }
.landing-workflow { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); }
.landing-workflow > div { padding: 4px 18px; border-left: 1px solid var(--rule); }
.landing-workflow > div:first-child { border-left: none; padding-left: 0; }
.landing-workflow > div:last-child { padding-right: 0; }
.landing-workflow i { display: inline-grid; place-items: center; height: 34px; width: 34px; border-radius: 8px; background: var(--paper); color: var(--ink); margin-bottom: 10px; }
.landing-workflow h2 { font-size: 18px; }
.landing-workflow p { margin: 6px 0 0; color: var(--ink-3); }

@media (max-width: 700px) {
  .landing-main { padding-top: 30px; padding-bottom: 30px; }
  .landing-heading { padding-bottom: 24px; }
  .landing-workflow { grid-template-columns: 1fr; gap: 14px; }
  .landing-workflow > div { padding: 14px 0 0; border-left: 0; border-top: 1px solid var(--rule); }
  .landing-workflow > div:first-child { padding-top: 0; border-top: 0; }
}
</style>
