<template>
  <div class="workspace-rail">
    <div class="rail-header">
      <router-link to="/app" class="rail-brand" @click="closeMenu()">
        <span class="rail-mark" aria-hidden="true"><i class="pi pi-shield"></i></span>
        <span class="rail-brand-text">
          <span>Industrace</span>
          <small v-if="auth.user?.tenant?.name">{{ auth.user.tenant.name }}</small>
        </span>
      </router-link>
      <button
        ref="menuButton"
        type="button"
        class="rail-toggle"
        aria-controls="workspace-navigation"
        :aria-expanded="menuOpen"
        @click="menuOpen = !menuOpen"
      >
        <i :class="menuOpen ? 'pi pi-times' : 'pi pi-bars'" aria-hidden="true"></i>
        {{ menuOpen ? t('common.actions.close') : t('menu.navigation.menu') }}
      </button>
    </div>

    <nav
      id="workspace-navigation"
      class="rail-navigation"
      :class="{ 'rail-navigation--open': menuOpen }"
      :aria-label="t('menu.navigation.mainNavigation')"
      @keydown.esc="closeMenu(true)"
    >
      <div class="rail-links">
        <button v-if="canRead('utility')" class="rail-link rail-search" type="button" aria-haspopup="dialog" @click="emit('search')">
          <i class="pi pi-search" aria-hidden="true"></i>
          {{ t('globalsearch.strings.workspace') }}
        </button>
        <router-link
          v-for="item in primaryLinks"
          :key="item.to"
          :to="item.to"
          class="rail-link"
          @click="closeMenu()"
        >
          <i :class="['pi', item.icon]" aria-hidden="true"></i>
          {{ t('menu.navigation.' + item.label) }}
        </router-link>

        <details v-if="toolLinks.length" class="rail-tools" :open="toolsActive || undefined">
          <summary class="rail-link" :class="{ 'rail-link--section-active': toolsActive }">
            <i class="pi pi-th-large" aria-hidden="true"></i>
            {{ t('menu.navigation.moreTools') }}
            <i class="pi pi-angle-down rail-chevron" aria-hidden="true"></i>
          </summary>
          <router-link
            v-for="item in toolLinks"
            :key="item.to"
            :to="item.to"
            class="rail-link rail-link--tool"
            @click="closeMenu()"
          >
            {{ t('menu.navigation.' + item.label) }}
          </router-link>
        </details>
      </div>

      <div class="rail-account">
        <ThemeSwitch />
        <router-link to="/profile" class="rail-link" @click="closeMenu()">
          <i class="pi pi-user" aria-hidden="true"></i>{{ t('menu.navigation.profile') }}
        </router-link>
        <router-link to="/logout" class="rail-link" @click="closeMenu()">
          <i class="pi pi-sign-out" aria-hidden="true"></i>{{ t('menu.navigation.logout') }}
        </router-link>
        <select
          id="sidebar_language_select"
          v-model="locale"
          class="rail-language"
          :aria-label="t('menu.navigation.language')"
          @change="setLanguage($event.target.value)"
        >
          <option value="en">English</option>
          <option value="it">Italiano</option>
        </select>
      </div>
    </nav>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import ThemeSwitch from './ThemeSwitch.vue'
import { useAuthStore } from '@/store/auth'
import { usePermissions } from '@/composables/usePermissions'
import { useTenantFeatures } from '@/composables/useTenantFeatures'
import { setLanguage } from '@/locales/loader-final.js'

const emit = defineEmits(['search'])
const { t, locale } = useI18n()
const { canRead } = usePermissions()
const auth = useAuthStore()
const { isIec62443Enabled } = useTenantFeatures()
const route = useRoute()
const menuOpen = ref(false)
const menuButton = ref(null)

function closeMenu(restoreFocus = false) {
  if (restoreFocus && menuOpen.value) menuButton.value?.focus()
  menuOpen.value = false
}

const primaryLinks = computed(() => [
  { label: 'dashboard', to: '/app', icon: 'pi-home', visible: true },
  { label: 'riskRegister', to: '/risk-register', icon: 'pi-shield', visible: canRead('risk_register') },
  { label: 'assets', to: '/assets', icon: 'pi-server', visible: canRead('assets') },
  { label: 'vulnerabilities', to: '/vulnerabilities', icon: 'pi-exclamation-triangle', visible: canRead('vulnerabilities') }
].filter(item => item.visible))

