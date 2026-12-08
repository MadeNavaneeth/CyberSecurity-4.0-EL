<template>
  <div class="vulnerabilities-page cohere-vulns">

    <header class="workspace-heading workspace-heading--secondary">
      <div class="cohere-masthead-copy">
        <h1 class="workspace-page-title">{{ t('vulnerabilities.title') }}</h1>
        <p class="workspace-page-description">{{ t('vulnerabilities.pageDescription') }}</p>
      </div>
    </header>

    <div class="stats-grid" role="group" :aria-label="t('vulnerabilities.severity')">
      <button
        v-for="level in severityViews"
        :key="level"
        type="button"
        :class="['stat-card', 'stat-' + level]"
        :aria-pressed="appliedSeverity === (level === 'total' ? null : level)"
        @click="selectSeverity(level)"
      >
        <span class="stat-value">{{ stats.total_vulnerabilities == null ? '—' : level === 'total' ? stats.total_vulnerabilities : stats.by_severity?.[level] ?? 0 }}</span>
        <span class="stat-label">{{ t('vulnerabilities.' + level) }}</span>
      </button>
    </div>

    <!-- Filters -->
    <section class="filters-section">
      <div class="filters-base">
        <div class="cohere-filter-field">
          <label class="cohere-filter-label" for="vuln-severity">{{ t('vulnerabilities.severity') }}</label>
          <Dropdown
            input-id="vuln-severity"
            v-model="filters.severity"
            :options="severityOptions"
            optionLabel="label"
            optionValue="value"
            :placeholder="t('vulnerabilities.allSeverities')"
            showClear
            class="w-full"
          />
        </div>
        <div class="cohere-filter-field">
          <label class="cohere-filter-label" for="vuln-source">{{ t('vulnerabilities.source') }}</label>
          <Dropdown
            input-id="vuln-source"
            v-model="filters.source"
            :options="sourceOptions"
            optionLabel="label"
            optionValue="value"
            :placeholder="t('vulnerabilities.allSources')"
            showClear
            class="w-full"
          />
        </div>
      </div>
      <details class="table-filter-disclosure">
        <summary>{{ t('assets.strings.advancedFilters') }}</summary>
        <div class="filters-base">
          <div class="cohere-filter-field">
            <label class="cohere-filter-label" for="vuln-publishedFrom">{{ t('vulnerabilities.publishedFrom') }}</label>
            <Calendar
              input-id="vuln-publishedFrom"
              v-model="filters.publishedFrom"
              :showIcon="true"
              dateFormat="yy-mm-dd"
              :maxDate="filters.publishedTo || new Date()"
              class="w-full"
            />
          </div>
          <div class="cohere-filter-field">
            <label class="cohere-filter-label" for="vuln-publishedTo">{{ t('vulnerabilities.publishedTo') }}</label>
            <Calendar
              input-id="vuln-publishedTo"
              v-model="filters.publishedTo"
              :showIcon="true"
              dateFormat="yy-mm-dd"
              :minDate="filters.publishedFrom"
              :maxDate="new Date()"
              class="w-full"
            />
          </div>
          <div class="cohere-filter-field">
            <label class="cohere-filter-label" for="vuln-cvssMin">{{ t('vulnerabilities.cvssMin') }}</label>
            <InputNumber
              input-id="vuln-cvssMin"
              v-model="filters.cvssMin"
              :min="0"
              :max="10"
              :step="0.1"
              :placeholder="t('vulnerabilities.min')"
              class="w-full"
            />
          </div>
          <div class="cohere-filter-field">
            <label class="cohere-filter-label" for="vuln-cvssMax">{{ t('vulnerabilities.cvssMax') }}</label>
            <InputNumber
              input-id="vuln-cvssMax"
              v-model="filters.cvssMax"
              :min="0"
              :max="10"
              :step="0.1"
              :placeholder="t('vulnerabilities.max')"
              class="w-full"
            />
          </div>
        </div>
      </details>
      <div class="filter-actions">
        <Button
          :label="t('common.actions.search')"
          icon="pi pi-search"
          class="cohere-btn-ink"
          @click="applyFilters"
        />
        <Button
          :label="t('common.actions.clear')"
          icon="pi pi-times"
          @click="clearFilters"
          class="cohere-clear p-button-text"
        />
      </div>
    </section>

    <!-- Vulnerabilities table — research-table pattern -->
    <section class="table-section">
      <DataTable
        :value="vulnerabilities" 
        :loading="loading"
        :paginator="true"
        :rows="rowsPerPage"
        :first="currentPage * rowsPerPage"
        :totalRecords="totalRecords"
        :rowsPerPageOptions="[50, 100, 200, 500]"
        :lazy="true"
        @page="onPage"
        @sort="onSort"
        :emptyMessage="t('vulnerabilities.noVulnerabilities')"
        :sortField="sortField"
        :sortOrder="sortOrder"
        class="p-datatable-sm"
      >
        <template #empty>
          <div class="empty-panel">
            <p class="empty-panel-title">{{ t('vulnerabilities.noVulnerabilities') }}</p>
            <p class="empty-panel-note">Adjust the filters or clear the search to widen the view.</p>
          </div>
        </template>

        <template #header>
          <div class="table-header">
            <div class="table-search-field">
              <span class="cohere-filter-label">{{ t('common.actions.search') }}</span>
              <span class="p-icon-field p-icon-field-left">
                <i class="pi pi-search p-input-icon" aria-hidden="true" />
                <InputText
                  v-model="globalFilter"
                  :placeholder="t('common.actions.search')"
                  @input="onGlobalFilter"
                />
              </span>
            </div>
          </div>
        </template>

        <Column field="cve_id" :header="t('vulnerabilities.cveId')" sortable class="vulns-col-cve">
          <template #body="{ data }">
            <span class="cve-cell">
              <a
                v-if="data.cve_id"
                :href="`https://nvd.nist.gov/vuln/detail/${data.cve_id}`"
                target="_blank"
                rel="noopener noreferrer"
                class="cve-link"
              >
                {{ data.cve_id }}
              </a>
              <span v-else>{{ data.title }}</span>
              <span v-if="(data.source || '').toLowerCase() === 'cisa'" class="cohere-kev-chip">{{ t('vulnerabilities.strings.kev') }}</span>
            </span>
          </template>
        </Column>

        <Column field="title" :header="t('vulnerabilities.title')" sortable>
          <template #body="{ data }">
            <div class="vuln-title">
              {{ data.title }}
              <Button 
                icon="pi pi-external-link" 
                class="p-button-text p-button-sm ml-2"
                @click="viewDetail(data.id)"
                v-tooltip.top="t('vulnerabilities.viewDetail')"
              />
            </div>
          </template>
        </Column>

        <Column field="severity" :header="t('vulnerabilities.severity')" sortable>
          <template #body="{ data }">
            <Tag
              :value="data.severity"
              :severity="getSeveritySeverity(data.severity)"
              :class="['cohere-sev', `cohere-sev-${(data.severity || 'none').toLowerCase()}`]"
            />
          </template>
        </Column>

        <Column field="cvss_v3_score" :header="t('vulnerabilities.cvssScore')" sortable class="vulns-col-cvss">
          <template #body="{ data }">
            <span
              class="cvss-score"
              :class="`cvss-${(data.cvss_v3_score || data.cvss_v2_score) ? (data.severity || 'none').toLowerCase() : 'none'}`"
            >{{ data.cvss_v3_score || data.cvss_v2_score || '—' }}</span>
          </template>
        </Column>

        <Column field="source" :header="t('vulnerabilities.source')" sortable>
          <template #body="{ data }">
            <Tag :value="data.source.toUpperCase()" class="cohere-mono-chip" />
          </template>
        </Column>

        <Column field="published_date" :header="t('vulnerabilities.publishedDate')" sortable class="vulns-col-date">
          <template #body="{ data }">
            {{ formatDate(data.published_date) }}
          </template>
        </Column>

        <Column field="affected_assets_count" :header="t('vulnerabilities.affectedAssets')" sortable>
          <template #body="{ data }">
            <Button 
              :label="(data.affected_assets_count || 0).toString()" 
              icon="pi pi-link"
              class="p-button-text p-button-sm"
              @click="viewAffectedAssets(data.id)"
              :disabled="(data.affected_assets_count || 0) === 0"
            />
          </template>
        </Column>

        <Column :header="t('common.strings.actions')">
          <template #body="{ data }">
            <Button 
              icon="pi pi-eye" 
              class="p-button-text vuln-row-action" 
              @click="viewDetail(data.id)"
              v-tooltip.top="t('vulnerabilities.viewDetail')"
            />
          </template>
        </Column>
      </DataTable>
    </section>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter, useRoute } from 'vue-router'
