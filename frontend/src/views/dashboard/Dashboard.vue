<template>
  <div class="dashboard">
    <div class="toolbar">
      <el-button v-permission="'recalc'" type="primary" plain size="small" :loading="recalculating" @click="recalcCarbon">重算碳足迹</el-button>
      <el-button v-if="filterStore.hasFilter" type="info" plain size="small" @click="filterStore.clearFilter(); loadCharts()">清除筛选</el-button>
    </div>
    <el-row :gutter="20">
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-label">今日碳足迹</div>
          <div class="stat-value">{{ overview.today }}</div>
          <div class="stat-unit">kgCO₂</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-label">本月碳足迹</div>
          <div class="stat-value">{{ overview.month }}</div>
          <div class="stat-unit">kgCO₂</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-label">本年碳足迹</div>
          <div class="stat-value">{{ overview.year }}</div>
          <div class="stat-unit">kgCO₂</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-label">监测楼栋</div>
          <div class="stat-value">{{ overview.building_count }}</div>
          <div class="stat-unit">栋</div>
        </div>
      </el-col>
    </el-row>
    <el-row :gutter="20">
      <el-col :span="12">
        <div class="chart-card">
          <div class="chart-title">碳足迹来源分布（本月）<span v-if="filterStore.energyTypeId" class="filter-tag">已筛选</span></div>
          <div ref="pieRef" class="chart" />
        </div>
      </el-col>
      <el-col :span="12">
        <div class="chart-card">
          <div class="chart-title">月度碳足迹趋势<span v-if="filterStore.startDate" class="filter-tag">已筛选</span></div>
          <div ref="lineRef" class="chart" />
        </div>
      </el-col>
    </el-row>
    <el-row :gutter="20">
      <el-col :span="24">
        <div class="chart-card">
          <div class="chart-title">楼栋碳足迹排名（本月）<span v-if="filterStore.hasFilter" class="filter-tag">已筛选</span><span class="hint">点击楼栋可跳转详情</span></div>
          <div ref="barRef" class="chart" />
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import { carbonApi } from '@/api/carbon'
import { useDashboardFilterStore } from '@/stores/dashboardFilter'

const filterStore = useDashboardFilterStore()
const router = useRouter()
const overview = reactive({ today: 0, month: 0, year: 0, building_count: 0 })
const recalculating = ref(false)

const pieRef = ref(null)
const lineRef = ref(null)
const barRef = ref(null)
let pieChart = null
let lineChart = null
let barChart = null

const colors = ['#a8d8ea', '#7fb3d3', '#5a9bc4', '#3d7a9e']

async function recalcCarbon() {
  recalculating.value = true
  try {
    const res = await carbonApi.calculate()
    if (res.data.code === 0) {
      ElMessage.success(res.data.msg)
      await loadOverview()
      await loadCharts()
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '重算失败')
  } finally {
    recalculating.value = false
  }
}

async function loadOverview() {
  const res = await carbonApi.getOverview()
  if (res.data.code === 0) {
    Object.assign(overview, res.data.data)
  }
}

function buildParams() {
  const p = { period: filterStore.period }
  if (filterStore.energyTypeId) p.energy_type_id = filterStore.energyTypeId
  if (filterStore.startDate) p.start_date = filterStore.startDate
  if (filterStore.endDate) p.end_date = filterStore.endDate
  return p
}

async function loadCharts() {
  const params = buildParams()
  const [bySource, trend, ranking] = await Promise.all([
    carbonApi.getBySource(params),
    carbonApi.getTrend({ months: 12, ...params }),
    carbonApi.getRanking({ period: filterStore.period, limit: 10, ...params }),
  ])

  if (bySource.data.code === 0 && bySource.data.data?.length) {
    if (!pieChart) pieChart = echarts.init(pieRef.value)
    const data = bySource.data.data.map((d) => ({
      name: d.name,
      value: d.value,
      energy_type_id: d.energy_type_id,
    }))
    pieChart.setOption({
      color: colors,
      tooltip: { trigger: 'item' },
      series: [{
        type: 'pie',
        radius: '60%',
        data,
        emphasis: { itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0,0,0,0.2)' } },
      }],
    })
  }

  if (trend.data.code === 0) {
    if (!lineChart) lineChart = echarts.init(lineRef.value)
    lineChart.setOption({
      color: ['#a8d8ea'],
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: trend.data.data.months || [] },
      yAxis: { type: 'value', name: 'kgCO₂' },
      series: [{
        type: 'line',
        smooth: true,
        data: trend.data.data.values || [],
        emphasis: { focus: 'series' },
      }],
    })
  }

  if (ranking.data.code === 0 && ranking.data.data?.length) {
    rankingData.value = ranking.data.data
    if (!barChart) barChart = echarts.init(barRef.value)
    const items = ranking.data.data
    barChart.setOption({
      color: ['#a8d8ea'],
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: items.map((r) => r.name) },
      yAxis: { type: 'value', name: 'kgCO₂' },
      series: [{
        type: 'bar',
        data: items.map((r) => r.value),
        emphasis: { focus: 'series' },
      }],
    })
  } else {
    rankingData.value = []
  }
}

function attachChartHandlers() {
  if (pieChart) {
    pieChart.off('click')
    pieChart.on('click', onPieClick)
  }
  if (lineChart) {
    lineChart.off('click')
    lineChart.on('click', onLineClick)
  }
  if (barChart) {
    barChart.off('click')
    barChart.on('click', onBarClick)
  }
}

function onPieClick(params) {
  const id = params.data?.energy_type_id
  if (id != null) {
    filterStore.setEnergyType(id)
    loadCharts()
  }
}

function onLineClick(params) {
  const monthStr = params.name
  if (!monthStr || !/^\d{4}-\d{2}$/.test(monthStr)) return
  const [y, m] = monthStr.split('-').map(Number)
  const lastDay = new Date(y, m, 0).getDate()
  const start = `${y}-${String(m).padStart(2, '0')}-01`
  const end = `${y}-${String(m).padStart(2, '0')}-${String(lastDay).padStart(2, '0')}`
  filterStore.setDateRange(start, end)
  loadCharts()
}

function onBarClick(params) {
  const items = rankingData.value
  if (!items?.length) return
  const idx = params.dataIndex
  const item = items[idx]
  if (item?.building_id) {
    router.push(`/buildings/${item.building_id}/detail`)
  }
}

const rankingData = ref([])

onMounted(async () => {
  await loadOverview()
  await loadCharts()
  attachChartHandlers()
})
</script>

<style scoped>
.dashboard { padding: 0; }
.toolbar { margin-bottom: 16px; }
.stat-card {
  background: var(--color-card);
  border-radius: 8px;
  padding: 24px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  margin-bottom: 20px;
}
.stat-label { font-size: 14px; color: var(--color-text-regular); margin-bottom: 8px; }
.stat-value { font-size: 28px; font-weight: 600; color: var(--color-primary); }
.stat-unit { font-size: 12px; color: var(--color-text-secondary); margin-top: 4px; }
.chart-card {
  background: var(--color-card);
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  margin-bottom: 20px;
}
.chart-title { font-size: 14px; color: var(--color-text-primary); margin-bottom: 16px; }
.filter-tag { margin-left: 8px; font-size: 12px; color: var(--el-color-primary); }
.hint { margin-left: 8px; font-size: 12px; color: var(--color-text-secondary); }
.chart { height: 280px; }
</style>
