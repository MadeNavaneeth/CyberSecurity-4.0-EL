<template>
  <div class="workspace-page risk-workspace">
    <div class="print-header" aria-hidden="true">
      {{ t('riskRegister.print.header', { date: printDate, total: openRiskTotal }) }}
      <span v-if="hasActiveFilters"> · {{ t('riskRegister.print.filteredView') }}</span>
    </div>

    <header class="workspace-heading risk-heading">
      <div>
        <h1>{{ t('riskRegister.title') }}</h1>
        <p>{{ t('riskRegister.subtitle') }}</p>
      </div>
      <Button v-if="canEdit" :label="t('riskRegister.actions.newEntry')" icon="pi pi-plus" @click="openCreateDialog" />
    </header>

    <section class="risk-summary" :aria-label="t('riskRegister.workspace.summary')">
      <button type="button" class="workspace-panel risk-summary-tile" :aria-pressed="activeView === 'open'" @click="setQuickView('open')">
        <span>{{ t('riskRegister.summary.open') }}</span>
        <strong>{{ summary?.open ?? '—' }}</strong>
        <i class="pi pi-arrow-right" aria-hidden="true"></i>
      </button>
      <button type="button" class="workspace-panel risk-summary-tile" :aria-pressed="activeView === 'critical'" @click="setQuickView('critical')">
        <span>{{ t('riskRegister.workspace.criticalRisks') }}</span>
        <strong :class="{ 'risk-alert': summary?.critical > 0 }">{{ summary?.critical ?? '—' }}</strong>
        <i class="pi pi-arrow-right" aria-hidden="true"></i>
      </button>
      <button type="button" class="workspace-panel risk-summary-tile" :aria-pressed="activeView === 'overdue'" @click="setQuickView('overdue')">
        <span>{{ t('riskRegister.summary.overdue') }}</span>
        <strong :class="{ 'risk-alert': hasOverdue }">{{ overdueDisplay }}</strong>
        <i class="pi pi-arrow-right" aria-hidden="true"></i>
      </button>
    </section>

    <details ref="matrixDisclosure" class="workspace-panel risk-matrix-panel">
      <summary>
        <i class="pi pi-th-large" aria-hidden="true"></i>
        {{ t('riskRegister.matrix.title') }}
        <i class="pi pi-angle-down disclosure-chevron" aria-hidden="true"></i>
      </summary>
      <div class="risk-matrix-body">
        <div class="risk-matrix-heading">
          <p>{{ t(matrixMode === 'residual' ? 'riskRegister.workspace.residualHelp' : 'riskRegister.workspace.matrixHelp') }}</p>
          <SelectButton v-model="matrixMode" :options="matrixModeOptions" option-label="label" option-value="value" :allow-empty="false" :aria-label="t('riskRegister.workspace.scoreType')" />
        </div>
        <p v-if="matrixLoading" role="status">{{ t('common.messages.loading') }}</p>
        <div v-else-if="!matrixData" class="risk-inline-error" role="status">
          <span>{{ t('riskRegister.workspace.matrixError') }}</span>
          <Button :label="t('riskRegister.actions.retry')" class="p-button-outlined" @click="fetchMatrix" />
        </div>
        <template v-else>
          <RiskMatrix :key="matrixMode" :mode="matrixMode" :counts="matrixCounts" :selected="cellFilter" @select="onMatrixSelect" />
          <p class="risk-matrix-averages">
            {{ t('riskRegister.workspace.averageBefore') }} <strong>{{ formatMean(summary?.mean_inherent) }}</strong>
            <span aria-hidden="true">·</span>
            {{ t('riskRegister.workspace.averageAfter') }} <strong>{{ formatMean(summary?.mean_residual) }}</strong>
          </p>
        </template>
      </div>
    </details>

    <section id="register" class="workspace-panel risk-list" aria-labelledby="risk-list-title">
      <div class="risk-list-heading">
        <div>
          <h2 id="risk-list-title" ref="registerTitle" tabindex="-1">{{ t('riskRegister.workspace.riskList') }}</h2>
          <p v-if="!loadError" class="risk-count" role="status">{{ totalRecords }} {{ t('riskRegister.countLabel') }}</p>
        </div>
        <details ref="actionsMenu" class="risk-actions" @keydown.esc="closeActions(true)">
          <summary>
            {{ t('riskRegister.workspace.moreActions') }}
            <i class="pi pi-angle-down" aria-hidden="true"></i>
          </summary>
          <div class="risk-actions-menu" @click="closeActions()">
            <Button v-if="canEdit" :label="t('riskRegister.actions.suggestForAsset')" icon="pi pi-calculator" class="p-button-text" @click="suggestDialogVisible = true" />
            <Button v-if="canEdit" :label="t(bulkMode ? 'riskRegister.workspace.doneSelecting' : 'riskRegister.workspace.selectRisks')" icon="pi pi-check-square" class="p-button-text" @click="setBulkMode" />
            <a :href="csvExportUrl" class="p-button p-component p-button-text">
              <i class="pi pi-download p-button-icon p-button-icon-left" aria-hidden="true"></i>
              <span class="p-button-label">{{ t('common.actions.exportCsv') }}</span>
            </a>
            <Button :label="t('riskRegister.print.button')" icon="pi pi-print" class="p-button-text" @click="printRegister" />
            <Button :label="t('riskRegister.actions.copyView')" icon="pi pi-link" class="p-button-text" @click="copyViewLink" />
          </div>
        </details>
      </div>

      <div class="risk-controls">
        <div class="risk-search-row">
          <span class="risk-search">
            <i class="pi pi-search" aria-hidden="true"></i>
            <InputText id="rr-search" v-model="filters.search" :aria-label="t('riskRegister.workspace.searchLabel')" :placeholder="t('riskRegister.filters.searchPlaceholder')" />
          </span>
          <Button
            :label="t(filtersOpen ? 'riskRegister.views.hideFilters' : 'riskRegister.views.filters') + (advancedFilterCount ? ' (' + advancedFilterCount + ')' : '')"
            class="p-button-outlined"
            icon="pi pi-filter"
            :aria-expanded="filtersOpen"
            aria-controls="rr-advanced-filters"
            @click="filtersOpen = !filtersOpen"
          />
        </div>
        <div v-show="filtersOpen" id="rr-advanced-filters" class="filters-grid">
          <div class="filter-item">
            <label for="rr-asset-type">{{ t('riskRegister.filters.assetType') }}</label>
            <InputText
              id="rr-asset-type"
              v-model="filters.assetType"
              :placeholder="t('riskRegister.filters.assetTypePlaceholder')"
              class="w-full"
            />
          </div>
          <div class="filter-item">
            <label for="rr-filter-asset">{{ t('riskRegister.filters.asset') }}</label>
            <Dropdown
              input-id="rr-filter-asset"
              v-model="filters.assetId"
              :options="assetOptions"
              optionLabel="label"
              optionValue="id"
              filter
              showClear
              :placeholder="t('riskRegister.filters.allAssets')"
              class="w-full"
            />
          </div>
          <div class="filter-item">
            <label for="rr-filter-status">{{ t('riskRegister.filters.status') }}</label>
            <Dropdown
              input-id="rr-filter-status"
              v-model="filters.status"
              :options="statusOptions"
              optionLabel="label"
              optionValue="value"
              showClear
              :placeholder="t('riskRegister.filters.allStatuses')"
              class="w-full"
            />
          </div>
          <div class="filter-item">
            <label for="rr-filter-treatment">{{ t('riskRegister.filters.treatment') }}</label>
            <Dropdown
              input-id="rr-filter-treatment"
              v-model="filters.treatment"
              :options="treatmentOptions"
              optionLabel="label"
              optionValue="value"
              showClear
              :placeholder="t('riskRegister.filters.allTreatments')"
              class="w-full"
            />
          </div>
          <div class="filter-item">
            <label for="rr-filter-category">{{ t('riskRegister.filters.category') }}</label>
            <Dropdown
              input-id="rr-filter-category"
              v-model="filters.category"
              :options="categoryOptions"
              optionLabel="label"
              optionValue="value"
              showClear
              :placeholder="t('riskRegister.filters.allCategories')"
              class="w-full"
            />
          </div>
          <div class="filter-item">
            <label for="rr-filter-band">{{ t('riskRegister.filters.band') }}</label>
            <Dropdown
              input-id="rr-filter-band"
              v-model="filters.band"
              :options="bandOptions"
              optionLabel="label"
              optionValue="value"
              showClear
              :placeholder="t('riskRegister.filters.allBands')"
              class="w-full"
            />
          </div>
        </div>


        <div class="risk-views" role="group" :aria-label="t('riskRegister.workspace.quickFilters')">
          <button v-for="view in quickViews" :key="view.key" type="button" class="risk-view" :aria-pressed="activeView === view.key" @click="setQuickView(view.key)">
            {{ view.label }}
          </button>
          <label class="risk-mobile-sort">
            {{ t('riskRegister.workspace.sort') }}
            <select :value="compactSort" @change="applyCompactSort">
              <option value="inherent_score">{{ t('riskRegister.workspace.sortPriority') }}</option>
              <option value="due_date">{{ t('riskRegister.workspace.sortDue') }}</option>
              <option value="created_at">{{ t('riskRegister.workspace.sortRecent') }}</option>
            </select>
          </label>
        </div>

        <div v-if="hasActiveFilters" class="active-filters">
          <button v-for="chip in activeChips" :key="chip.key" type="button" class="filter-chip"
            :aria-label="t('common.actions.clear') + ': ' + chip.label" @click="removeFilter(chip.key)">
            {{ chip.label }} <i class="pi pi-times" aria-hidden="true"></i>
          </button>
          <button type="button" class="risk-text-button" @click="clearAllFilters">{{ t('riskRegister.actions.clearAll') }}</button>
        </div>
      </div>

      <div v-if="loadError" class="risk-inline-error" role="alert">
        <span><strong>{{ t('riskRegister.error.title') }}</strong><br />{{ t('riskRegister.error.description') }}</span>
        <Button :label="t('riskRegister.error.retry')" icon="pi pi-refresh" class="p-button-outlined" @click="reloadAll" />
      </div>
      <div v-else>
        <div v-if="bulkMode && selectedEntries.length" class="bulk-bar" role="region" :aria-label="t('riskRegister.bulk.selected', { count: selectedEntries.length })">
          <span class="bulk-count"><i class="pi pi-check-square" aria-hidden="true" />{{ t('riskRegister.bulk.selected', { count: selectedEntries.length }) }}</span>
          <div class="bulk-control">
            <Dropdown
              v-model="bulkStatus"
              :options="statusOptions"
              optionLabel="label"
              optionValue="value"
              :placeholder="t('riskRegister.bulk.setStatus')"
              :aria-label="t('riskRegister.bulk.setStatus')"
              class="bulk-dropdown"
            />
            <Button
              :label="t('riskRegister.bulk.apply')"
              icon="pi pi-check"
              class="p-button-secondary p-button-sm"
              :disabled="!bulkStatus"
              :loading="bulkApplying"
              @click="applyBulk('status')"
            />
          </div>
          <div class="bulk-control">
            <Dropdown
              v-model="bulkTreatment"
              :options="treatmentOptions"
              optionLabel="label"
              optionValue="value"
              :placeholder="t('riskRegister.bulk.setTreatment')"
              :aria-label="t('riskRegister.bulk.setTreatment')"
              class="bulk-dropdown"
            />
            <Button
              :label="t('riskRegister.bulk.apply')"
              icon="pi pi-check"
              class="p-button-secondary p-button-sm"
              :disabled="!bulkTreatment"
              :loading="bulkApplying"
              @click="applyBulk('treatment')"
            />
          </div>
          <Button
            :label="t('riskRegister.bulk.clear')"
            icon="pi pi-times"
            class="p-button-text p-button-sm bulk-clear"
            @click="clearSelection"
          />
        </div>


        <DataTable
          :value="entries"
          :loading="loading"
          :paginator="totalRecords > 25"
          :rows="rowsPerPage"
          :total-records="totalRecords"
          :rows-per-page-options="[25, 50, 100]"
          lazy
          :first="currentPage * rowsPerPage"
          :sort-field="sortField"
          :sort-order="sortOrder"
          v-model:selection="selectedEntries"
          data-key="id"
          class="risk-table"
          @page="onPage"
          @sort="onSort"
        >
          <template #empty>
            <div class="risk-empty">
              <strong>{{ t(hasActiveFilters ? 'riskRegister.empty.filtered' : 'riskRegister.empty.title') }}</strong>
              <Button v-if="hasActiveFilters" :label="t('riskRegister.empty.clearFilters')" class="p-button-outlined" @click="clearAllFilters" />
              <Button v-else-if="canEdit" :label="t('riskRegister.actions.newEntry')" icon="pi pi-plus" @click="openCreateDialog" />
            </div>
          </template>

          <Column v-if="bulkMode && canEdit" selection-mode="multiple" header-class="risk-select-col" body-class="risk-select-col" />
          <Column :header="t('riskRegister.workspace.riskAndAsset')" body-class="risk-title-col">
            <template #body="{ data }">
              <button type="button" class="risk-title-link" @click="openDetail(data)">{{ data.title }}</button>
              <span class="risk-row-asset">
                <router-link v-if="data.asset_id" :to="'/assets/' + data.asset_id">{{ assetName(data) }}</router-link>
                <span v-else>{{ assetName(data) }}</span>
                <span v-if="assetTypeLabel(data) !== t('common.strings.na')" class="risk-asset-type"> · {{ assetTypeLabel(data) }}</span>
              </span>
            </template>
          </Column>
          <Column field="inherent_score" :header="t('riskRegister.workspace.priority')" sortable body-class="risk-priority-col">
            <template #body="{ data }">
              <span class="risk-score" :class="scoreBandClass(scoreOf(data))"><strong>{{ scoreOf(data) }}</strong>{{ bandLabel(scoreOf(data)) }}</span>
            </template>
          </Column>
          <Column field="status" :header="t('riskRegister.table.status')" body-class="risk-status-col">
            <template #body="{ data }">
              <Tag v-if="data.status" :value="statusLabel(data.status)" :severity="statusSeverity(data.status)" />
              <span v-if="data.treatment" class="risk-row-treatment">{{ treatmentLabel(data.treatment) }}</span>
            </template>
          </Column>
          <Column field="due_date" :header="t('riskRegister.workspace.dueDate')" sortable body-class="risk-due-col">
            <template #body="{ data }">
              <span :class="{ 'risk-alert': isOverdue(data) }">{{ formatDate(data.due_date) }}</span>
              <span v-if="isOverdue(data)" class="risk-row-overdue">{{ t('riskRegister.table.overdue') }}</span>
            </template>
          </Column>
        </DataTable>
      </div>
    </section>

    <!-- New/Edit dialog -->
    <RiskEntryDialog
      v-model:visible="entryDialogVisible"
      :entry="editingEntry"
      :prefill="prefillValues"
      @saved="onEntrySaved"
    />

    <!-- Detail dialog -->
    <RiskDetailDialog
      v-model:visible="detailDialogVisible"
      :entry="detailEntry"
      @edit="openEditFromDetail"
      @delete="confirmDelete"
    />

    <!-- Suggest for asset dialog -->
    <Dialog
      v-model:visible="suggestDialogVisible"
      :header="t('riskRegister.suggestDialog.title')"
      modal
      :closable="true"
      :dismissableMask="true"
      style="width: min(480px, 94vw)"
      class="suggest-dialog"
    >
      <p class="suggest-subtitle">{{ t('riskRegister.suggestDialog.subtitle') }}</p>
      <div class="form-field mb-3">
        <label for="rr-suggest-asset">{{ t('riskRegister.suggestDialog.asset') }}</label>
        <Dropdown
          input-id="rr-suggest-asset"
          v-model="suggestAssetId"
          :options="assetOptions"
          optionLabel="label"
          optionValue="id"
          filter
          showClear
          :placeholder="t('riskRegister.suggestDialog.selectAsset')"
          class="w-full"
        />
      </div>
      <div class="form-field mb-3">
        <label for="rr-suggest-threat">{{ t('riskRegister.suggestDialog.threatId') }}</label>
        <InputText
          id="rr-suggest-threat"
          v-model="suggestThreatId"
          :placeholder="t('riskRegister.suggestDialog.threatIdPlaceholder')"
          class="w-full"
        />
      </div>

      <div v-if="suggestion" class="suggest-result" aria-live="polite">
        <div class="suggest-result-title">{{ t('riskRegister.suggestDialog.resultTitle') }}</div>
        <div class="suggest-result-grid">
          <div class="suggest-result-item">
            <span class="suggest-result-label">{{ t('riskRegister.suggestDialog.likelihood') }}</span>
            <strong>{{ suggestion.likelihood }}</strong>
          </div>
          <div class="suggest-result-item">
            <span class="suggest-result-label">{{ t('riskRegister.suggestDialog.impact') }}</span>
            <strong>{{ suggestion.impact }}</strong>
          </div>
          <div class="suggest-result-item">
            <span class="suggest-result-label">{{ t('riskRegister.suggestDialog.score') }}</span>
            <strong :class="bandTextClass(suggestionScore)">{{ suggestionScore }}</strong>
          </div>
        </div>
      </div>

      <div class="form-footer">
        <Button
          :label="t('common.actions.cancel')"
          class="p-button-text"
          @click="suggestDialogVisible = false"
        />
        <Button
          v-if="!suggestion"
          :label="t('riskRegister.suggestDialog.run')"
          icon="pi pi-calculator"
          :disabled="!suggestAssetId"
          :loading="suggestLoading"
          @click="runSuggestion"
        />
        <Button
          v-else
          :label="t('riskRegister.suggestDialog.createEntry')"
          icon="pi pi-plus"
          @click="createEntryFromSuggestion"
        />
      </div>
    </Dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter, useRoute } from 'vue-router'
