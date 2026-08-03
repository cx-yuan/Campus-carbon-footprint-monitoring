<template>
  <div class="page">
    <el-card class="import-card">
      <template #header>
        <span>能耗数据批量导入</span>
      </template>
      <el-steps :active="step" finish-status="success" align-center style="margin-bottom:24px">
        <el-step title="选择文件" />
        <el-step title="预检结果" />
        <el-step title="导入完成" />
      </el-steps>
      <div v-if="step === 0">
        <el-upload
          ref="uploadRef"
          :auto-upload="false"
          :limit="1"
          accept=".xlsx,.xls,.csv"
          :on-change="handleFileChange"
          :on-exceed="() => ElMessage.warning('每次仅支持上传一个文件')"
        >
          <el-button type="primary">选择文件</el-button>
          <template #tip>
            <div class="el-upload__tip">支持 Excel(.xlsx/.xls) 或 CSV，列：楼栋编码、记录日期、能耗类型编码、用量</div>
          </template>
        </el-upload>
        <div v-if="selectedFile" class="file-info">
          已选：{{ selectedFile.name }}
          <el-button type="primary" :loading="prevalidating" style="margin-left:16px" @click="doPrevalidate">预检</el-button>
        </div>
      </div>
      <div v-if="step === 1">
        <div class="prevalidate-result">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="总条数">{{ prevalidateResult.total }}</el-descriptions-item>
            <el-descriptions-item label="有效条数">
              <el-tag type="success">{{ prevalidateResult.valid_count }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="无效条数">
              <el-tag type="danger">{{ prevalidateResult.invalid_count }}</el-tag>
            </el-descriptions-item>
          </el-descriptions>
          <div v-if="prevalidateResult.errors && prevalidateResult.errors.length" class="errors-section">
            <h4>错误明细（前100条）</h4>
            <el-table :data="prevalidateResult.errors" size="small" max-height="200" border>
              <el-table-column prop="row_num" label="行号" width="80" />
              <el-table-column prop="error_msg" label="错误信息" />
            </el-table>
          </div>
          <div class="step-actions">
            <el-button @click="step = 0">重新选择</el-button>
            <el-button type="primary" :loading="uploading" :disabled="prevalidateResult.valid_count === 0" @click="doImport">
              确认导入 {{ prevalidateResult.valid_count }} 条
            </el-button>
          </div>
        </div>
      </div>
      <div v-if="step === 2">
        <div class="result" :class="result.ok ? 'success' : 'error'">
          {{ result.msg }}
          <div v-if="result.batch_id" style="margin-top:8px">
            <el-button type="primary" link @click="goBatchDetail(result.batch_id)">查看批次详情</el-button>
            <el-button type="primary" link @click="goAudit">去审核</el-button>
          </div>
          <div v-if="result.errors && result.errors.length" class="errors">
            <div v-for="(e, i) in result.errors" :key="i">{{ e }}</div>
          </div>
        </div>
        <el-button type="primary" style="margin-top:16px" @click="reset">继续导入</el-button>
      </div>
    </el-card>
    <el-card class="template-card">
      <template #header>
        <span>导入模板说明</span>
      </template>
      <el-table :data="templateRows" border size="small" style="width:400px">
        <el-table-column prop="col" label="列名" width="140" />
        <el-table-column prop="desc" label="说明" />
      </el-table>
      <p class="tip">能耗类型编码：electricity(电力)、water(自来水)、gas(燃气)</p>
      <el-button type="primary" link @click="downloadTemplate">下载模板</el-button>
    </el-card>
    <el-card class="batch-card">
      <template #header>
        <div style="display:flex;justify-content:space-between;align-items:center">
          <span>导入批次</span>
          <el-button type="primary" link @click="loadBatches">刷新</el-button>
        </div>
      </template>
      <el-table :data="batches" size="small">
        <el-table-column prop="filename" label="文件名" show-overflow-tooltip />
        <el-table-column prop="import_time" label="导入时间" width="170" />
        <el-table-column prop="success_count" label="成功" width="70" />
        <el-table-column prop="fail_count" label="失败" width="70" />
        <el-table-column prop="status_text" label="状态" width="90" />
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button type="primary" link @click="goBatchDetail(row.id)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { energyApi } from '@/api/energy'
import { importBatchesApi } from '@/api/importBatches'

const router = useRouter()
const step = ref(0)
const uploadRef = ref(null)
const selectedFile = ref(null)
const prevalidating = ref(false)
const uploading = ref(false)
const prevalidateResult = ref({ total: 0, valid_count: 0, invalid_count: 0, errors: [] })
const result = ref({})
const batches = ref([])

const templateRows = [
  { col: '楼栋编码', desc: 'buildings 表中的 code' },
  { col: '记录日期', desc: 'YYYY-MM-DD' },
  { col: '能耗类型编码', desc: 'electricity/water/gas' },
  { col: '用量', desc: '数值' },
]

function handleFileChange(file) {
  selectedFile.value = file.raw
  result.value = {}
  step.value = 0
}

async function doPrevalidate() {
  if (!selectedFile.value) return
  prevalidating.value = true
  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value)
    const res = await energyApi.prevalidateImport(formData)
    if (res.data.code === 0) {
      prevalidateResult.value = res.data.data
      step.value = 1
    } else {
      ElMessage.error(res.data.msg || '预检失败')
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '预检失败')
  } finally {
    prevalidating.value = false
  }
}

