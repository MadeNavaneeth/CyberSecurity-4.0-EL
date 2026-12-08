<template>
  <Dialog
    v-model:visible="visible"
    modal
    dismissable-mask
    class="workspace-search-dialog"
    :style="{ width: 'min(35rem, calc(100vw - 2rem))' }"
    :header="t('globalsearch.strings.workspace')"
  >
    <InputText
      ref="input"
      v-model="query"
      class="workspace-search-input"
      :aria-label="t('globalsearch.strings.workspace')"
      :placeholder="t('globalsearch.strings.placeholder')"
      autofocus
      autocomplete="off"
      maxlength="100"
      @keydown.enter.prevent="openFirstResult"
    />
    <p v-if="loading" role="status">{{ t('globalsearch.strings.loading') }}</p>
    <p v-else-if="failed" role="status">
      {{ t('globalsearch.strings.failed') }}
      <button type="button" class="search-retry" @click="retrySearch">{{ t('riskRegister.actions.retry') }}</button>
    </p>
    <p v-else-if="!results.length" role="status">
      {{ t(query.trim().length < 2 ? 'globalsearch.strings.startTyping' : 'globalsearch.strings.noResults') }}
    </p>
    <section v-for="(items, type) in groupedResults" :key="type" class="search-group">
      <h3>{{ t('globalsearch.types.' + type) }}</h3>
      <ul>
        <li v-for="item in items" :key="item.id">
          <router-link :to="item.url" class="search-result" @click="visible = false">
            <span><strong>{{ item.title }}</strong><small v-if="item.desc">{{ item.desc }}</small></span>
            <i class="pi pi-angle-right" aria-hidden="true"></i>
          </router-link>
        </li>
      </ul>
    </section>
  </Dialog>
</template>

<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import Dialog from 'primevue/dialog'
import InputText from 'primevue/inputtext'
import { useGlobalSearch } from '@/composables/useGlobalSearch'

const { t } = useI18n()
const router = useRouter()
const { query, results, loading, failed, retry } = useGlobalSearch()
const visible = ref(false)
const input = ref(null)

const groupedResults = computed(() => {
  const groups = {}
  for (const item of results.value) {
    const url = item.type === 'location' ? '/locations' : item.url
    if (!groups[item.type]) groups[item.type] = []
    groups[item.type].push({ ...item, url })
  }
  return groups
})

function focusInput() {
  nextTick(() => input.value?.$el.focus())
}

function openSearch() {
  if (visible.value) focusInput()
  else visible.value = true
}

function openFirstResult() {
  const first = Object.values(groupedResults.value)[0]?.[0]
  if (!first) return
  router.push(first.url)
  visible.value = false
}

function retrySearch() {
  focusInput()
  retry()
}

function onKeydown(event) {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault()
    openSearch()
  }
}

watch(visible, (value) => { if (!value) query.value = '' })
onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => window.removeEventListener('keydown', onKeydown))
defineExpose({ openSearch })
</script>

<style scoped>
.workspace-search-input { width: 100%; min-height: 44px; }
.search-group h3 { margin: 18px 0 4px; color: var(--ink-2); font-size: 14px; }
.search-group ul { list-style: none; margin: 0; padding: 0; }
.search-result {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  padding: 9px 8px;
  min-height: 44px;
  border-top: 1px solid var(--rule);
  color: var(--ink);
  overflow-wrap: anywhere;
}
.search-result:hover { background: var(--paper); text-decoration: none; }
.search-result small { display: block; color: var(--ink-2); }
.search-retry { border: 0; background: transparent; color: inherit; font: inherit; text-decoration: underline; cursor: pointer; }
</style>