import { useToast } from 'primevue/usetoast'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import Button from 'primevue/button'
import Tag from 'primevue/tag'
import Dropdown from 'primevue/dropdown'
import Calendar from 'primevue/calendar'
import InputNumber from 'primevue/inputnumber'
import InputText from 'primevue/inputtext'
import api from '@/api/api'

const { t } = useI18n()
const router = useRouter()
const route = useRoute()
const toast = useToast()

const vulnerabilities = ref([])
const loading = ref(false)
const stats = ref({})
const globalFilter = ref('')
const totalRecords = ref(0)
const currentPage = ref(0)
const rowsPerPage = ref(100)
const sortField = ref(null)
const sortOrder = ref(null)
let searchTimeout = null

const filters = ref({
  severity: null,
  source: null,
  publishedFrom: null,
  publishedTo: null,
  cvssMin: null,
  cvssMax: null
})

const severityViews = ['total', 'critical', 'high', 'medium', 'low']
const appliedSeverity = ref(null)

const severityOptions = [
  { label: t('vulnerabilities.critical'), value: 'critical' },
  { label: t('vulnerabilities.high'), value: 'high' },
  { label: t('vulnerabilities.medium'), value: 'medium' },
  { label: t('vulnerabilities.low'), value: 'low' }
]

const sourceOptions = [
  { label: 'NVD', value: 'nvd' },
  { label: 'ICS-CERT', value: 'ics-cert' },
  { label: 'CISA', value: 'cisa' },
  { label: t('vulnerabilities.vendor'), value: 'vendor' },
  { label: t('vulnerabilities.custom'), value: 'custom' }
]


