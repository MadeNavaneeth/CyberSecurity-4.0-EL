<template>
  <Dialog
    :visible="visible"
    @update:visible="emit('update:visible', $event)"
    modal
    :closable="true"
    :dismissableMask="true"
    style="width: min(760px, 96vw)"
    :header="entry?.title || t('riskRegister.detail.title')"
    class="risk-detail-dialog"
  >
    <div v-if="entry" class="detail-body">
      <div class="detail-header">
        <div class="detail-tags">
          <Tag v-if="entry.status" :value="statusLabel(entry.status)" :severity="statusSeverity(entry.status)" />
          <Tag v-if="entry.treatment" :value="treatmentLabel(entry.treatment)" severity="secondary" />
        </div>
      </div>

      <div class="detail-scores">
        <div class="detail-score-card">
          <div class="detail-score-label">{{ t('riskRegister.detail.inherent') }}</div>
          <div class="detail-score-value" :class="bandOrMuted(inherentScore)">
            {{ inherentScore ?? '—' }} <span v-if="inherentScore != null" class="score-band-label">{{ bandLabel(inherentScore) }}</span>
          </div>
          <div class="detail-score-sub">{{ t('riskRegister.detail.likelihood') }} {{ entry.likelihood ?? '—' }} × {{ t('riskRegister.detail.impact') }} {{ entry.impact ?? '—' }}</div>
        </div>
        <div class="detail-score-card">
          <div class="detail-score-label">{{ t('riskRegister.detail.residual') }}</div>
          <div class="detail-score-value" :class="residualBand">
            {{ entry.residual_score ?? residualProduct }}
          </div>
          <div class="detail-score-sub">{{ t('riskRegister.detail.likelihood') }} {{ entry.residual_likelihood ?? '—' }} × {{ t('riskRegister.detail.impact') }} {{ entry.residual_impact ?? '—' }}</div>
        </div>
      </div>

      <dl class="detail-grid">
        <div class="detail-item">
          <dt>{{ t('riskRegister.detail.asset') }}</dt>
          <dd>
            <router-link v-if="entry.asset_id" :to="`/assets/${entry.asset_id}`" class="detail-link" @click="emit('update:visible', false)">
              {{ assetLabel }}
            </router-link>
            <span v-else>{{ t('common.strings.na') }}</span>
          </dd>
        </div>
        <div class="detail-item">
          <dt>{{ t('riskRegister.detail.dueDate') }}</dt>
          <dd :class="{ 'detail-overdue': isOverdue }">
            {{ formatDate(entry.due_date) }}
            <span v-if="isOverdue" class="overdue-pill">{{ t('riskRegister.table.overdue') }}</span>
          </dd>
        </div>
        <div class="detail-item">
          <dt>{{ t('riskRegister.detail.owner') }}</dt>
          <dd>{{ ownerLabel }}</dd>
        </div>
      </dl>

      <div v-if="entry.description" class="detail-section">
        <h3 class="detail-section-title">{{ t('riskRegister.detail.description') }}</h3>
        <p class="detail-description">{{ entry.description }}</p>
      </div>

      <div v-if="existingControls.length" class="detail-section">
        <h3 class="detail-section-title">{{ t('riskRegister.detail.controls') }}</h3>
        <div class="control-chips">
          <span v-for="control in existingControls" :key="control" class="control-chip">{{ control }}</span>
        </div>
      </div>

      <div v-if="reassess.status !== 'idle'" ref="reassessPanel" class="reassess-panel" tabindex="-1" role="region" :aria-label="t('riskRegister.reassess.title')">
        <div class="reassess-head">
          <span class="reassess-title">
            <i class="pi pi-refresh" aria-hidden="true"></i>
            {{ t('riskRegister.reassess.title') }}
          </span>
          <button type="button" class="reassess-close" :aria-label="t('common.actions.close')" @click="dismissReassess">
            <i class="pi pi-times" aria-hidden="true"></i>
          </button>
        </div>

        <div v-if="reassess.status === 'loading'" class="detail-history-status">{{ t('common.messages.loading') }}</div>

        <div v-else-if="reassess.status === 'error'" class="reassess-error">
          <i class="pi pi-exclamation-triangle" aria-hidden="true"></i>
          <span>{{ t('riskRegister.reassess.error') }}</span>
          <Button :label="t('riskRegister.actions.retry')" icon="pi pi-refresh" class="rr-btn-text p-button-sm" @click="runReassess" />
        </div>

        <template v-else-if="reassess.status === 'ready' && reassess.data">
          <div class="reassess-lines">
            <span class="reassess-line">{{ t('riskRegister.reassess.current', { likelihood: reassess.data.current.likelihood, impact: reassess.data.current.impact, score: reassessCurrentScore }) }}</span>
            <i class="pi pi-arrow-right reassess-arrow" aria-hidden="true"></i>
            <span class="reassess-line reassess-line-suggested">
              {{ t('riskRegister.reassess.suggested', { likelihood: reassess.data.suggested.likelihood, impact: reassess.data.suggested.impact, score: reassessSuggestedScore }) }}
              <span class="delta-badge" :class="deltaBadgeClass(reassess.data.delta.likelihood)" :aria-label="t('riskRegister.reassess.deltaLikelihood', { delta: signedDelta(reassess.data.delta.likelihood) })">{{ signedDelta(reassess.data.delta.likelihood) }}</span>
              <span class="delta-badge" :class="deltaBadgeClass(reassess.data.delta.impact)" :aria-label="t('riskRegister.reassess.deltaImpact', { delta: signedDelta(reassess.data.delta.impact) })">{{ signedDelta(reassess.data.delta.impact) }}</span>
            </span>
          </div>

          <p v-if="!reassess.data.changed" class="reassess-nochange">{{ t('riskRegister.reassess.noChange') }}</p>

          <div v-if="hasReassessInputs" class="suggest-why-groups reassess-factors">
            <div v-if="suggestionEntries(reassess.data.l_inputs).length" class="suggest-why-group">
              <div class="suggest-why-title">{{ t('riskRegister.form.whyLikelihood') }}</div>
              <ul class="suggest-why-list">
                <li v-for="item in suggestionEntries(reassess.data.l_inputs)" :key="`rl-${item.key}`">
                  <span>{{ item.label }}</span>
                  <strong :class="deltaSignClass(item.numeric)">{{ item.display }}</strong>
                </li>
              </ul>
            </div>
            <div v-if="suggestionEntries(reassess.data.i_inputs).length" class="suggest-why-group">
              <div class="suggest-why-title">{{ t('riskRegister.form.whyImpact') }}</div>
              <ul class="suggest-why-list">
                <li v-for="item in suggestionEntries(reassess.data.i_inputs)" :key="`ri-${item.key}`">
                  <span>{{ item.label }}</span>
                  <strong :class="deltaSignClass(item.numeric)">{{ item.display }}</strong>
                </li>
              </ul>
            </div>
          </div>

          <p v-if="reassess.applyError" class="reassess-apply-error">
            <i class="pi pi-exclamation-circle" aria-hidden="true"></i>
            <span>{{ t('riskRegister.reassess.applyError') }}</span>
          </p>

          <div class="reassess-actions">
            <Button :label="t('riskRegister.reassess.dismiss')" class="rr-btn-text" @click="dismissReassess" />
            <Button
              v-if="canWrite('risk_register')"
              :label="t('riskRegister.reassess.apply')"
              icon="pi pi-check"
              class="rr-btn-primary"
              :disabled="!reassess.data.changed"
              :loading="reassessApplying"
              @click="applySuggestion"
            />
          </div>
        </template>
      </div>

      <details class="detail-expand">
        <summary>{{ t('riskRegister.workspace.technicalDetails') }}</summary>
        <dl class="detail-grid">
        <div class="detail-item">
          <dt>{{ t('riskRegister.detail.threat') }}</dt>
          <dd>{{ threatLabel }}</dd>
        </div>
        <div class="detail-item">
          <dt>{{ t('riskRegister.detail.category') }}</dt>
          <dd>{{ entry.category ? categoryLabel(entry.category) : t('common.strings.na') }}</dd>
        </div>
        <div class="detail-item">
          <dt>{{ t('riskRegister.detail.created') }}</dt>
          <dd>{{ formatDateTime(entry.created_at) }}</dd>
        </div>
        <div class="detail-item">
          <dt>{{ t('riskRegister.detail.updated') }}</dt>
          <dd>{{ formatDateTime(entry.updated_at) }}</dd>
        </div>
        </dl>
      <div class="blast-strip" role="region" :aria-label="t('riskRegister.blast.aria')">
        <div class="blast-heading">
          <i class="pi pi-share-alt" aria-hidden="true"></i>
          <span>{{ t('riskRegister.blast.title') }}</span>
        </div>
        <div v-if="blastRadius.status === 'loading'" class="blast-muted">{{ t('riskRegister.blast.loading') }}</div>
        <div v-else-if="blastRadius.status === 'error'" class="blast-muted blast-unavailable">
          <i class="pi pi-info-circle" aria-hidden="true"></i>
          <span>{{ t('riskRegister.blast.unavailable') }}</span>
        </div>
        <template v-else-if="blastRadius.status === 'ready' && blastRadius.data">
          <div class="blast-body">
            <div class="blast-count">{{ blastRadius.data.total_affected_assets }}</div>
            <div class="blast-meta">
              <div class="blast-label">{{ t('riskRegister.blast.dependentAssets') }}</div>
              <div class="blast-sub">{{ t('riskRegister.blast.criticalSub', { critical: blastRadius.data.critical_affected, maxDepth: blastRadius.data.max_depth }) }}</div>
            </div>
          </div>
          <div v-if="blastRadius.data.top.length" class="blast-chips">
            <router-link
              v-for="item in blastRadius.data.top"
              :key="item.asset_id"
              :to="`/assets/${item.asset_id}`"
              class="blast-chip"
              :class="`blast-chip-${item.criticality}`"
              @click="emit('update:visible', false)"
            >
              <span class="blast-chip-name">{{ item.asset_name }}</span>
              <span class="blast-chip-risk">· risk {{ item.risk_score.toFixed(2) }}</span>
            </router-link>
          </div>
        </template>
      </div>

      <div v-if="hasSuggestionInputs" class="detail-section suggestion-aside">
        <h3 class="detail-section-title">{{ t('riskRegister.detail.whySuggested') }}</h3>
        <div class="suggest-why-groups">
          <div v-if="suggestionEntries(entry.l_inputs).length" class="suggest-why-group">
            <div class="suggest-why-title">{{ t('riskRegister.form.whyLikelihood') }}</div>
            <ul class="suggest-why-list">
              <li v-for="item in suggestionEntries(entry.l_inputs)" :key="`l-${item.key}`">
                <span>{{ item.label }}</span>
                <strong>{{ item.display }}</strong>
              </li>
            </ul>
          </div>
          <div v-if="suggestionEntries(entry.i_inputs).length" class="suggest-why-group">
            <div class="suggest-why-title">{{ t('riskRegister.form.whyImpact') }}</div>
            <ul class="suggest-why-list">
              <li v-for="item in suggestionEntries(entry.i_inputs)" :key="`i-${item.key}`">
                <span>{{ item.label }}</span>
                <strong>{{ item.display }}</strong>
              </li>
            </ul>
          </div>
        </div>
        <p v-if="suggestionStale" class="suggestion-stale-hint">
          <i class="pi pi-exclamation-circle" aria-hidden="true"></i>
          <span>{{ t('riskRegister.reassess.staleHint') }}</span>
        </p>
      </div>

      </details>

      <details class="detail-expand">
        <summary>{{ t('riskRegister.detail.history') }}</summary>
        <div v-if="historyLoading" class="detail-history-status">{{ t('common.messages.loading') }}</div>
        <div v-else-if="historyError" class="detail-history-status detail-history-error">
          {{ t('riskRegister.toasts.historyError') }}
          <Button :label="t('riskRegister.actions.retry')" class="rr-btn-text p-button-sm" @click="fetchHistory" />
        </div>
        <div v-else-if="history.length === 0" class="detail-history-status">{{ t('riskRegister.detail.historyEmpty') }}</div>
        <ol v-else class="history-timeline">
          <li v-for="item in history" :key="item.id || `${item.created_at}-${item.changed_by}`" class="history-item">
            <span class="history-dot" aria-hidden="true"></span>
            <div class="history-content">
              <div class="history-meta">
                <time>{{ formatDateTime(item.created_at) }}</time>
                <span v-if="item.changed_by" class="history-by">{{ t('riskRegister.detail.changedBy') }}: {{ item.changed_by }}</span>
              </div>
              <ul v-if="snapshotEntries(item.snapshot).length" class="history-snapshot">
                <li v-for="field in snapshotEntries(item.snapshot)" :key="field.key">
                  <span class="snapshot-key">{{ field.label }}</span>
                  <span class="snapshot-value">{{ field.value }}</span>
                </li>
              </ul>
            </div>
          </li>
        </ol>
      </details>

    </div>
    <template #footer>
      <div v-if="entry" class="form-footer">
        <Button
          v-if="canDelete('risk_register')"
          :label="t('riskRegister.detail.delete')"
          class="p-button-text p-button-danger detail-delete"
          @click="emit('delete', entry)"
        />
        <Button
          :label="t('riskRegister.reassess.button')"
          icon="pi pi-refresh"
          class="p-button-outlined"
          :loading="reassess.status === 'loading'"
          @click="runReassess"
        />
        <Button
          v-if="canWrite('risk_register')"
          :label="t('riskRegister.detail.edit')"
          icon="pi pi-pencil"
          @click="emit('edit', entry)"
        />
        <Button v-else :label="t('common.actions.close')" @click="emit('update:visible', false)" />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { ref, computed, watch, nextTick, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import Dialog from 'primevue/dialog'
import Button from 'primevue/button'
import Tag from 'primevue/tag'
import { useToast } from 'primevue/usetoast'
import api from '@/api/api'
import { usePermissions } from '@/composables/usePermissions'

const props = defineProps({
  visible: { type: Boolean, required: true },
  entry: { type: Object, default: null }
})

const emit = defineEmits(['update:visible', 'edit', 'delete'])

const { t, locale } = useI18n()
const { canWrite, canDelete } = usePermissions()
const toast = useToast()

const history = ref([])
const historyLoading = ref(false)
const historyError = ref(false)
const userLabels = ref({})

// Blast radius (one fetch per drawer open; fails silently)
const blastRadius = ref({ status: 'loading', data: null })

// Re-assessment (panel stays hidden until the action runs)
const reassess = ref({ status: 'idle', data: null, applyError: false })
const reassessApplying = ref(false)
const reassessPanel = ref(null)

const existingControls = computed(() =>
  Array.isArray(props.entry?.existing_controls) ? props.entry.existing_controls.filter(c => typeof c === 'string' && c.trim()) : []
)

const assetLabel = computed(() => {
  const asset = props.entry?.asset
  if (asset?.name) return asset.name
  if (props.entry?.asset_id) return props.entry.asset_id
  return t('common.strings.na')
})

const threatLabel = computed(() => {
  const threat = props.entry?.threat
  if (threat?.name) return threat.technique_id ? `${threat.name} (${threat.technique_id})` : threat.name
  if (threat?.technique_id) return threat.technique_id
  return t('common.strings.na')
})

const ownerLabel = computed(() => {
  if (!props.entry?.owner_id) return t('common.strings.na')
  return userLabels.value[props.entry.owner_id] || props.entry.owner_id
})

const isOverdue = computed(() => {
  if (!props.entry?.due_date) return false
  if ((props.entry.status || '').toLowerCase() === 'closed') return false
  const due = new Date(String(props.entry.due_date).slice(0, 10))
  if (isNaN(due)) return false
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return due < today
})

const residualProduct = computed(() => {
  const l = safeScale(props.entry?.residual_likelihood)
  const i = safeScale(props.entry?.residual_impact)
  return l && i ? l * i : '—'
})

const inherentScore = computed(() => {
  const stored = props.entry?.inherent_score
  if (stored != null && Number.isFinite(Number(stored))) return Number(stored)
  const l = safeScale(props.entry?.likelihood)
  const i = safeScale(props.entry?.impact)
  return l && i ? l * i : null
})

const hasSuggestionInputs = computed(() => {
  const e = props.entry
  return (e?.l_inputs && typeof e.l_inputs === 'object' && Object.keys(e.l_inputs).length > 0)
    || (e?.i_inputs && typeof e.i_inputs === 'object' && Object.keys(e.i_inputs).length > 0)
})

// Drawer-only hint: the entry's L/I were edited after the suggestion was
// recorded, so the factor breakdown may no longer match the current score.
const suggestionStale = computed(() => hasSuggestionInputs.value && Boolean(props.entry?.overridden_by))

const reassessCurrentScore = computed(() => {
  const d = reassess.value.data
  return d ? d.current.likelihood * d.current.impact : 0
})

const reassessSuggestedScore = computed(() => {
  const d = reassess.value.data
  return d ? d.suggested.likelihood * d.suggested.impact : 0
})

const hasReassessInputs = computed(() => {
  const d = reassess.value.data
  if (!d) return false
  const lCount = d.l_inputs && typeof d.l_inputs === 'object' ? Object.keys(d.l_inputs).length : 0
  const iCount = d.i_inputs && typeof d.i_inputs === 'object' ? Object.keys(d.i_inputs).length : 0
  return lCount > 0 || iCount > 0
})

function safeScale(value) {
  const n = Number(value)
  return Number.isFinite(n) && n > 0 ? Math.round(n) : 0
}

function bandOf(score) {
  const s = Number(score)
  if (!Number.isFinite(s)) return 'low'
  if (s >= 15) return 'critical'
  if (s >= 10) return 'high'
  if (s >= 5) return 'medium'
  return 'low'
}

function bandTextClass(score) {
  return `band-text-${bandOf(score)}`
}

// Missing/invalid scores render as a quiet dash, not a green "low" tint
function bandOrMuted(score) {
  const s = Number(score)
  if (!Number.isFinite(s)) return 'band-text-muted'
  return bandTextClass(s)
}

// Residual validity is decided from the RAW inputs: a "—" residual
// (no score and not both L and I) must not pick up a band colour.
const residualBand = computed(() => {
  const raw = props.entry?.residual_score
  if (raw !== null && raw !== undefined && raw !== '' && Number.isFinite(Number(raw))) {
    return bandTextClass(Number(raw))
  }
  const l = safeScale(props.entry?.residual_likelihood)
  const i = safeScale(props.entry?.residual_impact)
  return l && i ? bandTextClass(l * i) : 'band-text-muted'
})

function bandLabel(score) {
  const s = Number(score)
  if (!Number.isFinite(s)) return t('common.strings.na')
  return t(`riskRegister.band.${bandOf(score)}`)
}

function statusSeverity(status) {
  const map = { open: 'info', in_progress: 'warning', mitigated: 'success', accepted: 'secondary', closed: 'success' }
  return map[status] || 'info'
}

const STATUS_VALUES = ['open', 'in_progress', 'mitigated', 'accepted', 'closed']
const TREATMENT_VALUES = ['mitigate', 'accept', 'transfer', 'avoid']
const CATEGORY_VALUES = ['cyber', 'safety', 'operational', 'compliance', 'supply_chain', 'physical', 'environmental', 'financial']

function knownLabel(list, prefix, value) {
  return list.includes(value) ? t(`${prefix}.${value}`) : value
}

const statusLabel = (value) => knownLabel(STATUS_VALUES, 'riskRegister.status', value)
const treatmentLabel = (value) => knownLabel(TREATMENT_VALUES, 'riskRegister.treatment', value)
const categoryLabel = (value) => knownLabel(CATEGORY_VALUES, 'riskRegister.category', value)

function formatDate(value) {
  if (!value) return t('common.strings.na')
  const d = new Date(String(value).slice(0, 10) + 'T00:00:00')
  return isNaN(d) ? String(value) : d.toLocaleDateString(locale.value, { day: 'numeric', month: 'short', year: 'numeric' })
}

function formatDateTime(value) {
  if (!value) return t('common.strings.na')
  const d = new Date(value)
  return isNaN(d) ? String(value) : d.toLocaleString(locale.value)
}

function humanizeKey(key) {
  const words = String(key).replace(/[_-]+/g, ' ').trim()
  return words.charAt(0).toUpperCase() + words.slice(1)
}

function suggestionEntries(inputs) {
  if (!inputs || typeof inputs !== 'object') return []
  return Object.entries(inputs).map(([key, value]) => {
    const numeric = typeof value === 'number' ? value : NaN
    let display
    if (typeof value === 'number') display = value > 0 ? `+${value}` : String(value)
    else if (typeof value === 'boolean') display = value ? t('common.strings.yes') : t('common.strings.no')
    else if (value == null) display = t('common.strings.na')
    else display = String(value)
    return { key, label: humanizeKey(key), numeric: Number.isFinite(numeric) ? numeric : 0, display }
  }).sort((a, b) => Math.abs(b.numeric) - Math.abs(a.numeric))
}

// Render a bounded, readable slice of an arbitrary snapshot object
const SNAPSHOT_KEYS = ['title', 'status', 'treatment', 'category', 'likelihood', 'impact', 'inherent_score', 'residual_likelihood', 'residual_impact', 'residual_score', 'due_date', 'owner_id', 'existing_controls', 'asset_id', 'threat_id']

function snapshotEntries(snapshot) {
  if (!snapshot || typeof snapshot !== 'object') return []
  const entries = []
  for (const key of SNAPSHOT_KEYS) {
    if (snapshot[key] === undefined) continue
    entries.push({ key, label: humanizeKey(key), value: formatSnapshotValue(snapshot[key]) })
  }
  // Fallback: if none of the known keys exist, show a bounded slice of scalars
  if (entries.length === 0) {
    for (const [key, value] of Object.entries(snapshot)) {
      if (entries.length >= 6) break
      if (value == null || typeof value === 'object') continue
      entries.push({ key, label: humanizeKey(key), value: formatSnapshotValue(value) })
    }
  }
  return entries
}

function formatSnapshotValue(value) {
  if (Array.isArray(value)) return value.join(', ')
  if (typeof value === 'boolean') return value ? t('common.strings.yes') : t('common.strings.no')
  if (value == null) return t('common.strings.na')
  const text = String(value)
  return text.length > 80 ? `${text.slice(0, 80)}…` : text
}

function safeCount(value) {
  const n = Number(value)
  return Number.isFinite(n) && n > 0 ? Math.trunc(n) : 0
}

const BLAST_CRITICALITIES = ['low', 'medium', 'high', 'critical']

// Defensive parse of GET /risk-register/{id}/blast-radius. Returns null when
// the payload is unusable so the section can degrade to the muted note.
function parseBlastRadius(payload) {
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) return null
  const top = Array.isArray(payload.top) ? payload.top : []
  const items = []
  for (const raw of top) {
    if (items.length >= 5) break
    const assetId = raw?.asset_id != null ? String(raw.asset_id) : ''
    if (!assetId) continue
    const name = typeof raw?.asset_name === 'string' && raw.asset_name.trim() ? raw.asset_name.trim() : assetId
    const score = Number(raw?.risk_score)
    const criticality = String(raw?.criticality || '').toLowerCase()
    items.push({
      asset_id: assetId,
      asset_name: name,
      risk_score: Number.isFinite(score) ? score : 0,
      criticality: BLAST_CRITICALITIES.includes(criticality) ? criticality : 'low'
    })
  }
  return {
    total_affected_assets: safeCount(payload.total_affected_assets),
    max_depth: safeCount(payload.max_depth),
    critical_affected: safeCount(payload.critical_affected),
    top: items
  }
}

