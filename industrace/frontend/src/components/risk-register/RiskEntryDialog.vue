<template>
  <Dialog
    :visible="visible"
    @update:visible="onVisibleChange"
    modal
    :header="t(isEdit ? 'riskRegister.form.editTitle' : 'riskRegister.form.newTitle')"
    :closable="!saving"
    :close-on-escape="!saving"
    style="width: min(760px, 96vw)"
    class="risk-entry-dialog"
  >
    <form id="risk-entry-form" class="risk-form" @submit.prevent="submit">
      <!-- Asset + Suggest -->
      <div class="form-row form-row-split">
        <div class="form-field form-field-grow">
          <label for="rr-entry-asset">{{ t('riskRegister.form.asset') }} *</label>
          <Dropdown
            input-id="rr-entry-asset"
            v-model="form.asset_id"
            :options="assetOptions"
            optionLabel="label"
            optionValue="id"
            filter
            showClear
            :placeholder="t('riskRegister.form.selectAsset')"
            :emptyMessage="assetsLoading ? t('common.messages.loading') : t('common.messages.noData')"
            class="w-full"
            :class="{ 'p-invalid': errors.asset_id }"
          >
            <template #option="{ option }">
              <div class="asset-option">
                <span>{{ option.label }}</span>
                <small v-if="option.asset_type" class="asset-option-type">{{ option.asset_type }}</small>
              </div>
            </template>
          </Dropdown>
          <small v-if="errors.asset_id" class="p-error">{{ errors.asset_id }}</small>
        </div>
        <div class="form-field form-field-suggest">
          <Button
            type="button"
            :label="t('riskRegister.form.suggest')"
            icon="pi pi-calculator"
            class="p-button-outlined"
            :disabled="!form.asset_id || suggestLoading"
            :loading="suggestLoading"
            v-tooltip.top="form.asset_id ? t('riskRegister.form.suggest') : t('riskRegister.form.suggestHintSelectAsset')"
            @click="runSuggest"
          />
        </div>
      </div>

      <!-- Title -->
      <div class="form-field">
        <label for="rr-title">{{ t('riskRegister.form.title') }} *</label>
        <InputText
          id="rr-title"
          v-model="form.title"
          :placeholder="t('riskRegister.form.titlePlaceholder')"
          class="w-full"
          :class="{ 'p-invalid': errors.title }"
          maxlength="255"
        />
        <small v-if="errors.title" class="p-error">{{ errors.title }}</small>
      </div>

      <!-- Description -->
      <div class="form-field">
        <label for="rr-description">{{ t('riskRegister.form.description') }}</label>
        <Textarea
          id="rr-description"
          v-model="form.description"
          :placeholder="t('riskRegister.form.descriptionPlaceholder')"
          rows="2"
          autoResize
          class="w-full"
        />
      </div>

      <!-- Category + treatment + status -->
      <div class="form-row">
        <div class="form-field">
          <label for="rr-category">{{ t('riskRegister.form.category') }} *</label>
          <Dropdown
            input-id="rr-category"
            v-model="form.category"
            :options="categoryOptions"
            optionLabel="label"
            optionValue="value"
            :placeholder="t('riskRegister.form.category')"
            class="w-full"
            :class="{ 'p-invalid': errors.category }"
          />
          <small v-if="errors.category" class="p-error">{{ errors.category }}</small>
        </div>
        <div class="form-field">
          <label for="rr-treatment">{{ t('riskRegister.form.treatment') }}</label>
          <Dropdown
            input-id="rr-treatment"
            v-model="form.treatment"
            :options="treatmentOptions"
            optionLabel="label"
            optionValue="value"
            showClear
            class="w-full"
          />
        </div>
        <div class="form-field">
          <label for="rr-status">{{ t('riskRegister.form.status') }}</label>
          <Dropdown
            input-id="rr-status"
            v-model="form.status"
            :options="statusOptions"
            optionLabel="label"
            optionValue="value"
            class="w-full"
          />
        </div>
      </div>

      <!-- Inherent L/I -->
      <fieldset class="scale-fieldset">
        <legend>{{ t('riskRegister.detail.inherent') }}</legend>
        <div class="scale-header">
          <span class="scale-score" :class="scoreBandClass(inherentScore)">
            {{ t('riskRegister.form.inherentScore') }}: {{ inherentScore }}
          </span>
        </div>
        <div class="form-row">
          <div class="form-field">
            <label for="rr-likelihood">{{ t('riskRegister.form.likelihood') }} (1–5)</label>
            <InputNumber
              input-id="rr-likelihood"
              v-model="form.likelihood"
              :min="1"
              :max="5"
              :step="1"
              :useGrouping="false"
              showButtons
              buttonLayout="horizontal"
              incrementButtonIcon="pi pi-plus"
              decrementButtonIcon="pi pi-minus"
              class="w-full"
              :class="{ 'p-invalid': errors.scale }"
            />
            <small class="scale-hint">{{ likelihoodHint }}</small>
          </div>
          <div class="form-field">
            <label for="rr-impact">{{ t('riskRegister.form.impact') }} (1–5)</label>
            <InputNumber
              input-id="rr-impact"
              v-model="form.impact"
              :min="1"
              :max="5"
              :step="1"
              :useGrouping="false"
              showButtons
              buttonLayout="horizontal"
              incrementButtonIcon="pi pi-plus"
              decrementButtonIcon="pi pi-minus"
              class="w-full"
              :class="{ 'p-invalid': errors.scale }"
            />
            <small class="scale-hint">{{ impactHint }}</small>
          </div>
        </div>
        <small v-if="errors.scale" class="p-error">{{ errors.scale }}</small>

        <!-- Why block -->
        <p v-if="hasSuggestion" class="suggest-applied" role="status">{{ t('riskRegister.form.suggestApplied') }}</p>
        <details v-if="hasSuggestion" class="suggest-why">
          <summary>{{ t('riskRegister.form.suggestWhy') }}</summary>
          <div class="suggest-why-groups">
            <div v-if="suggestionEntries(lastSuggestion?.l_inputs).length" class="suggest-why-group">
              <div class="suggest-why-title">{{ t('riskRegister.form.whyLikelihood') }}</div>
              <ul class="suggest-why-list">
                <li v-for="item in suggestionEntries(lastSuggestion?.l_inputs)" :key="`l-${item.key}`">
                  <span class="why-factor">{{ item.label }}</span>
                  <span class="why-value" :class="{ positive: item.numeric > 0, negative: item.numeric < 0 }">{{ item.display }}</span>
                </li>
              </ul>
            </div>
            <div v-if="suggestionEntries(lastSuggestion?.i_inputs).length" class="suggest-why-group">
              <div class="suggest-why-title">{{ t('riskRegister.form.whyImpact') }}</div>
              <ul class="suggest-why-list">
                <li v-for="item in suggestionEntries(lastSuggestion?.i_inputs)" :key="`i-${item.key}`">
                  <span class="why-factor">{{ item.label }}</span>
                  <span class="why-value" :class="{ positive: item.numeric > 0, negative: item.numeric < 0 }">{{ item.display }}</span>
                </li>
              </ul>
            </div>
          </div>
        </details>
      </fieldset>

      <!-- Due date + owner -->
      <div class="form-row">
        <div class="form-field">
          <label for="rr-due-date">{{ t('riskRegister.form.dueDate') }}</label>
          <Calendar
            input-id="rr-due-date"
            v-model="form.due_date"
            dateFormat="yy-mm-dd"
            :showIcon="true"
            showButtonBar
            class="w-full"
          />
        </div>
        <div class="form-field">
          <label for="rr-owner">{{ t('riskRegister.form.owner') }}</label>
          <Dropdown
            input-id="rr-owner"
            v-model="form.owner_id"
            :options="userOptions"
            optionLabel="label"
            optionValue="id"
            :placeholder="t('riskRegister.form.ownerPlaceholder')"
            showClear
            filter
            class="w-full"
          />
          <small class="field-note">{{ t('riskRegister.form.ownerNote') }}</small>
        </div>
      </div>

      <details class="entry-extra">
        <summary>{{ t('riskRegister.workspace.controlsAndResidual') }}</summary>
        <!-- Existing controls -->
        <div class="form-field">
          <label for="rr-controls">{{ t('riskRegister.form.existingControls') }}</label>
          <Chips
            input-id="rr-controls"
            v-model="form.existing_controls"
            :placeholder="t('riskRegister.form.existingControlsPlaceholder')"
            class="w-full"
            separator=","
          />
        </div>

        <!-- Residual L/I -->
        <fieldset class="scale-fieldset">
          <legend>{{ t('riskRegister.detail.residual') }}</legend>
          <div class="scale-header">
            <div class="scale-header-actions">
              <span class="scale-score" :class="scoreBandClass(residualScore)">
                {{ t('riskRegister.form.residualScore') }}: {{ residualScore }}
              </span>
              <Button
                type="button"
                :label="t('riskRegister.form.copyFromInherent')"
                icon="pi pi-copy"
                class="rr-btn-text p-button-sm"
                @click="copyInherentToResidual"
              />
            </div>
          </div>
          <div class="form-row">
            <div class="form-field">
              <label for="rr-res-likelihood">{{ t('riskRegister.form.residualLikelihood') }} (1–5)</label>
              <InputNumber
                input-id="rr-res-likelihood"
                v-model="form.residual_likelihood"
                :min="1"
                :max="5"
                :step="1"
                :useGrouping="false"
                showButtons
                buttonLayout="horizontal"
                incrementButtonIcon="pi pi-plus"
                decrementButtonIcon="pi pi-minus"
                class="w-full"
                @update:modelValue="residualTouched = true"
              />
            </div>
            <div class="form-field">
              <label for="rr-res-impact">{{ t('riskRegister.form.residualImpact') }} (1–5)</label>
              <InputNumber
                input-id="rr-res-impact"
                v-model="form.residual_impact"
                :min="1"
                :max="5"
                :step="1"
                :useGrouping="false"
                showButtons
                buttonLayout="horizontal"
                incrementButtonIcon="pi pi-plus"
                decrementButtonIcon="pi pi-minus"
                class="w-full"
                @update:modelValue="residualTouched = true"
              />
            </div>
          </div>
        </fieldset>
      </details>
    </form>
    <template #footer>
      <div class="form-footer">
        <Button
          type="button"
          :label="t('common.actions.cancel')"
          class="p-button-outlined"
          :disabled="saving"
          @click="onCancel"
        />
        <Button
          type="submit"
          form="risk-entry-form"
          :label="t('riskRegister.form.save')"
          icon="pi pi-check"
          :loading="saving"
        />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { useToast } from 'primevue/usetoast'