import { useToast } from 'primevue/usetoast'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import Button from 'primevue/button'
import Tag from 'primevue/tag'
import Dropdown from 'primevue/dropdown'
import InputText from 'primevue/inputtext'
import SelectButton from 'primevue/selectbutton'
import Dialog from 'primevue/dialog'
import RiskMatrix from '@/components/risk-register/RiskMatrix.vue'
import RiskEntryDialog from '@/components/risk-register/RiskEntryDialog.vue'
import RiskDetailDialog from '@/components/risk-register/RiskDetailDialog.vue'
import api from '@/api/api'
import { usePermissions } from '@/composables/usePermissions'

const { t, locale } = useI18n()
const { canWrite } = usePermissions()
const canEdit = computed(() => canWrite('risk_register'))
const router = useRouter()
const route = useRoute()
const toast = useToast()

// ---------- Reference data ----------
const assetOptions = ref([])

async function fetchAssets() {
  try {
    const res = await api.getAssets({ limit: 200 })
    const raw = res?.data?.data ?? res?.data ?? []
    const list = Array.isArray(raw) ? raw : []
    assetOptions.value = list
      .filter(a => a && a.id)
      .map(a => ({
        id: a.id,
        label: a.name || a.id,
        asset_type: assetTypeOf(a)
      }))
  } catch (error) {
    console.error('Error fetching assets:', error)
    assetOptions.value = []
  }
}