function parseScale(value) {
  const n = Number(value)
  if (!Number.isFinite(n)) return null
  return Math.min(5, Math.max(1, Math.trunc(n)))
}

// Defensive parse of POST /risk-register/{id}/reassess. Returns null when the
// core current/suggested pair is missing.
function parseReassess(payload) {
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) return null
  const currentL = parseScale(payload.current?.likelihood)
  const currentI = parseScale(payload.current?.impact)
  const suggestedL = parseScale(payload.suggested?.likelihood)
  const suggestedI = parseScale(payload.suggested?.impact)
  if (currentL === null || currentI === null || suggestedL === null || suggestedI === null) return null
  const intOr = (value, fallback) => {
    const n = Number(value)
    return Number.isFinite(n) ? Math.trunc(n) : fallback
  }
  const deltaL = intOr(payload.delta?.likelihood, suggestedL - currentL)
  const deltaI = intOr(payload.delta?.impact, suggestedI - currentI)
  const changed = typeof payload.changed === 'boolean' ? payload.changed : (deltaL !== 0 || deltaI !== 0)
  const isPlainObject = (v) => v && typeof v === 'object' && !Array.isArray(v)
  return {
    current: { likelihood: currentL, impact: currentI },
    suggested: { likelihood: suggestedL, impact: suggestedI },
    delta: { likelihood: deltaL, impact: deltaI },
    changed,
    l_inputs: isPlainObject(payload.l_inputs) ? payload.l_inputs : null,
    i_inputs: isPlainObject(payload.i_inputs) ? payload.i_inputs : null
  }
}

