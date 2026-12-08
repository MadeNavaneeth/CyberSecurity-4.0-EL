<template>
  <div class="compliance-page cohere-compliance">
    <!-- Masthead — editorial front door: kicker, display headline, sub-copy -->
    <header class="workspace-heading workspace-heading--secondary">
      <div class="cohere-masthead-copy">
        <h1 class="workspace-page-title">{{ t('isa62443.compliance.title') }}</h1>
        <p class="workspace-page-description">{{ t('isa62443.compliance.mastheadSub') }}</p>
      </div>
    </header>

    <!-- Scope note -->
    <Message severity="info" class="scope-note" :closable="true">
      {{ t('isa62443.compliance.scopeBanner') }}
    </Message>

    <!-- Zone posture — research-table rows, not boxes -->
    <section class="posture-section" aria-labelledby="posture-label">
      <div class="section-head">
        <h2 class="section-label" id="posture-label">{{ t('isa62443.compliance.zoneCompliance') }}</h2>
        <span class="section-rule" aria-hidden="true"></span>
      </div>
      <div class="kpi-list">
        <router-link class="kpi-row" to="/security-zones">
          <span class="kpi-row-main">
            <span class="kpi-row-label">{{ t('isa62443.compliance.totalZones') }}</span>
          </span>
          <span class="kpi-row-meta">
            <span class="kpi-row-value">{{ zonesSummary.total }}</span>
            <i class="pi pi-arrow-right kpi-row-arrow" aria-hidden="true"></i>
          </span>
        </router-link>
        <router-link class="kpi-row" to="/security-zones">
          <span class="kpi-row-main">
            <span class="kpi-row-label">{{ t('isa62443.compliance.compliantZones') }}</span>
          </span>
          <span class="kpi-row-meta">
            <span class="kpi-row-value is-success">{{ zonesSummary.compliant }}</span>
            <i class="pi pi-arrow-right kpi-row-arrow" aria-hidden="true"></i>
          </span>
        </router-link>
        <router-link class="kpi-row" to="/security-zones">
          <span class="kpi-row-main">
            <span class="kpi-row-label">{{ t('isa62443.compliance.partialZones') }}</span>
          </span>
          <span class="kpi-row-meta">
            <span class="kpi-row-value is-warning">{{ zonesSummary.partial }}</span>
            <i class="pi pi-arrow-right kpi-row-arrow" aria-hidden="true"></i>
          </span>
        </router-link>
        <router-link class="kpi-row" to="/security-zones">
          <span class="kpi-row-main">
            <span class="kpi-row-label">{{ t('isa62443.compliance.nonCompliantZones') }}</span>
          </span>
          <span class="kpi-row-meta">
            <span class="kpi-row-value is-danger">{{ zonesSummary.nonCompliant }}</span>
            <i class="pi pi-arrow-right kpi-row-arrow" aria-hidden="true"></i>
          </span>
        </router-link>
      </div>
    </section>

    <TabView class="compliance-tabs">
      <!-- Gap Analysis Tab -->
      <TabPanel>
        <template #header>
          <span class="tab-header">
            <i class="pi pi-chart-line" aria-hidden="true"></i> {{ t('isa62443.compliance.gapAnalysis') }}
          </span>
        </template>

        <div v-if="gapAnalysisLoading" class="loading-block">
          <ProgressSpinner />
        </div>

        <div v-else-if="gapAnalysis.length === 0" class="empty-state">
          <p class="empty-caption">{{ t('isa62443.compliance.noZones') }}</p>
        </div>

        <DataTable
          v-else
          :value="gapAnalysis"
          :loading="gapAnalysisLoading"
          :paginator="true"
          :rows="20"
          class="p-datatable-sm"
        >
          <Column field="zone_name" :header="t('isa62443.securityZones.title')" sortable>
            <template #body="{ data }">
              <a
                v-if="data.zone_id"
                @click="goToZoneDetail(data.zone_id)"
                class="zone-link"
                :title="t('isa62443.securityZones.viewDetails')"
              >
                {{ data.zone_name }}
              </a>
              <span v-else>{{ data.zone_name }}</span>
            </template>
          </Column>
          <Column :header="t('isa62443.compliance.securityLevelTarget')">
            <template #body="{ data }">
              <span v-if="data.security_level_target" class="sl-value">SL-{{ data.security_level_target }}</span>
              <span v-else class="text-muted">-</span>
            </template>
          </Column>
          <Column :header="t('isa62443.compliance.securityLevelAchieved')">
            <template #body="{ data }">
              <span v-if="data.security_level_achieved" class="sl-value">SL-{{ data.security_level_achieved }}</span>
              <span v-else class="text-muted">-</span>
            </template>
          </Column>
          <Column :header="t('isa62443.compliance.gap')">
            <template #body="{ data }">
              <span
                v-if="data.gap !== null && data.gap !== undefined"
                class="gap-value"
                :class="data.gap > 0 ? 'is-gap' : 'is-ok'"
              >{{ data.gap > 0 ? `-${data.gap}` : '0' }}</span>
              <span v-else class="text-muted">-</span>
            </template>
          </Column>
          <Column :header="t('isa62443.compliance.status')">
            <template #body="{ data }">
              <span class="status-chip" :class="`is-${getComplianceSeverity(data.compliance_status)}`">
                <span class="status-dot" aria-hidden="true"></span>
                {{ getComplianceStatusLabel(data.compliance_status) }}
              </span>
            </template>
          </Column>
          <Column :header="t('isa62443.compliance.nonCompliantCount')">
            <template #body="{ data }">
              <span v-if="data.non_compliant_count > 0" class="count-num is-danger">
                {{ data.non_compliant_count }}
              </span>
              <span v-else class="count-num is-ok">0</span>
            </template>
          </Column>
          <Column :header="t('isa62443.compliance.missingRequirements')">
            <template #body="{ data }">
              <span v-if="data.missing_requirements_count > 0" class="count-num is-warn">
                {{ data.missing_requirements_count }}
              </span>
              <span v-else class="count-num is-ok">0</span>
            </template>
          </Column>
        </DataTable>
      </TabPanel>

      <!-- Security Requirements Reference Tab -->
      <TabPanel>
        <template #header>
          <span class="tab-header">
            <i class="pi pi-list" aria-hidden="true"></i> {{ t('isa62443.compliance.requirements') }}
          </span>
        </template>

        <div class="mb-3">
          <InputText
            v-model="requirementsFilter"
            :placeholder="t('common.actions.search')"
            class="requirements-filter"
            :aria-label="t('common.actions.search')"
          />
        </div>

        <DataTable
          :value="filteredRequirements"
          :loading="loading"
          :emptyMessage="t('isa62443.compliance.noRequirements')"
          :paginator="true"
          :rows="20"
          class="p-datatable-sm"
        >
          <Column field="requirement_id" :header="t('isa62443.compliance.requirementId')" sortable />
          <Column field="title" :header="t('common.fields.name')" sortable />
          <Column field="requirement_category" :header="t('isa62443.compliance.category')" sortable />
          <Column :header="t('isa62443.compliance.appliesTo')">
            <template #body="{ data }">
              <div class="chip-row">
                <span v-if="data.applies_to_zones" class="cohere-chip">Zones</span>
                <span v-if="data.applies_to_conduits" class="cohere-chip">Conduits</span>
                <span v-if="data.applies_to_assets" class="cohere-chip">Assets</span>
              </div>
            </template>
          </Column>
          <Column :header="t('isa62443.compliance.securityLevel')">
            <template #body="{ data }">
              <span v-if="data.min_security_level" class="sl-value">
                SL-{{ data.min_security_level }}
                <span v-if="data.max_security_level"> - SL-{{ data.max_security_level }}</span>
                <span v-else>+</span>
              </span>
              <span v-else class="text-muted">-</span>
            </template>
          </Column>
        </DataTable>
      </TabPanel>
    </TabView>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { useToast } from 'primevue/usetoast'
