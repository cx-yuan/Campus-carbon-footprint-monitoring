<template>
  <div class="building-detail">
    <div class="page-header">
      <el-button text @click="$router.push('/campus/buildings')">
        <el-icon><ArrowLeft /></el-icon> 返回楼栋列表
      </el-button>
      <h1 v-if="detail" class="title">{{ detail.name }} - 详情分析</h1>
    </div>

    <template v-if="loading">
      <el-skeleton :rows="8" animated />
    </template>
    <template v-else-if="detail">
      <!-- 基础信息 -->
      <div class="card info-card">
        <div class="info-main">
          <div class="cover-wrap">
            <el-image
              v-if="detail.cover_image"
              :src="imageUrl(detail.cover_image)"
              fit="cover"
              class="cover-img"
            />
            <div v-else class="cover-placeholder">暂无封面</div>
          </div>
          <div class="info-text">
            <h2>{{ detail.name }}</h2>
            <p><span class="label">编码</span> {{ detail.code }}</p>
            <p><span class="label">所属院系</span> {{ detail.department_name || '-' }}</p>
            <p><span class="label">所属区域</span> {{ areaNames }}</p>
            <p><span class="label">建筑面积</span> {{ detail.area_sqm ?? '-' }} ㎡</p>
            <p><span class="label">楼层数</span> {{ detail.floor_count ?? '-' }}</p>
            <el-image
              v-if="detail.floor_plan"
              :src="imageUrl(detail.floor_plan)"
              fit="contain"
              class="floor-plan"
              :preview-src-list="[imageUrl(detail.floor_plan)]"
            />
          </div>
        </div>
      </div>

      <!-- 汇总卡片 -->
      <div class="card summary-cards">
        <div class="card-title">能耗与碳排汇总</div>
        <el-row :gutter="16">
          <el-col :span="8">
            <div class="summary-card">
              <div class="summary-label">今日能耗</div>
              <div class="summary-value">{{ detail.summary?.energy_today ?? 0 }}</div>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="summary-card">
              <div class="summary-label">本月能耗</div>
              <div class="summary-value">{{ detail.summary?.energy_month ?? 0 }}</div>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="summary-card">
              <div class="summary-label">本年能耗</div>
              <div class="summary-value">{{ detail.summary?.energy_year ?? 0 }}</div>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="summary-card carbon">
              <div class="summary-label">今日碳排(kgCO₂)</div>
              <div class="summary-value">{{ detail.summary?.carbon_today ?? 0 }}</div>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="summary-card carbon">
              <div class="summary-label">本月碳排(kgCO₂)</div>
              <div class="summary-value">{{ detail.summary?.carbon_month ?? 0 }}</div>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="summary-card carbon">
              <div class="summary-label">本年碳排(kgCO₂)</div>
              <div class="summary-value">{{ detail.summary?.carbon_year ?? 0 }}</div>
            </div>
          </el-col>
        </el-row>
      </div>

      <!-- 时间范围 -->
      <div class="card toolbar-card">
        <el-radio-group v-model="months" @change="refreshCharts">
          <el-radio-button :value="6">近6个月</el-radio-button>
          <el-radio-button :value="12">近12个月</el-radio-button>
          <el-radio-button :value="24">近24个月</el-radio-button>
        </el-radio-group>
        <el-radio-group v-model="breakdownPeriod" @change="loadBreakdown" style="margin-left:16px">
          <el-radio-button value="today">今日</el-radio-button>
          <el-radio-button value="month">本月</el-radio-button>
          <el-radio-button value="year">本年</el-radio-button>
        </el-radio-group>
      </div>

      <!-- 趋势图 -->
      <el-row :gutter="16">
        <el-col :span="12">
          <div class="card chart-card">
            <div class="card-title">能耗趋势</div>
            <div ref="energyChartRef" class="chart" />
          </div>
        </el-col>
        <el-col :span="12">
          <div class="card chart-card">
            <div class="card-title">碳排趋势</div>
            <div ref="carbonChartRef" class="chart" />
          </div>
        </el-col>
      </el-row>

      <!-- 占比饼图 -->
      <el-row :gutter="16">
        <el-col :span="12">
          <div class="card chart-card">
            <div class="card-title">能耗分项占比</div>
            <div ref="energyPieRef" class="chart" />
            <el-empty v-if="!breakdown.energy?.length" description="暂无数据" />
          </div>
        </el-col>
        <el-col :span="12">
          <div class="card chart-card">
            <div class="card-title">碳排分项占比</div>
            <div ref="carbonPieRef" class="chart" />
            <el-empty v-if="!breakdown.carbon?.length" description="暂无数据" />
          </div>
        </el-col>
      </el-row>

      <!-- 排名变化 -->
      <div class="card chart-card">
        <div class="card-title">历史排名变化</div>
        <div ref="rankingChartRef" class="chart" />
      </div>

      <!-- 预警记录 -->
      <div class="card">
        <div class="card-title">异常预警记录</div>
        <el-table :data="alerts" stripe>
          <el-table-column prop="title" label="标题" min-width="160" show-overflow-tooltip />
          <el-table-column prop="alert_type_name" label="类型" width="100" />
          <el-table-column prop="level" label="等级" width="80" />
          <el-table-column prop="alert_date" label="时间" width="120" />
          <el-table-column prop="status" label="状态" width="90" />
          <el-table-column prop="message" label="描述" show-overflow-tooltip />
        </el-table>
        <el-empty v-if="!alerts.length" description="暂无预警记录" />
      </div>

      <!-- 节能潜力 -->
      <div class="card potential-card">
        <div class="card-title">节能潜力建议</div>
        <el-alert :title="potential?.suggestion || '暂无'" type="info" :closable="false" show-icon />
        <div v-if="potential" class="potential-row">
          <span>碳排放(kgCO₂): {{ potential.total_carbon }}</span>
          <span>节能潜力(kgCO₂): {{ potential.potential_save }}</span>
          <span>预估节能率: {{ potential.save_rate_percent }}%</span>
        </div>
      </div>

      <!-- 近期明细 -->
      <div class="card">
        <div class="card-title">近期能耗明细</div>
        <el-table :data="records" stripe>
          <el-table-column prop="record_date" label="日期" width="120" />
          <el-table-column prop="energy_type_name" label="能耗类型" width="120" />
          <el-table-column prop="value" label="用量" width="120" />
          <el-table-column prop="unit" label="单位" width="80" />
        </el-table>
        <el-empty v-if="!records.length" description="暂无能耗记录" />
      </div>
    </template>
    <el-empty v-else description="楼栋不存在或无权限" />
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { ArrowLeft } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { campusApi } from '@/api/campus'

