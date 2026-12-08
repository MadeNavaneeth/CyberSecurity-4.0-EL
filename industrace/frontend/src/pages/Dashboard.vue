<template>
  <div class="workspace-page dashboard-page">
    <header class="workspace-heading">
      <div>
        <h1>{{ auth.user?.tenant?.name || t('dashboard.workspace.title') }}</h1>
        <p>{{ t('dashboard.workspace.subtitle') }}</p>
      </div>
      <router-link v-if="canRead('risk_register')" class="workspace-action" to="/risk-register">
        {{ t('dashboard.workspace.openRegister') }} <i class="pi pi-arrow-right" aria-hidden="true"></i>
      </router-link>
    </header>

    <section v-if="dashboardMetrics.length" class="dashboard-metrics" :aria-label="t('dashboard.workspace.keyMetrics')" :aria-busy="dashboardLoading">
      <router-link v-for="item in dashboardMetrics" :key="item.label" :to="item.to" class="workspace-panel dashboard-metric">
        <span class="metric-label"><i :class="['pi', item.icon]" aria-hidden="true"></i>{{ item.label }}</span>
        <div>
          <strong :class="{ 'dashboard-attention': item.tone && item.value > 0 }">{{ formatValue(item.value) }}</strong>
          <i class="pi pi-arrow-right" aria-hidden="true"></i>
        </div>
      </router-link>
    </section>

    <section v-if="canRead('risk_register')" class="workspace-panel dashboard-queue" aria-labelledby="attention-heading">
      <div class="dashboard-panel-heading">
        <div>
          <h2 id="attention-heading">{{ t('dashboard.workspace.needsAttention') }}</h2>
          <p>{{ t('dashboard.workspace.overdueDescription') }}</p>
        </div>
        <router-link class="workspace-action workspace-action--secondary" :to="{ path: '/risk-register', query: { status: 'overdue' } }">
          {{ t('dashboard.workspace.viewOverdue') }} <i class="pi pi-arrow-right" aria-hidden="true"></i>
        </router-link>
      </div>
      <p v-if="dashboardLoading" role="status">{{ t('common.messages.loading') }}</p>
      <div v-else-if="overdueFailed" class="dashboard-panel-heading queue-message" role="status">
        <span>{{ t('riskRegister.error.title') }}</span>
        <Button class="p-button-outlined" :label="t('riskRegister.actions.retry')" @click="loadDashboardData" />
      </div>
      <p v-else-if="!overdueRisks.length" class="queue-message">
        <i class="pi pi-check-circle" aria-hidden="true"></i> {{ t('dashboard.workspace.noOverdue') }}
      </p>
      <ul v-else class="queue-list">
        <li v-for="risk in overdueRisks" :key="risk.id">
          <router-link :to="{ path: '/risk-register', query: { search: risk.title, asset_id: risk.asset_id, status: 'overdue' } }">
            <span class="queue-icon"><i class="pi pi-clock" aria-hidden="true"></i></span>
            <span class="queue-name">
              <strong>{{ risk.title }}</strong>
              <span v-if="risk.asset_name">{{ risk.asset_name }}</span>
            </span>
            <time :datetime="risk.due_date">{{ formatDueDate(risk.due_date) }}</time>
            <i class="pi pi-angle-right" aria-hidden="true"></i>
          </router-link>
        </li>
      </ul>
    </section>

    <section v-if="equipment.length" class="workspace-panel dashboard-equipment" aria-labelledby="equipment-heading">
      <div class="dashboard-panel-heading">
        <div>
          <h2 id="equipment-heading">{{ t('dashboard.workspace.equipment') }}</h2>
          <p>{{ t('dashboard.workspace.equipmentDescription') }}</p>
        </div>
        <router-link class="workspace-action workspace-action--secondary" :to="{ path: '/assets', query: { global_search: 'EQ-' } }">
          {{ t('dashboard.workspace.viewEquipment') }} <i class="pi pi-arrow-right" aria-hidden="true"></i>
        </router-link>
      </div>
      <ul class="equipment-list">
        <li v-for="asset in equipment" :key="asset.id">
          <router-link :to="'/assets/' + asset.id" class="equipment-link">
            <span class="equipment-icon"><i :class="['pi', getAssetIcon(asset)]" aria-hidden="true"></i></span>
            <span class="equipment-identity">
              <strong>{{ asset.name }}</strong>
              <span>{{ asset.tag }} · {{ asset.asset_type?.name }}</span>
              <span v-if="asset.status?.name" class="equipment-status">
                <i :class="asset.status.name === 'In maintenance' ? 'pi pi-wrench' : 'pi pi-circle-fill'" aria-hidden="true"></i>
                {{ asset.status.name }}
              </span>
            </span>
          </router-link>
        </li>
      </ul>
    </section>

    <section v-if="canRead('assets')" class="workspace-panel dashboard-activity" aria-labelledby="dashboard-activity">
      <div class="dashboard-panel-heading">
        <h2 id="dashboard-activity">{{ t('dashboard.workspace.recentActivity') }}</h2>
        <router-link class="workspace-action workspace-action--secondary" to="/assets?sort=updated_at&order=desc">
          {{ t('dashboard.actions.viewAssets') }}
        </router-link>
      </div>
      <p v-if="dashboardLoading" role="status">{{ t('common.messages.loading') }}</p>
      <p v-else-if="!recentChanges.length">{{ t('dashboard.change.noRecentChanges') }}</p>
      <ul v-else class="dashboard-changes">
        <li v-for="change in recentChanges" :key="change.asset_id">
          <router-link :to="'/assets/' + change.asset_id">{{ change.asset_name }}</router-link>
          <span>{{ change.change_type === 'created' ? t('dashboard.change.created') : t('dashboard.change.updated') }}</span>
          <time :datetime="utcTimestamp(change.timestamp)">{{ formatTimeAgo(change.timestamp) }}</time>
        </li>
      </ul>
    </section>

    <details class="workspace-panel dashboard-details" v-if="canRead('assets') || isIec62443Enabled">
      <summary>{{ t('dashboard.workspace.moreMetrics') }}</summary>
      <dl v-if="canRead('assets')" class="dashboard-detail-grid">
        <div v-for="item in operationalMetrics" :key="item.label">
          <dt><router-link v-if="item.to" :to="item.to">{{ item.label }}</router-link><template v-else>{{ item.label }}</template></dt>
          <dd>{{ formatValue(item.value, item.suffix) }}</dd>
        </div>
      </dl>
      <template v-if="isIec62443Enabled">
        <h3><router-link to="/compliance">{{ t('dashboard.widgets.compliance') }}</router-link></h3>
        <dl class="dashboard-detail-grid">
          <div v-for="item in complianceMetrics" :key="item.label">
            <dt>{{ item.label }}</dt>
            <dd>{{ formatValue(item.value, item.suffix) }}</dd>
          </div>
        </dl>
      </template>
      <Button
        v-if="canWrite('assets')"
        :label="t('dashboard.actions.recalculateRiskScores')"
        icon="pi pi-refresh"
        class="p-button-outlined"
        :loading="recalculatingRiskScores"
        @click="recalculateRiskScores"
      />
    </details>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useToast } from 'primevue/usetoast'