const CATEGORY_VALUES = ['unauth_access', 'malware', 'firmware', 'network', 'insider', 'supply_chain', 'hw_failure', 'other']
const TREATMENT_VALUES = ['mitigate', 'accept', 'transfer', 'avoid']
const STATUS_VALUES = ['open', 'in_progress', 'mitigated', 'accepted', 'closed']
const BAND_RANGES = { low: [1, 4], medium: [5, 9], high: [10, 14], critical: [15, 25] }

const categoryOptions = computed(() => CATEGORY_VALUES.map(value => ({ value, label: t(`riskRegister.category.${value}`) })))
const treatmentOptions = computed(() => TREATMENT_VALUES.map(value => ({ value, label: t(`riskRegister.treatment.${value}`) })))
const statusOptions = computed(() => STATUS_VALUES.map(value => ({ value, label: t(`riskRegister.status.${value}`) })))
const bandOptions = computed(() => [
  { value: 'low', label: t('riskRegister.filters.bandLow') },
  { value: 'medium', label: t('riskRegister.filters.bandMedium') },
  { value: 'high', label: t('riskRegister.filters.bandHigh') },
  { value: 'critical', label: t('riskRegister.filters.bandCritical') }
])

// ---------- Filters & pagination ----------
const filters = ref({
  search: '',
  assetType: '',
  assetId: null,
  status: null,
  treatment: null,
  category: null,
  band: null
})
const cellFilter = ref(null) // { likelihood, impact } | null
const filtersOpen = ref(false)
const currentPage = ref(0)
const rowsPerPage = ref(50)
const sortField = ref('inherent_score')
const sortOrder = ref(-1)
const registerTitle = ref(null)
const actionsMenu = ref(null)
const matrixDisclosure = ref(null)
const bulkMode = ref(false)
const defaultSort = computed(() => sortField.value === 'inherent_score' && sortOrder.value === -1)
const compactSort = computed(() => sortField.value === 'due_date' ? 'due_date' : sortField.value === 'created_at' ? 'created_at' : 'inherent_score')

const entries = ref([])
const totalRecords = ref(0)
const loading = ref(false)
const loadError = ref(false)