async function fetchVulnerabilities() {
  loading.value = true
  try {
    const params = {
      skip: currentPage.value * rowsPerPage.value,
      limit: rowsPerPage.value
    }
    
    if (appliedSeverity.value) params.severity = appliedSeverity.value

    if (filters.value.source) params.source = filters.value.source
    
    // Date filters
    if (filters.value.publishedFrom) {
      // Convert Date to ISO string format
      params.published_from = filters.value.publishedFrom.toISOString().split('T')[0]
    }
    if (filters.value.publishedTo) {
      // Convert Date to ISO string format
      params.published_to = filters.value.publishedTo.toISOString().split('T')[0]
    }
    
    // CVSS score filters
    if (filters.value.cvssMin !== null && filters.value.cvssMin !== undefined && filters.value.cvssMin !== '') {
      params.cvss_min = parseFloat(filters.value.cvssMin)
    }
    if (filters.value.cvssMax !== null && filters.value.cvssMax !== undefined && filters.value.cvssMax !== '') {
      params.cvss_max = parseFloat(filters.value.cvssMax)
    }
    
    if (globalFilter.value && globalFilter.value.trim()) {
      params.search = globalFilter.value.trim()
    }
    if (sortField.value) {
      params.sort_field = sortField.value
      params.sort_order = sortOrder.value === 1 ? 'asc' : 'desc'
    }
    
    const res = await api.getVulnerabilities(params)
    
    // Handle both old format (array) and new format (object with items and total)
    if (Array.isArray(res.data)) {
      vulnerabilities.value = res.data
      // Estimate total if not provided
      if (vulnerabilities.value.length < rowsPerPage.value) {
        totalRecords.value = currentPage.value * rowsPerPage.value + vulnerabilities.value.length
      } else {
        totalRecords.value = (currentPage.value + 1) * rowsPerPage.value + 1
      }
    } else if (res.data && res.data.items) {
      vulnerabilities.value = res.data.items || []
      totalRecords.value = res.data.total || 0
    } else {
      vulnerabilities.value = []
      totalRecords.value = 0
    }
  } catch (error) {
    console.error('Error fetching vulnerabilities:', error)
    toast.add({
      severity: 'error',
      summary: t('common.messages.error'),
      detail: t('vulnerabilities.errorLoading'),
      life: 3000
    })
  } finally {
    loading.value = false
  }
}