import { useTenantFeatures } from '../composables/useTenantFeatures'
import { usePermissions } from '../composables/usePermissions'
import { useAuthStore } from '@/store/auth'
import { getAssetIcon } from '@/utils/assetIcons'
import Button from 'primevue/button'
import api from '../api/api'

const { t, n, locale } = useI18n()
const toast = useToast()
const auth = useAuthStore()
const { isIec62443Enabled } = useTenantFeatures()
const { canRead, canWrite } = usePermissions()

// Reactive data
const recalculatingRiskScores = ref(false)
const exposureData = ref(null)
const reviewsSummary = ref(null)
const dependenciesSummary = ref(null)
const complianceSummary = ref(null)
const recentChanges = ref([])
const dashboardLoading = ref(true)
const riskSummary = ref(null)
const equipment = ref([])
const overdueRisks = ref([])
const overdueFailed = ref(false)
const evidenceMissing = ref(null)

const getPostureScore = () => {
  const total = complianceSummary.value.total_zones || 1
  const compliant = complianceSummary.value.compliant_zones || 0
  return Math.round((compliant / total) * 10)
}

const dashboardMetrics = computed(() => [
  { label: t('riskRegister.summary.open'), value: riskSummary.value?.open, icon: 'pi-folder-open', to: { path: '/risk-register', query: { status: 'open' } }, visible: canRead('risk_register') },
  { label: t('dashboard.workspace.criticalRisks'), value: riskSummary.value?.critical, icon: 'pi-exclamation-circle', to: { path: '/risk-register', query: { band: 'critical' } }, tone: 'attention', visible: canRead('risk_register') },
  { label: t('dashboard.exposure.assetsAtRisk'), value: exposureData.value?.assets_at_risk, icon: 'pi-shield', to: '/assets?risk_score_min=5', visible: canRead('assets') },
  { label: t('dashboard.workspace.highRiskVulnerabilities'), value: exposureData.value?.high_risk_vulnerabilities, icon: 'pi-exclamation-triangle', to: '/vulnerabilities', visible: canRead('vulnerabilities') }
].filter(item => item.visible))

