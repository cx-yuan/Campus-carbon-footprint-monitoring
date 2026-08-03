/**
 * 字典下拉框封装
 * 用法：const { roles, energyTypes } = useDict(['roles', 'energy_types'])
 * 或：const { getOptions } = useDict(); getOptions('energy_types')
 */
import { ref, onMounted } from 'vue'
import request from '@/api/request'

const cache = {}
const loading = {}

export function useDict(codes = []) {
  const result = {}
  codes.forEach(code => {
    result[code] = ref(cache[code] || [])
  })

  async function fetchDict(code) {
    if (loading[code]) return cache[code] || []
    loading[code] = true
    try {
      const urlMap = {
        roles: '/dict/roles',
        area_types: '/dict/area-types',
        energy_types: '/dict/energy-types',
        record_sources: '/dict/record-sources',
        alert_types: '/dict/alert-types',
      }
      const url = urlMap[code]
      if (!url) return []
      const res = await request.get(url, { params: { cache: 1 } })
      if (res.data.code === 0) {
        cache[code] = res.data.data || []
        return cache[code]
      }
      return []
    } finally {
      loading[code] = false
    }
  }

  async function loadAll() {
    const list = codes.length ? codes : Object.keys(cache)
    const toLoad = list.filter(c => !cache[c])
    if (toLoad.length === 0) {
      codes.forEach(c => { result[c].value = cache[c] || [] })
      return
    }
    const res = await request.get('/dict/all', { params: { codes: toLoad.join(',') } })
    if (res.data.code === 0) {
      const data = res.data.data || {}
      Object.keys(data).forEach(c => {
        cache[c] = data[c] || []
        if (result[c]) result[c].value = cache[c]
      })
    }
  }

  function getOptions(code) {
    return cache[code] || []
  }

  function refresh(code) {
    delete cache[code]
    return fetchDict(code)
  }

  onMounted(() => {
    if (codes.length) loadAll()
  })

  return {
    ...result,
    getOptions,
    loadAll,
    refresh,
  }
}