async function fetchStats() {
  try {
    const res = await api.getVulnerabilityStats()
    stats.value = res.data || {}
  } catch (error) {
    console.error('Error fetching stats:', error)
  }
}

function onPage(event) {
  currentPage.value = event.page
  rowsPerPage.value = event.rows
  fetchVulnerabilities()
}

function onSort(event) {
  // Handle server-side sorting
  // PrimeVue passes: { sortField: string, sortOrder: number (1=asc, -1=desc) }
  if (event && event.sortField) {
    sortField.value = event.sortField
    sortOrder.value = event.sortOrder // 1 for asc, -1 for desc
  } else {
    sortField.value = null
    sortOrder.value = null
  }
  // Reset to first page when sorting changes
  currentPage.value = 0
  fetchVulnerabilities()
}

function applyFilters() {
  appliedSeverity.value = filters.value.severity
  currentPage.value = 0
  fetchVulnerabilities()
}

function selectSeverity(level) {
  filters.value.severity = level === 'total' ? null : level
  applyFilters()
}

function clearFilters() {
  filters.value = {
    severity: null,
    source: null,
    publishedFrom: null,
    publishedTo: null,
    cvssMin: null,
    cvssMax: null
  }
  globalFilter.value = ''
  // Remove query parameters when clearing filters
  if (Object.keys(route.query).length) router.replace({ query: {} })
  else applyFilters()
}

function onGlobalFilter() {
  // Debounce search to avoid too many API calls
  if (searchTimeout) {
    clearTimeout(searchTimeout)
  }
  searchTimeout = setTimeout(() => {
    // Reset to first page when searching
    currentPage.value = 0
    fetchVulnerabilities()
  }, 500) // 500ms debounce
}

function viewDetail(vulnerabilityId) {
  router.push(`/vulnerabilities/${vulnerabilityId}`)
}

function viewAffectedAssets(vulnerabilityId) {
  // Navigate to vulnerability detail with assets tab
  router.push(`/vulnerabilities/${vulnerabilityId}?tab=assets`)
}

function formatDate(dateString) {
  if (!dateString) return '-'
  const date = new Date(dateString)
  return date.toLocaleDateString()
}

function getSeveritySeverity(severity) {
  const severityMap = {
    'critical': 'danger',
    'high': 'warning',
    'medium': 'info',
    'low': 'success'
  }
  return severityMap[severity] || null
}

// Initialize filters from query parameters
function initializeFiltersFromQuery() {
  const query = route.query
  
  const severity = Array.isArray(query.severity) ? query.severity[0] : query.severity
  filters.value.severity = severity?.split(',')[0]?.trim() || null
  appliedSeverity.value = filters.value.severity

  if (query.source) {
    filters.value.source = Array.isArray(query.source) ? query.source[0] : query.source
  }
  
  // Date filters
  if (query.publishedFrom) {
    const dateStr = Array.isArray(query.publishedFrom) ? query.publishedFrom[0] : query.publishedFrom
    filters.value.publishedFrom = new Date(dateStr)
  }
  
  if (query.publishedTo) {
    const dateStr = Array.isArray(query.publishedTo) ? query.publishedTo[0] : query.publishedTo
    filters.value.publishedTo = new Date(dateStr)
  }
  
  // CVSS score filters
  if (query.cvssMin) {
    filters.value.cvssMin = parseFloat(Array.isArray(query.cvssMin) ? query.cvssMin[0] : query.cvssMin)
  }
  
  if (query.cvssMax) {
    filters.value.cvssMax = parseFloat(Array.isArray(query.cvssMax) ? query.cvssMax[0] : query.cvssMax)
  }
}

onMounted(() => {
  initializeFiltersFromQuery()
  fetchVulnerabilities()
  fetchStats()
})

// Watch for route query changes
watch(() => route.query, () => {
  initializeFiltersFromQuery()
  currentPage.value = 0
  fetchVulnerabilities()
}, { deep: true })
</script>
<style scoped>
/* =============================================================
   Folio Press — Vulnerabilities
   ============================================================= */
.vulnerabilities-page {
  margin: 0;
  background: var(--paper);
  color: var(--ink);
  font-family: 'Geist', 'Inter', 'Helvetica Neue', Arial, system-ui, sans-serif;
  font-size: var(--t-body, 15px);
  line-height: 1.55;
  min-height: calc(100vh - 56px);
}

