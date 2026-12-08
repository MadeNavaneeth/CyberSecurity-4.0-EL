<!--
  AssetCommunicationGraph
  Lightweight SVG topology for asset communications. Replaces the former
  vis-network renderer (~620 kB) for this tab; Network Map keeps its own graph.
-->
<template>
  <div class="asset-comm-graph">
    <div class="graph-controls">
      <button type="button" class="graph-control" title="Zoom in" aria-label="Zoom in" @click="zoomBy(1.2)">
        <i class="pi pi-plus" aria-hidden="true"></i>
      </button>
      <button type="button" class="graph-control" title="Zoom out" aria-label="Zoom out" @click="zoomBy(1 / 1.2)">
        <i class="pi pi-minus" aria-hidden="true"></i>
      </button>
      <button type="button" class="graph-control" title="Reset view" aria-label="Reset view" @click="resetView">
        <i class="pi pi-refresh" aria-hidden="true"></i>
      </button>
    </div>

    <div v-if="hasGraph" class="graph-frame">
      <svg
        ref="svgEl"
        class="graph-svg"
        :viewBox="`0 0 ${width} ${height}`"
        role="img"
        :aria-label="t('assets.communications.title')"
        @pointerdown="onPointerDown"
        @pointermove="onPointerMove"
        @pointerup="onPointerUp"
        @pointercancel="onPointerUp"
      >
        <defs>
          <marker id="comm-arrow" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M0 0 L8 4 L0 8 z" fill="var(--folio-rule-strong)"></path>
          </marker>
        </defs>

        <g :transform="viewportTransform">
          <g class="edges">
            <g
              v-for="edge in positionedEdges"
              :key="edge.key"
              :class="['edge-group', `is-${type}`]"
            >
              <line
                class="edge-line"
                :x1="edge.x1"
                :y1="edge.y1"
                :x2="edge.x2"
                :y2="edge.y2"
                marker-end="url(#comm-arrow)"
              />
              <text class="edge-label" :x="edge.midX" :y="edge.midY">
                {{ edge.label }}
              </text>
            </g>
          </g>

          <g class="nodes">
            <g
              v-for="node in positionedNodes"
              :key="node.id"
              class="node"
              :transform="`translate(${node.x} ${node.y})`"
            >
              <circle r="22"></circle>
              <text class="node-label" y="39">{{ truncate(node.label) }}</text>
              <title>{{ node.label }}</title>
            </g>
          </g>
        </g>
      </svg>
    </div>

    <div v-else class="placeholder">
      <span>{{ t('assets.communications.noGraphData') }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps({
  type: { type: String, default: 'physical' },
  nodes: { type: Array, default: () => [] },
  edges: { type: Array, default: () => [] }
})

const { t } = useI18n()

const width = 800
const height = 420
const svgEl = ref(null)
const scale = ref(1)
const pan = ref({ x: 0, y: 0 })
let drag = null

function asArray(value) {
  if (Array.isArray(value)) return value
  return Array.isArray(value?.value) ? value.value : []
}

const graphNodes = computed(() => asArray(props.nodes).filter(node => node?.id != null))
const graphEdges = computed(() => asArray(props.edges).filter(edge => edge?.from != null && edge?.to != null))

const positionedNodes = computed(() => {
  const nodes = graphNodes.value
  const centerX = width / 2
  const centerY = height / 2
  const radius = nodes.length === 1 ? 0 : nodes.length <= 3 ? 130 : 165
  return nodes.map((node, index) => {
    const angle = nodes.length === 1 ? 0 : -Math.PI / 2 + (index * Math.PI * 2) / nodes.length
    return {
      id: String(node.id),
      label: node.label || String(node.id),
      x: centerX + Math.cos(angle) * radius,
      y: centerY + Math.sin(angle) * radius
    }
  })
})

const positionById = computed(() => {
  const map = new Map()
  positionedNodes.value.forEach(node => map.set(node.id, node))
  return map
})

const positionedEdges = computed(() => {
  return graphEdges.value.flatMap((edge, index) => {
    const from = positionById.value.get(String(edge.from))
    const to = positionById.value.get(String(edge.to))
    if (!from || !to || from.id === to.id) return []
    const dx = to.x - from.x
    const dy = to.y - from.y
    const length = Math.hypot(dx, dy) || 1
    const ux = dx / length
    const uy = dy / length
    const x1 = from.x + ux * 24
    const y1 = from.y + uy * 24
    const x2 = to.x - ux * 24
    const y2 = to.y - uy * 24
    return [{
      key: `${edge.from}-${edge.to}-${index}`,
      x1,
      y1,
      x2,
      y2,
      midX: (x1 + x2) / 2,
      midY: (y1 + y2) / 2 - 5,
      label: edge.label || (edge.value != null ? `${edge.value} pkt` : '')
    }]
  })
})

const viewportTransform = computed(() =>
  `translate(${pan.value.x} ${pan.value.y}) translate(${width / 2} ${height / 2}) scale(${scale.value}) translate(${-width / 2} ${-height / 2})`
)

const hasGraph = computed(() => positionedNodes.value.length > 0 && positionedEdges.value.length > 0)

function truncate(value) {
  const text = String(value || '')
  return text.length > 24 ? `${text.slice(0, 22)}…` : text
}

function zoomBy(factor) {
  scale.value = Math.min(2.4, Math.max(0.6, scale.value * factor))
}

function resetView() {
  scale.value = 1
  pan.value = { x: 0, y: 0 }
}

function onPointerDown(event) {
  if (event.button !== 0) return
  drag = {
    startX: event.clientX,
    startY: event.clientY,
    panX: pan.value.x,
    panY: pan.value.y
  }
  svgEl.value?.setPointerCapture?.(event.pointerId)
}

function onPointerMove(event) {
  if (!drag || !svgEl.value) return
  const box = svgEl.value.getBoundingClientRect()
  const dx = ((event.clientX - drag.startX) * width) / Math.max(1, box.width)
  const dy = ((event.clientY - drag.startY) * height) / Math.max(1, box.height)
  pan.value = { x: drag.panX + dx, y: drag.panY + dy }
}

function onPointerUp(event) {
  drag = null
  svgEl.value?.releasePointerCapture?.(event.pointerId)
}
</script>

<style scoped>
.asset-comm-graph {
  margin-bottom: 1.5em;
}

.graph-controls {
  display: flex;
  justify-content: flex-end;
  gap: 2px;
  margin-bottom: 6px;
}

.graph-control {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  padding: 0;
  background: transparent;
  border: 1px solid var(--folio-rule);
  color: var(--folio-ink-3);
  cursor: pointer;
  transition: color 0.12s ease, border-color 0.12s ease, background-color 0.12s ease;
}
.graph-control:hover {
  background: var(--folio-paper-sunk);
  border-color: var(--folio-rule-strong);
  color: var(--folio-ink);
}
.graph-control .pi {
  font-size: 0.72rem;
}

.graph-frame {
  border: 1px solid var(--folio-rule);
  background: var(--folio-paper-raised);
  overflow: hidden;
}

.graph-svg {
  display: block;
  width: 100%;
  height: 350px;
  cursor: grab;
  touch-action: none;
  user-select: none;
}
.graph-svg:active {
  cursor: grabbing;
}

.edge-line {
  stroke: var(--folio-rule-strong);
  stroke-width: 1.5;
}
.edge-group.is-logical .edge-line {
  stroke-dasharray: 5 4;
}

.edge-label {
  fill: var(--folio-ink-3);
  font-family: var(--font-mono);
  font-size: 9px;
  text-anchor: middle;
  paint-order: stroke;
  stroke: var(--folio-paper-raised);
  stroke-width: 3px;
  stroke-linejoin: round;
}

.node circle {
  fill: var(--folio-paper-raised);
  stroke: var(--folio-ink);
  stroke-width: 1.5;
}

.node-label {
  fill: var(--folio-ink);
  font-family: var(--font-display);
  font-size: 11px;
  text-anchor: middle;
}

.placeholder {
  padding: 3rem 1rem;
  border: 1px solid var(--folio-rule);
  color: var(--folio-ink-3);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.06em;
  text-align: center;
  text-transform: uppercase;
}
</style>