// Single-entry payload may be bare (this API's style) or wrapped in {data: …}
function extractEntryPayload(payload) {
  if (!payload || typeof payload !== 'object') return null
  if (Array.isArray(payload)) {
    const first = payload[0]
    return first && typeof first === 'object' ? first : null
  }
  if ('id' in payload || 'likelihood' in payload) return payload
  const inner = payload.data
  if (inner && typeof inner === 'object' && !Array.isArray(inner) && ('id' in inner || 'likelihood' in inner)) {
    return inner
  }
  return null
}

function signedDelta(value) {
  const n = Math.trunc(Number(value) || 0)
  return n > 0 ? `+${n}` : String(n)
}

function deltaBadgeClass(value) {
  const n = Number(value)
  if (!Number.isFinite(n) || n === 0) return 'delta-flat'
  // Risk went up = worse; down = better
  return n > 0 ? 'delta-up' : 'delta-down'
}

function deltaSignClass(value) {
  const n = Number(value)
  if (!Number.isFinite(n) || n === 0) return ''
  return n > 0 ? 'delta-sign-up' : 'delta-sign-down'
}

async function fetchBlastRadius() {
  if (!props.entry?.id) {
    blastRadius.value = { status: 'error', data: null }
    return
  }
  try {
    const res = await api.riskRegisterBlastRadius(props.entry.id)
    const data = parseBlastRadius(res?.data)
    blastRadius.value = data ? { status: 'ready', data } : { status: 'error', data: null }
  } catch (error) {
    // 404 and transient failures both degrade to the muted note — the drawer
    // must remain fully usable without the blast radius.
    console.error('Blast radius unavailable:', error)
    blastRadius.value = { status: 'error', data: null }
  }
}

