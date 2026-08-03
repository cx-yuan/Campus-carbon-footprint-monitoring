<template>
  <div class="page">
    <div class="toolbar">
      <el-button v-permission="'edit'" type="primary" @click="openForm()">新增规则</el-button>
      <el-select v-model="filterRuleType" placeholder="规则类型" clearable style="width:140px;margin-left:12px" @change="load">
        <el-option v-for="t in ruleTypes" :key="t.value" :label="t.label" :value="t.value" />
      </el-select>
      <el-select v-model="filterActive" placeholder="启用状态" clearable style="width:120px;margin-left:12px" @change="load">
        <el-option label="已启用" :value="1" />
        <el-option label="已停用" :value="0" />
      </el-select>
    </div>
    <el-table :data="list" stripe>
      <el-table-column prop="name" label="规则名称" min-width="140" />
      <el-table-column prop="rule_type" label="类型" width="100">
        <template #default="{ row }">{{ ruleTypeLabel(row.rule_type) }}</template>
      </el-table-column>
      <el-table-column prop="scope_type" label="适用范围" width="100">
        <template #default="{ row }">{{ scopeLabel(row) }}</template>
      </el-table-column>
      <el-table-column prop="threshold_value" label="阈值" width="90" />
      <el-table-column prop="compare_op" label="比较" width="70">
        <template #default="{ row }">{{ compareOpLabel(row.compare_op) }}</template>
      </el-table-column>
      <el-table-column prop="level" label="等级" width="70">
        <template #default="{ row }">
          <el-tag :type="levelTagType(row.level)" size="small">{{ levelLabel(row.level) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'" size="small">{{ row.is_active ? '启用' : '停用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{ row }">
          <el-button v-permission="'edit'" type="primary" link @click="openForm(row)">编辑</el-button>
          <el-button v-permission="'edit'" type="primary" link @click="toggleRule(row)">
            {{ row.is_active ? '停用' : '启用' }}
          </el-button>
          <el-popconfirm title="确定删除？" @confirm="delRule(row)">
            <template #reference>
              <el-button v-permission="'edit'" type="danger" link>删除</el-button>
            </template>
          </el-popconfirm>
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

    <el-dialog v-model="formVisible" :title="formId ? '编辑规则' : '新增规则'" width="560px" @close="formRef?.resetFields()">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="规则名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入规则名称" />
        </el-form-item>
        <el-form-item label="规则类型" prop="rule_type">
          <el-select v-model="form.rule_type" placeholder="请选择" style="width:100%">
            <el-option v-for="t in ruleTypes" :key="t.value" :label="t.label" :value="t.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="适用范围" prop="scope_type">
          <el-select v-model="form.scope_type" placeholder="请选择" style="width:100%" @change="onScopeChange">
            <el-option label="全校" value="all" />
            <el-option label="院系" value="department" />
            <el-option label="楼栋" value="building" />
            <el-option label="楼栋+能耗类型" value="specific" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="form.scope_type === 'department'" label="院系" prop="department_id">
          <el-select v-model="form.department_id" placeholder="请选择院系" style="width:100%" filterable>
            <el-option v-for="d in departments" :key="d.id" :label="d.name" :value="d.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="form.scope_type === 'building' || form.scope_type === 'specific'" label="楼栋" prop="building_id">
          <el-select v-model="form.building_id" placeholder="请选择楼栋" style="width:100%" filterable>
            <el-option v-for="b in buildings" :key="b.id" :label="b.name" :value="b.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="form.scope_type === 'specific'" label="能耗类型" prop="energy_type_id">
          <el-select v-model="form.energy_type_id" placeholder="请选择" style="width:100%">
            <el-option v-for="e in energyTypes" :key="e.id" :label="e.name" :value="e.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="form.rule_type === 'threshold'" label="阈值" prop="threshold_value">
          <el-input-number v-model="form.threshold_value" :min="0" :precision="2" style="width:100%" placeholder="阈值数值" />
        </el-form-item>
        <el-form-item v-if="form.rule_type === 'threshold'" label="比较方式" prop="compare_op">
          <el-select v-model="form.compare_op" style="width:100%">
            <el-option label="大于" value="gt" />
            <el-option label="大于等于" value="gte" />
            <el-option label="小于" value="lt" />
            <el-option label="小于等于" value="lte" />
          </el-select>
        </el-form-item>
        <el-form-item label="连续触发" prop="consecutive_count">
          <el-input-number v-model="form.consecutive_count" :min="1" :max="10" />
        </el-form-item>
        <el-form-item label="预警等级" prop="level">
          <el-select v-model="form.level" style="width:100%">
            <el-option v-for="l in levels" :key="l.value" :label="l.label" :value="l.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注" prop="remark">
          <el-input v-model="form.remark" type="textarea" :rows="2" placeholder="可选" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="formVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { warningRulesApi } from '@/api/analysis'
import { campusApi } from '@/api/campus'
import request from '@/api/request'

const list = ref([])
const page = ref(1)
const perPage = ref(20)
const total = ref(0)
const filterRuleType = ref(null)
const filterActive = ref(null)
const formVisible = ref(false)
const formRef = ref(null)
const formId = ref(null)

const ruleTypes = [
  { value: 'threshold', label: '阈值预警' },
  { value: 'yoy', label: '同比异常' },
  { value: 'mom', label: '环比异常' },
  { value: 'night', label: '夜间异常' },
  { value: 'holiday', label: '节假日异常' },
]
const levels = [
  { value: 1, label: '低' },
  { value: 2, label: '中' },
  { value: 3, label: '高' },
  { value: 4, label: '严重' },
  { value: 5, label: '紧急' },
]

const form = reactive({
  name: '',
  rule_type: 'threshold',
  scope_type: 'all',
  department_id: null,
  building_id: null,
  energy_type_id: null,
  threshold_value: null,
  compare_op: 'gt',
  consecutive_count: 1,
  level: 2,
  remark: '',
})

const rules = {
  name: [{ required: true, message: '请输入规则名称', trigger: 'blur' }],
  rule_type: [{ required: true, message: '请选择规则类型', trigger: 'change' }],
}

const departments = ref([])
const buildings = ref([])
const energyTypes = ref([])

function ruleTypeLabel(v) {
  return ruleTypes.find(t => t.value === v)?.label || v
}
function compareOpLabel(v) {
  const m = { gt: '>', gte: '≥', lt: '<', lte: '≤' }
  return m[v] || v
}
function levelLabel(v) {
  return levels.find(l => l.value === v)?.label || v
}
function levelTagType(v) {
  const t = { 1: 'info', 2: '', 3: 'warning', 4: 'danger', 5: 'danger' }
  return t[v] || ''
}
function scopeLabel(row) {
  if (row.scope_type === 'all') return '全校'
  if (row.scope_type === 'department') return row.department_name || '院系'
  if (row.scope_type === 'building') return row.building_name || '楼栋'
  if (row.scope_type === 'specific') return `${row.building_name || ''}+${row.energy_type_name || ''}`
  return row.scope_type
}

function onScopeChange() {
  form.department_id = null
  form.building_id = null
  form.energy_type_id = null
}

async function load() {
  const res = await warningRulesApi.getList({
    page: page.value,
    per_page: perPage.value,
    rule_type: filterRuleType.value,
    is_active: filterActive.value,
  })
  if (res.data.code === 0) {
    list.value = res.data.data.items
    total.value = res.data.data.total
  }
}

async function loadOptions() {
  const [dRes, bRes, eRes] = await Promise.all([
    request.get('/campus/departments'),
    request.get('/campus/buildings', { params: { per_page: 200 } }),
    request.get('/dict/energy-types'),
  ])
  if (dRes.data.code === 0) departments.value = dRes.data.data || []
  if (bRes.data.code === 0) buildings.value = bRes.data.data?.items || bRes.data.data || []
  if (eRes.data.code === 0) energyTypes.value = eRes.data.data || []
}

function openForm(row) {
  formId.value = row?.id || null
  if (row) {
    Object.assign(form, {
      name: row.name,
      rule_type: row.rule_type,
      scope_type: row.scope_type || 'all',
      department_id: row.department_id,
      building_id: row.building_id,
      energy_type_id: row.energy_type_id,
      threshold_value: row.threshold_value,
      compare_op: row.compare_op || 'gt',
      consecutive_count: row.consecutive_count || 1,
      level: row.level ?? 2,
      remark: row.remark || '',
    })
  } else {
    Object.assign(form, {
      name: '',
      rule_type: 'threshold',
      scope_type: 'all',
      department_id: null,
      building_id: null,
      energy_type_id: null,
      threshold_value: null,
      compare_op: 'gt',
      consecutive_count: 1,
      level: 2,
      remark: '',
    })
  }
  formVisible.value = true
}

async function submitForm() {
  await formRef.value?.validate()
  const payload = { ...form }
  if (form.scope_type === 'all') {
    payload.department_id = null
    payload.building_id = null
    payload.energy_type_id = null
  } else if (form.scope_type === 'department') {
    payload.building_id = null
    payload.energy_type_id = null
  } else if (form.scope_type === 'building') {
    payload.department_id = null
    payload.energy_type_id = null
  }
  try {
    if (formId.value) {
      await warningRulesApi.update(formId.value, payload)
      ElMessage.success('更新成功')
    } else {
      await warningRulesApi.create(payload)
      ElMessage.success('创建成功')
    }
    formVisible.value = false
    load()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '操作失败')
  }
}

async function toggleRule(row) {
  try {
    await warningRulesApi.toggle(row.id)
    ElMessage.success('操作成功')
    load()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '操作失败')
  }
}

async function delRule(row) {
  try {
    await warningRulesApi.delete(row.id)
    ElMessage.success('删除成功')
    load()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '操作失败')
  }
}

onMounted(() => {
  load()
  loadOptions()
})
</script>

<style scoped>
.page { padding: 0; }
.toolbar { margin-bottom: 16px; }
</style>
