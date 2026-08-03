<template>
  <div class="page">
    <div class="toolbar">
      <el-button type="success" :disabled="!selectedIds.length" @click="batchApprove">批量通过</el-button>
      <el-button type="danger" :disabled="!selectedIds.length" @click="batchReject">批量驳回</el-button>
      <el-select v-model="filterBuilding" placeholder="楼栋" clearable style="width:160px;margin-left:12px" @change="load">
        <el-option v-for="b in buildings" :key="b.id" :label="b.name" :value="b.id" />
      </el-select>
      <el-select v-model="filterBatchId" placeholder="批次" clearable style="width:160px;margin-left:12px" @change="load">
        <el-option v-for="b in batches" :key="b.id" :label="b.filename" :value="b.id" />
      </el-select>
    </div>
    <el-table :data="list" stripe @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="50" />
      <el-table-column prop="building_name" label="楼栋" min-width="120" />
      <el-table-column prop="energy_type_name" label="能耗类型" width="100" />
      <el-table-column prop="value" label="用量" width="100">
        <template #default="{ row }">{{ row.value }} {{ row.unit || '' }}</template>
      </el-table-column>
      <el-table-column prop="record_date" label="记录日期" width="110" />
      <el-table-column prop="import_batch_id" label="批次ID" width="80" />
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{ row }">
          <el-button type="success" link @click="singleApprove(row)">通过</el-button>
          <el-button type="danger" link @click="singleReject(row)">驳回</el-button>
        </template>
      </el-table-column>
    </el-table>
    <div class="pagination-center">
      <el-pagination
        :current-page="page"
        :page-size="perPage"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next"
        @current-change="page = $event; load()"
        @size-change="perPage = $event; load()"
      />
    </div>

    <el-dialog v-model="remarkDialogVisible" :title="remarkAction === 'approve' ? '通过备注' : '驳回备注'" width="400px">
      <el-input v-model="remarkText" type="textarea" rows="3" placeholder="选填" />
      <template #footer>
        <el-button @click="remarkDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmRemarkAction">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { auditApi } from '@/api/audit'
import { campusApi } from '@/api/campus'
import { importBatchesApi } from '@/api/importBatches'

const list = ref([])
const page = ref(1)
const perPage = ref(20)
const total = ref(0)
const buildings = ref([])
const batches = ref([])
const filterBuilding = ref(null)
const filterBatchId = ref(null)
const selectedIds = ref([])
const remarkDialogVisible = ref(false)
const remarkText = ref('')
const remarkAction = ref('approve')
const pendingBatchIds = ref([])

async function load() {
  const res = await auditApi.getPending({
    page: page.value,
    per_page: perPage.value,
    building_id: filterBuilding.value || undefined,
    batch_id: filterBatchId.value || undefined,
  })
  if (res.data.code === 0) {
    list.value = res.data.data.items || []
    total.value = res.data.data.total || 0
  }
}

async function loadBuildings() {
  const res = await campusApi.getBuildings({ per_page: 500 })
  if (res.data.code === 0) buildings.value = res.data.data.items || []
}

async function loadBatches() {
  const res = await importBatchesApi.getList({ per_page: 100 })
  if (res.data.code === 0) batches.value = res.data.data.items || []
}

function handleSelectionChange(rows) {
  selectedIds.value = rows.map((r) => r.id)
}

function batchApprove() {
  remarkAction.value = 'approve'
  remarkText.value = ''
  remarkDialogVisible.value = true
}

function batchReject() {
  remarkAction.value = 'reject'
  remarkText.value = ''
  remarkDialogVisible.value = true
}

async function confirmRemarkAction() {
  if (remarkAction.value === 'approve') {
    const res = await auditApi.batchApprove({ ids: selectedIds.value, remark: remarkText.value })
    if (res.data.code === 0) {
      ElMessage.success(res.data.msg)
      remarkDialogVisible.value = false
      load()
    }
  } else {
    const res = await auditApi.batchReject({ ids: selectedIds.value, remark: remarkText.value })
    if (res.data.code === 0) {
      ElMessage.success(res.data.msg)
      remarkDialogVisible.value = false
      load()
    }
  }
}

async function singleApprove(row) {
  await ElMessageBox.confirm('确定通过该条记录？', '提示', { type: 'info' })
  const res = await auditApi.singleApprove(row.id, { remark: '' })
  if (res.data.code === 0) {
    ElMessage.success('已通过')
    load()
  }
}

async function singleReject(row) {
  await ElMessageBox.confirm('确定驳回该条记录？', '提示', { type: 'warning' })
  const res = await auditApi.singleReject(row.id, { remark: '' })
  if (res.data.code === 0) {
    ElMessage.success('已驳回')
    load()
  }
}

import { useRoute } from 'vue-router'
const route = useRoute()

onMounted(() => {
  loadBuildings()
  loadBatches()
  if (route.query.batch_id) filterBatchId.value = parseInt(route.query.batch_id)
  load()
})
</script>

<style scoped>
.page { padding: 0; }
.toolbar { margin-bottom: 16px; }
.pagination-center { margin-top: 16px; display: flex; justify-content: center; }
</style>