async function runReassess() {
  if (!props.entry?.id || reassess.value.status === 'loading') return
  reassess.value = { status: 'loading', data: null, applyError: false }
  try {
    await nextTick()
    reassessPanel.value?.focus()
    const res = await api.riskRegisterReassess(props.entry.id)
    const data = parseReassess(res?.data)
    if (data) {
      reassess.value = { status: 'ready', data, applyError: false }
      return
    }
    reassess.value = { status: 'error', data: null, applyError: false }
    toast.add({ severity: 'error', summary: t('common.messages.error'), detail: t('riskRegister.reassess.error'), life: 4000 })
  } catch (error) {
    console.error('Re-assessment failed:', error)
    reassess.value = { status: 'error', data: null, applyError: false }
    toast.add({
      severity: 'error',
      summary: t('common.messages.error'),
      detail: error?.response?.data?.detail || t('riskRegister.reassess.error'),
      life: 4000
    })
  }
}

function dismissReassess() {
  if (reassessApplying.value) return
  reassess.value = { status: 'idle', data: null, applyError: false }
}

async function fetchFreshEntry(id) {
  try {
    const res = await api.riskRegisterGet(id)
    return extractEntryPayload(res?.data)
  } catch (error) {
    console.error('Could not reload the entry after applying the suggestion:', error)
    return null
  }
}

