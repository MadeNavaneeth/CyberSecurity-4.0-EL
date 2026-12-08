<!--
  - AssetDetailRiskRegisterTab.vue
  - Embedded Risk Register view for an asset detail page.
  - Fetches this asset's entries via /api/risk-register?asset_id=… (list endpoint,
  - bare JSON array; wrapped shapes tolerated defensively).
-->
<template>
  <div class="asset-risk-register-tab">
    <div class="rr-toolbar">
      <p class="rr-caption">{{ t('riskRegister.assetPanel.caption') }}</p>
      <Button
        :label="t('riskRegister.assetPanel.openFullRegister')"
        icon="pi pi-arrow-right"
        iconPos="right"
        class="p-button-sm"
        @click="openFullRegister"
      />
    </div>

    <!-- Loading -->
    <div v-if="loading" class="rr-loading" aria-live="polite">
      <ProgressSpinner style="width: 2rem; height: 2rem" strokeWidth="4" />
      <span class="rr-loading-text">{{ t('riskRegister.assetPanel.loading') }}</span>
    </div>

    <!-- Error -->
    <div v-else-if="loadError" class="rr-error" role="alert">
      <i class="pi pi-exclamation-triangle rr-error-icon" aria-hidden="true"></i>
      <div class="rr-error-text">
        <strong>{{ t('riskRegister.assetPanel.errorTitle') }}</strong>
        <span>{{ t('riskRegister.error.description') }}</span>
      </div>
      <Button
        :label="t('riskRegister.error.retry')"
        icon="pi pi-refresh"
        class="p-button-outlined p-button-sm"
        @click="fetchEntries"
      />
    </div>

    <!-- Empty -->
    <div v-else-if="entries.length === 0" class="rr-empty">
      <i class="pi pi-shield rr-empty-icon" aria-hidden="true"></i>
      <strong class="rr-empty-title">{{ t('riskRegister.assetPanel.emptyTitle') }}</strong>
      <p class="rr-empty-description">{{ t('riskRegister.assetPanel.emptyDescription') }}</p>
    </div>

    <!-- Content -->
    <template v-else>
      <!-- Compact summary strip: counts by status / treatment + mean inherent -->
      <div class="rr-strip" role="group" :aria-label="t('riskRegister.assetPanel.stripAria')">
        <div class="rr-strip-item">
          <span class="rr-strip-value">{{ entries.length }}{{ truncated ? '+' : '' }}</span>
          <span class="rr-strip-label">{{ t('riskRegister.assetPanel.total') }}</span>
        </div>
        <div class="rr-strip-item">
          <span class="rr-strip-value">{{ formatMean(meanInherent) }}</span>
          <span class="rr-strip-label">{{ t('riskRegister.summary.meanInherent') }}</span>
        </div>
        <div class="rr-strip-divider" aria-hidden="true"></div>
        <div class="rr-strip-group">
          <span class="rr-strip-group-label">{{ t('riskRegister.filters.status') }}</span>
          <span
            v-for="status in STATUS_VALUES"
            :key="status"
            class="rr-pill"
            :class="{ 'rr-pill-zero': statusCounts[status] === 0 }"
          >{{ statusLabel(status) }} <strong>{{ statusCounts[status] }}</strong></span>
        </div>
        <div class="rr-strip-group">
          <span class="rr-strip-group-label">{{ t('riskRegister.filters.treatment') }}</span>
          <span
            v-for="treatment in TREATMENT_VALUES"
            :key="treatment"
            class="rr-pill"
            :class="{ 'rr-pill-zero': treatmentCounts[treatment] === 0 }"
          >{{ treatmentLabel(treatment) }} <strong>{{ treatmentCounts[treatment] }}</strong></span>
        </div>
      </div>
      <p v-if="truncated" class="rr-note">{{ t('riskRegister.assetPanel.truncatedNote') }}</p>

      <!-- Compact table -->
      <DataTable
        :value="entries"
        class="p-datatable-sm rr-table"
        :rows="entries.length"
        :aria-label="t('riskRegister.title')"
      >
        <Column :header="t('riskRegister.table.score')" style="width: 76px">
          <template #body="{ data }">
            <span
              class="score-badge"
              :class="scoreBandClass(scoreOf(data))"
              :title="`${t('riskRegister.detail.inherent')} ${scoreOf(data)} · ${t('riskRegister.detail.residual')} ${residualScoreOf(data) ?? '—'}`"
            >
              {{ scoreOf(data) }}
            </span>
          </template>
        </Column>

        <Column :header="t('riskRegister.table.title')" style="min-width: 200px">
          <template #body="{ data }">
            <span class="rr-title-text">{{ data.title }}</span>
          </template>
        </Column>

        <Column :header="t('riskRegister.table.likelihoodImpact')" style="width: 76px">
          <template #body="{ data }">
            <span class="li-cell">{{ scaleOf(data.likelihood) }} × {{ scaleOf(data.impact) }}</span>
          </template>
        </Column>

        <Column :header="t('riskRegister.table.status')" style="width: 118px">
          <template #body="{ data }">
            <Tag v-if="data.status" :value="statusLabel(data.status)" :severity="statusSeverity(data.status)" />
            <span v-else>{{ t('common.strings.na') }}</span>
          </template>
        </Column>

        <Column :header="t('riskRegister.table.treatment')" style="width: 118px">
          <template #body="{ data }">
            {{ data.treatment ? treatmentLabel(data.treatment) : t('common.strings.na') }}
          </template>
        </Column>

        <Column :header="t('riskRegister.table.due')" style="width: 120px">
          <template #body="{ data }">
            <span :class="{ 'due-overdue': isOverdue(data) }" :title="isOverdue(data) ? t('riskRegister.table.overdue') : undefined">
              {{ formatDate(data.due_date) }}
            </span>
          </template>
        </Column>
      </DataTable>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import Button from 'primevue/button'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import Tag from 'primevue/tag'