/* ---------- Masthead ---------- */
.cohere-masthead {
  max-width: none;
  margin: 0;
  padding: 0;
}

.cohere-kicker {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 0 14px;
  font-family: 'Geist Mono', ui-monospace, monospace;
  font-size: var(--t-micro, 11px);
  font-weight: 400;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--ink-3);
}

.cohere-kicker-mark {
  width: 6px;
  height: 6px;
  background: var(--vermilion);
  flex-shrink: 0;
}

.cohere-masthead-title {
  margin: 0;
  font-family: 'Geist', 'Inter', system-ui, sans-serif;
  font-size: clamp(32px, 3.4vw, 44px);
  font-weight: 400;
  line-height: 1.02;
  letter-spacing: -0.03em;
  color: var(--ink);
}

.masthead-stop { color: var(--vermilion); }

.masthead-rule {
  border: 0;
  border-top: 1px solid var(--ink);
  margin: 20px 0 16px;
  width: 100%;
}

.cohere-masthead-sub {
  margin: 0;
  max-width: 62ch;
  font-size: clamp(18px, 1.4vw, 20px);
  line-height: 1.45;
  letter-spacing: -0.01em;
  color: var(--ink-2);
}

/* ---------- Filters ---------- */
.filters-section {
  max-width: none;
  margin: 28px 0 0;
  padding: 14px 0;
  border-top: 1px solid var(--ink);
  border-bottom: 1px solid var(--rule);
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
}

.filters-base {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  align-items: end;
  gap: 14px;
  flex: 1;
  min-width: 0;
}

.cohere-filter-field {
  display: flex;
  flex-direction: column;
  gap: 5px;
  min-width: 0;
}

.cohere-filter-label {
  font-family: 'Geist Mono', ui-monospace, monospace;
  font-size: var(--t-micro, 11px);
  font-weight: 400;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--ink-3);
}

.filter-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-bottom: 0;
}

.vulnerabilities-page :deep(.p-button) {
  border-radius: 0 !important;
  box-shadow: none !important;
  font-family: 'Geist', 'Inter', system-ui, sans-serif !important;
  font-size: 13px !important;
  font-weight: 500 !important;
  letter-spacing: 0 !important;
  min-height: 38px !important;
  padding: 0 14px !important;
  background: transparent !important;
  border: 1px solid var(--ink) !important;
  color: var(--ink) !important;
}
.vulnerabilities-page :deep(.p-button:hover) { background: var(--ink) !important; color: var(--paper) !important; }
.vulnerabilities-page :deep(.p-button .p-button-icon) { font-size: 12px; }
.vulnerabilities-page :deep(.cohere-btn-ink) {
  background: var(--violet-500) !important;
  border-color: var(--violet-500) !important;
  color: #fff !important;
}
.vulnerabilities-page :deep(.cohere-btn-ink:hover) { background: var(--ink) !important; border-color: var(--ink) !important; }
.vulnerabilities-page :deep(.p-button.p-button-text) { border-color: transparent !important; color: var(--ink-2) !important; padding: 0 6px !important; }
.vulnerabilities-page :deep(.p-button.p-button-text:hover) { color: var(--ink) !important; background: transparent !important; }

.vulnerabilities-page :deep(.p-dropdown),
.vulnerabilities-page :deep(.p-inputtext),
.vulnerabilities-page :deep(.p-inputnumber-input),
.vulnerabilities-page :deep(.p-calendar .p-inputtext) {
  border: 1px solid var(--rule) !important;
  border-radius: 0 !important;
  background: var(--paper-raised) !important;
  color: var(--ink) !important;
  box-shadow: none !important;
  font-family: 'Geist', 'Inter', system-ui, sans-serif !important;
  font-size: 13px !important;
  height: 38px !important;
  min-height: 38px !important;
}
.vulnerabilities-page :deep(.p-dropdown) { min-width: 0; width: 100%; align-items: center; }
.vulnerabilities-page :deep(.p-calendar),
.vulnerabilities-page :deep(.p-inputnumber) { width: 100% !important; }
.vulnerabilities-page :deep(.p-dropdown .p-dropdown-label) { padding: 0 10px !important; font-size: 13px !important; display: flex; align-items: center; }
.vulnerabilities-page :deep(.p-dropdown .p-dropdown-trigger) { width: 32px; color: var(--ink-3); }
.vulnerabilities-page :deep(.p-calendar .p-button) {
  border: 0 !important;
  border-left: 1px solid var(--rule) !important;
  border-radius: 0 !important;
  background: transparent !important;
  color: var(--ink-3) !important;
  width: 34px;
  min-height: 36px !important;
}
.vulnerabilities-page :deep(.p-dropdown:not(.p-disabled).p-focus),
.vulnerabilities-page :deep(.p-inputtext:enabled:focus) { border-color: var(--ink) !important; box-shadow: none !important; }
.vulnerabilities-page :deep(.p-inputnumber) { width: 100%; }
.vulnerabilities-page :deep(.p-inputnumber-input) { width: 100%; padding: 0 10px !important; }