import Dialog from 'primevue/dialog'
import Button from 'primevue/button'
import Dropdown from 'primevue/dropdown'
import InputText from 'primevue/inputtext'
import InputNumber from 'primevue/inputnumber'
import Textarea from 'primevue/textarea'
import Calendar from 'primevue/calendar'
import Chips from 'primevue/chips'
import api from '@/api/api'

const props = defineProps({
  visible: { type: Boolean, required: true },
  // Existing entry when editing, null when creating
  entry: { type: Object, default: null },
  // Pre-fill from the “Suggest for asset” flow: { asset_id, likelihood, impact, l_inputs, i_inputs }
  prefill: { type: Object, default: null }
})

const emit = defineEmits(['update:visible', 'saved'])

const { t } = useI18n()
const toast = useToast()

const isEdit = computed(() => !!props.entry?.id)

const emptyForm = () => ({
  asset_id: null,
  threat_id: null,
  title: '',
  description: '',
  category: null,
  likelihood: 3,
  impact: 3,
  existing_controls: [],
  residual_likelihood: 3,
  residual_impact: 3,
  treatment: null,
  status: 'open',
  due_date: null, // Date | null (Calendar v-model)
  owner_id: null
})

const form = ref(emptyForm())
const errors = ref({})
const saving = ref(false)
const suggestLoading = ref(false)
const residualTouched = ref(false)
const lastSuggestion = ref(null) // { l_inputs, i_inputs }
const assetsLoading = ref(false)
const assetOptions = ref([])
const userOptions = ref([])

