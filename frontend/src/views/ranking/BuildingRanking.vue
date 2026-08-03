<template>
  <div class="page">
    <div class="toolbar">
      <el-radio-group v-model="period" @change="load">
        <el-radio-button label="today">今日</el-radio-button>
        <el-radio-button label="month">本月</el-radio-button>
        <el-radio-button label="year">本年</el-radio-button>
      </el-radio-group>
    </div>
    <el-table :data="list" stripe>
      <el-table-column type="index" label="排名" width="80" />
      <el-table-column prop="name" label="楼栋名称" />
      <el-table-column prop="code" label="编码" width="120" />
      <el-table-column prop="value" label="碳足迹(kgCO₂)" width="140">
        <template #default="{ row }">{{ row.value }}</template>
      </el-table-column>
    </el-table>
    <div v-if="list.length" class="chart-wrap">
      <div ref="chartRef" class="chart" />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import * as echarts from 'echarts'
import { carbonApi } from '@/api/carbon'

const period = ref('month')
const list = ref([])
const chartRef = ref(null)

async function load() {
  const res = await carbonApi.getRanking({ period: period.value, limit: 15 })
  if (res.data.code === 0) {
    list.value = res.data.data
    if (chartRef.value && list.value.length) {
      const chart = echarts.init(chartRef.value)
      chart.setOption({
        color: ['#a8d8ea'],
        tooltip: { trigger: 'axis' },
        xAxis: { type: 'category', data: list.value.map((r) => r.name) },
        yAxis: { type: 'value', name: 'kgCO₂' },
        series: [{ type: 'bar', data: list.value.map((r) => r.value) }],
      })
    }
  }
}

onMounted(load)
</script>

<style scoped>
.page { padding: 0; }
.toolbar { margin-bottom: 16px; }
.chart-wrap { margin-top: 24px; background: var(--color-card); border-radius: 8px; padding: 20px; }
.chart { height: 320px; }
</style>