/* ---------- Stats strip ---------- */
.stats-grid {
  max-width: none;
  margin: 0 !important;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 8px;
}

.stat-card {
  display: grid;
  gap: 4px;
  padding: 14px 12px;
  min-width: 0;
  text-align: left;
  background: var(--paper-raised);
  border: 1px solid var(--rule);
  border-radius: var(--radius-element);
  cursor: pointer;
}
.stat-card:hover { border-color: var(--ink-3); }
.stat-card[aria-pressed="true"] { border-color: var(--ink); background: var(--color-background-sunken); }

.stat-value {
  font-family: 'Geist', 'Inter', system-ui, sans-serif;
  font-size: clamp(40px, 3.8vw, 58px);
  font-weight: 400;
  line-height: 0.95;
  letter-spacing: -0.035em;
  color: var(--ink);
  font-variant-numeric: lining-nums tabular-nums;
  margin-bottom: 8px;
}

.stat-label {
  font-family: 'Geist Mono', ui-monospace, monospace;
  font-size: var(--t-micro, 11px);
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--ink-3);
}

.stat-critical .stat-value,
.stat-high .stat-value { color: var(--vermilion-ink); }
.stat-medium .stat-value { color: var(--violet-ink); }
.stat-low .stat-value { color: var(--ink-3); }

/* ---------- Table ---------- */
.table-section {
  max-width: none;
  margin: 0;
  padding: 0 0 96px;
}

.table-section :deep(.p-datatable) {
  background: transparent !important;
  font-family: 'Geist', 'Inter', system-ui, sans-serif !important;
  font-size: var(--t-body, 15px) !important;
}

.table-section :deep(.p-datatable-header) {
  background: transparent !important;
  border: 0 !important;
  border-bottom: 1px solid var(--ink) !important;
  padding: 12px 0 !important;
}

.table-search-field {
  display: flex;
  align-items: center;
  gap: 14px;
}

.table-search-field :deep(.p-inputtext) {
  width: 260px !important;
  height: 34px !important;
  border: 1px solid var(--rule) !important;
  border-radius: 0 !important;
  background: var(--paper-raised) !important;
  font-size: 12px !important;
  padding: 0 10px 0 30px !important;
}
.table-search-field :deep(.p-icon-field) {
  position: relative;
  display: block;
  width: 260px;
}
.table-search-field :deep(.p-icon-field > .p-input-icon) {
  position: absolute;
  font-size: 11px;
  color: var(--ink-3);
  left: 10px;
  top: 50%;
  transform: translateY(-50%);
  margin: 0;
  z-index: 1;
}

.table-section :deep(.p-datatable-thead > tr > th) {
  background: var(--paper) !important;
  border: 0 !important;
  border-bottom: 1px solid var(--ink) !important;
  color: var(--ink-3) !important;
  font-family: 'Geist Mono', ui-monospace, monospace !important;
  font-size: var(--t-micro, 11px) !important;
  font-weight: 400 !important;
  letter-spacing: 0.04em !important;
  text-transform: uppercase !important;
  padding: 12px !important;
  text-align: left;
  white-space: nowrap;
}

.table-section :deep(.p-datatable-thead > tr > th .p-sortable-column-icon) { font-size: 10px; color: var(--ink-3); margin-left: 4px; }

.table-section :deep(.p-datatable-tbody > tr) { background: transparent !important; }