const route = useRoute()
const buildingId = computed(() => parseInt(route.params.id, 10))

const loading = ref(true)
const detail = ref(null)
const months = ref(12)
const breakdownPeriod = ref('month')
const trend = ref({ energy: { labels: [], values: [] }, carbon: { labels: [], values: [] } })
const breakdown = ref({ energy: [], carbon: [] })
const rankingHistory = ref({ labels: [], ranks: [], values: [] })
const alerts = ref([])
const potential = ref(null)
const records = ref([])

const energyChartRef = ref(null)
const carbonChartRef = ref(null)
const energyPieRef = ref(null)
const carbonPieRef = ref(null)
const rankingChartRef = ref(null)

let energyChart = null
let carbonChart = null
let energyPieChart = null
let carbonPieChart = null
let rankingChart = null

const areaNames = computed(() => {
  const a = detail.value?.areas || []
  return a.length ? a.map(x => x.name).join('、') : '-'
})

function imageUrl(path) {
  if (!path) return ''
  return path.startsWith('http') ? path : `/api/upload/file/${path}`
}

async function loadDetail() {
  loading.value = true
  try {
    const res = await campusApi.getBuildingDetail(buildingId.value)
    if (res.data.code === 0) detail.value = res.data.data
  } catch (e) {
    detail.value = null
  } finally {
    loading.value = false
  }
}

async function loadTrend() {
  if (!detail.value) return
  const res = await campusApi.getBuildingTrend(buildingId.value, { months: months.value })
  if (res.data.code === 0) trend.value = res.data.data
}

async function loadBreakdown() {
  if (!detail.value) return
  const res = await campusApi.getBuildingBreakdown(buildingId.value, { period: breakdownPeriod.value })
  if (res.data.code === 0) breakdown.value = res.data.data
}

async function loadRankingHistory() {
  if (!detail.value) return
  const res = await campusApi.getBuildingRankingHistory(buildingId.value, { months: months.value })
  if (res.data.code === 0) rankingHistory.value = res.data.data
}

async function loadAlerts() {
  if (!detail.value) return
  const res = await campusApi.getBuildingAlerts(buildingId.value, { limit: 20 })
  if (res.data.code === 0) alerts.value = res.data.data
}

async function loadPotential() {
  if (!detail.value) return
  const res = await campusApi.getBuildingPotential(buildingId.value)
  if (res.data.code === 0) potential.value = res.data.data
}

async function loadRecords() {
  if (!detail.value) return
  const res = await campusApi.getBuildingRecords(buildingId.value, { limit: 50 })
  if (res.data.code === 0) records.value = res.data.data
}

function refreshCharts() {
  loadTrend()
  loadRankingHistory()
}

function initEnergyChart() {
  if (!energyChartRef.value) return
  energyChart = echarts.init(energyChartRef.value)
  const opt = {
    color: ['#a8d8ea'],
    tooltip: { trigger: 'axis' },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: trend.value.energy.labels },
    yAxis: { type: 'value' },
    series: [{ type: 'line', smooth: true, data: trend.value.energy.values }],
  }
  energyChart.setOption(opt)
}

