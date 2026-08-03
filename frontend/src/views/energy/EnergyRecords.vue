<template>
  <div class="page">
    <div class="toolbar">
      <el-button v-permission="'create'" type="primary" @click="openDialog()">手工录入</el-button>
      <el-button type="success" :href="exportUrl" download target="_blank">导出CSV</el-button>
      <el-select v-model="filterBuilding" placeholder="楼栋" clearable style="width:160px;margin-left:12px" @change="load">
        <el-option v-for="b in buildings" :key="b.id" :label="b.name" :value="b.id" />
      </el-select>
      <el-date-picker
        v-model="filterDate"
        type="date"
        placeholder="记录日期"
        value-format="YYYY-MM-DD"
        style="margin-left:12px"
        @change="load"
      />
      <el-select v-model="filterEnergyType" placeholder="能耗类型" clearable style="width:120px;margin-left:12px" @change="load">
        <el-option v-for="t in energyTypes" :key="t.id" :label="t.name" :value="t.id" />
      </el-select>
    </div>
    <el-table :data="list" stripe>
      <el-table-column prop="building_name" label="楼栋" min-width="130" />
      <el-table-column prop="energy_type_name" label="能耗类型" width="95" />
      <el-table-column prop="value" label="用量" width="115">
        <template #default="{ row }">{{ row.value }} {{ row.unit || '' }}</template>
      </el-table-column>
      <el-table-column prop="record_date" label="记录日期" width="108" />
      <el-table-column prop="remark" label="备注" width="100" show-overflow-tooltip />
      <el-table-column label="操作" width="140" fixed="right" align="center">
        <template #default="{ row }">
          <span class="table-actions">
            <el-button v-permission="'edit'" type="primary" link @click="openDialog(row)">编辑</el-button>
            <el-button v-permission="'delete'" type="danger" link @click="handleDelete(row)">删除</el-button>
          </span>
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

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑能耗' : '手工录入能耗'" width="480px" @close="resetForm">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="楼栋" prop="building_id">
          <el-select v-model="form.building_id" placeholder="请选择楼栋" style="width:100%">
            <el-option v-for="b in buildings" :key="b.id" :label="b.name" :value="b.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="能耗类型" prop="energy_type_id">
          <el-select v-model="form.energy_type_id" placeholder="请选择" style="width:100%">
            <el-option v-for="t in energyTypes" :key="t.id" :label="`${t.name} (${t.unit})`" :value="t.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="用量" prop="value">
          <el-input-number v-model="form.value" :min="0" :precision="4" style="width:100%" />
        </el-form-item>
        <el-form-item label="记录日期" prop="record_date">
          <el-date-picker v-model="form.record_date" type="date" value-format="YYYY-MM-DD" style="width:100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" rows="2" placeholder="备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitForm">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed } from 'vue'
import request from '@/api/request'
import { campusApi } from '@/api/campus'
import { energyApi } from '@/api/energy'

const buildings = ref([])
const energyTypes = ref([])
const list = ref([])
const page = ref(1)
const perPage = ref(20)
const total = ref(0)
const filterBuilding = ref(null)
const filterDate = ref(null)
const filterEnergyType = ref(null)
const dialogVisible = ref(false)
const editing = ref(false)
const submitting = ref(false)
const formRef = ref(null)
const form = reactive({
  id: null, building_id: null, energy_type_id: null, value: null, record_date: '', remark: '',
})
const rules = {
  building_id: [{ required: true, message: '请选择楼栋', trigger: 'change' }],
  energy_type_id: [{ required: true, message: '请选择能耗类型', trigger: 'change' }],
  value: [{ required: true, message: '请输入用量', trigger: 'blur' }],
  record_date: [{ required: true, message: '请选择记录日期', trigger: 'change' }],
}

async function loadBuildings() {
  const res = await campusApi.getBuildings({ per_page: 500 })
  if (res.data.code === 0) buildings.value = res.data.data.items
}

async function loadEnergyTypes() {
  const res = await request.get('/dict/energy-types')
  if (res.data.code === 0) energyTypes.value = res.data.data
}

async function load() {
  const res = await energyApi.getRecords({
    page: page.value,
    per_page: perPage.value,
    building_id: filterBuilding.value || undefined,
    record_date: filterDate.value || undefined,
    energy_type_id: filterEnergyType.value || undefined,
  })
  if (res.data.code === 0) {
    list.value = res.data.data.items
    total.value = res.data.data.total
  }
}

function openDialog(row) {
  editing.value = !!row
  if (row) {
    form.id = row.id
    form.building_id = row.building_id
    form.energy_type_id = row.energy_type_id
    form.value = row.value
    form.record_date = row.record_date
    form.remark = row.remark || ''
  } else {
    form.record_date = new Date().toISOString().slice(0, 10)
  }
  dialogVisible.value = true
}

function resetForm() {
  form.id = null
  form.building_id = null
  form.energy_type_id = null
  form.value = null
  form.record_date = ''
  form.remark = ''
}

async function submitForm() {
  await formRef.value?.validate().catch(() => {})
  submitting.value = true
  try {
    if (editing.value) {
      await energyApi.updateRecord(form.id, form)
      ElMessage.success('更新成功')
    } else {
      await energyApi.createRecord(form)
      ElMessage.success('录入成功')
    }
    dialogVisible.value = false
    load()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '操作失败')
  } finally {
    submitting.value = false
  }
}

async function handleDelete(row) {
  await ElMessageBox.confirm('确定删除该记录吗？', '提示', { type: 'warning' })
  try {
    await energyApi.deleteRecord(row.id)
    ElMessage.success('删除成功')
    load()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '删除失败')
  }
}

const exportUrl = computed(() => {
  const params = {}
  if (filterBuilding.value) params.building_id = filterBuilding.value
  if (filterDate.value) params.start_date = params.end_date = filterDate.value
  const q = new URLSearchParams(params).toString()
  return '/api/energy/records/export' + (q ? '?' + q : '')
})

onMounted(() => {
  loadBuildings()
  loadEnergyTypes()
  load()
})
</script>

<style scoped>
.page { padding: 0; }
.toolbar { margin-bottom: 16px; }
.table-actions { display: inline-flex; gap: 8px; }
</style>