const operationalMetrics = computed(() => [
  { label: t('dashboard.exposure.overallExposure'), value: exposureData.value?.overall_exposure_score, suffix: ' / 10' },
  { label: t('dashboard.exposure.criticalAssets'), value: exposureData.value?.critical_assets, to: '/assets?business_criticality=critical,high' },
  { label: t('dashboard.exposure.assetsWithCriticalVulns'), value: exposureData.value?.assets_with_critical_vulns, to: '/assets?has_critical_vulns=true' },
  { label: t('dashboard.attention.reviewsOverdue'), value: reviewsSummary.value?.overdue_count, to: '/asset-reviews?status=overdue' },
  { label: t('dashboard.attention.missingDependencies'), value: dependenciesSummary.value?.missing_dependencies_count, to: '/assets' }
])

const complianceMetrics = computed(() => [
  { label: t('dashboard.posture.securityPosture'), value: complianceSummary.value?.total_zones ? getPostureScore() : null, suffix: ' / 10' },
  { label: t('dashboard.posture.iec62443Coverage'), value: complianceSummary.value?.coverage_percentage, suffix: '%' },
  { label: t('dashboard.posture.nonCompliantZones'), value: complianceSummary.value?.non_compliant_zones },
  { label: t('dashboard.attention.complianceGaps'), value: complianceSummary.value ? (complianceSummary.value.non_compliant_zones || 0) + (complianceSummary.value.partial_compliant_zones || 0) : null },
  { label: t('dashboard.posture.slGapSummary'), value: complianceSummary.value?.sl_gap_summary?.zones_with_gap },
  { label: t('dashboard.attention.evidenceMissing'), value: evidenceMissing.value }
])

const dueDateFormatter = computed(() => new Intl.DateTimeFormat(locale.value, { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' }))
const formatDueDate = value => dueDateFormatter.value.format(new Date(value))

const formatValue = (value, suffix = '') => value == null ? '—' : n(value) + suffix

// Recent asset activity uses UTC timestamps from the database.
const utcTimestamp = (timestamp) => timestamp && (
  /(?:Z|[+-]\d{2}:\d{2})$/i.test(timestamp) ? timestamp : `${timestamp}Z`
)

const formatTimeAgo = (timestamp) => {
  if (!timestamp) return ''

  const time = Date.parse(utcTimestamp(timestamp))
  if (!Number.isFinite(time)) return ''
  const diffMs = Date.now() - time
  const diffMins = Math.floor(diffMs / 60000)
  const diffHours = Math.floor(diffMs / 3600000)
  const diffDays = Math.floor(diffMs / 86400000)

  const relativeTime = new Intl.RelativeTimeFormat(locale.value)
  if (diffMins < 1) {
    return t('dashboard.change.justNow')
  } else if (diffMins < 60) {
    return relativeTime.format(-diffMins, 'minute')
  } else if (diffHours < 24) {
    return relativeTime.format(-diffHours, 'hour')
  } else {
    return relativeTime.format(-diffDays, 'day')
  }
}

const recalculateRiskScores = async () => {
  recalculatingRiskScores.value = true
  try {
    const response = await api.recalculateAllRiskScores()
    await loadDashboardData()
    toast.add({
      severity: 'success',
      summary: t('common.messages.success'),
      detail: response.data.message || t('dashboard.workspace.recalculated'),
      life: 3000
    })
  } catch (error) {
    console.error('Errore durante il ricalcolo dei risk score:', error)
    toast.add({
      severity: 'error',
      summary: t('common.messages.error'),
      detail: t('dashboard.workspace.recalculateError'),
      life: 3000
    })
  } finally {
    recalculatingRiskScores.value = false
  }
}

const loadDashboardData = async () => {
  dashboardLoading.value = true
  try {
    const [
      exposure,
      reviews,
      dependencies,
      compliance,
      changes,
      evidence,
      register,
      equipmentResult,
      overdueResult
    ] = await Promise.allSettled([
      api.getExposureSummary(),
      api.getReviewsSummary(),
      api.getDependenciesSummary(),
      isIec62443Enabled.value ? api.getComplianceSummary() : null,
      api.getRecentChanges(10),
      isIec62443Enabled.value ? api.getEvidenceMissing() : null,
      canRead('risk_register') ? api.riskRegisterSummary() : null,
      canRead('assets') ? api.getAssets({ global_search: 'EQ-', limit: 4 }) : null,
      canRead('risk_register') ? api.riskRegisterList({ status: 'overdue', sort_by: 'due_date', sort_dir: 'asc', limit: 3 }) : null
    ])

    exposureData.value = exposure.value?.data ?? null
    reviewsSummary.value = reviews.value?.data ?? null
    dependenciesSummary.value = dependencies.value?.data ?? null
    complianceSummary.value = compliance.value?.data ?? null
    recentChanges.value = Array.isArray(changes.value?.data) ? changes.value.data : []
    evidenceMissing.value = evidence.value?.data?.missing_evidence_count ?? null
    riskSummary.value = register.value?.data ?? null
    overdueFailed.value = overdueResult.status === 'rejected'
    overdueRisks.value = overdueResult.value?.data ?? []
    equipment.value = (equipmentResult.value?.data?.data ?? []).filter(asset => asset.tag?.startsWith("EQ-"))
  } finally {
    dashboardLoading.value = false
  }
}

onMounted(loadDashboardData)
</script>

<style scoped>
.dashboard-metrics {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.dashboard-metric {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 12px;
  color: var(--ink-2);
  font-weight: 500;
  text-decoration: none;
}

.dashboard-metric:hover { border-color: var(--ink-3); color: var(--ink); text-decoration: none; }
.dashboard-metric div { display: flex; align-items: baseline; justify-content: space-between; }
.dashboard-metric strong { color: var(--ink); font-size: 30px; font-weight: 650; font-variant-numeric: tabular-nums; }
.dashboard-metric .dashboard-attention { color: var(--color-text-red); }
.dashboard-metric i { font-size: 14px; }
.dashboard-panel-heading { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; }
.dashboard-activity p { margin: 16px 0 0; color: var(--ink-3); }
.dashboard-changes { list-style: none; margin: 16px 0 0; padding: 0; }
.dashboard-changes li {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 100px minmax(92px, auto);
  align-items: baseline;
  gap: 6px 16px;
  padding: 12px 0;
  border-top: 1px solid var(--rule);
  color: var(--ink-3);
  font-size: 14px;
}
.dashboard-changes a { color: var(--ink); font-weight: 550; font-size: 16px; overflow-wrap: anywhere; }
.dashboard-changes time { justify-self: end; }
.dashboard-details summary { cursor: pointer; font-size: 18px; font-weight: 600; }
.dashboard-detail-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 185px), 1fr)); gap: 16px; margin: 20px 0; }
.dashboard-detail-grid div { padding: 8px 0 0; border-top: 1px solid var(--rule); }
.dashboard-detail-grid dt { color: var(--ink-2); }
.dashboard-detail-grid dd { margin: 4px 0 0; color: var(--ink); font-size: 21px; font-weight: 600; }

