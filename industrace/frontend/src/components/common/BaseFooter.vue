<template>
  <footer class="footer workspace-footer">
    <div class="footer-inner">
      <div class="footer-meta">
        <span>v{{ appConfig.version }}</span>
        <a :href="appConfig.links.license" target="_blank" rel="noopener">{{ t('footer.license') }}</a>
      </div>
    </div>
  </footer>
</template>

<script setup>
import { useI18n } from 'vue-i18n'
import { appConfig } from '@/config/app'

const { t } = useI18n()
</script>

<style scoped>
.workspace-footer {
  width: 100%;
  padding: 14px var(--outer-margin);
}

.footer-inner, .footer-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 12px 20px;
}

.footer-inner {
  justify-content: space-between;
}

.footer-inner, .footer-inner a {
  color: var(--ink-3);
  font-size: 14px;
}

.footer-inner a:hover {
  color: var(--ink);
}
</style>
