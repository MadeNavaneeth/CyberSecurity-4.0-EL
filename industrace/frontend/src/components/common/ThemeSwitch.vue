<template>
  <div class="theme-switch" role="group" :aria-label="t('menu.appearance.label')">
    <button type="button" data-appearance="light" :aria-pressed="appearance === 'light'" @click="setAppearance('light')">
      <i class="pi pi-sun" aria-hidden="true"></i>{{ t('menu.appearance.light') }}
    </button>
    <button type="button" data-appearance="dark" :aria-pressed="appearance === 'dark'" @click="setAppearance('dark')">
      <i class="pi pi-moon" aria-hidden="true"></i>{{ t('menu.appearance.dark') }}
    </button>
  </div>
</template>

<script>
import { ref } from 'vue'

const STORAGE_KEY = 'industrace.appearance'
const appearance = ref(document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light')

function setAppearance(value) {
  appearance.value = value
  document.documentElement.dataset.theme = value
  const color = document.querySelector('meta[name="theme-color"]')
  if (color) color.content = value === 'dark' ? '#181a1e' : '#f5f1ec'
  try {
    localStorage.setItem(STORAGE_KEY, value)
  } catch {
    // The theme still applies for this page when storage is unavailable.
  }
}
</script>

<script setup>
import { useI18n } from 'vue-i18n'

const { t } = useI18n()
</script>

<style scoped>
.theme-switch {
  display: inline-flex;
  gap: 3px;
  padding: 3px;
  border: 1px solid var(--rule);
  border-radius: var(--radius-element);
  background: var(--color-background-sunken);
}

.theme-switch button {
  flex: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 38px;
  padding: 4px 9px;
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--ink-2);
  font: 500 14px/1.2 var(--font-sans);
  cursor: pointer;
}

.theme-switch button:hover {
  color: var(--ink);
}

.theme-switch button[aria-pressed='true'] {
  background: var(--paper-raised);
  border-color: var(--rule);
  color: var(--ink);
  font-weight: 650;
}

@media print {
  .theme-switch { display: none; }
}
</style>