import TabView from 'primevue/tabview'
import TabPanel from 'primevue/tabpanel'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import InputText from 'primevue/inputtext'
import ProgressSpinner from 'primevue/progressspinner'
import Message from 'primevue/message'
import api from '@/api/api'

const { t } = useI18n()
const router = useRouter()
const toast = useToast()

// Data
const requirements = ref([])
const gapAnalysis = ref([])
const loading = ref(false)
const gapAnalysisLoading = ref(false)
const requirementsFilter = ref('')

// Computed
const filteredRequirements = computed(() => {
  if (!requirementsFilter.value) return requirements.value
  const filter = requirementsFilter.value.toLowerCase()
  return requirements.value.filter(req =>
    req.requirement_id?.toLowerCase().includes(filter) ||
    req.title?.toLowerCase().includes(filter) ||
    req.requirement_category?.toLowerCase().includes(filter)
  )
})

const zonesSummary = computed(() => {
  const total = gapAnalysis.value.length
  const compliant = gapAnalysis.value.filter(z => z.compliance_status === 'compliant').length
  const partial = gapAnalysis.value.filter(z => z.compliance_status === 'partial').length
  const nonCompliant = gapAnalysis.value.filter(z => z.compliance_status === 'non_compliant').length

  return { total, compliant, partial, nonCompliant }
})

