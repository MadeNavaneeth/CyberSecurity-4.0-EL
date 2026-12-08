<!--
  - AuditLogs.vue
  - Componente per la gestione dei log di audit
  - Sistema di change management e timeline
-->
<template>
  <div class="audit-logs-page cohere-audit">
    <header class="workspace-heading workspace-heading--secondary">
      <div class="cohere-masthead-copy">
        <h1 class="workspace-page-title">{{ t('auditlog.title') }}</h1>
        <p class="workspace-page-description">{{ t('auditlog.mastheadSub') }}</p>
      </div>
      <div class="cohere-masthead-actions">
        <Button
          :label="t('common.actions.export')"
          icon="pi pi-file-excel"
          class="cohere-btn-text"
          @click="exportAuditLogs"
        />
        <Button
          :label="t('auditlog.strings.timeline')"
          icon="pi pi-clock"
          class="cohere-btn-outline"
          @click="showTimelineView = !showTimelineView"
        />
      </div>
    </header>

    <!-- Filtri Avanzati -->
    <div class="filters-section">
      <div class="filters-base">
        <div class="cohere-filter-field">
          <label class="cohere-filter-label">{{ t('auditlog.strings.dateRange') }}</label>
          <Calendar
            v-model="filters.dateRange"
            selectionMode="range"
            :placeholder="t('auditlog.strings.selectDateRange')"
            dateFormat="dd/mm/yy"
            showIcon
            class="w-full"
          />
        </div>

        <div class="cohere-filter-field">
          <label class="cohere-filter-label">{{ t('auditlog.strings.action') }}</label>
          <Dropdown
            v-model="filters.action"
            :options="actionOptions"
            optionLabel="label"
            optionValue="value"
            :placeholder="t('auditlog.strings.selectAction')"
            showClear
            class="w-full"
          />
        </div>

        <div class="cohere-filter-field">
          <label class="cohere-filter-label">{{ t('auditlog.strings.entity') }}</label>
          <Dropdown
            v-model="filters.entity"
            :options="entityOptions"
            optionLabel="label"
            optionValue="value"
            :placeholder="t('auditlog.strings.selectEntity')"
            showClear
            class="w-full"
          />
        </div>

        <div class="cohere-filter-field">
          <label class="cohere-filter-label">{{ t('auditlog.strings.user') }}</label>
          <Dropdown
            v-model="filters.user_id"
            :options="userOptions"
            optionLabel="label"
            optionValue="value"
            :placeholder="t('auditlog.strings.selectUser')"
            showClear
            class="w-full"
          />
        </div>
      </div>

      <div class="filter-actions">
        <Button
          :label="t('common.actions.search')"
          icon="pi pi-search"
          class="cohere-btn-ink"
          @click="fetchAuditLogs"
        />
        <Button
          :label="t('common.actions.clear')"
          icon="pi pi-times"
          class="cohere-clear"
          @click="clearFilters"
        />
      </div>
    </div>

    <!-- Vista Timeline -->
    <div v-if="showTimelineView" class="timeline-view">
      <h3 class="timeline-heading">{{ t('auditlog.strings.timelineView') }}</h3>
      <div class="timeline-container">
        <div v-for="log in auditLogs" :key="log.id" class="timeline-item">
          <div class="timeline-marker" :class="getActionClass(log.action)">
            <i :class="getActionIcon(log.action)"></i>
          </div>
          <div class="timeline-content">
            <div class="timeline-header">
              <span class="timeline-time">{{ formatTimestamp(log.timestamp) }}</span>
              <span class="timeline-user">{{ getUserName(log.user_id) }}</span>
              <Tag :value="getActionLabel(log.action)" :severity="getActionSeverity(log.action)" />
            </div>
            <div class="timeline-body">
              <p class="timeline-description">{{ getFormattedDescription(log) }}</p>
              <div v-if="log.entity_id" class="timeline-entity">
                <Button 
                  v-if="log.entity_id && canNavigateToEntity(log.entity)"
                  :label="t('auditlog.strings.viewEntity')" 
                  icon="pi pi-external-link" 
                  size="small"
                  severity="secondary"
                  @click="viewEntity(log.entity, log.entity_id)"
                />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Vista Tabella -->
    <div v-else>
      <BaseDataTable
        :data="auditLogs"
        :loading="loading"
        :columns="columnOptions"
        :filters="tableFilters"
        :globalFilterFields="['description','entity','action','user_name']"
        :showExport="false"
        @filter-change="updateFilter"
        @refresh="fetchAuditLogs"
      >
        <template #body-timestamp="{ data }">
          <span class="audit-time">{{ formatTimestamp(data.timestamp) }}</span>
        </template>

        <template #body-user_name="{ data }">
          <div class="flex items-center gap-2">
            <Avatar :label="getUserInitials(data.user_id)" size="small" />
            <span class="audit-actor">{{ getUserName(data.user_id) }}</span>
          </div>
        </template>
        
        <template #body-action="{ data }">
          <Tag :value="getActionLabel(data.action)" :severity="getActionSeverity(data.action)" />
        </template>
        
        <template #body-entity="{ data }">
          <div class="flex items-center gap-2">
            <i :class="getEntityIcon(data.entity)" class="audit-entity-icon"></i>
            <span class="audit-entity-chip">{{ getEntityLabel(data.entity) }}</span>
          </div>
        </template>

        <template #body-description="{ data }">
          <span class="audit-desc">{{ getFormattedDescription(data) }}</span>
        </template>
        
        <template #body-actions="{ data }">
          <div class="flex gap-2">
            <Button 
              icon="pi pi-eye" :aria-label="t('common.actions.view')"
              size="small"
              severity="secondary"
              @click="showDetails(data)" 
            />
            <Button 
              v-if="data.entity_id && canNavigateToEntity(data.entity)"
              icon="pi pi-external-link" 
              size="small"
              severity="info"
              @click="viewEntity(data.entity, data.entity_id)"
            />
          </div>
        </template>
      </BaseDataTable>
    </div>

    <!-- Dialog Dettagli -->
    <BaseDialog
      v-model:visible="showDialog"
      :title="t('auditlog.strings.details')"
      :showFooter="false"
      @close="closeDialog"
    >
      <div v-if="selectedLog" class="audit-details">
        <div class="detail-grid">
          <div class="detail-item">
            <label class="detail-label">{{ t('auditlog.strings.timestamp') }}</label>
            <p>{{ formatTimestamp(selectedLog.timestamp) }}</p>
          </div>
          <div class="detail-item">
            <label class="detail-label">{{ t('auditlog.strings.user') }}</label>
            <p>{{ getUserName(selectedLog.user_id) }}</p>
          </div>
          <div class="detail-item">
            <label class="detail-label">{{ t('auditlog.strings.action') }}</label>
            <Tag :value="getActionLabel(selectedLog.action)" :severity="getActionSeverity(selectedLog.action)" />
          </div>
          <div class="detail-item">
            <label class="detail-label">{{ t('auditlog.strings.entity') }}</label>
            <p>{{ getEntityLabel(selectedLog.entity) }}</p>
          </div>
          <div class="detail-item">
            <label class="detail-label">{{ t('auditlog.strings.ip') }}</label>
            <p>{{ selectedLog.ip_address || '-' }}</p>
          </div>
          <div class="detail-item">
            <label class="detail-label">{{ t('auditlog.strings.description') }}</label>
            <p>{{ selectedLog.description }}</p>
          </div>
        </div>
        
        <div v-if="selectedLog.old_data || selectedLog.new_data" class="data-changes">
          <h4>{{ t('auditlog.strings.dataChanges') }}</h4>
          
          <div v-if="selectedLog.old_data" class="mb-4">
            <h5 class="text-md font-medium mb-2 text-red-600">{{ t('auditlog.strings.oldData') }}</h5>
            <div class="json-viewer">
              <pre>{{ formatJson(selectedLog.old_data) }}</pre>
            </div>
          </div>
          
          <div v-if="selectedLog.new_data">
            <h5 class="text-md font-medium mb-2 text-green-600">{{ t('auditlog.strings.newData') }}</h5>
            <div class="json-viewer">
              <pre>{{ formatJson(selectedLog.new_data) }}</pre>
            </div>
          </div>
        </div>
        
        <div v-if="selectedLog.entity_id && canNavigateToEntity(selectedLog.entity)" class="mt-6">
          <Button 
            :label="t('auditlog.strings.viewEntity')" 
            icon="pi pi-external-link"
            @click="viewEntity(selectedLog.entity, selectedLog.entity_id)"
          />
        </div>
      </div>
    </BaseDialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import i18n from '../locales/loader-final.js'