const SORT_FIELD_MAP = {
  inherent_score: 'inherent_score',
  likelihood: 'likelihood',
  impact: 'impact',
  due_date: 'due_date',
  created_at: 'created_at'
}

// ---------- Bulk selection ----------
// Selection is a page-local working set: it is cleared on every list reload
// (see fetchEntries) so it can never point at stale/filtered-out ids.
const selectedEntries = ref([])
const bulkStatus = ref(null)
const bulkTreatment = ref(null)
const bulkApplying = ref(false)

function clearSelection() {
  selectedEntries.value = []
}

const hasActiveFilters = computed(() =>
  !!(filters.value.search?.trim() || filters.value.assetType?.trim() || filters.value.assetId ||
    filters.value.status || filters.value.treatment || filters.value.category || filters.value.band ||
    cellFilter.value)
)

function buildListParams() {
  const params = {
    skip: currentPage.value * rowsPerPage.value,
    limit: rowsPerPage.value
  }
  const f = filters.value
  const search = f.search?.trim()
  if (search) params.search = search
  const assetType = f.assetType?.trim()
  if (assetType) params.asset_type = assetType
  if (f.assetId) params.asset_id = f.assetId
  if (f.status) params.status = f.status
  if (f.treatment) params.treatment = f.treatment
  if (f.category) params.category = f.category
  if (cellFilter.value) {
    params.likelihood = cellFilter.value.likelihood
    params.impact = cellFilter.value.impact
    // Match matrix semantics: matrix counts exclude closed entries.
    if (f.status !== 'overdue') params.status = 'non_closed'
  } else if (f.band) {
    const range = BAND_RANGES[f.band]
    params.min_inherent_score = range[0]
    params.max_inherent_score = range[1]
  }
  if (sortField.value && SORT_FIELD_MAP[sortField.value]) {
    params.sort_by = SORT_FIELD_MAP[sortField.value]
    params.sort_dir = sortOrder.value === -1 ? 'desc' : 'asc'
  }
  return params
}

let latestListRequest = 0

async function fetchEntries() {
  const request = ++latestListRequest
  // Any list reload (filters, page, sort, matrix, route query) drops the
  // selection — selected ids may no longer be visible or valid.
  clearSelection()
  loading.value = true
  loadError.value = false
  try {
    const params = buildListParams()
    const res = await api.riskRegisterList(params)
    if (request !== latestListRequest) return
    const data = res?.data
    // Contract: GET /risk-register returns a bare JSON array. Handle the
    // wrapped shapes defensively so a drifting backend degrades gracefully.
    const raw = Array.isArray(data) ? data : []
    const headerTotal = Number(
      res?.headers?.['x-total-count'] ?? res?.headers?.get?.('x-total-count')
    )
    // Server-side filters now cover cell clicks (likelihood/impact + non_closed)
    // and band ranges; no client-side narrowing is needed.
    if (Number.isFinite(headerTotal) && headerTotal >= 0) {
      totalRecords.value = headerTotal
    } else if (Array.isArray(data)) {
      // Fallback for older backends: a short page is the end; a full page
      // implies at least one more row.
      totalRecords.value = raw.length < rowsPerPage.value
        ? params.skip + raw.length
        : params.skip + rowsPerPage.value + 1
    } else {
      totalRecords.value = raw.length
    }
    entries.value = raw
    // Keep an open detail view in sync with the freshest list data
    if (detailEntry.value?.id) {
      const fresh = entries.value.find(e => e?.id === detailEntry.value.id)
      if (fresh) detailEntry.value = fresh
    }
  } catch (error) {
    if (request !== latestListRequest) return
    console.error('Error fetching risk register:', error)
    entries.value = []
    loadError.value = true
  } finally {
    if (request === latestListRequest) loading.value = false
  }
}

// ---------- Summary & matrix ----------
const summary = ref(null)
const matrixData = ref(null)
const matrixLoading = ref(false)
const matrixMode = ref('inherent')

const matrixModeOptions = computed(() => [
  { value: 'inherent', label: t('riskRegister.matrix.modeInherent') },
  { value: 'residual', label: t('riskRegister.matrix.modeResidual') }
])

const matrixCounts = computed(() => {
  const key = matrixMode.value
  const matrix = matrixData.value?.[key]
  return Array.isArray(matrix) ? matrix : []
})

/* ---------- Quick views: one-click filters, counts from the summary payload ---------- */
const quickViews = computed(() => [
  { key: 'all', label: t('riskRegister.views.all') },
  { key: 'critical', label: t('riskRegister.band.critical') },
  { key: 'high', label: t('riskRegister.band.high') },
  { key: 'open', label: t('riskRegister.status.open') },
  { key: 'in_progress', label: t('riskRegister.status.in_progress') },
  { key: 'overdue', label: t('riskRegister.summary.overdue') }
])

const activeView = computed(() => {
  if (cellFilter.value) return 'custom'
  const f = filters.value
  if (!f.band && !f.status) return 'all'
  if (f.band === 'critical' && !f.status) return 'critical'
  if (f.band === 'high' && !f.status) return 'high'
  if (!f.band && f.status === 'open') return 'open'
  if (!f.band && f.status === 'in_progress') return 'in_progress'
  if (!f.band && f.status === 'overdue') return 'overdue'
  return 'custom'
})

const advancedFilterCount = computed(() => {
  const f = filters.value
  let count = 0
  if (f.assetType?.trim()) count += 1
  if (f.assetId) count += 1
  if (f.treatment) count += 1
  if (f.category) count += 1
  if (activeView.value === 'custom') {
    if (f.band) count += 1
    if (f.status) count += 1
  }
  if (cellFilter.value) count += 1
  return count
})

async function fetchSummary() {
  try {
    const res = await api.riskRegisterSummary()
    summary.value = res?.data ?? null
  } catch (error) {
    console.error('Error fetching risk summary:', error)
    summary.value = null
  }
}

async function fetchMatrix() {
  matrixLoading.value = true
  try {
    const res = await api.riskRegisterMatrix()
    matrixData.value = res?.data ?? null
  } catch (error) {
    console.error('Error fetching risk matrix:', error)
    matrixData.value = null
  } finally {
    matrixLoading.value = false
  }
}

// ---------- Overdue / aging (additive summary keys, defensive) ----------
function summaryInt(value) {
  if (value === null || value === undefined) return null
  const n = Number(value)
  return Number.isFinite(n) ? Math.trunc(n) : null
}

const overdueCount = computed(() => summaryInt(summary.value?.overdue))
const hasOverdue = computed(() => overdueCount.value !== null && overdueCount.value > 0)
const overdueDisplay = computed(() => (overdueCount.value === null ? '—' : String(overdueCount.value)))

async function reloadAll() {
  clearSelection()
  await Promise.allSettled([fetchEntries(), fetchSummary(), fetchMatrix()])
}

