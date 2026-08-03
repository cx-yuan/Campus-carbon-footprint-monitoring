import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

/** Dashboard 图表联动筛选状态 */
export const useDashboardFilterStore = defineStore('dashboardFilter', () => {
  const energyTypeId = ref(null)
  const startDate = ref(null)
  const endDate = ref(null)
  const period = ref('month')

  const hasFilter = computed(() => !!energyTypeId.value || !!startDate.value || !!endDate.value)

  const apiParams = computed(() => {
    const p = { period: period.value }
    if (energyTypeId.value) p.energy_type_id = energyTypeId.value
    if (startDate.value) p.start_date = startDate.value
    if (endDate.value) p.end_date = endDate.value
    return p
  })

  function setEnergyType(id) {
    energyTypeId.value = id
  }

  function setDateRange(start, end) {
    startDate.value = start
    endDate.value = end
  }

  function clearFilter() {
    energyTypeId.value = null
    startDate.value = null
    endDate.value = null
    period.value = 'month'
  }

  return {
    energyTypeId,
    startDate,
    endDate,
    period,
    hasFilter,
    apiParams,
    setEnergyType,
    setDateRange,
    clearFilter,
  }
})