const inherentScore = computed(() => (Number(form.value.likelihood) || 0) * (Number(form.value.impact) || 0))
const residualScore = computed(() => (Number(form.value.residual_likelihood) || 0) * (Number(form.value.residual_impact) || 0))
const scaleLabel = (prefix, value) => {
  const n = Number(value)
  return Number.isInteger(n) && n >= 1 && n <= 5 ? t(`riskRegister.${prefix}.${n}`) : '—'
}
const likelihoodHint = computed(() => scaleLabel('likelihoodLabels', form.value.likelihood))
const impactHint = computed(() => scaleLabel('impactLabels', form.value.impact))
const hasSuggestion = computed(() => !!lastSuggestion.value)

const categoryOptions = ['unauth_access', 'malware', 'firmware', 'network', 'insider', 'supply_chain', 'hw_failure', 'other']
  .map(value => ({ value, label: t(`riskRegister.category.${value}`) }))
const treatmentOptions = ['mitigate', 'accept', 'transfer', 'avoid']
  .map(value => ({ value, label: t(`riskRegister.treatment.${value}`) }))
const statusOptions = ['open', 'in_progress', 'mitigated', 'accepted', 'closed']
  .map(value => ({ value, label: t(`riskRegister.status.${value}`) }))

function parseDate(value) {
  if (!value) return null
  const raw = String(value).slice(0, 10)
  const [y, m, d] = raw.split('-').map(Number)
  if (!y || !m || !d) return null
  return new Date(y, m - 1, d)
}