// ---------- Active filter chips ----------
const activeChips = computed(() => {
  const chips = []
  const f = filters.value
  if (f.search?.trim()) chips.push({ key: 'search', label: t('riskRegister.filters.chipSearch', { value: f.search.trim() }) })
  if (f.assetType?.trim()) chips.push({ key: 'assetType', label: t('riskRegister.filters.chipAssetType', { value: f.assetType.trim() }) })
  if (f.assetId) {
    const match = assetOptions.value.find(a => a.id === f.assetId)
    chips.push({ key: 'assetId', label: t('riskRegister.filters.chipAsset', { value: match?.label || f.assetId }) })
  }
  if (f.treatment) chips.push({ key: 'treatment', label: t('riskRegister.filters.chipTreatment', { value: treatmentLabel(f.treatment) }) })
  if (f.category) chips.push({ key: 'category', label: t('riskRegister.filters.chipCategory', { value: categoryLabel(f.category) }) })
  if (f.band && activeView.value === 'custom' && !cellFilter.value) chips.push({ key: 'band', label: bandLabel(BAND_RANGES[f.band][1]) })
  if (f.status && activeView.value === 'custom' && !cellFilter.value) chips.push({ key: 'status', label: statusLabel(f.status) })
  if (cellFilter.value) {
    chips.push({ key: 'cell', label: t('riskRegister.filters.cellChip', { likelihood: cellFilter.value.likelihood, impact: cellFilter.value.impact }) })
  }
  return chips
})

function removeFilter(key) {
  if (key === 'cell') {
    cellFilter.value = null
  } else {
    filters.value[key] = key === 'search' || key === 'assetType' ? '' : null
  }
  currentPage.value = 0
  fetchEntries()
  syncUrl()
}

let suppressQueryWatch = false

function firstQueryValue(value) {
  return Array.isArray(value) ? value[0] : value
}

/**
 * Canonical shareable query for the current register view. Only non-default
 * state is written, so an untouched register keeps a clean /risk-register URL.
 */
function buildUrlQuery() {
  const f = filters.value
  const q = {}
  if (f.search?.trim()) q.search = f.search.trim()
  if (f.assetType) q.asset_type = f.assetType
  if (f.assetId) q.asset_id = f.assetId
  if (f.category) q.category = f.category
  if (f.treatment) q.treatment = f.treatment
  if (f.status) q.status = f.status
  if (cellFilter.value) {
    q.likelihood = cellFilter.value.likelihood
    q.impact = cellFilter.value.impact
  } else if (f.band) {
    q.band = f.band
  }
  if (!defaultSort.value && SORT_FIELD_MAP[sortField.value]) {
    q.sort = SORT_FIELD_MAP[sortField.value]
    q.dir = sortOrder.value === -1 ? 'desc' : 'asc'
  }
  if (rowsPerPage.value !== 50) q.rows = rowsPerPage.value
  if (currentPage.value > 0) q.page = currentPage.value + 1
  return q
}

function normalizedQuery(query = {}) {
  const out = {}
  for (const [key, value] of Object.entries(query || {})) {
    out[key] = firstQueryValue(value)
  }
  return out
}

function queryMatchesState(query) {
  const routeQuery = normalizedQuery(query)
  const stateQuery = buildUrlQuery()
  const keys = new Set([...Object.keys(routeQuery), ...Object.keys(stateQuery)])
  return [...keys].every(key => String(routeQuery[key] ?? '') === String(stateQuery[key] ?? ''))
}

/** Keep the URL shareable without creating a history entry per filter change. */
function syncUrl() {
  if (queryMatchesState(route.query)) return Promise.resolve()
  suppressQueryWatch = true
  return router
    .replace({ query: buildUrlQuery() })
    .catch(() => {})
    .finally(() => {
      suppressQueryWatch = false
    })
}

async function copyViewLink() {
  await syncUrl()
  const url = window.location.href
  try {
    if (!navigator.clipboard?.writeText) throw new Error('clipboard unavailable')
    await navigator.clipboard.writeText(url)
    toast.add({
      severity: 'success',
      summary: t('common.messages.success'),
      detail: t('riskRegister.toasts.linkCopied'),
      life: 2500
    })
  } catch (error) {
    console.error('Error copying risk register view link:', error)
    toast.add({
      severity: 'error',
      summary: t('common.messages.error'),
      detail: t('riskRegister.toasts.linkCopyError'),
      life: 3000
    })
  }
}

function clearAllFilters() {
  filters.value = { search: '', assetType: '', assetId: null, status: null, treatment: null, category: null, band: null }
  cellFilter.value = null
  filtersOpen.value = false
  currentPage.value = 0
  fetchEntries()
  syncUrl()
}

function setQuickView(key) {
  const hadCell = !!cellFilter.value
  const previousBand = filters.value.band
  const previousStatus = filters.value.status
  cellFilter.value = null
  const target = {
    all: { band: null, status: null },
    critical: { band: 'critical', status: null },
    high: { band: 'high', status: null },
    open: { band: null, status: 'open' },
    in_progress: { band: null, status: 'in_progress' },
    overdue: { band: null, status: 'overdue' }
  }[key]
  if (!target) return
  filters.value.band = target.band
  filters.value.status = target.status
  currentPage.value = 0
  const filtersChanged = previousBand !== target.band || previousStatus !== target.status
  // The filter watcher performs the fetch when something changed; clearing a
  // matrix cell while the same view stays active needs an explicit one.
  if (!filtersChanged && hadCell) {
    fetchEntries()
    syncUrl()
  }
}

// Debounced refetch on text input; immediate refetch on selects
let searchTimeout = null
watch(() => [filters.value.search, filters.value.assetType], () => {
  if (applyingRouteQuery) return
  if (searchTimeout) clearTimeout(searchTimeout)
  searchTimeout = setTimeout(() => {
    currentPage.value = 0
    fetchEntries()
    syncUrl()
  }, 400)
})

watch(() => [filters.value.assetId, filters.value.status, filters.value.treatment, filters.value.category, filters.value.band], () => {
  if (applyingRouteQuery) return
  currentPage.value = 0
  fetchEntries()
  syncUrl()
})

function onPage(event) {
  currentPage.value = event.page ?? 0
  rowsPerPage.value = event.rows ?? rowsPerPage.value
  fetchEntries()
  syncUrl()
}

function onSort(event) {
  if (event?.sortField) {
    sortField.value = event.sortField
    sortOrder.value = event.sortOrder ?? 1
  } else {
    sortField.value = 'inherent_score'
    sortOrder.value = -1
  }
  currentPage.value = 0
  fetchEntries()
  syncUrl()
}

function closeActions(restoreFocus = false) {
  if (!actionsMenu.value?.open) return
  actionsMenu.value.open = false
  if (restoreFocus) actionsMenu.value.querySelector('summary')?.focus()
}

function setBulkMode() {
  bulkMode.value = !bulkMode.value
  if (!bulkMode.value) clearSelection()
}

function applyCompactSort(event) {
  const sortField = event.target.value
  onSort({ sortField, sortOrder: sortField === 'due_date' ? 1 : -1 })
}

async function onMatrixSelect({ likelihood, impact }) {
  if (cellFilter.value && cellFilter.value.likelihood === likelihood && cellFilter.value.impact === impact) {
    cellFilter.value = null
  } else {
    cellFilter.value = { likelihood, impact }
  }
  currentPage.value = 0
  fetchEntries()
  syncUrl()
  matrixDisclosure.value.open = false
  await nextTick()
  registerTitle.value?.focus()
}