async function applySuggestion() {
  const data = reassess.value.data
  const target = props.entry
  if (!data?.changed || !target?.id || reassessApplying.value) return
  reassessApplying.value = true
  reassess.value = { ...reassess.value, applyError: false }
  try {
    await api.riskRegisterUpdate(target.id, {
      likelihood: data.suggested.likelihood,
      impact: data.suggested.impact
    })
    const fresh = await fetchFreshEntry(target.id)
    if (fresh) {
      // The drawer and the table row behind it share the same object
      // reference, so merging the fresh entry in place refreshes both.
      Object.assign(target, fresh)
    } else {
      Object.assign(target, {
        likelihood: data.suggested.likelihood,
        impact: data.suggested.impact,
        inherent_score: data.suggested.likelihood * data.suggested.impact,
        updated_at: new Date().toISOString()
      })
    }
    toast.add({ severity: 'success', summary: t('common.messages.success'), detail: t('riskRegister.reassess.appliedToast'), life: 3000 })
    reassess.value = { status: 'idle', data: null, applyError: false }
    // Keep the HISTORY timeline in sync with the update the PATCH just wrote.
    fetchHistory()
  } catch (error) {
    console.error('Could not apply the suggestion:', error)
    reassess.value = { ...reassess.value, applyError: true }
    toast.add({
      severity: 'error',
      summary: t('common.messages.error'),
      detail: error?.response?.data?.detail || t('riskRegister.reassess.applyError'),
      life: 4000
    })
  } finally {
    reassessApplying.value = false
  }
}