import { useApi } from '../composables/useApi'
import { useFilters } from '../composables/useFilters'
import { useDialog } from '../composables/useDialog'
import { useAuditLogLabels } from '../composables/useAuditLogLabels'
import api from '../api/api'

import BaseDataTable from '../components/base/BaseDataTable.vue'
import BaseDialog from '../components/base/BaseDialog.vue'
import Button from 'primevue/button'
import Dropdown from 'primevue/dropdown'
import Calendar from 'primevue/calendar'
import Tag from 'primevue/tag'
import Avatar from 'primevue/avatar'

const { t } = useI18n()
const router = useRouter()

const { loading, execute } = useApi()
const { filters: tableFilters, updateFilter } = useFilters({
  global: { value: null, matchMode: 'contains' }
}, 'auditLogs')

const { isVisible: showDialog, data: selectedLog, openEdit, close: closeDialog } = useDialog()

const auditLogs = ref([])
const users = ref([])
const showTimelineView = ref(false)

const filters = ref({
  dateRange: null,
  action: null,
  entity: null,
  user_id: null
})

const {
  actionOptions,
  entityOptions,
  getActionLabel,
  getEntityLabel,
  getActionSeverity,
  getActionClass,
  getActionIcon,
  getEntityIcon,
  getEntityRoute,
  canNavigateToEntity,
  formatDescription,
} = useAuditLogLabels()