// ---------- Row helpers ----------
function scoreOf(entry) {
  if (Number.isFinite(Number(entry?.inherent_score))) return Number(entry.inherent_score)
  const l = Number(entry?.likelihood)
  const i = Number(entry?.impact)
  return Number.isFinite(l) && Number.isFinite(i) ? l * i : 0
}

function assetTypeOf(a) {
  const raw = a?.asset_type
  if (!raw) return null
  if (typeof raw === 'string') return raw
  return raw?.name || raw?.type || null
}

function assetName(entry) {
  if (entry?.asset?.name) return entry.asset.name
  if (entry?.asset_id) {
    const match = assetOptions.value.find(a => a.id === entry.asset_id)
    if (match?.label) return match.label
    return `${String(entry.asset_id).slice(0, 8)}…`
  }
  return t('common.strings.na')
}

function assetTypeLabel(entry) {
  const joined = assetTypeOf(entry?.asset)
  if (joined) return joined
  const direct = assetTypeOf(entry)
  if (direct) return direct
  const match = entry?.asset_id ? assetOptions.value.find(a => a.id === entry.asset_id) : null
  return match?.asset_type || t('common.strings.na')
}

function isOverdue(entry) {
  if (!entry?.due_date) return false
  if ((entry.status || '').toLowerCase() === 'closed') return false
  const due = new Date(String(entry.due_date).slice(0, 10) + 'T00:00:00')
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return due < today
}