import ProgressSpinner from 'primevue/progressspinner'
import api from '@/api/api'

const props = defineProps({
  assetId: { type: [String, Number], required: true }
})

const { t } = useI18n()
const router = useRouter()

const STATUS_VALUES = ['open', 'in_progress', 'mitigated', 'accepted', 'closed']
const TREATMENT_VALUES = ['mitigate', 'accept', 'transfer', 'avoid']
const FETCH_LIMIT = 50

const entries = ref([])
const loading = ref(true)
const loadError = ref(false)
const truncated = ref(false)

// ---------- Data ----------
async function fetchEntries() {
  loading.value = true
  loadError.value = false
  try {
    const res = await api.riskRegisterList({ asset_id: props.assetId, limit: FETCH_LIMIT })
    const data = res?.data
    // Contract: GET /risk-register returns a bare JSON array. Tolerate wrapped
    // shapes so a drifting backend degrades gracefully.
    const raw = Array.isArray(data) ? data : (Array.isArray(data?.items) ? data.items : [])
    entries.value = raw.filter(e => e && typeof e === 'object')
    truncated.value = entries.value.length >= FETCH_LIMIT
  } catch (error) {
    console.error('Error fetching asset risk entries:', error)
    entries.value = []
    loadError.value = true
  } finally {
    loading.value = false
  }
}

function openFullRegister() {
  router.push({ path: '/risk-register', query: { asset_id: String(props.assetId) } })
}

// ---------- Derived summary (this asset only) ----------
const statusCounts = computed(() => {
  const counts = Object.fromEntries(STATUS_VALUES.map(s => [s, 0]))
  for (const entry of entries.value) {
    const status = (entry?.status || '').toLowerCase()
    if (status in counts) counts[status] += 1
  }
  return counts
})

const treatmentCounts = computed(() => {
  const counts = Object.fromEntries(TREATMENT_VALUES.map(tr => [tr, 0]))
  for (const entry of entries.value) {
    const treatment = (entry?.treatment || '').toLowerCase()
    if (treatment in counts) counts[treatment] += 1
  }
  return counts
})

const meanInherent = computed(() => {
  const scores = entries.value
    .map(scoreOf)
    .filter(n => Number.isFinite(n))
  if (scores.length === 0) return null
  return scores.reduce((sum, n) => sum + n, 0) / scores.length
})

// ---------- Row helpers ----------
function scaleOf(value) {
  const n = Number(value)
  return Number.isFinite(n) && n > 0 ? Math.round(n) : '—'
}

function scoreOf(entry) {
  if (Number.isFinite(Number(entry?.inherent_score))) return Number(entry.inherent_score)
  const l = Number(entry?.likelihood)
  const i = Number(entry?.impact)
  return Number.isFinite(l) && Number.isFinite(i) ? l * i : 0
}

function residualScoreOf(entry) {
  if (Number.isFinite(Number(entry?.residual_score))) return Number(entry.residual_score)
  const l = Number(entry?.residual_likelihood)
  const i = Number(entry?.residual_impact)
  return Number.isFinite(l) && Number.isFinite(i) ? l * i : null
}

