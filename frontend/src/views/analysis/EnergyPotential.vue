<template>
  <div class="page">
    <div class="toolbar">
      <el-select v-model="months" style="width:140px" @change="load">
        <el-option label="近6个月" :value="6" />
        <el-option label="近12个月" :value="12" />
        <el-option label="近24个月" :value="24" />
      </el-select>
    </div>
    <div class="chart-card">
      <div ref="chartRef" class="chart" />
    </div>
    <el-table :data="list" stripe style="margin-top:16px">
      <el-table-column prop="building_name" label="楼栋" width="140" />
      <el-table-column prop="building_code" label="编码" width="100" />
      <el-table-column prop="total_carbon" label="碳排放(kgCO₂)" width="140" />
      <el-table-column prop="potential_save" label="节能潜力(kgCO₂)" width="140" />
      <el-table-column prop="save_rate_percent" label="预估节能率(%)" width="120" />
    </el-table>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import * as echarts from 'echarts'
import { analysisApi } from '@/api/analysis'

const months = ref(12)
const list = ref([])
const chartRef = ref(null)

async function load() {
  const res = await analysisApi.getEnergyPotential({ months: months.value })
  if (res.data.code !== 0) return
  const data = res.data.data
  list.value = data.items || []

  if (chartRef.value && list.value.length) {
    const chart = echarts.init(chartRef.value)
    chart.setOption({
      color: ['#a8d8ea', '#7fb3d3'],
      tooltip: { trigger: 'axis' },
      legend: { data: ['碳排放', '节能潜力'] },
      xAxis: { type: 'category', data: list.value.slice(0, 15).map((x) => x.building_name) },
      yAxis: { type: 'value', name: 'kgCO₂' },
      series: [
        { name: '碳排放', type: 'bar', data: list.value.slice(0, 15).map((x) => x.total_carbon) },
        { name: '节能潜力', type: 'bar', data: list.value.slice(0, 15).map((x) => x.potential_save) },
      ],
    })
  }
}

onMounted(load)
</script>

<style scoped>
.page { padding: 0; }
.toolbar { margin-bottom: 16px; }
.chart-card { background: var(--color-card); border-radius: 8px; padding: 20px; }
.chart { height: 360px; }
</style>
