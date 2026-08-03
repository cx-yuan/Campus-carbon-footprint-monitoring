<template>
  <div class="page">
    <el-page-header @back="goBack" title="返回" />
    <el-card v-if="detail" class="detail-card">
      <template #header>
        <span>批次详情：{{ detail.filename }}</span>
      </template>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="总条数">{{ detail.total_count }}</el-descriptions-item>
        <el-descriptions-item label="成功">{{ detail.success_count }}</el-descriptions-item>
        <el-descriptions-item label="失败">{{ detail.fail_count }}</el-descriptions-item>
        <el-descriptions-item label="状态">{{ detail.status === 2 ? '全部成功' : detail.status === 1 ? '部分成功' : '失败' }}</el-descriptions-item>
        <el-descriptions-item label="导入时间">{{ detail.import_time }}</el-descriptions-item>
        <el-descriptions-item label="导入人">{{ detail.user_name }}</el-descriptions-item>
      </el-descriptions>
      <div v-if="detail.errors?.length" class="errors-section">
        <h4>错误明细</h4>
        <el-table :data="detail.errors" size="small" border max-height="200">
          <el-table-column prop="row_num" label="行号" width="80" />
          <el-table-column prop="error_msg" label="错误信息" />
        </el-table>
      </div>
      <div v-if="detail.records?.length" class="records-section">
        <h4>导入记录（前500条）</h4>
        <el-table :data="detail.records" size="small" border>
          <el-table-column prop="building_name" label="楼栋" />
          <el-table-column prop="energy_type_name" label="能耗类型" />
          <el-table-column prop="value" label="用量" />
          <el-table-column prop="record_date" label="日期" />
          <el-table-column prop="audit_status" label="审核状态" width="90">
            <template #default="{ row }">
              <el-tag :type="row.audit_status === 1 ? 'success' : row.audit_status === 2 ? 'danger' : 'warning'" size="small">
                {{ row.audit_status === 1 ? '已通过' : row.audit_status === 2 ? '已驳回' : '待审核' }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
        <el-button type="primary" style="margin-top:12px" @click="goAudit">去审核</el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { importBatchesApi } from '@/api/importBatches'

const route = useRoute()
const router = useRouter()
const detail = ref(null)

const batchId = computed(() => route.params.id)

async function load() {
  const res = await importBatchesApi.getDetail(batchId.value)
  if (res.data.code === 0) detail.value = res.data.data
}

function goBack() {
  router.push('/energy/import')
}

function goAudit() {
  router.push({ path: '/energy/audit', query: { batch_id: batchId.value } })
}

onMounted(load)
</script>

<style scoped>
.page { padding: 0; }
.detail-card { margin-top: 16px; }
.errors-section, .records-section { margin-top: 24px; }
.errors-section h4, .records-section h4 { margin-bottom: 12px; font-size: 14px; }
</style>