async function doImport() {
  if (!selectedFile.value) return
  uploading.value = true
  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value)
    const res = await energyApi.importRecords(formData)
    if (res.data.code === 0) {
      result.value = { ok: true, msg: res.data.msg, batch_id: res.data.data?.batch_id, errors: res.data.data?.errors }
      ElMessage.success(res.data.msg)
      step.value = 2
      selectedFile.value = null
      uploadRef.value?.clearFiles()
      loadBatches()
    } else {
      result.value = { ok: false, msg: res.data.msg, errors: res.data.errors }
      ElMessage.error(res.data.msg)
      step.value = 2
    }
  } catch (e) {
    const msg = e.response?.data?.msg || '导入失败'
    result.value = { ok: false, msg, errors: e.response?.data?.errors }
    ElMessage.error(msg)
    step.value = 2
  } finally {
    uploading.value = false
  }
}

function reset() {
  step.value = 0
  selectedFile.value = null
  result.value = {}
  prevalidateResult.value = { total: 0, valid_count: 0, invalid_count: 0, errors: [] }
  uploadRef.value?.clearFiles()
}

function goBatchDetail(id) {
  router.push(`/energy/import/batches/${id}`)
}

function goAudit() {
  router.push('/energy/audit')
}

async function loadBatches() {
  const res = await importBatchesApi.getList({ per_page: 10 })
  if (res.data.code === 0) batches.value = res.data.data.items || []
}

function downloadTemplate() {
  const csv = '楼栋编码,记录日期,能耗类型编码,用量\nB001,2025-03-01,electricity,1250\nB001,2025-03-01,water,85'
  const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = '能耗导入模板.csv'
  a.click()
  URL.revokeObjectURL(url)
}

onMounted(loadBatches)
</script>

<style scoped>
.page { padding: 0; }
.import-card, .template-card, .batch-card { margin-bottom: 20px; }
.file-info { margin-top: 16px; }
.prevalidate-result { padding: 12px 0; }
.errors-section { margin-top: 16px; }
.errors-section h4 { margin-bottom: 8px; font-size: 14px; }
.step-actions { margin-top: 20px; }
.result { margin-top: 16px; padding: 12px; border-radius: 4px; }
.result.success { background: #f0f9eb; color: #67c23a; }
.result.error { background: #fef0f0; color: #f56c6c; }
.errors { margin-top: 8px; font-size: 12px; max-height: 120px; overflow-y: auto; }
.tip { margin-top: 12px; font-size: 13px; color: var(--color-text-regular); }
</style>