// Methods
function getComplianceStatusLabel(status) {
  const labels = {
    'compliant': t('isa62443.compliance.compliant'),
    'non_compliant': t('isa62443.compliance.nonCompliant'),
    'partial': t('isa62443.compliance.partial'),
    'not_assessed': t('isa62443.compliance.notAssessed'),
    'not_applicable': t('isa62443.compliance.notApplicable')
  }
  return labels[status] || status
}

function getComplianceSeverity(status) {
  const severities = {
    'compliant': 'success',
    'non_compliant': 'danger',
    'partial': 'warning',
    'not_assessed': 'info',
    'not_applicable': 'secondary'
  }
  return severities[status] || 'info'
}

async function fetchRequirements() {
  loading.value = true
  try {
    const res = await api.getSecurityRequirements()
    requirements.value = res.data || []
  } catch (error) {
    console.error('Error fetching requirements:', error)
    console.error('Error details:', error.response?.data)
    toast.add({
      severity: 'error',
      summary: t('common.messages.error'),
      detail: error.response?.data?.detail || t('isa62443.compliance.errorLoading')
    })
  } finally {
    loading.value = false
  }
}

async function fetchGapAnalysis() {
  gapAnalysisLoading.value = true
  try {
    const res = await api.getGapAnalysis()
    // Backend returns { zones: [...], summary: {...} }
    if (res.data?.zones) {
      gapAnalysis.value = res.data.zones
    } else if (Array.isArray(res.data)) {
      gapAnalysis.value = res.data
    } else {
      gapAnalysis.value = []
    }
  } catch (error) {
    console.error('Error fetching gap analysis:', error)
    // Se non ci sono zone, non è un errore critico
    if (error.response?.status === 404 || error.response?.status === 400) {
      gapAnalysis.value = []
    } else {
      toast.add({
        severity: 'error',
        summary: t('common.messages.error'),
        detail: error.response?.data?.detail || error.message || t('isa62443.compliance.errorLoading')
      })
    }
  } finally {
    gapAnalysisLoading.value = false
  }
}

function goToZoneDetail(zoneId) {
  router.push(`/security-zones/${zoneId}`)
}

onMounted(async () => {
  try {
    // Fetch requirements and gap analysis in parallel
    await Promise.all([
      fetchRequirements(),
      fetchGapAnalysis()
    ])
  } catch (error) {
    console.error('Error during page initialization:', error)
  }
})
</script>

<style src="@/assets/css/compliance-cohere.css"></style>
