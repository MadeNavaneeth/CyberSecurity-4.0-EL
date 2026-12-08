import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import { createI18n } from 'vue-i18n'
import AssetCommunicationGraph from '../../src/components/features/assets/components/AssetCommunicationGraph.vue'

const i18n = createI18n({
  legacy: false,
  locale: 'en',
  messages: {
    en: {
      assets: {
        communications: {
          title: 'Communications',
          noGraphData: 'No graph data'
        }
      }
    }
  }
})

function mountGraph(props = {}) {
  return mount(AssetCommunicationGraph, {
    props,
    global: { plugins: [i18n] }
  })
}

describe('AssetCommunicationGraph', () => {
  it('renders one node per graph node and one edge per link', () => {
    const wrapper = mountGraph({
      nodes: [
        { id: 'plc-1', label: 'PLC A' },
        { id: 'hmi-1', label: 'HMI B' }
      ],
      edges: [{ from: 'plc-1', to: 'hmi-1', label: '12 pkt' }]
    })

    expect(wrapper.findAll('.node')).toHaveLength(2)
    expect(wrapper.findAll('.edge-group')).toHaveLength(1)
    expect(wrapper.find('.placeholder').exists()).toBe(false)
    expect(wrapper.text()).toContain('12 pkt')
  })

  it('shows the empty state when the graph has no usable edges', () => {
    const wrapper = mountGraph({
      nodes: [{ id: 'plc-1', label: 'PLC A' }],
      edges: []
    })

    expect(wrapper.findAll('.node')).toHaveLength(0)
    expect(wrapper.find('.placeholder').exists()).toBe(true)
  })

  it('ignores edges that reference unknown nodes', () => {
    const wrapper = mountGraph({
      nodes: [{ id: 'plc-1', label: 'PLC A' }],
      edges: [{ from: 'plc-1', to: 'missing', label: '1 pkt' }]
    })

    expect(wrapper.findAll('.edge-group')).toHaveLength(0)
    expect(wrapper.find('.placeholder').exists()).toBe(true)
  })
})