function formatDate(value) {
  if (!value) return t('common.strings.na')
  const d = new Date(String(value).slice(0, 10) + 'T00:00:00')
  return isNaN(d) ? String(value) : d.toLocaleDateString(locale.value, { day: 'numeric', month: 'short', year: 'numeric' })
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

function bandTextClass(score) {
  if (score >= 15) return 'band-text-critical'
  if (score >= 10) return 'band-text-high'
  if (score >= 5) return 'band-text-medium'
  return 'band-text-low'
}

function bandLabel(score) {
  const value = Number(score)
  if (!Number.isFinite(value)) return '—'
  if (value >= 15) return t('riskRegister.band.critical')
  if (value >= 10) return t('riskRegister.band.high')
  if (value >= 5) return t('riskRegister.band.medium')
  return t('riskRegister.band.low')
}

const STATUS_VALUES_LIST = STATUS_VALUES
const knownLabel = (list, prefix, value) => (list.includes(value) ? t(`${prefix}.${value}`) : value)
const statusLabel = (value) => value === 'overdue' ? t('riskRegister.summary.overdue') : knownLabel(STATUS_VALUES_LIST, 'riskRegister.status', value)
const treatmentLabel = (value) => knownLabel(TREATMENT_VALUES, 'riskRegister.treatment', value)
const categoryLabel = (value) => knownLabel(CATEGORY_VALUES, 'riskRegister.category', value)

function statusSeverity(status) {
  const map = { open: 'info', in_progress: 'warning', mitigated: 'success', accepted: 'secondary', closed: 'success' }
  return map[status] || 'info'
}

// ---------- Dialogs ----------
const entryDialogVisible = ref(false)
const editingEntry = ref(null)
const prefillValues = ref(null)
const detailDialogVisible = ref(false)
const detailEntry = ref(null)
const suggestDialogVisible = ref(false)
const suggestAssetId = ref(null)
const suggestThreatId = ref('')
const suggestLoading = ref(false)
const suggestion = ref(null)

const suggestionScore = computed(() => {
  const l = Number(suggestion.value?.likelihood)
  const i = Number(suggestion.value?.impact)
  return Number.isFinite(l) && Number.isFinite(i) ? l * i : 0
})

function openCreateDialog() {
  editingEntry.value = null
  prefillValues.value = null
  entryDialogVisible.value = true
}

function openEditDialog(entry) {
  editingEntry.value = entry
  prefillValues.value = null
  entryDialogVisible.value = true
}

function openEditFromDetail(entry) {
  detailDialogVisible.value = false
  openEditDialog(entry)
}

function openDetail(entry) {
  detailEntry.value = entry
  detailDialogVisible.value = true
}

function onEntrySaved() {
  entryDialogVisible.value = false
  toast.add({
    severity: 'success',
    summary: t('common.messages.success'),
    detail: editingEntry.value ? t('riskRegister.toasts.updated') : t('riskRegister.toasts.created'),
    life: 3000
  })
  reloadAll()
}

async function confirmDelete(entry) {
  if (!window.confirm(t('riskRegister.confirmDelete'))) return
  try {
    await api.riskRegisterDelete(entry.id)
    toast.add({ severity: 'success', summary: t('common.messages.success'), detail: t('riskRegister.toasts.deleted'), life: 3000 })
    if (detailEntry.value?.id === entry.id) {
      detailDialogVisible.value = false
    }
    reloadAll()
  } catch (error) {
    console.error('Error deleting risk entry:', error)
    toast.add({
      severity: 'error',
      summary: t('common.messages.error'),
      detail: error?.response?.data?.detail || t('riskRegister.toasts.deleteError'),
      life: 4000
    })
  }
}

async function runSuggestion() {
  if (!suggestAssetId.value) return
  suggestLoading.value = true
  try {
    const payload = { asset_id: suggestAssetId.value }
    if (suggestThreatId.value?.trim()) payload.threat_id = suggestThreatId.value.trim()
    const res = await api.riskRegisterSuggest(payload)
    const data = res?.data ?? {}
    const likelihood = Number(data.likelihood)
    const impact = Number(data.impact)
    if (!Number.isFinite(likelihood) || !Number.isFinite(impact)) {
      throw new Error('Suggest response missing likelihood/impact')
    }
    suggestion.value = {
      asset_id: suggestAssetId.value,
      threat_id: suggestThreatId.value?.trim() || undefined,
      likelihood: Math.min(5, Math.max(1, Math.round(likelihood))),
      impact: Math.min(5, Math.max(1, Math.round(impact))),
      l_inputs: data.l_inputs ?? null,
      i_inputs: data.i_inputs ?? null
    }
  } catch (error) {
    console.error('Error suggesting risk scores:', error)
    toast.add({
      severity: 'error',
      summary: t('common.messages.error'),
      detail: error?.response?.data?.detail || t('riskRegister.toasts.suggestError'),
      life: 4000
    })
  } finally {
    suggestLoading.value = false
  }
}

function createEntryFromSuggestion() {
  if (!suggestion.value) return
  prefillValues.value = { ...suggestion.value }
  editingEntry.value = null
  suggestDialogVisible.value = false
  suggestion.value = null
  entryDialogVisible.value = true
}

const csvExportUrl = computed(() => {
  const params = buildListParams()
  const supported = [
    'asset_id', 'asset_type', 'category', 'status', 'treatment',
    'min_inherent_score', 'max_inherent_score', 'likelihood', 'impact',
    'search', 'sort_by', 'sort_dir'
  ]
  const query = new URLSearchParams()
  supported.forEach((key) => {
    if (params[key] !== undefined && params[key] !== null && params[key] !== '') {
      query.set(key, String(params[key]))
    }
  })
  const suffix = query.toString() ? `?${query.toString()}` : ''
  return `/api/risk-register/export.csv${suffix}`
})

// ---------- Bulk actions ----------
async function applyBulk(field) {
  const ids = selectedEntries.value.map(entry => entry?.id).filter(Boolean)
  if (ids.length === 0) return
  const value = field === 'status' ? bulkStatus.value : bulkTreatment.value
  if (!value) return
  bulkApplying.value = true
  try {
    const body = field === 'status' ? { ids, status: value } : { ids, treatment: value }
    const res = await api.riskRegisterBulkStatus(body)
    const data = res?.data ?? {}
    const updated = Number(data.updated) || 0
    const skipped = Number(data.skipped) || 0
    const parts = [t('riskRegister.bulk.updatedToast', { count: updated })]
    if (skipped > 0) parts.push(t('riskRegister.bulk.skippedToast', { count: skipped }))
    toast.add({ severity: 'success', summary: t('common.messages.success'), detail: parts.join(' · '), life: 3500 })
    if (field === 'status') bulkStatus.value = null
    else bulkTreatment.value = null
    clearSelection()
    await reloadAll()
  } catch (error) {
    console.error('Error applying bulk update:', error)
    // Selection and dropdown value are kept so the user can retry with Apply.
    toast.add({
      severity: 'error',
      summary: t('common.messages.error'),
      detail: error?.response?.data?.detail || t('riskRegister.bulk.bulkError'),
      life: 5000
    })
  } finally {
    bulkApplying.value = false
  }
}

// ---------- Print ----------
const printDate = ref(new Date().toLocaleDateString())
const openRiskTotal = computed(() => {
  const n = summaryInt(summary.value?.open)
  return n !== null ? n : totalRecords.value
})

function printRegister() {
  printDate.value = new Date().toLocaleDateString()
  window.print()
}

// ---------- Route query integration ----------
let applyingRouteQuery = false

function applyRouteQuery(query) {
  const q = normalizedQuery(query)
  const status = String(q.status || '')
  const treatment = String(q.treatment || '')
  const category = String(q.category || '')
  const band = String(q.band || '')
  const sort = String(q.sort || '')

  filters.value = {
    search: q.search ? String(q.search) : '',
    assetType: q.asset_type ? String(q.asset_type) : '',
    assetId: q.asset_id ? String(q.asset_id) : null,
    status: STATUS_VALUES.includes(status) || status === 'overdue' ? status : null,
    treatment: TREATMENT_VALUES.includes(treatment) ? treatment : null,
    category: CATEGORY_VALUES.includes(category) ? category : null,
    band: BAND_RANGES[band] ? band : null
  }

  const likelihood = Number(q.likelihood)
  const impact = Number(q.impact)
  cellFilter.value = (
    Number.isInteger(likelihood) && likelihood >= 1 && likelihood <= 5 &&
    Number.isInteger(impact) && impact >= 1 && impact <= 5
  ) ? { likelihood, impact } : null

  const page = Number(q.page)
  currentPage.value = Number.isFinite(page) && page > 1 ? Math.floor(page) - 1 : 0

  const rows = Number(q.rows)
  rowsPerPage.value = [25, 50, 100].includes(rows) ? rows : 50

  if (SORT_FIELD_MAP[sort]) {
    sortField.value = sort
    sortOrder.value = String(q.dir || 'asc') === 'desc' ? -1 : 1
  } else {
    sortField.value = 'inherent_score'
    sortOrder.value = -1
  }
}

watch(() => route.query, async (query) => {
  if (suppressQueryWatch || queryMatchesState(query)) return
  applyingRouteQuery = true
  applyRouteQuery(query)
  await nextTick()
  applyingRouteQuery = false
  fetchEntries()
}, { deep: true })

onMounted(async () => {
  applyingRouteQuery = true
  applyRouteQuery(route.query)
  await nextTick()
  applyingRouteQuery = false
  // Reset the suggestion dialog state each time it closes
  fetchAssets()
  reloadAll()
})

watch(suggestDialogVisible, (visible) => {
  if (!visible) {
    suggestion.value = null
    suggestAssetId.value = null
    suggestThreatId.value = ''
  }
})
</script>

<style scoped>
.risk-summary { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.risk-summary-tile { position: relative; display: grid; align-content: start; gap: 5px; text-align: left; font: inherit; color: var(--ink-2); padding: 14px 18px; }
button.risk-summary-tile { cursor: pointer; }
button.risk-summary-tile:hover, .risk-summary-tile[aria-pressed='true'] { border-color: var(--ink-3); }
.risk-summary-tile[aria-pressed='true'] { background: var(--color-background-muted); }
.risk-summary-tile strong { color: var(--ink); font-size: 29px; line-height: 1.2; font-weight: 650; }
.risk-summary-tile i { position: absolute; bottom: 17px; right: 16px; font-size: 14px; color: var(--ink-2); }
.risk-workspace .risk-alert { color: var(--color-text-red); }

.risk-matrix-panel { padding: 0; }
.risk-matrix-panel summary, .risk-actions summary { display: flex; align-items: center; min-height: 44px; gap: 9px; list-style: none; font-weight: 600; cursor: pointer; }
.risk-matrix-panel summary::-webkit-details-marker, .risk-actions summary::-webkit-details-marker { display: none; }
.risk-matrix-panel summary { padding: 10px 18px; border-radius: var(--radius-container); }
.risk-matrix-panel summary:hover { background: var(--color-background-sunken); }
.risk-matrix-panel[open] summary { border-bottom: 1px solid var(--rule); border-bottom-left-radius: 0; border-bottom-right-radius: 0; }
.disclosure-chevron { margin-left: auto; }
.risk-matrix-panel[open] .disclosure-chevron, .risk-actions[open] summary i { transform: rotate(180deg); }
.risk-matrix-body { padding: clamp(12px, 2.4vw, 24px); }
.risk-matrix-body > .risk-matrix { max-width: 680px; margin: 16px auto 0; }
.risk-matrix-heading { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }
.risk-matrix-heading p, .risk-matrix-averages { margin: 0; color: var(--ink-2); }
.risk-matrix-averages { margin-top: 12px; text-align: center; font-size: 14px; }

.risk-list { padding: 0; }
.risk-list-heading { display: flex; align-items: center; justify-content: space-between; gap: 8px 16px; padding: 18px clamp(12px, 2vw, 24px) 12px; }
.risk-count { margin: 2px 0 0; color: var(--ink-3); font-size: 14px; }
.risk-actions { position: relative; flex-shrink: 0; }
.risk-actions summary { padding: 6px 11px; border: 1px solid var(--rule); border-radius: var(--radius-element); font-size: 14px; }
.risk-actions summary:hover, .risk-actions[open] summary { background: var(--paper); }
.risk-actions-menu { position: absolute; top: calc(100% + 4px); right: 0; z-index: 5; display: grid; min-width: 190px; padding: 5px; background: var(--paper-raised); border: 1px solid var(--rule); border-radius: var(--radius-element); box-shadow: 0 6px 18px #36271814; }
.risk-actions-menu :deep(.p-button) { white-space: nowrap; justify-content: flex-start; }
.risk-actions-menu :deep(.p-button-label) { flex: 0 1 auto; }

.risk-controls { display: grid; gap: 10px; padding: 0 clamp(12px, 2vw, 24px) 12px; }
.risk-search-row, .risk-views, .active-filters { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.risk-search { position: relative; display: block; flex: 1 1 155px; max-width: 420px; }
.risk-search > i { position: absolute; top: 50%; left: 12px; transform: translateY(-50%); color: var(--ink-3); pointer-events: none; }
.risk-search input { width: 100%; padding-left: 2.45rem !important; }
.filters-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 150px), 1fr)); gap: 10px; padding: 12px; border: 1px solid var(--rule); border-radius: var(--radius-element); background: var(--color-background-sunken); }
.filter-item { min-width: 0; }
.filter-item label { display: block; font-size: 14px; font-weight: 600; margin-bottom: 5px; }
.filter-item :deep(.p-dropdown) { width: 100%; }
.risk-view, .filter-chip, .risk-text-button { min-height: 40px; padding: 4px 11px; border: 1px solid transparent; border-radius: var(--radius-element); background: transparent; color: var(--ink-2); font: inherit; font-size: 14px; cursor: pointer; }
.risk-view:hover, .risk-view[aria-pressed='true'], .filter-chip { background: var(--paper); border-color: var(--rule); color: var(--ink); }
.risk-view[aria-pressed='true'] { font-weight: 650; }
.filter-chip i { margin-left: 5px; font-size: 12px; }
.risk-text-button { text-decoration: underline; }
.risk-mobile-sort { display: none; }

