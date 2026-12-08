<template>
  <header class="asset-masthead">
    <div class="asset-masthead-bar">
      <Button
        :label="t('common.actions.back')"
        icon="pi pi-arrow-left"
        class="p-button-text cohere-back-action"
        @click="$emit('back')"
      />
      <div class="asset-masthead-actions">
        <Button
          v-if="canWrite('assets')"
          :label="t('common.actions.edit')"
          icon="pi pi-pencil"
          class="cohere-btn-ink"
          @click="$emit('edit')"
        />
        <Button
          :label="t('common.actions.print')"
          icon="pi pi-print"
          class="p-button-text cohere-btn-text-action"
          @click="$emit('print')"
        />
        <Button
          v-if="hasFloorplan && canWrite('assets')"
          :label="t('assets.strings.floorplan')"
          icon="pi pi-map"
          class="cohere-btn-outline"
          @click="showPositioningDialog = true"
        />
      </div>
    </div>

    <div class="asset-masthead-spread">
      <div class="asset-masthead-identity">
        <h1 class="asset-title"><i :class="['pi', getAssetIcon(asset)]" class="asset-heading-icon" aria-hidden="true"></i>{{ asset.name }}</h1>
      </div>

      <div v-if="riskScore !== null" class="risk-figure" :class="riskFigureClass" v-tooltip.top="riskTooltip">
        <span class="risk-caption">{{ t('assets.fields.riskScore') }}</span>
        <span class="risk-numeral">{{ riskScore.toFixed(2) }}</span>
        <span class="risk-level">{{ riskLevelLabel(riskScore) }}</span>
      </div>
    </div>

    <div class="asset-meta">
      <span class="meta-item">
        <span class="meta-key">{{ t('common.fields.type') }}</span>
        <span class="meta-value">{{ asset.asset_type?.name || t('common.strings.na') }}</span>
      </span>
      <span v-if="asset.serial_number" class="meta-item">
        <span class="meta-key">{{ t('assets.fields.serialNumber') }}</span>
        <span class="meta-value">{{ asset.serial_number }}</span>
      </span>
      <span v-if="asset.status?.name" class="meta-item meta-status">
        <span class="meta-dot" :style="{ background: asset.status?.color || '#93939f' }" aria-hidden="true"></span>
        <span class="meta-key">{{ t('common.fields.status') }}</span>
        <span class="meta-value">{{ asset.status.name }}</span>
      </span>
      <span v-if="purdueLevelDisplay" class="meta-item">
        <span class="meta-key">{{ t('assets.fields.purdueLevel') }}</span>
        <span class="meta-value">{{ purdueLevelDisplay }}</span>
      </span>
      <span class="meta-item">
        <span class="meta-key">{{ t('assets.fields.site') }}</span>
        <span class="meta-value">{{ asset.site?.name || t('common.strings.na') }}</span>
      </span>
      <span v-if="asset.area_name" class="meta-item">
        <span class="meta-key">{{ t('assets.fields.area') }}</span>
        <span class="meta-value">{{ asset.area_name }}</span>
      </span>
      <CriticalityBadge
        v-if="asset.business_criticality"
        :value="asset.business_criticality"
        :showText="true"
        class="meta-criticality"
      />
    </div>
  </header>

  <!-- Floorplan Positioning Dialog -->
  <FloorplanPositioningDialog
    v-model:visible="showPositioningDialog"
    :assetId="asset.id"
    :locationId="asset.location?.id || null"
    @position-saved="onAssetPositionSaved"
  />
</template>

<script setup>
import { getAssetIcon } from '@/utils/assetIcons'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import Button from 'primevue/button'
import CriticalityBadge from '../../common/CriticalityBadge.vue'
import FloorplanPositioningDialog from './widgets/FloorplanPositioningDialog.vue'
import { useRiskLabels, getRiskLevel } from '@/composables/useRiskLabels'

const props = defineProps({
  asset: { type: Object, required: true },
  riskBreakdown: { type: Object, default: null },
  totalRiskScore: { type: Number, default: null },
  canWrite: { type: Function, required: true }
})

const { t } = useI18n()
const { riskLevelLabel } = useRiskLabels()
const emit = defineEmits(['back', 'edit', 'print', 'position-saved'])

// State
const showPositioningDialog = ref(false)

// Purdue level dall'asset_type (esplicito in testata)
const purdueLevelDisplay = computed(() => {
  const level = props.asset?.asset_type?.purdue_level
  if (level === null || level === undefined) return null
  const key = level === 1.5 ? 'level1_5' : `level${level}`
  return t('assettypes.' + key)
})

// Computed properties
const hasFloorplan = computed(() => !!(props.asset?.location?.floorplan?.id))

// Risk score — normalised so the masthead can render one figure
const riskScore = computed(() => {
  if (props.totalRiskScore !== null && props.totalRiskScore !== undefined) {
    return props.totalRiskScore
  }
  const finalScore = props.riskBreakdown?.final_score
  if (finalScore !== null && finalScore !== undefined) {
    return Number(finalScore)
  }
  return null
})

const riskFigureClass = computed(() => {
  const level = getRiskLevel(riskScore.value)
  if (level === 'high') return 'is-high'
  if (level === 'medium') return 'is-medium'
  return 'is-low'
})

const riskTooltip = computed(() => {
  const score = riskScore.value
  if (score === null) return ''
  const finalScore = props.riskBreakdown?.final_score
  if (props.riskBreakdown && finalScore !== score) {
    const base = finalScore?.toFixed(2) || '0.00'
    const dep = (score - (finalScore || 0)).toFixed(2)
    return `${t('assets.riskBreakdown.baseRiskScore')}: ${base} + ${t('assets.riskBreakdown.riskFromDependencies')}: ${dep}`
  }
  return ''
})

// Methods
function onAssetPositionSaved({ id, map_x, map_y }) {
  // Emetti un evento per aggiornare l'asset nel componente padre
  emit('position-saved', { id, map_x, map_y })
}
</script>

<style scoped>
.asset-heading-icon { margin-right: 10px; font-size: 0.65em; color: var(--ink-3); }
/* Layout only — the Wave D visual language lives in
   src/assets/css/asset-detail-cohere.css (prefix .cohere-asset-detail). */
</style>
