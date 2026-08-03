<template>
  <div class="page">
    <el-card class="query-card">
      <template #header>高级查询</template>
      <el-form :model="form" inline>
        <el-form-item label="楼栋">
          <el-select v-model="form.building_ids" multiple collapse-tags placeholder="全部" style="width:200px">
            <el-option v-for="b in buildings" :key="b.id" :label="b.name" :value="b.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="日期范围">
          <el-date-picker
            v-model="dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始"
            end-placeholder="结束"
            value-format="YYYY-MM-DD"
          />
        </el-form-item>
        <el-form-item label="能耗类型">
          <el-select v-model="form.energy_type_id" placeholder="全部" clearable style="width:120px">
            <el-option v-for="t in energyTypes" :key="t.id" :label="t.name" :value="t.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="数据类型">
          <el-select v-model="form.data_type" style="width:120px">
            <el-option label="能耗+碳足迹" value="both" />
            <el-option label="仅能耗" value="energy" />
            <el-option label="仅碳足迹" value="carbon" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="query">查询</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-tabs v-model="activeTab" style="margin-top:16px">
      <el-tab-pane label="能耗数据" name="energy">
        <el-table :data="result.energy" stripe max-height="400">
          <el-table-column prop="building_name" label="楼栋" width="120" />
          <el-table-column prop="energy_type_name" label="能耗类型" width="100" />
          <el-table-column prop="value" label="用量" width="100" />
          <el-table-column prop="unit" label="单位" width="80" />
          <el-table-column prop="record_date" label="记录日期" width="120" />
        </el-table>
      </el-tab-pane>
      <el-tab-pane label="碳足迹数据" name="carbon">
        <el-table :data="result.carbon" stripe max-height="400">
          <el-table-column prop="building_name" label="楼栋" width="120" />
          <el-table-column prop="energy_type_name" label="能耗类型" width="100" />
          <el-table-column prop="carbon_value" label="碳排放(kgCO₂)" width="120" />
          <el-table-column prop="record_date" label="记录日期" width="120" />
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import request from '@/api/request'
import { campusApi } from '@/api/campus'

const buildings = ref([])
const energyTypes = ref([])
const form = reactive({
  building_ids: [],
  energy_type_id: null,
  data_type: 'both',
})
const dateRange = ref(null)
const loading = ref(false)
const activeTab = ref('energy')
const result = reactive({ energy: [], carbon: [] })

async function loadOptions() {
  const [bRes, tRes] = await Promise.all([
    campusApi.getBuildings({ per_page: 200 }),
    request.get('/dict/energy-types'),
  ])
  if (bRes.data.code === 0) buildings.value = bRes.data.data.items || []
  if (tRes.data.code === 0) energyTypes.value = tRes.data.data || []
}

async function query() {
  loading.value = true
  try {
    const params = {
      data_type: form.data_type,
      energy_type_id: form.energy_type_id || undefined,
    }
    if (form.building_ids?.length) params.building_ids = form.building_ids
    if (dateRange.value?.length === 2) {
      params.start_date = dateRange.value[0]
      params.end_date = dateRange.value[1]
    }
    const res = await request.post('/query/advanced', params)
    if (res.data.code === 0) {
      result.energy = res.data.data.energy || []
      result.carbon = res.data.data.carbon || []
      activeTab.value = form.data_type === 'carbon' ? 'carbon' : 'energy'
    }
  } finally {
    loading.value = false
  }
}

onMounted(loadOptions)
</script>

<style scoped>
.page { padding: 0; }
.query-card { margin-bottom: 16px; }
</style>
