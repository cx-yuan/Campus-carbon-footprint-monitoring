<template>
  <div class="report-center">
    <!-- 筛选区 -->
    <div class="filter-card">
      <div class="filter-row">
        <el-select v-model="reportType" placeholder="报表类型" style="width:180px" @change="onReportTypeChange">
          <el-option v-for="t in reportTypes" :key="t.value" :label="t.label" :value="t.value" />
        </el-select>
        <el-date-picker
          v-if="reportType !== 'potential'"
          v-model="dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          value-format="YYYY-MM-DD"
          style="width:260px"
        />
        <el-select v-else v-model="months" placeholder="统计月数" style="width:140px">
          <el-option label="近6个月" :value="6" />
          <el-option label="近12个月" :value="12" />
          <el-option label="近24个月" :value="24" />
        </el-select>
        <el-select v-model="filterDepartment" placeholder="院系" clearable filterable style="width:140px">
          <el-option v-for="d in departments" :key="d.id" :label="d.name" :value="d.id" />
        </el-select>
        <el-select v-model="filterArea" placeholder="区域" clearable filterable style="width:140px">
          <el-option v-for="a in areas" :key="a.id" :label="a.name" :value="a.id" />
        </el-select>
        <el-select v-model="filterBuilding" placeholder="楼栋" clearable filterable style="width:160px">
          <el-option v-for="b in buildings" :key="b.id" :label="b.name" :value="b.id" />
        </el-select>
        <el-select v-if="reportType !== 'anomaly'" v-model="filterEnergyType" placeholder="能耗类型" clearable style="width:120px">
          <el-option v-for="e in energyTypes" :key="e.id" :label="e.name" :value="e.id" />
        </el-select>
        <el-button type="primary" :loading="loading" @click="loadReport">查询</el-button>
      </div>
    </div>

    <!-- 操作栏 -->
    <div class="toolbar">
      <span class="report-title">{{ reportTitle }}</span>
      <div>
        <el-button type="success" :loading="exporting" :disabled="!rows.length" @click="handleExport">
          导出 Excel
        </el-button>
        <el-button :disabled="!rows.length" @click="handlePrint">打印</el-button>
      </div>
    </div>

    <!-- 表格区 -->
    <div ref="tableWrapRef" class="table-wrap">
      <el-table
        v-loading="loading"
        :data="rows"
        stripe
        border
        class="report-table"
      >
        <el-table-column
          v-for="col in columns"
          :key="col.prop"
          :prop="col.prop"
          :label="col.label"
          :min-width="col.prop === 'message' || col.prop === 'handle_remark' ? 180 : 100"
          show-overflow-tooltip
        />
      </el-table>
      <el-empty v-if="!loading && !rows.length" description="暂无数据，请选择筛选条件后查询" />
    </div>

    <!-- 打印用隐藏区域 -->
    <div ref="printAreaRef" class="print-area" style="display:none">
      <h2>{{ reportTitle }}</h2>
      <table class="print-table">
        <thead>
          <tr>
            <th v-for="col in columns" :key="col.prop">{{ col.label }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, i) in rows" :key="i">
            <td v-for="col in columns" :key="col.prop">{{ row[col.prop] }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { reportsApi } from '@/api/reports'
import request from '@/api/request'

const reportTypes = [
  { value: 'energy', label: '能耗统计报表' },
  { value: 'carbon', label: '碳排放统计报表' },
  { value: 'ranking', label: '楼栋排名报表' },
  { value: 'anomaly', label: '异常预警报表' },
  { value: 'potential', label: '节能潜力分析报表' },
]

const reportType = ref('energy')
const dateRange = ref(null)
const months = ref(12)
const filterDepartment = ref(null)
const filterArea = ref(null)
const filterBuilding = ref(null)
const filterEnergyType = ref(null)

const loading = ref(false)
const exporting = ref(false)
const columns = ref([])
const rows = ref([])
const reportTitle = ref('')
const tableWrapRef = ref(null)
const printAreaRef = ref(null)

const departments = ref([])
const areas = ref([])
const buildings = ref([])
const energyTypes = ref([])

function setDefaultDateRange() {
  const end = new Date()
  const start = new Date(end.getFullYear(), end.getMonth(), 1)
  dateRange.value = [start.toISOString().slice(0, 10), end.toISOString().slice(0, 10)]
}

function onReportTypeChange() {
  if (reportType.value === 'potential') {
    dateRange.value = null
  } else {
    setDefaultDateRange()
  }
  columns.value = []
  rows.value = []
}

function buildParams() {
  const p = { report_type: reportType.value }
  if (reportType.value === 'potential') {
    p.months = months.value
  } else {
    if (dateRange.value && dateRange.value.length === 2) {
      p.start_date = dateRange.value[0]
      p.end_date = dateRange.value[1]
    }
  }
  if (filterDepartment.value) p.department_id = filterDepartment.value
  if (filterArea.value) p.area_id = filterArea.value
  if (filterBuilding.value) p.building_ids = [filterBuilding.value]
  if (filterEnergyType.value) p.energy_type_id = filterEnergyType.value
  return p
}

async function loadReport() {
  loading.value = true
  try {
    const res = await reportsApi.query(buildParams())
    if (res.data.code === 0) {
      const d = res.data.data
      columns.value = d.columns || []
      rows.value = d.rows || []
      reportTitle.value = d.report_title || reportTypes.find(t => t.value === reportType.value)?.label || ''
    } else {
      ElMessage.error(res.data.msg || '查询失败')
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '查询失败')
  } finally {
    loading.value = false
  }
}

async function handleExport() {
  exporting.value = true
  try {
    const res = await reportsApi.exportExcel(buildParams())
    const blob = res.data
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${reportTitle.value}_${new Date().toISOString().slice(0, 10)}.xlsx`
    a.click()
    window.URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch (e) {
    if (e.response?.data instanceof Blob) {
      const text = await e.response.data.text()
      try {
        const err = JSON.parse(text)
        ElMessage.error(err.msg || '导出失败')
      } catch {
        ElMessage.error('导出失败')
      }
    } else {
      ElMessage.error(e.response?.data?.msg || '导出失败')
    }
  } finally {
    exporting.value = false
  }
}

function handlePrint() {
  const printContent = printAreaRef.value?.innerHTML
  if (!printContent) return
  const win = window.open('', '_blank')
  win.document.write(`
    <!DOCTYPE html>
    <html>
    <head><meta charset="utf-8"><title>${reportTitle.value}</title>
    <style>
      body{font-family:Microsoft YaHei,sans-serif;padding:20px;}
      h2{text-align:center;margin-bottom:16px;}
      .print-table{width:100%;border-collapse:collapse;}
      .print-table th,.print-table td{border:1px solid #ddd;padding:8px;text-align:left;}
      .print-table th{background:#f5f5f5;}
    </style>
    </head>
    <body>${printContent}</body>
    </html>
  `)
  win.document.close()
  win.focus()
  setTimeout(() => {
    win.print()
    win.close()
  }, 250)
}

async function loadOptions() {
  const [dRes, aRes, bRes, eRes] = await Promise.all([
    request.get('/campus/departments'),
    request.get('/campus/areas', { params: { per_page: 200 } }),
    request.get('/campus/buildings', { params: { per_page: 200 } }),
    request.get('/dict/energy-types'),
  ])
  if (dRes.data.code === 0) departments.value = dRes.data.data || []
  if (aRes.data.code === 0) areas.value = aRes.data.data?.items || aRes.data.data || []
  if (bRes.data.code === 0) buildings.value = bRes.data.data?.items || bRes.data.data || []
  if (eRes.data.code === 0) energyTypes.value = eRes.data.data || []
}

onMounted(() => {
  loadOptions()
  setDefaultDateRange()
})
</script>

<style scoped>
.report-center { padding: 0; }
.filter-card {
  background: var(--color-card);
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 16px;
}
.filter-row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
}
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}
.report-title { font-size: 16px; font-weight: 500; }
.table-wrap {
  background: var(--color-card);
  border-radius: 8px;
  padding: 16px;
  min-height: 200px;
}
.print-table { font-size: 12px; }
</style>