async function fetchHistory() {
  if (!props.entry?.id) return
  historyLoading.value = true
  historyError.value = false
  try {
    const res = await api.riskRegisterHistory(props.entry.id)
    const data = res?.data
    history.value = Array.isArray(data) ? data : []
  } catch (error) {
    console.error('Error fetching risk entry history:', error)
    history.value = []
    historyError.value = true
  } finally {
    historyLoading.value = false
  }
}

async function fetchUsers() {
  try {
    const res = await api.getUsers()
    const raw = res?.data?.data ?? res?.data ?? []
    const list = Array.isArray(raw) ? raw : []
    const map = {}
    for (const u of list) {
      if (u?.id) map[u.id] = u.full_name || u.name || u.username || u.email || String(u.id)
    }
    userLabels.value = map
  } catch (error) {
    console.error('Error fetching users for risk detail:', error)
  }
}

onMounted(fetchUsers)

watch(() => [props.visible, props.entry?.id], ([visible]) => {
  if (visible && props.entry?.id) {
    history.value = []
    // One blast-radius fetch per drawer open; the panel resets with the entry
    reassess.value = { status: 'idle', data: null, applyError: false }
    reassessApplying.value = false
    blastRadius.value = { status: 'loading', data: null }
    fetchHistory()
    fetchBlastRadius()
  } else if (!visible) {
    reassess.value = { status: 'idle', data: null, applyError: false }
    reassessApplying.value = false
  }
}, { immediate: true })
</script>
<style scoped>
.detail-body {
  display: flex;
  flex-direction: column;
  gap: 0;
  font-family: var(--font-sans);
  color: var(--ink);
}

.detail-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
  padding-bottom: 20px;
}

.detail-title {
  margin: 0;
  font-family: var(--font-sans);
  font-size: clamp(22px, 2.4vw, 28px);
  font-weight: 400;
  line-height: 1.15;
  letter-spacing: -0.025em;
  color: var(--ink);
  max-width: 46ch;
}

.detail-tags { display: flex; gap: 6px; flex-wrap: wrap; flex-shrink: 0; }

/* Scores — ruled columns */
.detail-scores {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  border-top: 1px solid var(--ink);
  border-bottom: 1px solid var(--rule);
  margin-bottom: 24px;
}

.detail-score-card {
  padding: 16px 20px 18px 0;
  border-right: 1px solid var(--rule);
}
.detail-score-card:nth-child(2), .detail-score-card:nth-child(3) { padding-left: 20px; }
.detail-score-card:last-child { border-right: 0; }

.detail-score-label {
  font-family: var(--font-sans);
  font-size: 14px;
  letter-spacing: 0;
  text-transform: none;
  color: var(--ink-3);
  margin-bottom: 6px;
}

.detail-score-value {
  font-size: 28px;
  font-weight: 400;
  line-height: 1;
  letter-spacing: -0.035em;
  color: var(--ink);
  font-variant-numeric: lining-nums tabular-nums;
}
.detail-score-value.band-critical,
.detail-score-value.band-text-critical { color: var(--vermilion-ink); }
.detail-score-value.band-text-high { color: var(--vermilion-ink); }
.detail-score-value.band-text-medium { color: var(--violet-ink); }
.detail-score-value.band-text-low { color: var(--violet-ink); }
.detail-score-value.band-text-muted { color: var(--ink-3); }
.detail-score-value.band-critical { color: var(--vermilion-ink); }
.detail-score-value.band-high { color: var(--vermilion-ink); }
.detail-score-value.band-medium { color: var(--violet-ink); }
.detail-score-value.band-low { color: var(--violet-ink); }
.detail-score-value.band-muted { color: var(--ink-3); }

