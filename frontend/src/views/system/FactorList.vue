<template>
  <div class="page">
    <div class="toolbar">
      <el-button type="primary" @click="openDialog()">新增因子</el-button>
      <el-button type="success" @click="openRecalcDialog">触发重算</el-button>
      <el-select v-model="filterEnergyType" placeholder="能源类型" clearable style="width:140px;margin-left:12px" @change="load">
        <el-option v-for="t in energyTypes" :key="t.id" :label="t.name" :value="t.id" />
      </el-select>
      <el-select v-model="filterStatus" placeholder="状态" clearable style="width:100px;margin-left:12px" @change="load">
        <el-option label="启用" :value="1" />
        <el-option label="停用" :value="0" />
      </el-select>
    </div>
    <el-table :data="list" stripe>
      <el-table-column prop="name" label="因子名称" min-width="140" show-overflow-tooltip />
      <el-table-column prop="energy_type_name" label="能源类型" width="100" />
      <el-table-column prop="factor_value" label="因子值" width="120">
        <template #default="{ row }">{{ row.factor_value }} kgCO₂/{{ row.unit }}</template>
      </el-table-column>
      <el-table-column prop="effective_date" label="生效日期" width="110" />
      <el-table-column prop="expire_date" label="失效日期" width="110">
        <template #default="{ row }">{{ row.expire_date || '长期有效' }}</template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="80">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'info'" size="small">{{ row.status === 1 ? '启用' : '停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="version" label="版本" width="70" />
      <el-table-column prop="remark" label="备注" min-width="120" show-overflow-tooltip />
      <el-table-column label="操作" width="220" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link @click="openDialog(row)">编辑</el-button>
          <el-button type="warning" link @click="handleToggle(row)">{{ row.status === 1 ? '停用' : '启用' }}</el-button>
          <el-button type="danger" link @click="handleDelete(row)">删除</el-button>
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

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑因子' : '新增因子'" width="520px" @close="resetForm">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="因子名称" prop="name">
          <el-input v-model="form.name" placeholder="如：电力碳排放因子2024" />
        </el-form-item>
        <el-form-item label="能源类型" prop="energy_type_id">
          <el-select v-model="form.energy_type_id" placeholder="请选择" style="width:100%">
            <el-option v-for="t in energyTypes" :key="t.id" :label="`${t.name} (${t.unit})`" :value="t.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="因子值" prop="factor_value">
          <el-input-number v-model="form.factor_value" :min="0" :precision="6" :step="0.01" style="width:100%" />
        </el-form-item>
        <el-form-item label="单位" prop="unit">
          <el-input v-model="form.unit" placeholder="如：kWh、m³" />
        </el-form-item>
        <el-form-item label="生效日期" prop="effective_date">
          <el-date-picker v-model="form.effective_date" type="date" value-format="YYYY-MM-DD" style="width:100%" />
        </el-form-item>
        <el-form-item label="失效日期">
          <el-date-picker v-model="form.expire_date" type="date" value-format="YYYY-MM-DD" clearable style="width:100%" placeholder="留空表示长期有效" />
        </el-form-item>
        <el-form-item label="状态" v-if="editing">
          <el-radio-group v-model="form.status">
            <el-radio :value="1">启用</el-radio>
            <el-radio :value="0">停用</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="版本号" v-if="editing">
          <el-input-number v-model="form.version" :min="1" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" rows="2" placeholder="数据来源、说明等" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitForm">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="recalcDialogVisible" title="碳排放重算" width="440px">
      <el-form ref="recalcFormRef" :model="recalcForm" label-width="100px">
        <el-form-item label="重算模式">
          <el-radio-group v-model="recalcForm.mode">
            <el-radio value="full">全量重算</el-radio>
            <el-radio value="date_range">按时间范围</el-radio>
            <el-radio value="building">按楼栋</el-radio>
          </el-radio-group>
        </el-form-item>
        <template v-if="recalcForm.mode === 'date_range'">
          <el-form-item label="开始日期" prop="start_date">
            <el-date-picker v-model="recalcForm.start_date" type="date" value-format="YYYY-MM-DD" style="width:100%" />
          </el-form-item>
          <el-form-item label="结束日期" prop="end_date">
            <el-date-picker v-model="recalcForm.end_date" type="date" value-format="YYYY-MM-DD" style="width:100%" />
          </el-form-item>
        </template>
        <el-form-item v-if="recalcForm.mode === 'building'" label="楼栋" prop="building_id">
          <el-select v-model="recalcForm.building_id" placeholder="请选择楼栋" filterable style="width:100%">
            <el-option v-for="b in buildings" :key="b.id" :label="b.name" :value="b.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="recalcDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="recalcLoading" @click="doRecalc">执行重算</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '@/api/request'
import { factorsApi } from '@/api/factors'
import { campusApi } from '@/api/campus'

const list = ref([])
const page = ref(1)
const perPage = ref(20)
const total = ref(0)
const energyTypes = ref([])
const buildings = ref([])
const filterEnergyType = ref(null)
const filterStatus = ref(null)
const dialogVisible = ref(false)
const editing = ref(false)
const submitting = ref(false)
const formRef = ref(null)
const recalcDialogVisible = ref(false)
const recalcLoading = ref(false)
const recalcFormRef = ref(null)