function toIsoDate(date) {
  if (!(date instanceof Date) || isNaN(date)) return null
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

function intOrNull(value, fallback = null) {
  const n = Number(value)
  return Number.isFinite(n) ? Math.round(n) : fallback
}

function scoreBandClass(score) {
  if (score >= 15) return 'band-critical'
  if (score >= 10) return 'band-high'
  if (score >= 5) return 'band-medium'
  return 'band-low'
}

function resetForm() {
  const entry = props.entry
  errors.value = {}
  lastSuggestion.value = null
  residualTouched.value = !!(entry?.residual_likelihood || entry?.residual_impact)

  if (entry) {
    form.value = {
      asset_id: entry.asset_id ?? entry.asset?.id ?? null,
      threat_id: entry.threat_id ?? null,
      title: entry.title ?? '',
      description: entry.description ?? '',
      category: entry.category ?? null,
      likelihood: intOrNull(entry.likelihood, 3),
      impact: intOrNull(entry.impact, 3),
      existing_controls: Array.isArray(entry.existing_controls) ? [...entry.existing_controls] : [],
      residual_likelihood: intOrNull(entry.residual_likelihood ?? entry.likelihood, 3),
      residual_impact: intOrNull(entry.residual_impact ?? entry.impact, 3),
      treatment: entry.treatment ?? null,
      status: entry.status ?? 'open',
      due_date: parseDate(entry.due_date),
      owner_id: entry.owner_id ?? null
    }
    if (entry.l_inputs || entry.i_inputs) {
      lastSuggestion.value = { l_inputs: entry.l_inputs || null, i_inputs: entry.i_inputs || null }
    }
  } else {
    form.value = emptyForm()
    if (props.prefill) {
      form.value.asset_id = props.prefill.asset_id ?? null
      form.value.threat_id = props.prefill.threat_id ?? null
      form.value.likelihood = intOrNull(props.prefill.likelihood, 3)
      form.value.impact = intOrNull(props.prefill.impact, 3)
      form.value.residual_likelihood = form.value.likelihood
      form.value.residual_impact = form.value.impact
      if (props.prefill.l_inputs || props.prefill.i_inputs) {
        lastSuggestion.value = { l_inputs: props.prefill.l_inputs || null, i_inputs: props.prefill.i_inputs || null }
      }
    }
  }
}

watch(() => props.visible, (visible) => {
  if (visible) resetForm()
})

// Residual mirrors inherent until the user overrides it manually
watch([() => form.value.likelihood, () => form.value.impact], ([l, i]) => {
  if (!residualTouched.value) {
    form.value.residual_likelihood = intOrNull(l, 3)
    form.value.residual_impact = intOrNull(i, 3)
  }
})

async function fetchAssets() {
  assetsLoading.value = true
  try {
    const res = await api.getAssets({ limit: 200 })
    const raw = res?.data?.data ?? res?.data ?? []
    const list = Array.isArray(raw) ? raw : []
    assetOptions.value = list
      .filter(a => a && a.id)
      .map(a => ({
        id: a.id,
        label: a.name || a.id,
        asset_type: a.asset_type?.name || a.asset_type || a.type || null
      }))
    // Ensure the asset currently referenced by an edit entry stays selectable
    if (props.entry && form.value.asset_id && !assetOptions.value.some(o => o.id === form.value.asset_id)) {
      const embedded = props.entry.asset
      assetOptions.value = [
        ...assetOptions.value,
        { id: form.value.asset_id, label: embedded?.name || form.value.asset_id, asset_type: embedded?.asset_type?.name || embedded?.asset_type || null }
      ]
    }
  } catch (error) {
    console.error('Error fetching assets for risk register form:', error)
    assetOptions.value = []
  } finally {
    assetsLoading.value = false
  }
}

async function fetchUsers() {
  try {
    const res = await api.getUsers()
    const raw = res?.data?.data ?? res?.data ?? []
    const list = Array.isArray(raw) ? raw : []
    userOptions.value = list
      .filter(u => u && u.id)
      .map(u => ({
        id: u.id,
        label: u.full_name || u.name || u.username || u.email || String(u.id)
      }))
  } catch (error) {
    console.error('Error fetching users for risk register form:', error)
    userOptions.value = []
  }
}

onMounted(() => {
  fetchAssets()
  fetchUsers()
})

function copyInherentToResidual() {
  form.value.residual_likelihood = intOrNull(form.value.likelihood, 3)
  form.value.residual_impact = intOrNull(form.value.impact, 3)
  residualTouched.value = true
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
    return {
      key,
      label: humanizeKey(key),
      numeric: Number.isFinite(numeric) ? numeric : 0,
      display
    }
  }).sort((a, b) => Math.abs(b.numeric) - Math.abs(a.numeric))
}