.detail-score-sub {
  margin-top: 6px;
  font-family: var(--font-sans);
  font-size: 14px;
  letter-spacing: 0;
  color: var(--ink-3);
}

.detail-score-band .detail-score-value { font-size: 20px; letter-spacing: -0.02em; margin-top: 12px; }

/* Blast radius */
.blast-strip {
  border-top: 1px solid var(--rule);
  border-bottom: 1px solid var(--rule);
  padding: 14px 0 16px;
  margin-bottom: 8px;
}

.blast-heading {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  font-family: var(--font-sans);
  font-size: 14px;
  letter-spacing: 0;
  text-transform: none;
  color: var(--ink-3);
  margin-bottom: 10px;
}
.blast-heading i { font-size: 14px; color: var(--ink-3); }

.blast-body { display: flex; align-items: baseline; gap: 14px; }
.blast-count {
  font-size: 40px;
  font-weight: 400;
  line-height: 1;
  letter-spacing: -0.035em;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}
.blast-label { font-size: 13px; color: var(--ink-2); }
.blast-sub {
  margin-top: 3px;
  font-family: var(--font-sans);
  font-size: 14px;
  color: var(--ink-3);
}
.blast-muted { font-size: 13px; color: var(--ink-3); }
.blast-unavailable { display: flex; align-items: center; gap: 6px; }

.blast-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.blast-chip {
  display: inline-flex;
  align-items: baseline;
  gap: 5px;
  border: 1px solid var(--rule);
  padding: 3px 7px;
  color: var(--ink-2);
  text-decoration: none;
  font-size: 14px;
}
.blast-chip:hover { border-color: var(--ink); color: var(--ink); }
.blast-chip-risk { font-family: var(--font-sans); font-size: 14px; color: var(--ink-3); }
.blast-chip-critical { border-color: var(--vermilion-tint); }
.blast-chip-high { border-color: var(--vermilion-tint); }

/* Metadata */
.detail-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  margin: 20px 0 0;
  border-top: 1px solid var(--rule);
}

.detail-item {
  display: grid;
  grid-template-columns: 120px minmax(0, 1fr);
  gap: 12px;
  padding: 9px 0;
  border-bottom: 1px solid var(--rule);
  align-items: baseline;
}
.detail-item:nth-child(odd) { padding-right: 24px; border-right: 1px solid var(--rule); }
.detail-item:nth-child(even) { padding-left: 24px; }

.detail-item dt {
  font-family: var(--font-sans);
  font-size: 14px;
  letter-spacing: 0;
  text-transform: none;
  color: var(--ink-3);
}

.detail-item dd {
  margin: 0;
  font-size: 13px;
  line-height: 1.45;
  color: var(--ink);
  overflow-wrap: anywhere;
}

.detail-link { color: var(--ink); text-decoration: none; border-bottom: 1px solid var(--rule); }
.detail-link:hover { border-color: var(--ink); }

.detail-overdue { color: var(--vermilion-ink); }
.overdue-pill {
  display: inline-block;
  margin-left: 6px;
  padding: 1px 5px;
  border: 1px solid var(--vermilion);
  font-family: var(--font-sans);
  font-size: 8px;
  letter-spacing: 0;
  text-transform: none;
  color: var(--vermilion-ink);
}

/* Sections */
.detail-section {
  margin-top: 22px;
  border-top: 1px solid var(--ink);
  padding-top: 12px;
}

.detail-section-title {
  margin: 0 0 10px;
  font-family: var(--font-sans);
  font-size: 14px;
  font-weight: 400;
  letter-spacing: 0;
  text-transform: none;
  color: var(--ink-3);
}

.detail-description {
  margin: 0;
  max-width: 62ch;
  font-size: var(--t-body, 15px);
  line-height: 1.55;
  color: var(--ink-2);
}

.control-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.control-chip {
  border: 1px solid var(--rule);
  padding: 3px 8px;
  font-family: var(--font-sans);
  font-size: 14px;
  letter-spacing: 0;
  color: var(--ink-2);
}

.suggest-why-groups { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 20px; }
.suggest-why-group { min-width: 0; }
.suggest-why-title {
  font-family: var(--font-sans);
  font-size: 14px;
  letter-spacing: 0;
  text-transform: none;
  color: var(--ink-3);
  margin-bottom: 4px;
}
.suggest-why-list { list-style: none; margin: 0; padding: 0; }
.suggest-why-list li {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding: 5px 0;
  border-bottom: 1px solid var(--rule);
  font-size: 14px;
  color: var(--ink-2);
}
.suggest-why-list li:last-child { border-bottom: 0; }
.suggest-why-list strong { font-family: var(--font-sans); font-size: 14px; font-weight: 400; color: var(--ink-3); }
.suggestion-stale-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 8px 0 0;
  font-size: 14px;
  color: var(--ink-3);
}

/* History */
.history-timeline { list-style: none; margin: 0; padding: 0 0 0 14px; border-left: 1px solid var(--rule); }
.history-item { position: relative; padding: 0 0 12px 14px; }
.history-item:last-child { padding-bottom: 0; }
.history-dot {
  position: absolute;
  left: -19px;
  top: 4px;
  width: 9px;
  height: 9px;
  background: var(--paper-raised);
  border: 1px solid var(--violet-ink);
}
.history-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 12px;
  font-family: var(--font-sans);
  font-size: 14px;
  color: var(--ink-3);
}
.history-by { color: var(--ink-3); }
.history-snapshot { list-style: none; margin: 5px 0 0; padding: 0; display: grid; gap: 3px; }
.history-snapshot li { display: flex; gap: 8px; font-size: 14px; color: var(--ink-2); }
.snapshot-key {
  min-width: 96px;
  font-family: var(--font-sans);
  font-size: 14px;
  letter-spacing: 0;
  text-transform: none;
  color: var(--ink-3);
  padding-top: 2px;
}
.snapshot-value { color: var(--ink); }

