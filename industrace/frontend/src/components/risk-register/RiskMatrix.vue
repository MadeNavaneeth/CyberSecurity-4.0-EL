<template>
  <div class="risk-matrix">
    <div class="matrix-frame">
      <span class="impact-axis">{{ t('riskRegister.matrix.impact') }}</span>
      <div class="matrix-grid" role="group" :aria-label="gridAriaLabel">
        <template v-for="impact in impactRows" :key="'row-' + impact">
          <div class="matrix-impact">
            <span class="matrix-axis-word">{{ t('riskRegister.impactLabels.' + impact) }}</span>
            <strong>{{ impact }}</strong>
          </div>
          <component
            :is="mode === 'inherent' ? 'button' : 'span'"
            v-for="likelihood in likelihoodCols"
            :key="impact + '-' + likelihood"
            :type="mode === 'inherent' ? 'button' : undefined"
            :role="mode === 'residual' ? 'img' : undefined"
            class="matrix-cell"
            :class="[bandClass(likelihood * impact), { 'matrix-selected': mode === 'inherent' && isSelected(likelihood, impact) }]"
            :aria-label="cellAriaLabel(likelihood, impact)"
            :aria-pressed="mode === 'inherent' ? isSelected(likelihood, impact) : undefined"
            :title="cellAriaLabel(likelihood, impact)"
            @click="onSelect(likelihood, impact)"
          >
            <span aria-hidden="true">{{ cellCount(likelihood, impact) }}</span>
          </component>
        </template>
        <span></span>
        <div v-for="likelihood in likelihoodCols" :key="'column-' + likelihood" class="matrix-likelihood">
          <strong>{{ likelihood }}</strong>
          <span class="matrix-axis-word">{{ t('riskRegister.likelihoodLabels.' + likelihood) }}</span>
        </div>
      </div>
    </div>
    <div class="likelihood-axis">{{ t('riskRegister.matrix.likelihood') }}</div>
    <div class="matrix-legend">
      <span v-for="band in ['low', 'medium', 'high', 'critical']" :key="band">
        <i :class="'band-' + band" aria-hidden="true"></i>
        {{ t('riskRegister.matrix.legend' + band[0].toUpperCase() + band.slice(1)) }}
      </span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps({
  mode: {
    type: String,
    default: 'inherent',
    validator: (value) => ['inherent', 'residual'].includes(value)
  },
  // 5×5 counts indexed [likelihood - 1][impact - 1]. Defensive: any malformed
  // input degrades to an all-zero matrix instead of crashing the page.
  counts: {
    type: Array,
    default: () => []
  },
  selected: {
    type: Object,
    default: null // { likelihood, impact } | null
  }
})

const emit = defineEmits(['select'])

const { t } = useI18n()

const likelihoodCols = [1, 2, 3, 4, 5]
const impactRows = [5, 4, 3, 2, 1] // classic orientation: catastrophic on top

const normalizedCounts = computed(() => {
  const zero = Array.from({ length: 5 }, () => [0, 0, 0, 0, 0])
  if (!Array.isArray(props.counts)) return zero
  return zero.map((row, li) => {
    const src = props.counts[li]
    if (!Array.isArray(src)) return row
    return row.map((_, ii) => {
      const value = Number(src[ii])
      return Number.isFinite(value) && value > 0 ? Math.floor(value) : 0
    })
  })
})

function cellCount(likelihood, impact) {
  return normalizedCounts.value[likelihood - 1]?.[impact - 1] ?? 0
}

function bandName(score) {
  if (score >= 15) return 'critical'
  if (score >= 10) return 'high'
  if (score >= 5) return 'medium'
  return 'low'
}

function bandClass(score) {
  return `band-${bandName(score)}`
}

function isSelected(likelihood, impact) {
  return !!props.selected && props.selected.likelihood === likelihood && props.selected.impact === impact
}

const modeLabel = computed(() =>
  props.mode === 'residual'
    ? t('riskRegister.matrix.modeResidual')
    : t('riskRegister.matrix.modeInherent')
)

const gridAriaLabel = computed(() =>
  `${t('riskRegister.matrix.title')} — ${modeLabel.value}`
)

function cellAriaLabel(likelihood, impact) {
  return t(props.mode === 'inherent' ? 'riskRegister.matrix.cellAria' : 'riskRegister.workspace.matrixReadOnlyCell', {
    likelihood,
    impact,
    score: likelihood * impact,
    count: cellCount(likelihood, impact),
    likelihoodLabel: t(`riskRegister.likelihoodLabels.${likelihood}`),
    impactLabel: t(`riskRegister.impactLabels.${impact}`)
  })
}

function onSelect(likelihood, impact) {
  if (props.mode === 'inherent') emit('select', { likelihood, impact })
}
</script>

<style scoped>
.matrix-frame { display: flex; align-items: stretch; gap: 8px; }
.impact-axis { writing-mode: vertical-rl; transform: rotate(180deg); text-align: center; font-weight: 600; }
.matrix-grid { flex: 1; min-width: 0; display: grid; grid-template-columns: minmax(36px, 1fr) repeat(5, minmax(0, 1fr)); gap: 3px; }
.matrix-impact, .matrix-likelihood { display: flex; align-items: center; justify-content: flex-end; gap: 5px; padding: 4px; color: var(--ink-2); font-size: 13px; text-align: center; }
.matrix-likelihood { flex-direction: column; justify-content: flex-start; }
.matrix-cell { display: grid; place-items: center; min-height: 48px; padding: 0; border: 1px solid transparent; border-radius: var(--radius-sm); font: inherit; font-size: 19px; font-weight: 650; font-variant-numeric: tabular-nums; }
button.matrix-cell { cursor: pointer; }
button.matrix-cell:hover, .matrix-selected { border-color: currentColor; }
.matrix-cell:focus-visible { outline: 2px solid var(--ink); outline-offset: -3px; }
.band-low { background: var(--color-background-green); color: var(--color-text-green); }
.band-medium { background: var(--color-background-yellow); color: var(--color-text-yellow); }
.band-high { background: var(--color-background-orange); color: var(--color-text-orange); }
.band-critical { background: var(--color-background-red); color: var(--color-text-red); }
.likelihood-axis { margin: 6px 0 12px; text-align: center; font-weight: 600; }
.matrix-legend { display: flex; justify-content: center; flex-wrap: wrap; gap: 5px 14px; font-size: 14px; }
.matrix-legend span { display: flex; align-items: center; gap: 5px; }
.matrix-legend i { display: inline-block; width: 13px; height: 13px; border: 1px solid currentColor; border-radius: 4px; }

@media (max-width: 615px) {
  .matrix-axis-word { display: none; }
  .matrix-grid { grid-template-columns: 24px repeat(5, minmax(0, 1fr)); }
  .matrix-impact { justify-content: center; }
}
</style>