function humanizeKey(key) {
  const words = String(key).replace(/[_-]+/g, ' ').trim()
  return words.charAt(0).toUpperCase() + words.slice(1)
}

async function runSuggest() {
  if (!form.value.asset_id) return
  suggestLoading.value = true
  try {
    const payload = { asset_id: form.value.asset_id }
    if (form.value.threat_id) payload.threat_id = form.value.threat_id
    const res = await api.riskRegisterSuggest(payload)
    const data = res?.data ?? {}
    const likelihood = intOrNull(data.likelihood, null)
    const impact = intOrNull(data.impact, null)
    if (likelihood && likelihood >= 1 && likelihood <= 5) form.value.likelihood = likelihood
    if (impact && impact >= 1 && impact <= 5) form.value.impact = impact
    lastSuggestion.value = { l_inputs: data.l_inputs ?? null, i_inputs: data.i_inputs ?? null }
  } catch (error) {
    console.error('Error suggesting risk scores:', error)
    toast.add({ severity: 'error', summary: t('common.messages.error'), detail: t('riskRegister.toasts.suggestError'), life: 4000 })
  } finally {
    suggestLoading.value = false
  }
}

function validate() {
  const next = {}
  if (!form.value.asset_id) next.asset_id = t('riskRegister.form.validation.assetRequired')
  if (!form.value.title || !form.value.title.trim()) next.title = t('riskRegister.form.validation.titleRequired')
  if (!form.value.category) next.category = t('riskRegister.form.validation.categoryRequired')
  const l = Number(form.value.likelihood)
  const i = Number(form.value.impact)
  if (!Number.isInteger(l) || !Number.isInteger(i) || l < 1 || l > 5 || i < 1 || i > 5) {
    next.scale = t('riskRegister.form.validation.scaleRange')
  }
  errors.value = next
  return Object.keys(next).length === 0
}