function isOverdue(entry) {
  if (!entry?.due_date) return false
  if ((entry.status || '').toLowerCase() === 'closed') return false
  const due = new Date(String(entry.due_date).slice(0, 10))
  if (isNaN(due)) return false
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return due < today
}

function formatDate(value) {
  if (!value) return t('common.strings.na')
  const d = new Date(String(value).slice(0, 10))
  return isNaN(d) ? String(value) : d.toLocaleDateString()
}

function formatMean(value) {
  if (value === null || value === undefined || value === '') return '—'
  const n = Number(value)
  return Number.isFinite(n) ? n.toFixed(1) : '—'
}

function scoreBandClass(score) {
  if (score >= 15) return 'band-critical'
  if (score >= 10) return 'band-high'
  if (score >= 5) return 'band-medium'
  return 'band-low'
}

const knownLabel = (list, prefix, value) => (list.includes(value) ? t(`${prefix}.${value}`) : value)
const statusLabel = (value) => knownLabel(STATUS_VALUES, 'riskRegister.status', value)
const treatmentLabel = (value) => knownLabel(TREATMENT_VALUES, 'riskRegister.treatment', value)

function statusSeverity(status) {
  const map = { open: 'info', in_progress: 'warning', mitigated: 'success', accepted: 'secondary', closed: 'success' }
  return map[status] || 'info'
}

onMounted(fetchEntries)
</script>

<style scoped>
.asset-risk-register-tab {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--main-radius);
  padding: 1.25rem;
  max-width: 1200px;
}

.rr-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  margin-bottom: 1rem;
}

.rr-caption {
  margin: 0;
  color: var(--text-color-light);
  font-size: 0.88rem;
}

/* Loading / error / empty states */
.rr-loading {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 2rem 1rem;
  color: var(--text-color-light);
  justify-content: center;
}

.rr-loading-text {
  font-size: 0.9rem;
}

.rr-error {
  display: flex;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
  padding: 1.25rem 1rem;
}

.rr-error-icon {
  font-size: 1.5rem;
  color: var(--warning-color);
}

.rr-error-text {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  flex: 1;
  min-width: 220px;
}

.rr-error-text span {
  color: var(--text-color-light);
  font-size: 0.88rem;
}

.rr-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
  padding: 2.5rem 1rem;
  text-align: center;
}

.rr-empty-icon {
  font-size: 2.5rem;
  color: var(--text-color-light);
}

.rr-empty-title {
  font-size: 1.05rem;
}

.rr-empty-description {
  margin: 0;
  color: var(--text-color-light);
  max-width: 46ch;
  font-size: 0.9rem;
}

/* Summary strip */
.rr-strip {
  display: flex;
  align-items: center;
  gap: 1.25rem;
  flex-wrap: wrap;
  padding: 0.75rem 1rem;
  margin-bottom: 0.75rem;
  border: 1px solid var(--surface-border);
  border-radius: var(--main-radius);
  background: var(--surface-ground);
}

.rr-strip-item {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.1rem;
  min-width: 4rem;
}

.rr-strip-value {
  font-size: 1.35rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  line-height: 1.1;
}

.rr-strip-label {
  font-size: 0.72rem;
  color: var(--text-color-light);
  text-transform: uppercase;
  letter-spacing: 0.06em;
  font-weight: 600;
}

.rr-strip-divider {
  width: 1px;
  align-self: stretch;
  background: var(--surface-border);
}

.rr-strip-group {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  flex-wrap: wrap;
}

.rr-strip-group-label {
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-color-light);
  margin-right: 0.15rem;
}

.rr-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  padding: 0.12rem 0.55rem;
  border-radius: 999px;
  border: 1px solid var(--surface-border);
  background: var(--surface-card);
  font-size: 0.76rem;
  font-weight: 600;
  color: var(--text-color);
}

.rr-pill strong {
  font-variant-numeric: tabular-nums;
}

.rr-pill-zero {
  opacity: 0.45;
  font-weight: 500;
}

.rr-note {
  margin: 0 0 0.5rem 0;
  font-size: 0.78rem;
  color: var(--text-color-light);
}

/* Table */
.rr-title-text {
  font-weight: 600;
  white-space: normal;
}