.risk-title-link { padding: 0; border: 0; background: none; color: var(--ink); font: inherit; font-weight: 600; text-align: left; line-height: 1.4; text-decoration: underline; text-decoration-color: var(--rule); text-underline-offset: 3px; cursor: pointer; overflow-wrap: anywhere; }
.risk-title-link:hover { text-decoration-color: currentColor; }
.risk-row-asset, .risk-row-treatment, .risk-row-overdue { display: block; color: var(--ink-3); font-size: 14px; }
.risk-row-asset { margin-top: 5px; overflow-wrap: anywhere; }
.risk-row-asset a { color: var(--ink-2); }
.risk-row-overdue { color: var(--color-text-red); }
.risk-score { display: inline-flex; align-items: baseline; gap: 6px; width: max-content; padding: 4px 8px; border-radius: var(--radius-sm); color: var(--score-text); background: var(--score-background); font-size: 14px; font-weight: 550; }
.risk-score strong { font-variant-numeric: tabular-nums; }
.band-critical { --score-text: var(--color-text-red); --score-background: var(--color-background-red); }
.band-high { --score-text: var(--color-text-orange); --score-background: var(--color-background-orange); }
.band-medium { --score-text: var(--color-text-yellow); --score-background: var(--color-background-yellow); }
.band-low { --score-text: var(--color-text-green); --score-background: var(--color-background-green); }
.risk-table :deep(.risk-select-col) { width: 44px; }
.risk-table :deep(.risk-title-col) { min-width: 180px; }
.risk-table :deep(.p-datatable-tbody > tr > td) { vertical-align: top; }
.risk-table :deep(.p-datatable-thead > tr > th:first-child),
.risk-table :deep(.p-datatable-tbody > tr > td:first-child) { padding-left: clamp(12px, 2vw, 24px) !important; }
.risk-table :deep(.p-datatable-thead > tr > th:last-child),
.risk-table :deep(.p-datatable-tbody > tr > td:last-child) { padding-right: clamp(12px, 2vw, 24px) !important; }
.risk-empty { min-height: 112px; display: grid; justify-items: start; align-content: center; gap: 9px; }
.risk-inline-error { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; padding: 12px 16px; background: var(--color-background-red); color: var(--color-text-red); }
.bulk-bar { display: flex; gap: 8px 14px; align-items: center; flex-wrap: wrap; padding: 12px; background: var(--paper); border-top: 1px solid var(--rule); }
.bulk-count, .bulk-control { display: inline-flex; align-items: center; gap: 6px; }
.bulk-control { max-width: 100%; }
.bulk-dropdown { min-width: 145px; }
.bulk-clear { margin-left: auto; }
.suggest-subtitle { color: var(--ink-3); margin-top: 0; }
.suggest-dialog .form-field label { display: block; margin-bottom: 5px; font-weight: 600; }
.suggest-result { background: var(--paper); border-radius: var(--radius-element); padding: 10px 12px; margin: 12px 0; }
.suggest-result-grid { display: flex; flex-wrap: wrap; gap: 12px 20px; margin-top: 8px; }
.suggest-result-item { display: grid; }
.suggest-result-label { font-size: 14px; color: var(--ink-3); }
.band-text-critical { color: var(--color-text-red); }
.band-text-high { color: var(--color-text-orange); }
.band-text-medium { color: var(--color-text-yellow); }
.band-text-low { color: var(--color-text-green); }
.form-footer { display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; margin-top: 16px; }

.print-header { display: none; }
@media screen and (max-width: 1000px) {
  .risk-mobile-sort { display: inline-flex; align-items: center; gap: 6px; margin-left: auto; font-size: 14px; }
  .risk-mobile-sort select { min-height: 40px; max-width: 145px; background: var(--paper-raised); border: 1px solid var(--rule); border-radius: var(--radius-element); font: inherit; color: var(--ink); padding: 4px 6px; }
  .risk-table :deep(.p-datatable-table) { display: block; }
  .risk-table :deep(.p-datatable-thead) { position: absolute; inset: auto; width: 1px; height: 1px; margin: -1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
  .risk-table :deep(.p-datatable-wrapper) { position: relative; }
  .risk-table :deep(.p-datatable-thead th) { padding: 0 !important; }
  .risk-table :deep(.p-datatable-tbody) { display: block; }
  .risk-table :deep(.p-datatable-tbody > tr) { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 8px; padding: 10px 12px; border-top: 1px solid var(--rule); }
  .risk-table :deep(.p-datatable-tbody > tr > td) { display: block; border: 0 !important; padding: 3px 0 !important; }
  .risk-table :deep(.p-datatable-tbody > tr > td.risk-title-col) { flex: 1 1 calc(100% - 52px); min-width: 0; }
  .risk-table :deep(.p-datatable-tbody > tr > td.risk-due-col) { margin-left: auto; }
  .risk-table :deep(.risk-row-treatment) { display: none; }
}
@media (max-width: 540px) {
  .risk-summary { gap: 6px; }
  .risk-summary-tile { padding: 10px 8px; font-size: 13px; }
  .risk-summary-tile strong { font-size: 24px; }
  .risk-summary-tile i { display: none; }
  .risk-list-heading { align-items: start; }
  .risk-mobile-sort { margin-left: 0; }
}
@media print {
  .print-header { display: block; font-weight: 700; margin-bottom: 10px; }
  .risk-heading, .risk-summary, .risk-matrix-panel, .risk-list-heading, .risk-controls, .bulk-bar,
  .risk-table :deep(.p-paginator), .risk-table :deep(.risk-select-col), .risk-table :deep(.p-sortable-column-icon) { display: none !important; }
  .risk-workspace, .risk-list { display: block; }
  .risk-table :deep(tr) { break-inside: avoid; }
  .risk-table :deep(.p-datatable-wrapper) { overflow: visible; }
}
</style>