async function submit() {
  if (saving.value) return
  if (!validate()) return
  saving.value = true
  try {
    const payload = {
      asset_id: form.value.asset_id,
      title: form.value.title.trim(),
      description: form.value.description?.trim() || null,
      category: form.value.category,
      likelihood: intOrNull(form.value.likelihood, undefined),
      impact: intOrNull(form.value.impact, undefined),
      existing_controls: Array.isArray(form.value.existing_controls) ? form.value.existing_controls : [],
      residual_likelihood: intOrNull(form.value.residual_likelihood, null),
      residual_impact: intOrNull(form.value.residual_impact, null),
      treatment: form.value.treatment || undefined,
      status: form.value.status || undefined,
      due_date: toIsoDate(form.value.due_date),
      owner_id: form.value.owner_id || null
    }
    // Preserve threat_id on edit; it is not editable in this form
    if (form.value.threat_id) payload.threat_id = form.value.threat_id

    let res
    if (isEdit.value) {
      res = await api.riskRegisterUpdate(props.entry.id, payload)
    } else {
      res = await api.riskRegisterCreate(payload)
    }
    emit('saved', res?.data ?? null)
  } catch (error) {
    console.error('Error saving risk entry:', error)
    toast.add({
      severity: 'error',
      summary: t('common.messages.error'),
      detail: error?.response?.data?.detail || t('riskRegister.toasts.saveError'),
      life: 4000
    })
  } finally {
    saving.value = false
  }
}

function onCancel() {
  emit('update:visible', false)
}

function onVisibleChange(value) {
  emit('update:visible', value)
}
</script>

<style scoped>
.risk-form { display: grid; gap: 16px; color: var(--ink); }
.form-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 160px), 1fr)); gap: 12px; }
.form-row-split { grid-template-columns: minmax(0, 1fr) auto; align-items: end; }
.form-field { display: grid; align-content: start; gap: 5px; min-width: 0; }
.form-field-suggest { align-self: start; margin-top: 27px; }
.form-field label { color: var(--ink); font-weight: 600; font-size: 15px; }
.form-field :deep(.p-inputnumber), .form-field :deep(.p-inputnumber input),
.form-field :deep(.p-chips-multiple-container) { width: 100%; min-width: 0; }
.form-field :deep(.p-error) { color: var(--color-text-red); }
.asset-option { display: flex; align-items: center; justify-content: space-between; gap: 10px; white-space: normal; }
.asset-option-type, .scale-hint, .field-note, .suggest-applied { color: var(--ink-3); font-size: 14px; }
.scale-fieldset { min-inline-size: 0; margin: 0; padding: 12px; border: 1px solid var(--rule); border-radius: var(--radius-element); background: var(--color-background-sunken); }
.scale-fieldset legend { padding: 0 5px; font-size: 16px; font-weight: 600; }
.scale-header { display: flex; margin-bottom: 8px; }
.scale-header-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.scale-header-actions :deep(.p-button) { padding-left: 8px !important; }
.scale-score { display: inline-block; border-radius: var(--radius-sm); padding: 3px 7px; font-size: 14px; font-weight: 600; }
.scale-score.band-critical { background: var(--color-background-red); color: var(--color-text-red); }
.scale-score.band-high { background: var(--color-background-orange); color: var(--color-text-orange); }
.scale-score.band-medium { background: var(--color-background-yellow); color: var(--color-text-yellow); }
.scale-score.band-low { background: var(--color-background-green); color: var(--color-text-green); }
.entry-extra { border-top: 1px solid var(--rule); padding-top: 8px; }
.entry-extra summary, .suggest-why summary { cursor: pointer; padding: 7px 0; font-weight: 600; }
.entry-extra .form-field { margin: 8px 0; }
.suggest-applied { margin: 8px 0 0; }
.suggest-why-groups { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 195px), 1fr)); gap: 10px; }
.suggest-why-title { font-weight: 600; }
.suggest-why-list { list-style: none; padding: 0; margin: 4px 0 0; }
.suggest-why-list li { display: flex; justify-content: space-between; gap: 10px; padding: 3px 0; border-bottom: 1px solid var(--rule); font-size: 14px; }
.form-footer { display: flex; justify-content: flex-end; gap: 8px; flex-wrap: wrap; }
.form-footer :deep(.p-button) { margin: 0; }

@media (max-width: 530px) {
  .form-row-split { grid-template-columns: 1fr; }
  .form-field-suggest { margin: 0; justify-self: start; }
}
</style>
