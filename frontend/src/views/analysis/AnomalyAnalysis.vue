<template>
  <div class="page">
    <div class="toolbar">
      <el-button v-permission="'recalc'" type="primary" :loading="detecting" @click="openDetectDialog">执行检测</el-button>
      <el-select v-model="filterStatus" placeholder="状态" clearable style="width:110px;margin-left:12px" @change="load">
        <el-option v-for="s in statusOptions" :key="s.value" :label="s.label" :value="s.value" />
      </el-select>
      <el-select v-model="filterLevel" placeholder="等级" clearable style="width:100px;margin-left:12px" @change="load">
        <el-option v-for="l in levelOptions" :key="l.value" :label="l.label" :value="l.value" />
      </el-select>
      <el-select v-model="filterBuilding" placeholder="楼栋" clearable filterable style="width:160px;margin-left:12px" @change="load">
        <el-option v-for="b in buildings" :key="b.id" :label="b.name" :value="b.id" />
      </el-select>
    </div>
    <el-table :data="list" stripe>
      <el-table-column prop="title" label="标题" min-width="160" show-overflow-tooltip />
      <el-table-column prop="alert_type_name" label="类型" width="100" />
      <el-table-column prop="level" label="等级" width="80">
        <template #default="{ row }">
          <el-tag :type="levelTagType(row.level)" size="small">{{ levelLabel(row.level) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="building_name" label="楼栋" width="120" />
      <el-table-column prop="alert_date" label="时间" width="120" />
      <el-table-column prop="message" label="描述" show-overflow-tooltip />
      <el-table-column prop="status" label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link @click="openDetail(row)">详情</el-button>
          <el-button v-if="row.status !== 2 && row.status !== 3" v-permission="'edit'" type="primary" link @click="openHandle(row)">
            处理
          </el-button>
        </template>
      </el-table-column>
    </el-table>
    <div class="pagination-center">
      <el-pagination
        :current-page="page"
        :page-size="perPage"
        :total="total"
        layout="total, prev, pager, next"
        @current-change="page = $event; load()"
      />
    </div>

    <!-- 详情抽屉 -->
    <el-drawer v-model="detailVisible" title="预警详情" size="420px">
      <template v-if="detail">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="标题">{{ detail.title || '-' }}</el-descriptions-item>
          <el-descriptions-item label="预警类型">{{ detail.alert_type_name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="等级">
            <el-tag :type="levelTagType(detail.level)" size="small">{{ levelLabel(detail.level) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="楼栋">{{ detail.building_name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="时间">{{ detail.alert_date || '-' }}</el-descriptions-item>
          <el-descriptions-item label="描述">{{ detail.message || '-' }}</el-descriptions-item>
          <el-descriptions-item label="阈值">{{ detail.threshold ?? '-' }}</el-descriptions-item>
          <el-descriptions-item label="实际值">{{ detail.actual_value ?? '-' }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="statusTagType(detail.status)" size="small">{{ statusLabel(detail.status) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="处理人">{{ detail.handled_by ?? '-' }}</el-descriptions-item>
          <el-descriptions-item label="处理时间">{{ detail.handled_at || '-' }}</el-descriptions-item>
          <el-descriptions-item label="处理意见">{{ detail.handle_remark || '-' }}</el-descriptions-item>
        </el-descriptions>
        <div v-if="detail.status !== 2 && detail.status !== 3" class="drawer-footer">
          <el-button v-permission="'edit'" type="primary" @click="openHandle(detail)">去处理</el-button>
        </div>
      </template>
    </el-drawer>

    <!-- 处理弹窗 -->
    <el-dialog v-model="handleVisible" title="处理预警" width="480px">
      <el-form ref="handleFormRef" :model="handleForm" label-width="90px">
        <el-form-item label="处理状态" prop="status">
          <el-radio-group v-model="handleForm.status">
            <el-radio :value="1">处理中</el-radio>
            <el-radio :value="2">已处理</el-radio>
            <el-radio :value="3">已忽略</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="处理意见" prop="handle_remark">
          <el-input v-model="handleForm.handle_remark" type="textarea" :rows="4" placeholder="请输入处理意见" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="handleVisible = false">取消</el-button>
        <el-button type="primary" :loading="handleSubmitting" @click="submitHandle">确定</el-button>
      </template>
    </el-dialog>

    <!-- 执行检测弹窗 -->
    <el-dialog v-model="detectVisible" title="执行异常检测" width="420px">
      <el-form :model="detectForm" label-width="100px">
        <el-form-item label="检测日期">
          <el-date-picker
            v-model="detectDateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
            style="width:100%"
          />
        </el-form-item>
        <el-form-item>
          <el-text type="info">打开窗口时已默认最近 30 天（覆盖常见历史能耗）；清空日期则只检测当天。</el-text>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="detectVisible = false">取消</el-button>
        <el-button type="primary" :loading="detecting" @click="runDetect">开始检测</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { analysisApi } from '@/api/analysis'
import request from '@/api/request'

const list = ref([])
const page = ref(1)
const perPage = ref(20)
const total = ref(0)
const filterStatus = ref(null)
const filterLevel = ref(null)
const filterBuilding = ref(null)
const buildings = ref([])
const detecting = ref(false)
const detailVisible = ref(false)
const detail = ref(null)
const handleVisible = ref(false)
const handleFormRef = ref(null)
const handleSubmitting = ref(false)
const detectVisible = ref(false)
const detectDateRange = ref(null)

const statusOptions = [
  { value: 0, label: '待处理' },
  { value: 1, label: '处理中' },
  { value: 2, label: '已处理' },
  { value: 3, label: '已忽略' },
]
const levelOptions = [
  { value: 1, label: '低' },
  { value: 2, label: '中' },
  { value: 3, label: '高' },
  { value: 4, label: '严重' },
  { value: 5, label: '紧急' },
]

const handleForm = reactive({
  id: null,
  status: 2,
  handle_remark: '',
})
const detectForm = reactive({})

function levelLabel(v) {
  const m = { 1: '低', 2: '中', 3: '高', 4: '严重', 5: '紧急' }
  return m[v] ?? '中'
}
function levelTagType(v) {
  const t = { 1: 'info', 2: '', 3: 'warning', 4: 'danger', 5: 'danger' }
  return t[v] || ''
}
function statusLabel(v) {
  const m = { 0: '待处理', 1: '处理中', 2: '已处理', 3: '已忽略' }
  return m[v] ?? '待处理'
}
function statusTagType(v) {
  const t = { 0: 'warning', 1: 'primary', 2: 'success', 3: 'info' }
  return t[v] || ''
}

async function load() {
  const res = await analysisApi.getAnomalyList({
    page: page.value,
    per_page: perPage.value,
    status: filterStatus.value,
    level: filterLevel.value,
    building_id: filterBuilding.value,
  })
  if (res.data.code === 0) {
    list.value = res.data.data.items
    total.value = res.data.data.total
  }
}

async function loadBuildings() {
  const res = await request.get('/campus/buildings', { params: { per_page: 200 } })
  if (res.data.code === 0) buildings.value = res.data.data?.items || res.data.data || []
}

function openDetail(row) {
  detail.value = { ...row }
  detailVisible.value = true
  analysisApi.getAnomalyDetail(row.id).then(res => {
    if (res.data.code === 0) detail.value = res.data.data
  })
}

function openHandle(row) {
  handleForm.id = row.id
  handleForm.status = 2
  handleForm.handle_remark = row.handle_remark || ''
  handleVisible.value = true
  detailVisible.value = false
}

async function submitHandle() {
  handleSubmitting.value = true
  try {
    await analysisApi.handleAnomaly(handleForm.id, {
      status: handleForm.status,
      handle_remark: handleForm.handle_remark,
    })
    ElMessage.success('已更新')
    handleVisible.value = false
    load()
    if (detail.value?.id === handleForm.id) {
      detail.value = { ...detail.value, status: handleForm.status, handle_remark: handleForm.handle_remark }
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '操作失败')
  } finally {
    handleSubmitting.value = false
  }
}

function openDetectDialog() {
  const end = new Date()
  const start = new Date()
  start.setDate(end.getDate() - 30)
  const fmt = (d) => {
    const y = d.getFullYear()
    const m = String(d.getMonth() + 1).padStart(2, '0')
    const day = String(d.getDate()).padStart(2, '0')
    return `${y}-${m}-${day}`
  }
  detectDateRange.value = [fmt(start), fmt(end)]
  detectVisible.value = true
}

async function runDetect() {
  detecting.value = true
  try {
    const payload = {}
    if (detectDateRange.value && Array.isArray(detectDateRange.value) && detectDateRange.value.length === 2) {
      payload.start_date = detectDateRange.value[0]
      payload.end_date = detectDateRange.value[1]
    }
    const res = await analysisApi.detectAnomaly(payload)
    if (res.data.code === 0) {
      ElMessage.success(res.data.msg)
      detectVisible.value = false
      load()
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '检测失败')
  } finally {
    detecting.value = false
  }
}

onMounted(() => {
  load()
  loadBuildings()
})
</script>

<style scoped>
.page { padding: 0; }
.toolbar { margin-bottom: 16px; }
.drawer-footer { margin-top: 20px; }
</style>
