<template>
  <div>
    <h2>{{ t('assets.communications.title') }}</h2>
    <AssetCommunicationGraph :nodes="communicationsNodes" :edges="communicationsEdges" />
    <AssetCommunicationTable :rows="communications" />
  </div>
</template>

<script setup>
import { ref, watch, onMounted, defineAsyncComponent } from 'vue'
import { useI18n } from 'vue-i18n'
import { useToast } from 'primevue/usetoast'
import AssetCommunicationTable from '@/components/tables/AssetCommunicationTable.vue'
import api from '@/api/api'

// The graph pulls in vis-network (~620 kB). Keep it out of the tab's main
// chunk so the communications table can render while the graph loads.
const AssetCommunicationGraph = defineAsyncComponent(
  () => import('../components/AssetCommunicationGraph.vue')
)

const props = defineProps({
  assetId: { type: [String, Number], required: true }
})

const { t } = useI18n()
const toast = useToast()

// Stato
const communications = ref([])
const communicationsNodes = ref([])
const communicationsEdges = ref([])

// Funzioni
function buildCommunicationGraphData(communications) {
  const nodesMap = new Map()
  const edges = []
  communications.forEach(comm => {
    // Nodo sorgente
    if (comm.src_asset) {
      nodesMap.set(comm.src_asset.id, { id: comm.src_asset.id, label: comm.src_asset.name })
    }
    // Nodo destinazione
    if (comm.dst_asset) {
      nodesMap.set(comm.dst_asset.id, { id: comm.dst_asset.id, label: comm.dst_asset.name })
    }
    // Arco
    if (comm.src_asset && comm.dst_asset) {
      edges.push({
        from: comm.src_asset.id,
        to: comm.dst_asset.id,
        label: `${comm.packet_count} pkt`,
        value: comm.packet_count
      })
    }
  })
  return {
    nodes: Array.from(nodesMap.values()),
    edges
  }
}

async function fetchCommunications() {
  if (!props.assetId) return
  try {
    const response = await api.getAssetCommunications(props.assetId)
    communications.value = response.data
    const graphData = buildCommunicationGraphData(response.data)
    communicationsNodes.value = graphData.nodes
    communicationsEdges.value = graphData.edges
  } catch (e) {
    toast.add({ 
      severity: 'error', 
      summary: t('common.strings.error'), 
      detail: t('assets.communications.fetchError'), 
      life: 3000 
    })
  }
}

// Lifecycle
onMounted(async () => {
  await fetchCommunications()
})

watch(() => props.assetId, async (newId, oldId) => {
  if (newId !== oldId) {
    await fetchCommunications()
  }
})
</script>

<style scoped>
.asset-communications-section {
  margin-top: 1rem;
}
.communications-graph-loading {
  margin: 1rem 0;
  padding: 2rem;
  border: 1px solid var(--folio-rule);
  color: var(--folio-ink-3);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.08em;
  text-align: center;
  text-transform: uppercase;
}
</style> 