.detail-history-status { font-size: 13px; color: var(--ink-3); }
.detail-history-error { color: var(--vermilion-ink); }

/* Reassessment */
.reassess-panel {
  margin-top: 22px;
  border: 1px solid var(--ink);
  background: var(--paper);
  padding: 16px;
}

.reassess-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.reassess-title {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  font-family: var(--font-sans);
  font-size: 14px;
  letter-spacing: 0;
  text-transform: none;
  color: var(--ink);
}
.reassess-title i { font-size: 14px; color: var(--violet-ink); }

.reassess-close {
  appearance: none;
  border: 1px solid var(--rule);
  background: transparent;
  width: 26px;
  height: 26px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--ink-2);
  cursor: pointer;
}
.reassess-close:hover { border-color: var(--ink); color: var(--ink); }

.reassess-lines {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--rule);
}

.reassess-line {
  font-family: var(--font-sans);
  font-size: 14px;
  color: var(--ink-2);
}
.reassess-line-suggested { color: var(--ink); display: inline-flex; align-items: center; gap: 5px; flex-wrap: wrap; }
.reassess-arrow { font-size: 14px; color: var(--ink-3); }

.delta-badge {
  border: 1px solid var(--rule);
  padding: 1px 4px;
  font-size: 14px;
  line-height: 1.3;
  color: var(--ink-2);
}
.delta-up { border-color: var(--vermilion-tint); color: var(--vermilion-ink); }
.delta-down { border-color: var(--violet-200); color: var(--violet-ink); }

.reassess-nochange { font-size: 14px; color: var(--ink-3); margin: 10px 0; }
.reassess-factors { margin-top: 12px; }
.reassess-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 14px; }
.reassess-error, .reassess-apply-error {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  color: var(--vermilion-ink);
}
.reassess-error :deep(.p-button), .reassess-actions :deep(.p-button) {
  border-radius: 0 !important;
  box-shadow: none !important;
  min-height: 34px !important;
  font-size: 14px !important;
  padding: 0 12px !important;
}
.reassess-actions :deep(.rr-btn-primary) {
  background: var(--violet-500) !important;
  border: 1px solid var(--violet-500) !important;
  color: #fff !important;
}
.reassess-actions :deep(.rr-btn-text) {
  background: transparent !important;
  border: 1px solid var(--ink) !important;
  color: var(--ink) !important;
}

/* Footer */
.form-footer {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid var(--ink);
  flex-wrap: wrap;
}

.form-footer .mr-auto { margin-right: auto; }

.form-footer :deep(.p-button) {
  border-radius: 0 !important;
  box-shadow: none !important;
  min-height: 38px !important;
  padding: 0 14px !important;
  font-family: var(--font-sans) !important;
  font-size: 14px !important;
  font-weight: 500 !important;
  letter-spacing: 0 !important;
}
.form-footer :deep(.rr-btn-secondary) {
  background: transparent !important;
  border: 1px solid var(--ink) !important;
  color: var(--ink) !important;
}
.form-footer :deep(.rr-btn-secondary:hover) { background: var(--ink) !important; color: var(--paper) !important; }
.form-footer :deep(.rr-btn-primary) {
  background: var(--violet-500) !important;
  border: 1px solid var(--violet-500) !important;
  color: #fff !important;
}
.form-footer :deep(.rr-btn-primary:hover) { background: var(--ink) !important; border-color: var(--ink) !important; }
.form-footer :deep(.rr-btn-pill-outline) {
  background: transparent !important;
  border: 1px solid var(--rule) !important;
  color: var(--ink) !important;
}
.form-footer :deep(.rr-btn-pill-outline:hover) { border-color: var(--ink) !important; }
.form-footer :deep(.rr-btn-danger-text) {
  background: transparent !important;
  border: 0 !important;
  color: var(--vermilion-ink) !important;
  padding-left: 0 !important;
}
.form-footer :deep(.rr-btn-danger-text:hover) { color: var(--vermilion) !important; }

@media (max-width: 640px) {
  .detail-scores { grid-template-columns: 1fr 1fr; }
  .detail-score-card { border-bottom: 1px solid var(--rule); }
  .detail-score-card:nth-child(2) { border-right: 0; }
  .detail-score-card:nth-child(3) { border-bottom: 0; }
  .detail-score-band { grid-column: 1 / -1; padding-left: 0 !important; }
  .detail-grid { grid-template-columns: 1fr; }
  .detail-item:nth-child(odd) { padding-right: 0; border-right: 0; }
  .detail-item:nth-child(even) { padding-left: 0; }
  .detail-item { grid-template-columns: 104px minmax(0, 1fr); }
}

.detail-scores {
  border: 1px solid var(--rule);
  border-radius: var(--radius-element);
  background: var(--color-background-sunken);
  margin-bottom: 8px;
}
.detail-score-card { padding: 12px; }
.detail-score-card:nth-child(2) { padding-left: 12px; }
.score-band-label { font-size: 14px; font-weight: 600; }
.detail-expand { border-top: 1px solid var(--rule); padding: 4px 0; }
.detail-expand summary { cursor: pointer; padding: 7px 0; font-weight: 600; color: var(--ink); }
.detail-expand .detail-grid { padding-top: 12px; margin-bottom: 12px; }
.detail-body .detail-grid { row-gap: 12px; }
.form-footer { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 7px; padding: 0; border: 0; }
.form-footer :deep(.p-button) { margin: 0; }
.detail-delete { margin-right: auto !important; }
</style>