const userOptions = computed(() => {
  return users.value.map(user => ({
    label: user.name || user.email || user.username || user.id,
    value: user.id
  }))
})

const columnOptions = [
  { field: 'timestamp', header: t('auditlog.strings.timestamp'), sortable: true, class: 'audit-col-time' },
  { field: 'user_name', header: t('auditlog.strings.user'), sortable: false, class: 'audit-col-user' },
  { field: 'action', header: t('auditlog.strings.action'), sortable: false, class: 'audit-col-action' },
  { field: 'entity', header: t('auditlog.strings.entity'), sortable: false, class: 'audit-col-entity' },
  { field: 'description', header: t('auditlog.strings.description'), sortable: false, class: 'audit-col-description' },
  { field: 'actions', header: t('common.strings.actions'), sortable: false }
]

onMounted(async () => {
  await fetchUsers()
  await fetchAuditLogs()
})

async function fetchUsers() {
  await execute(async () => {
    const response = await api.getUsers()
    users.value = response.data
    return response
  }, {
    errorContext: t('auditlog.strings.fetchUsersError'),
    showToast: false
  })
}

async function fetchAuditLogs() {
  await execute(async () => {
    const params = {
      from: filters.value.dateRange && filters.value.dateRange[0] ? filters.value.dateRange[0].toISOString() : undefined,
      to: filters.value.dateRange && filters.value.dateRange[1] ? filters.value.dateRange[1].toISOString() : undefined,
      action: filters.value.action,
      entity: filters.value.entity,
      user_id: filters.value.user_id,
      skip: 0,
      limit: 100
    }
    
    const response = await api.getAuditLogs(params)
    
    // Aggiungi campi derivati per la visualizzazione
    auditLogs.value = response.data.map(log => ({
      ...log,
      user_name: getUserName(log.user_id),
      entity_label: getEntityLabel(log.entity)
    }))
    
    return response
  }, {
    errorContext: t('auditlog.strings.fetchError'),
    showToast: false
  })
}

function clearFilters() {
  filters.value = {
    dateRange: null,
    action: null,
    entity: null,
    user_id: null
  }
  fetchAuditLogs()
}

function showDetails(log) {
  openEdit(t('auditlog.strings.details'), log)
}

function viewEntity(entity, entityId) {
  const route = getEntityRoute(entity, entityId)
  if (route) {
    router.push(route)
  }
}

function getUserName(userId) {
  const user = users.value.find(u => u.id === userId)
  return user ? (user.name || user.email || user.username || userId) : userId
}

function getUserInitials(userId) {
  const user = users.value.find(u => u.id === userId)
  if (!user) return '?'
  
  const name = user.name || user.email || user.username || ''
  return name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2)
}
function getFormattedDescription(log) {
  return formatDescription(log)
}

function formatTimestamp(timestamp) {
  if (!timestamp) return '-'
  const date = new Date(timestamp)
  const locale = i18n.global.locale.value;
  const dateLocale = locale === 'it' ? 'it-IT' : 'en-US';
  return date.toLocaleString(dateLocale, {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
}

function formatJson(data) {
  if (!data) return '-'
  try {
    return JSON.stringify(data, null, 2)
  } catch {
    return data
  }
}

async function exportAuditLogs() {
  try {
    const params = {
      from: filters.value.dateRange && filters.value.dateRange[0] ? filters.value.dateRange[0].toISOString() : undefined,
      to: filters.value.dateRange && filters.value.dateRange[1] ? filters.value.dateRange[1].toISOString() : undefined,
      action: filters.value.action,
      entity: filters.value.entity,
      user_id: filters.value.user_id,
    }
    const response = await api.exportAuditLogs(params)
    const url = window.URL.createObjectURL(new Blob([response.data], { type: 'text/csv' }))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', 'audit_logs.csv')
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  } catch {
    // Error handled silently; user can retry export
  }
}
</script>

<style src="@/assets/css/audit-logs-cohere.css"></style> 