const toolLinks = computed(() => [
  { label: 'assetReviews', to: '/asset-reviews', visible: canRead('asset_reviews') },
  { label: 'compliance', to: '/compliance', visible: isIec62443Enabled.value && canRead('compliance') },
  { label: 'sites', to: '/sites', visible: canRead('sites') },
  { label: 'networkMap', to: '/network-map', visible: canRead('assets') },
  { label: 'auditLogs', to: '/audit-logs', visible: canRead('audit_logs') },
  { label: 'setup', to: '/setup', visible: canRead('users') }
].filter(item => item.visible))

watch(() => route.path, () => closeMenu())

const toolsActive = computed(() => toolLinks.value.some(({ to }) =>
  route.path === to || route.path.startsWith(to + '/')
))
</script>

<style scoped>
.workspace-rail {
  position: sticky;
  top: 0;
  align-self: flex-start;
  display: flex;
  flex-direction: column;
  flex: 0 0 224px;
  width: 224px;
  height: 100dvh;
  background: var(--paper-raised);
  border-right: 1px solid var(--rule);
  z-index: 20;
}

.rail-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 74px;
  padding: 12px 18px;
  border-bottom: 1px solid var(--rule);
}

.rail-brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  color: var(--ink);
  font-size: 19px;
  font-weight: 650;
  text-decoration: none;
}

.rail-brand-text { display: grid; line-height: 1.25; }
.rail-brand-text small { color: var(--ink-3); font-size: 11px; font-weight: 500; }

.rail-mark {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border-radius: var(--radius-element);
  background: var(--ink);
  color: var(--white);
}

.rail-navigation {
  display: flex;
  justify-content: space-between;
  flex-direction: column;
  flex: 1;
  min-height: 0;
  gap: 28px;
  padding: 16px 12px;
  overflow-y: auto;
}

.rail-links, .rail-account {
  display: grid;
  align-content: start;
  gap: 4px;
}

.rail-account {
  border-top: 1px solid var(--rule);
  padding-top: 12px;
}

.rail-link, .rail-toggle, .rail-language {
  min-height: 44px;
  border: 1px solid transparent;
  border-radius: var(--radius-element);
  color: var(--ink-2);
  font: inherit;
  font-size: 15px;
}

.rail-link, .rail-toggle {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 7px 10px;
  text-decoration: none;
  cursor: pointer;
}

.rail-link i {
  flex: 0 0 16px;
  text-align: center;
}

.rail-link:hover, .rail-toggle:hover,
.rail-link--section-active, .rail-link.router-link-active {
  background: var(--paper);
  color: var(--ink);
  text-decoration: none;
}

.rail-link.router-link-active {
  border-color: var(--rule);
  font-weight: 600;
}

.rail-search {
  margin-bottom: 8px;
  background: var(--paper);
  border-color: var(--rule);
  text-align: left;
}
.rail-search:hover { border-color: var(--ink-3); }

.rail-tools summary { list-style: none; }
.rail-tools summary::-webkit-details-marker { display: none; }
.rail-chevron { margin-left: auto; }
.rail-tools[open] .rail-chevron { transform: rotate(180deg); }
.rail-link--tool { padding-left: 34px; }

.rail-language {
  width: 100%;
  padding: 6px 10px;
  background: var(--paper-raised);
  border-color: var(--rule);
}

.rail-toggle { display: none; }

@media (max-width: 800px) {
  .workspace-rail {
    flex: 0 0 auto;
    width: 100%;
    height: auto;
    border-right: 0;
  }

  .rail-header { min-height: 60px; }
  .rail-toggle { display: flex; background: var(--paper-raised); border-color: var(--rule); }
  .rail-navigation { display: none; }

  .rail-navigation--open {
    position: absolute;
    inset: 100% 0 auto;
    display: flex;
    max-height: calc(100dvh - 60px);
    background: var(--paper-raised);
    border-bottom: 1px solid var(--rule);
  }
}

@media print {
  .workspace-rail { display: none; }
}
</style>