function initCarbonChart() {
  if (!carbonChartRef.value) return
  carbonChart = echarts.init(carbonChartRef.value)
  const opt = {
    color: ['#7fb3d3'],
    tooltip: { trigger: 'axis' },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: trend.value.carbon.labels },
    yAxis: { type: 'value', name: 'kgCO₂' },
    series: [{ type: 'line', smooth: true, data: trend.value.carbon.values }],
  }
  carbonChart.setOption(opt)
}

function initEnergyPie() {
  if (!energyPieRef.value) return
  energyPieChart = echarts.init(energyPieRef.value)
  const data = breakdown.value.energy || []
  const opt = {
    color: ['#a8d8ea', '#7fb3d3', '#5a9bc4', '#3d7a9e'],
    tooltip: { trigger: 'item' },
    series: [{ type: 'pie', radius: '60%', data }],
  }
  energyPieChart.setOption(opt)
}

function initCarbonPie() {
  if (!carbonPieRef.value) return
  carbonPieChart = echarts.init(carbonPieRef.value)
  const data = breakdown.value.carbon || []
  const opt = {
    color: ['#a8d8ea', '#7fb3d3', '#5a9bc4', '#3d7a9e'],
    tooltip: { trigger: 'item' },
    series: [{ type: 'pie', radius: '60%', data }],
  }
  carbonPieChart.setOption(opt)
}

function initRankingChart() {
  if (!rankingChartRef.value) return
  rankingChart = echarts.init(rankingChartRef.value)
  const rh = rankingHistory.value
  const opt = {
    color: ['#a8d8ea'],
    tooltip: { trigger: 'axis' },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: rh.labels },
    yAxis: { type: 'value', name: '排名', inverse: true },
    series: [{ type: 'line', smooth: true, data: rh.ranks }],
  }
  rankingChart.setOption(opt)
}

function updateCharts() {
  if (energyChart && trend.value.energy?.labels?.length) {
    energyChart.setOption({ xAxis: { data: trend.value.energy.labels }, series: [{ data: trend.value.energy.values }] })
  }
  if (carbonChart && trend.value.carbon?.labels?.length) {
    carbonChart.setOption({ xAxis: { data: trend.value.carbon.labels }, series: [{ data: trend.value.carbon.values }] })
  }
  if (energyPieChart && breakdown.value.energy?.length) {
    energyPieChart.setOption({ series: [{ data: breakdown.value.energy }] })
  }
  if (carbonPieChart && breakdown.value.carbon?.length) {
    carbonPieChart.setOption({ series: [{ data: breakdown.value.carbon }] })
  }
  if (rankingChart && rankingHistory.value.labels?.length) {
    rankingChart.setOption({ xAxis: { data: rankingHistory.value.labels }, series: [{ data: rankingHistory.value.ranks }] })
  }
}

watch([trend, breakdown, rankingHistory], () => {
  nextTick(updateCharts)
}, { deep: true })

async function loadAll() {
  await loadDetail()
  if (!detail.value) return
  await Promise.all([
    loadTrend(),
    loadBreakdown(),
    loadRankingHistory(),
    loadAlerts(),
    loadPotential(),
    loadRecords(),
  ])
  await nextTick()
  initEnergyChart()
  initCarbonChart()
  initEnergyPie()
  initCarbonPie()
  initRankingChart()
}

watch(buildingId, loadAll)

onMounted(loadAll)
</script>

<style scoped>
.building-detail { padding: 0; }
.page-header { margin-bottom: 20px; }
.page-header .title { font-size: 20px; margin: 8px 0 0; color: var(--color-text-primary); }
.card {
  background: var(--color-card);
  border-radius: 8px;
  padding: 20px;
  margin-bottom: 16px;
}
.card-title { font-size: 16px; font-weight: 500; margin-bottom: 16px; color: var(--color-text-primary); }
.info-card {
  display: flex;
  align-items: flex-start;
}
.info-main { display: flex; gap: 24px; }
.cover-wrap { flex-shrink: 0; }
.cover-img { width: 200px; height: 140px; border-radius: 8px; }
.cover-placeholder {
  width: 200px; height: 140px; border-radius: 8px;
  background: var(--color-border-light); display: flex; align-items: center; justify-content: center;
  color: var(--color-text-secondary);
}
.info-text h2 { margin: 0 0 12px; font-size: 18px; }
.info-text p { margin: 6px 0; color: var(--color-text-regular); }
.info-text .label { display: inline-block; width: 80px; color: var(--color-text-secondary); }
.floor-plan { width: 120px; height: 90px; border-radius: 4px; cursor: pointer; }
.summary-card {
  padding: 16px; background: var(--color-bg); border-radius: 8px; text-align: center; margin-bottom: 12px;
}
.summary-card.carbon { background: #e8f8fa; }
.summary-label { font-size: 12px; color: var(--color-text-secondary); margin-bottom: 4px; }
.summary-value { font-size: 20px; font-weight: 600; color: var(--color-primary-dark-2); }
.chart { height: 280px; }
.potential-row { margin-top: 12px; display: flex; gap: 24px; color: var(--color-text-regular); }
</style>