.dashboard-queue p { margin: 5px 0 0; color: var(--ink-3); }
.queue-list { list-style: none; padding: 0; margin: 15px 0 0; }
.queue-list li { border-top: 1px solid var(--rule); }
.queue-list a {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto auto;
  gap: 12px;
  align-items: center;
  padding: 11px 6px;
  color: var(--ink);
  text-decoration: none;
}
.queue-list a:hover { background: var(--color-background-sunken); }
.queue-icon { display: grid; place-items: center; width: 36px; height: 36px; border-radius: var(--radius-element); background: var(--color-background-orange); color: var(--color-text-orange); }
.queue-name { display: grid; gap: 2px; overflow-wrap: anywhere; }
.queue-name span { color: var(--ink-3); font-size: 14px; }
.queue-list time { font-size: 14px; color: var(--color-text-orange); }
.dashboard-queue .queue-message { margin-top: 12px; }
@media (max-width: 540px) {
  .queue-list a { grid-template-columns: auto minmax(0, 1fr) auto; gap: 4px 10px; }
  .queue-list time { grid-column: 2; }
  .queue-list a > .pi-angle-right { grid-column: 3; grid-row: 1 / span 2; }
}
.metric-label { display: inline-flex; align-items: baseline; gap: 8px; }
.metric-label i { color: var(--ink-3); }
.dashboard-equipment p { margin: 5px 0 0; color: var(--ink-3); }
.equipment-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; list-style: none; margin: 16px 0 0; padding: 0; }
.equipment-link { display: flex; align-items: start; gap: 11px; height: 100%; padding: 12px; border: 1px solid var(--rule); border-radius: var(--radius-element); color: var(--ink); text-decoration: none; }
.equipment-link:hover { background: var(--color-background-sunken); color: var(--ink); text-decoration: none; }
.equipment-icon { display: grid; place-items: center; flex: 0 0 38px; height: 38px; border-radius: var(--radius-element); background: var(--paper); }
.equipment-identity { display: grid; gap: 3px; min-width: 0; overflow-wrap: anywhere; }
.equipment-identity > span { color: var(--ink-3); font-size: 14px; }
.equipment-status i { margin-right: 4px; font-size: 10px; }

@media (max-width: 610px) {
  .equipment-list { grid-template-columns: 1fr; }
}
@media (max-width: 1150px) {
  .dashboard-metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 510px) {
  .dashboard-changes li { grid-template-columns: 1fr auto; }
  .dashboard-changes a { grid-column: 1 / -1; }
}
</style>
