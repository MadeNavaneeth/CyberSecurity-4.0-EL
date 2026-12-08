
import { createRouter, createWebHistory } from 'vue-router'
import Login from './pages/Login.vue'
import api from './api/api'
import { useAuthStore } from './store/auth'
import { useTenantFeatures } from './composables/useTenantFeatures'
import { usePermissions } from './composables/usePermissions'

const routes = [
  { path: '/login', name: 'Login', component: Login },
  { path: '/mfa/verify', name: 'MfaVerify', component: () => import('./pages/MfaVerify.vue') },
  { path: '/mfa/setup', name: 'MfaSetup', component: () => import('./pages/MfaSetup.vue') },
  { path: '/auth/sso/success', name: 'SSOSuccess', component: () => import('./pages/SSOSuccess.vue') },
  { path: '/auth/sso/error', name: 'SSOError', component: () => import('./pages/SSOError.vue') },
  { path: '/', name: 'Landing', component: () => import('./pages/Landing.vue'), meta: { requiresAuth: false } },
  { path: '/app', name: 'AppHome', component: () => import('./pages/Dashboard.vue'), meta: { requiresAuth: true } },
  { path: '/assets', name: 'Assets', component: () => import('./pages/Assets.vue'), meta: { requiresAuth: true } },
  { path: '/assets/:id', name: 'AssetDetail', component: () => import('./pages/AssetDetail.vue'), meta: { requiresAuth: true } },
  { path: '/asset-reviews', name: 'AssetReviews', component: () => import('./pages/AssetReviews.vue'), meta: { requiresAuth: true, requiresPermission: 'asset_reviews' } },
  { path: '/notifications', name: 'Notifications', component: () => import('./pages/Notifications.vue'), meta: { requiresAuth: true } },
  { path: '/security-zones', name: 'SecurityZones', component: () => import('./pages/SecurityZones.vue'), meta: { requiresAuth: true, requiresIec62443: true } },
  { path: '/security-zones/:id', name: 'SecurityZoneDetail', component: () => import('./pages/SecurityZoneDetail.vue'), meta: { requiresAuth: true, requiresIec62443: true } },
  { path: '/conduits', name: 'Conduits', component: () => import('./pages/Conduits.vue'), meta: { requiresAuth: true, requiresIec62443: true } },
  { path: '/compliance', name: 'Compliance', component: () => import('./pages/Compliance.vue'), meta: { requiresAuth: true, requiresIec62443: true } },
  { path: '/sso-config', name: 'SSOConfig', component: () => import('./pages/SSOConfig.vue'), meta: { requiresAuth: true } },
  { path: '/sites', name: 'Sites', component: () => import('./pages/Sites.vue'), meta: { requiresAuth: true } },
  { path: '/sites/:id', name: 'SiteDetail', component: () => import('./pages/SiteDetail.vue'), meta: { requiresAuth: true } },
  { path: '/areas', name: 'Areas', component: () => import('./pages/Areas.vue'), meta: { requiresAuth: true } },
  { path: '/suppliers', name: 'Suppliers', component: () => import('./pages/Suppliers.vue'), meta: { requiresAuth: true } },
  { path: '/suppliers/:id', name: 'SupplierDetail', component: () => import('./pages/SupplierDetail.vue'), meta: { requiresAuth: true } },
  { path: '/manufacturers', name: 'Manufacturers', component: () => import('./pages/Manufacturers.vue'), meta: { requiresAuth: true } },
  { path: '/manufacturers/:id', name: 'ManufacturerDetail', component: () => import('./pages/ManufacturerDetail.vue'), meta: { requiresAuth: true } },
  { path: '/asset-types', name: 'AssetTypes', component: () => import('./pages/AssetTypes.vue'), meta: { requiresAuth: true } },
  { path: '/asset-types/:id', name: 'AssetTypeDetail', component: () => import('./pages/AssetTypeDetail.vue'), meta: { requiresAuth: true } },  
  { path: '/utility', name: 'Utility', component: () => import('./pages/Utility.vue'), meta: { requiresAuth: true } },
  { path: '/users', name: 'Users', component: () => import('./pages/Users.vue'), meta: { requiresAuth: true } },
  { path: '/users/:id', name: 'UserDetail', component: () => import('./pages/UserDetail.vue'), meta: { requiresAuth: true } },
  { path: '/asset-statuses', name: 'AssetStatuses', component: () => import('./pages/AssetStatuses.vue'), meta: { requiresAuth: true } },
  { path: '/locations', name: 'Locations', component: () => import('./pages/Locations.vue'), meta: { requiresAuth: true } },
  { path: '/contacts', name: 'Contacts', component: () => import('./pages/Contacts.vue'), meta: { requiresAuth: true } },
  { path: '/contacts/:id', name: 'ContactDetail', component: () => import('./pages/ContactDetail.vue'),meta: { requiresAuth: true }  },
  { path: '/audit-logs', name: 'AuditLogs', component: () => import('./pages/AuditLogs.vue'), meta: { requiresAuth: true, requiresPermission: 'audit_logs' } },
  { path: '/roles', name: 'Roles', component: () => import('./pages/Roles.vue'), meta: { requiresAuth: true } },
  { path: '/roles/:id', name: 'RoleDetails', component: () => import('./pages/RoleDetails.vue'), meta: { requiresAuth: true } },
  { path: '/setup', name: 'Setup', component: () => import('./pages/Setup.vue'), meta: { requiresAuth: true } },
  { path: '/setup-wizard', name: 'SetupWizard', component: () => import('./pages/SetupWizard.vue'), meta: { requiresAuth: true } },
  { path: '/vulnerability-feeds', name: 'VulnerabilityFeeds', component: () => import('./pages/VulnerabilityFeeds.vue'), meta: { requiresAuth: true, requiresPermission: 'vulnerabilities' } },
  { path: '/vulnerabilities', name: 'Vulnerabilities', component: () => import('./pages/Vulnerabilities.vue'), meta: { requiresAuth: true, requiresPermission: 'vulnerabilities' } },
  { path: '/vulnerabilities/:id', name: 'VulnerabilityDetail', component: () => import('./pages/VulnerabilityDetail.vue'), meta: { requiresAuth: true, requiresPermission: 'vulnerabilities' } },
  { path: '/risk-register', name: 'RiskRegister', component: () => import('./pages/RiskRegister.vue'), meta: { requiresAuth: true, requiresPermission: 'risk_register' } },
  { path: '/profile', name: 'Profile', component: () => import('./pages/Profile.vue'), meta: { requiresAuth: true } },
  { path: '/network-map', name: 'NetworkMap', component: () => import('./pages/NetworkMap.vue'), meta: { requiresAuth: true } },
  { path: '/network-probes', name: 'NetworkProbes', component: () => import('./pages/NetworkProbes.vue'), meta: { requiresAuth: true } },
  { path: '/discovered-devices', name: 'DiscoveredDevices', component: () => import('./pages/DiscoveredDevices.vue'), meta: { requiresAuth: true } },
  { path: '/logout', name: 'Logout', beforeEnter: async () => {
    await useAuthStore().logout(false)
    return '/login'
  } }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach(async (to, from, next) => {
  // Allow SSO success/error pages without auth check
  if (to.name === 'SSOSuccess' || to.name === 'SSOError' || to.name === 'MfaVerify' || to.name === 'MfaSetup') {
    next()
    return
  }
  
  // SaaS-style public marketing landing at /
  if (to.path === '/') {
    const auth = useAuthStore()
    try { await auth.fetchUser(true) } catch (e) {}
    if (auth.isAuthenticated) {
      // Signed-in users land on the Risk Register. Fall back to the
      // dashboard when the account has no risk_register permission, so
      // the requiresPermission guard below cannot bounce-loop via '/'.
      const { canRead } = usePermissions()
      next(canRead('risk_register') ? '/risk-register' : '/app')
      return
    }
  }

  if (to.meta.requiresAuth) {
    const auth = useAuthStore()
    try {
      if (!await auth.fetchUser(true)) {
        next('/login')
        return
      }
      if (to.meta.requiresIec62443) {
        const { isIec62443Enabled } = useTenantFeatures()
        if (!isIec62443Enabled.value) {
          next('/')
          return
        }
      }
      if (to.meta.requiresPermission) {
        const { canRead } = usePermissions()
        if (!canRead(to.meta.requiresPermission)) {
          next('/')
          return
        }
      }
      next()
    } catch (error) {
      // Clear any stale auth state
      const auth = useAuthStore()
      if (auth.isAuthenticated) {
        auth.logout()
      }
      next('/login')
    }
  } else {
    next()
  }
})

router.afterEach((to, from) => {
  // Move keyboard/screen-reader focus to the page region on authenticated
  // page changes. Query-only updates (register filters) keep the current
  // focus so typing/searching is not interrupted.
  if (!to.meta.requiresAuth || !to.name || to.name === from.name) return
  requestAnimationFrame(() => {
    const main = document.getElementById('main-content')
    if (main) main.focus({ preventScroll: true })
  })
})

export default router