.table-section :deep(.p-datatable-tbody > tr > td) {
  background: transparent !important;
  border: 0 !important;
  border-bottom: 1px solid var(--rule) !important;
  padding: 12px !important;
  font-family: 'Geist', 'Inter', system-ui, sans-serif !important;
  font-size: var(--t-body, 15px) !important;
  color: var(--ink) !important;
  vertical-align: middle;
}

.table-section :deep(.p-datatable-tbody > tr:hover > td) { background: var(--paper-raised) !important; }
.table-section :deep(.p-datatable-tbody > tr > td:first-child),
.table-section :deep(.p-datatable-thead > tr > th:first-child) { padding-left: 0 !important; }

.table-section :deep(.p-paginator) {
  background: transparent !important;
  border: 0 !important;
  border-top: 1px solid var(--rule) !important;
  padding: 12px 0 !important;
  justify-content: flex-start;
  font-family: 'Geist Mono', ui-monospace, monospace !important;
  font-size: 11px !important;
  color: var(--ink-3) !important;
}
.table-section :deep(.p-paginator .p-paginator-page),
.table-section :deep(.p-paginator .p-paginator-first),
.table-section :deep(.p-paginator .p-paginator-prev),
.table-section :deep(.p-paginator .p-paginator-next),
.table-section :deep(.p-paginator .p-paginator-last) {
  min-width: 30px;
  height: 30px;
  border-radius: 0 !important;
  border: 1px solid transparent;
  color: var(--ink-2);
  font-family: 'Geist Mono', monospace;
  font-size: 11px;
}
.table-section :deep(.p-paginator .p-paginator-page.p-highlight) { background: var(--ink) !important; border-color: var(--ink); color: var(--paper) !important; }
.table-section :deep(.p-paginator .p-dropdown) { height: 30px !important; width: auto !important; min-width: 74px; border: 1px solid var(--rule) !important; background: transparent !important; }
.table-section :deep(.p-paginator .p-dropdown .p-dropdown-label) { padding: 0 8px !important; font-family: 'Geist Mono', monospace !important; font-size: 11px !important; }

/* Cells */
.cve-cell { display: inline-flex; align-items: center; gap: 7px; flex-wrap: wrap; }

.cve-link {
  font-family: 'Geist Mono', ui-monospace, monospace;
  font-size: 12px;
  color: var(--ink);
  text-decoration: none;
  border-bottom: 1px solid var(--rule);
}
.cve-link:hover { border-color: var(--ink); }

.cohere-kev-chip {
  border: 1px solid var(--vermilion) !important;
  background: transparent !important;
  border-radius: 0 !important;
  color: var(--vermilion-ink) !important;
  font-family: 'Geist Mono', ui-monospace, monospace !important;
  font-size: 8px !important;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  padding: 1px 4px !important;
}

.vuln-title { display: inline-flex; align-items: center; gap: 4px; color: var(--ink); line-height: 1.4; }
.vuln-row-action.p-button {
  width: 24px !important;
  height: 24px !important;
  min-height: 24px !important;
  padding: 0 !important;
  border: 1px solid transparent !important;
  color: var(--ink-3) !important;
}
.vuln-row-action.p-button:hover { border-color: var(--rule) !important; color: var(--ink) !important; background: transparent !important; }

.table-section :deep(.cohere-sev.p-tag) {
  border-radius: 0 !important;
  border: 1px solid var(--rule) !important;
  background: transparent !important;
  color: var(--ink-2) !important;
  font-family: 'Geist Mono', ui-monospace, monospace !important;
  font-size: 9px !important;
  font-weight: 400 !important;
  letter-spacing: 0.04em !important;
  text-transform: uppercase !important;
  padding: 3px 7px !important;
  box-shadow: none !important;
}
.table-section :deep(.cohere-sev-critical) {
  background: color-mix(in srgb, var(--vermilion) 16%, var(--paper)) !important;
  border-color: var(--vermilion-tint) !important;
  color: var(--vermilion-ink) !important;
}
.table-section :deep(.cohere-sev-high) {
  background: color-mix(in srgb, var(--vermilion) 9%, var(--paper)) !important;
  border-color: var(--vermilion-tint) !important;
  color: var(--vermilion-ink) !important;
}
.table-section :deep(.cohere-sev-medium) {
  background: var(--violet-100) !important;
  border-color: var(--violet-200) !important;
  color: var(--violet-ink) !important;
}
.table-section :deep(.cohere-sev-low) {
  background: transparent !important;
  border-color: var(--rule) !important;
  color: var(--ink-3) !important;
}