.li-cell {
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.due-overdue {
  color: color-mix(in srgb, var(--danger-color) 78%, var(--text-color));
  font-weight: 700;
}

.score-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 2rem;
  padding: 0.15rem 0.5rem;
  border-radius: 999px;
  font-weight: 800;
  font-size: 0.82rem;
  font-variant-numeric: tabular-nums;
  border: 1px solid transparent;
}

.band-low { background: color-mix(in srgb, var(--success-color) 18%, transparent); color: var(--success-color); border-color: color-mix(in srgb, var(--success-color) 40%, transparent); }
.band-medium { background: color-mix(in srgb, var(--warning-color) 20%, transparent); color: color-mix(in srgb, var(--warning-color) 70%, var(--text-color)); border-color: color-mix(in srgb, var(--warning-color) 45%, transparent); }
.band-high { background: color-mix(in srgb, var(--warning-color) 35%, var(--danger-color) 15%); color: color-mix(in srgb, var(--danger-color) 80%, var(--text-color)); border-color: color-mix(in srgb, var(--warning-color) 50%, var(--danger-color) 50%); }
.band-critical { background: color-mix(in srgb, var(--danger-color) 18%, transparent); color: var(--danger-color); border-color: color-mix(in srgb, var(--danger-color) 45%, transparent); }

/* =============================================================
   Astryx Neutral refinements
   ============================================================= */
.asset-risk-register-tab {
  padding: 24px;
  border: 1px solid var(--color-border-subtle);
  border-radius: var(--radius-container);
  background: var(--color-background-surface);
}

.rr-toolbar {
  margin-bottom: 18px;
}

.rr-caption {
  color: var(--color-text-secondary);
  font-size: 14px;
  line-height: 1.55;
  max-width: 70ch;
}

.rr-strip {
  gap: 16px;
  padding: 14px 16px;
  margin-bottom: 14px;
  border: 1px solid var(--color-border-subtle);
  border-radius: var(--radius-element);
  background: var(--color-background-sunken);
}

.rr-strip-label,
.rr-strip-group-label {
  font-size: 13px;
  font-weight: 500;
  color: var(--color-text-tertiary);
  text-transform: none;
  letter-spacing: 0;
}

.rr-strip-value {
  font-size: 22px;
  font-weight: 600;
  line-height: 1.2;
  letter-spacing: -0.01em;
}

.rr-strip-divider {
  background: var(--color-border-subtle);
}

.rr-pill {
  padding: 3px 10px;
  border: 1px solid var(--color-border-subtle);
  background: var(--color-background-surface);
  font-size: 13px;
  font-weight: 500;
  color: var(--color-text-secondary);
}

.rr-pill strong {
  color: var(--color-text-primary);
  font-weight: 600;
}

.rr-pill-zero {
  opacity: 0.5;
}

.rr-note {
  color: var(--color-text-tertiary);
  font-size: 13px;
}

.rr-title-text {
  font-size: 15px;
  font-weight: 500;
}

.li-cell {
  font-size: 14px;
  color: var(--color-text-secondary);
}

.due-overdue {
  color: var(--color-text-red);
  font-weight: 600;
}

.score-badge {
  min-width: 36px;
  padding: 3px 8px;
  border-radius: var(--radius-sm);
  border: 1px solid transparent;
  font-size: 14px;
  font-weight: 600;
}

.band-low {
  background: var(--color-background-green);
  color: var(--color-text-green);
  border-color: var(--color-border-green);
}
.band-medium {
  background: var(--color-background-yellow);
  color: var(--color-text-yellow);
  border-color: var(--color-border-yellow);
}
.band-high {
  background: var(--color-background-orange);
  color: var(--color-text-orange);
  border-color: var(--color-border-orange);
}
.band-critical {
  background: var(--color-background-red);
  color: var(--color-text-red);
  border-color: var(--color-border-red);
}

.rr-empty {
  padding: 48px 16px;
}
.rr-empty-icon {
  font-size: 30px;
  color: var(--color-text-tertiary);
}
.rr-empty-title {
  font-size: 17px;
  font-weight: 600;
}
.rr-empty-description {
  color: var(--color-text-secondary);
  font-size: 14px;
}

.rr-error {
  border: 1px solid var(--color-border-subtle);
  border-left: 3px solid var(--color-text-red);
  border-radius: var(--radius-sm);
  padding: 16px;
  background: var(--color-background-surface);
}
.rr-error-icon {
  color: var(--color-text-red);
}
.rr-error-text span {
  color: var(--color-text-secondary);
  font-size: 14px;
}

.rr-loading {
  color: var(--color-text-secondary);
}
</style>
