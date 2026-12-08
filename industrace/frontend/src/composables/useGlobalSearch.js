import { ref, watch } from 'vue'
import api from '@/api/api'

export function useGlobalSearch() {
  const query = ref('')
  const results = ref([])
  const loading = ref(false)
  const failed = ref(false)
  const retryCount = ref(0)

  watch([query, retryCount], ([value], _, onCleanup) => {
    results.value = []
    failed.value = false
    const term = value.trim()
    loading.value = term.length >= 2
    if (!loading.value) return

    let active = true
    const timer = setTimeout(async () => {
      try {
        const response = await api.globalSearch(term, 5)
        if (active) results.value = response.data.results
      } catch {
        if (active) failed.value = true
      } finally {
        if (active) loading.value = false
      }
    }, 250)

    onCleanup(() => {
      clearTimeout(timer)
      active = false
    })
  }, { flush: 'sync' })

  return { query, results, loading, failed, retry: () => retryCount.value++ }
}