.cvss-score {
  font-family: 'Geist Mono', ui-monospace, monospace;
  font-size: 14px;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}
.cvss-critical, .cvss-high { color: var(--vermilion-ink); }
.cvss-medium { color: var(--violet-ink); }
.cvss-low, .cvss-none { color: var(--ink-3); }

.table-section :deep(.cohere-mono-chip.p-tag) {
  background: transparent !important;
  border: 1px solid var(--rule) !important;
  border-radius: 0 !important;
  color: var(--ink-2) !important;
  font-family: 'Geist Mono', ui-monospace, monospace !important;
  font-size: 9px !important;
  font-weight: 400 !important;
  letter-spacing: 0.04em !important;
  padding: 3px 6px !important;
  box-shadow: none !important;
}

/* Affected assets link button */
.table-section :deep(.p-datatable-tbody .p-button.p-button-text) {
  min-height: 24px !important;
  height: 24px !important;
  padding: 0 !important;
  border: 0 !important;
  color: var(--violet-ink) !important;
  font-family: 'Geist Mono', monospace !important;
  font-size: 11px !important;
  text-decoration: underline;
  text-underline-offset: 3px;
}
.table-section :deep(.p-datatable-tbody .p-button.p-button-text:hover) { color: var(--ink) !important; background: transparent !important; }

/* Empty state */
.empty-panel {
  border-bottom: 1px solid var(--rule);
  padding: 40px 0;
  text-align: left;
}
.empty-panel-title {
  margin: 0 0 6px;
  font-size: 20px;
  font-weight: 400;
  letter-spacing: -0.02em;
  color: var(--ink);
}
.empty-panel-note { margin: 0; font-size: var(--t-body, 15px); color: var(--ink-2); max-width: 52ch; }
.table-section :deep(.p-datatable-emptymessage td) { padding: 0 !important; border-bottom: 0 !important; }

/* Motion */
@keyframes vuln-rise {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}
.cohere-kicker, .cohere-masthead-title, .cohere-masthead-sub, .stat-card {
  animation: vuln-rise 600ms cubic-bezier(0.2, 0, 0, 1) both;
}
.cohere-masthead-title { animation-delay: 60ms; }
.cohere-masthead-sub { animation-delay: 120ms; }
.stat-card:nth-child(1) { animation-delay: 180ms; }
.stat-card:nth-child(2) { animation-delay: 220ms; }
.stat-card:nth-child(3) { animation-delay: 260ms; }
.stat-card:nth-child(4) { animation-delay: 300ms; }
.stat-card:nth-child(5) { animation-delay: 340ms; }

@media (prefers-reduced-motion: reduce) {
  .cohere-kicker, .cohere-masthead-title, .cohere-masthead-sub, .stat-card { animation: none; }
}

/* Responsive */
@media (max-width: 1100px) {
  .filters-section { flex-direction: column; align-items: stretch; gap: 14px; }
  .filters-base { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .filter-actions { justify-content: flex-start; }
  .stats-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .stat-card:nth-child(3) { border-right: 0; }
  .stat-card:nth-child(n+4) { border-top: 1px solid var(--rule); }
  .stat-card:nth-child(4) { padding-left: 0; }
}

@media (max-width: 900px) {
  .cohere-masthead { padding: 0; }
  .filters-section { padding-left: 0; padding-right: 0; }
  .stats-grid { padding: 0; }
  .table-section { padding: 0 0 64px; }
}

@media (max-width: 640px) {
  .filters-base { flex-direction: column; align-items: stretch; }
  .cohere-filter-field { width: 100%; }
  .vulnerabilities-page :deep(.p-dropdown) { width: 100%; max-width: none; }
  .stats-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .stat-card:nth-child(2) { border-right: 0; }
  .stat-card:nth-child(3) { padding-left: 0; border-top: 1px solid var(--rule); }
  .stat-card:nth-child(4) { border-top: 1px solid var(--rule); }
  .stat-card:nth-child(5) { border-top: 1px solid var(--rule); }
  .table-search-field { width: 100%; }
  .table-search-field :deep(.p-inputtext) { width: 100% !important; }
}

@media print {
  .filters-section, .stat-card { break-inside: avoid; }
}
</style>
