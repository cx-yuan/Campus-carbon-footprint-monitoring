<template>
  <div class="page">
    <div class="toolbar">
      <el-breadcrumb separator="/">
        <el-breadcrumb-item :to="{ path: '/analysis/time' }" @click="goLevel(0)">总览</el-breadcrumb-item>
        <el-breadcrumb-item v-if="level >= 1">{{ drillContext.year }}年</el-breadcrumb-item>
        <el-breadcrumb-item v-if="level >= 2">{{ drillContext.month }}月</el-breadcrumb-item>
      </el-breadcrumb>
      <el-button v-if="level > 0" type="primary" link size="small" @click="goBack">返回上一级</el-button>
    </div>
    <div class="chart-card">
      <div class="chart-title">{{ chartTitle }}</div>
      <div ref="chartRef" class="chart" />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import * as echarts from 'echarts'
import { analysisApi } from '@/api/analysis'

const chartRef = ref(null)
let chart = null

const level = ref(0)
const drillContext = ref({ year: null, month: null })

const chartTitle = computed(() => {
  if (level.value === 0) return '年度碳足迹趋势'
  if (level.value === 1) return `${drillContext.value.year}年 各月碳足迹`
  return `${drillContext.value.year}年${drillContext.value.month}月 每日碳足迹`
})

function goLevel(l) {
  level.value = l
  if (l === 0) drillContext.value = { year: null, month: null }
  else if (l === 1) drillContext.value = { ...drillContext.value, month: null }
  load()
}

function goBack() {
  if (level.value > 0) goLevel(level.value - 1)
}

async function load() {
  let params = {}
  if (level.value === 0) {
    params = { dim: 'year' }
  } else if (level.value === 1) {
    const y = drillContext.value.year
    params = {
      dim: 'month',
      start_date: `${y}-01-01`,
      end_date: `${y}-12-31`,
    }
  } else {
    const y = drillContext.value.year
    const m = String(drillContext.value.month).padStart(2, '0')
    const lastDay = new Date(y, m, 0).getDate()
    params = {
      dim: 'day',
      start_date: `${y}-${m}-01`,
      end_date: `${y}-${m}-${String(lastDay).padStart(2, '0')}`,
    }
  }
  const res = await analysisApi.getTimeDimension(params)
  if (res.data.code === 0 && chartRef.value) {
    if (!chart) chart = echarts.init(chartRef.value)
    const labels = res.data.data.labels || []
    const values = res.data.data.values || []
    chart.setOption({
      color: ['#a8d8ea'],
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: labels },
      yAxis: { type: 'value', name: 'kgCO₂' },
      series: [{
        type: 'line',
        smooth: true,
        data: values,
        emphasis: { focus: 'series' },
      }],
    })
    chart.off('click')
    chart.on('click', onChartClick)
  }
}

function onChartClick(params) {
  const idx = params.dataIndex
  const label = params.name
  if (level.value === 0) {
    const year = parseInt(label, 10)
    if (!isNaN(year)) {
      drillContext.value = { year, month: null }
      goLevel(1)
    }
  } else if (level.value === 1) {
    const y = drillContext.value.year
    let month = null
    if (/^\d{4}-\d{2}$/.test(label)) {
      month = parseInt(label.split('-')[1], 10)
    } else {
      month = idx + 1
    }
    if (month >= 1 && month <= 12) {
      drillContext.value = { ...drillContext.value, month }
      goLevel(2)
    }
  }
}

onMounted(load)
</script>

<style scoped>
.page { padding: 0; }
.toolbar { margin-bottom: 16px; display: flex; align-items: center; gap: 12px; }
.chart-card { background: var(--color-card); border-radius: 8px; padding: 20px; }
.chart-title { font-size: 14px; color: var(--color-text-primary); margin-bottom: 16px; }
.chart { height: 360px; }
</style>