const form = reactive({
  id: null,
  name: '',
  energy_type_id: null,
  factor_value: 0.5,
  unit: 'kWh',
  effective_date: '',
  expire_date: null,
  status: 1,
  version: 1,
  remark: '',
})
const rules = {
  energy_type_id: [{ required: true, message: '请选择能源类型', trigger: 'change' }],
  factor_value: [{ required: true, message: '请输入因子值', trigger: 'blur' }],
  unit: [{ required: true, message: '请输入单位', trigger: 'blur' }],
  effective_date: [{ required: true, message: '请选择生效日期', trigger: 'change' }],
}

const recalcForm = reactive({
  mode: 'full',
  start_date: '',
  end_date: '',
  building_id: null,
})

async function load() {
  const res = await factorsApi.getList({
    page: page.value,
    per_page: perPage.value,
    energy_type_id: filterEnergyType.value || undefined,
    status: filterStatus.value,
  })
  if (res.data.code === 0) {
    list.value = res.data.data.items || []
    total.value = res.data.data.total || 0
  }
}

async function loadEnergyTypes() {
  const res = await request.get('/dict/energy-types')
  if (res.data.code === 0) energyTypes.value = res.data.data || []
}

async function loadBuildings() {
  const res = await campusApi.getBuildings({ per_page: 500 })
  if (res.data.code === 0) buildings.value = res.data.data.items || []
}

function openDialog(row) {
  editing.value = !!row
  if (row) {
    form.id = row.id
    form.name = row.name || ''
    form.energy_type_id = row.energy_type_id
    form.factor_value = row.factor_value
    form.unit = row.unit || ''
    form.effective_date = row.effective_date || ''
    form.expire_date = row.expire_date || null
    form.status = row.status
    form.version = row.version || 1
    form.remark = row.remark || ''
  } else {
    form.effective_date = new Date().toISOString().slice(0, 10)
    const et = energyTypes.value[0]
    if (et) {
      form.energy_type_id = et.id
      form.unit = et.unit || 'kWh'
    }
  }
  dialogVisible.value = true
}

function resetForm() {
  form.id = null
  form.name = ''
  form.energy_type_id = null
  form.factor_value = 0.5
  form.unit = 'kWh'
  form.effective_date = ''
  form.expire_date = null
  form.status = 1
  form.version = 1
  form.remark = ''
}

async function submitForm() {
  await formRef.value?.validate().catch(() => {})
  submitting.value = true
  try {
    const payload = {
      name: form.name || undefined,
      energy_type_id: form.energy_type_id,
      factor_value: form.factor_value,
      unit: form.unit,
      effective_date: form.effective_date,
      expire_date: form.expire_date || undefined,
      remark: form.remark || undefined,
    }
    if (editing.value) {
      payload.status = form.status
      payload.version = form.version
      await factorsApi.update(form.id, payload)
      ElMessage.success('更新成功')
    } else {
      await factorsApi.create(payload)
      ElMessage.success('新增成功')
    }
    dialogVisible.value = false
    load()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '操作失败')
  } finally {
    submitting.value = false
  }
}

async function handleToggle(row) {
  const action = row.status === 1 ? '停用' : '启用'
  await ElMessageBox.confirm(`确定${action}该因子吗？`, '提示', { type: 'warning' })
  try {
    await factorsApi.toggle(row.id)
    ElMessage.success('操作成功')
    load()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '操作失败')
  }
}

async function handleDelete(row) {
  await ElMessageBox.confirm('确定删除该因子吗？删除后无法恢复。', '提示', { type: 'warning' })
  try {
    await factorsApi.delete(row.id)
    ElMessage.success('删除成功')
    load()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '删除失败')
  }
}

function openRecalcDialog() {
  recalcForm.mode = 'full'
  recalcForm.start_date = ''
  recalcForm.end_date = ''
  recalcForm.building_id = null
  loadBuildings()
  recalcDialogVisible.value = true
}

async function doRecalc() {
  if (recalcForm.mode === 'date_range' && (!recalcForm.start_date || !recalcForm.end_date)) {
    ElMessage.warning('请选择开始和结束日期')
    return
  }
  if (recalcForm.mode === 'building' && !recalcForm.building_id) {
    ElMessage.warning('请选择楼栋')
    return
  }
  recalcLoading.value = true
  try {
    const payload = { mode: recalcForm.mode }
    if (recalcForm.mode === 'date_range') {
      payload.start_date = recalcForm.start_date
      payload.end_date = recalcForm.end_date
    }
    if (recalcForm.mode === 'building') {
      payload.building_id = recalcForm.building_id
    }
    const res = await factorsApi.recalc(payload)
    if (res.data.code === 0) {
      ElMessage.success(res.data.msg)
      recalcDialogVisible.value = false
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '重算失败')
  } finally {
    recalcLoading.value = false
  }
}

onMounted(() => {
  loadEnergyTypes()
  load()
})
</script>

<style scoped>
.page { padding: 0; }
.toolbar { margin-bottom: 16px; }
.pagination-center { margin-top: 16px; display: flex; justify-content: center; }
</style>
