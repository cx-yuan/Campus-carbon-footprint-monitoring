<template>
  <div class="page dict-manage">
    <el-row :gutter="16">
      <el-col :span="6">
        <div class="card type-list">
          <div class="card-title">字典类型</div>
          <el-menu :default-active="activeType" @select="onTypeSelect">
            <el-menu-item v-for="t in types" :key="t.code" :index="t.code">
              {{ t.name }}
            </el-menu-item>
          </el-menu>
        </div>
      </el-col>
      <el-col :span="18">
        <div class="card item-list">
          <div class="card-title">{{ typeName }} - 字典项</div>
          <div class="toolbar">
            <el-button type="primary" @click="openForm()">新增</el-button>
          </div>
          <el-table :data="items" stripe>
            <el-table-column prop="code" label="编码" width="120" />
            <el-table-column prop="name" label="名称" width="140" />
            <el-table-column v-if="activeType === 'energy_types'" prop="unit" label="单位" width="80" />
            <el-table-column prop="sort_order" label="排序" width="80" />
            <el-table-column prop="is_active" label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
                  {{ row.is_active ? '启用' : '停用' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="remark" label="备注" show-overflow-tooltip />
            <el-table-column label="操作" width="160" fixed="right">
              <template #default="{ row }">
                <el-button type="primary" link @click="openForm(row)">编辑</el-button>
                <el-button type="primary" link @click="toggleItem(row)">{{ row.is_active ? '停用' : '启用' }}</el-button>
                <el-popconfirm title="确定删除？" @confirm="delItem(row)">
                  <template #reference>
                    <el-button type="danger" link>删除</el-button>
                  </template>
                </el-popconfirm>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!items.length && !loading" description="暂无数据" />
        </div>
      </el-col>
    </el-row>

    <el-dialog v-model="formVisible" :title="formId ? '编辑' : '新增'" width="480px" @close="formRef?.resetFields()">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="编码" prop="code">
          <el-input v-model="form.code" :disabled="!!formId" placeholder="如 admin" />
        </el-form-item>
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" placeholder="显示名称" />
        </el-form-item>
        <el-form-item v-if="activeType === 'energy_types'" label="单位" prop="unit">
          <el-input v-model="form.unit" placeholder="如 kWh" />
        </el-form-item>
        <el-form-item label="排序" prop="sort_order">
          <el-input-number v-model="form.sort_order" :min="0" />
        </el-form-item>
        <el-form-item label="启用" prop="is_active">
          <el-switch v-model="form.is_active" :active-value="1" :inactive-value="0" />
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
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { dictManageApi } from '@/api/system'

const types = ref([])
const activeType = ref('')
const items = ref([])
const loading = ref(false)
const formVisible = ref(false)
const formRef = ref(null)
const formId = ref(null)

const form = reactive({
  code: '',
  name: '',
  unit: '',
  sort_order: 0,
  is_active: 1,
  remark: '',
})

const rules = {
  code: [{ required: true, message: '请输入编码', trigger: 'blur' }],
  name: [{ required: true, message: '请输入名称', trigger: 'blur' }],
}

const typeName = computed(() => types.value.find(t => t.code === activeType.value)?.name || '')

async function loadTypes() {
  const res = await dictManageApi.getTypes()
  if (res.data.code === 0) {
    types.value = res.data.data || []
    if (types.value.length && !activeType.value) {
      activeType.value = types.value[0].code
    }
  }
}

async function loadItems() {
  if (!activeType.value) return
  loading.value = true
  try {
    const res = await dictManageApi.getItems(activeType.value, { active_only: 0 })
    if (res.data.code === 0) items.value = res.data.data || []
  } finally {
    loading.value = false
  }
}

function onTypeSelect(code) {
  activeType.value = code
  loadItems()
}

function openForm(row) {
  formId.value = row?.id || null
  if (row) {
    form.code = row.code
    form.name = row.name
    form.unit = row.unit || ''
    form.sort_order = row.sort_order ?? 0
    form.is_active = row.is_active ?? 1
    form.remark = row.remark || ''
  } else {
    form.code = ''
    form.name = ''
    form.unit = ''
    form.sort_order = 0
    form.is_active = 1
    form.remark = ''
  }
  formVisible.value = true
}

async function submitForm() {
  await formRef.value?.validate().catch(() => {})
  try {
    const payload = { code: form.code, name: form.name, sort_order: form.sort_order, is_active: form.is_active, remark: form.remark }
    if (activeType.value === 'energy_types') payload.unit = form.unit
    if (formId.value) {
      await dictManageApi.updateItem(activeType.value, formId.value, payload)
      ElMessage.success('更新成功')
    } else {
      await dictManageApi.createItem(activeType.value, payload)
      ElMessage.success('新增成功')
    }
    formVisible.value = false
    loadItems()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '操作失败')
  }
}

async function toggleItem(row) {
  try {
    await dictManageApi.toggleItem(activeType.value, row.id)
    ElMessage.success('操作成功')
    loadItems()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '操作失败')
  }
}

async function delItem(row) {
  try {
    await dictManageApi.deleteItem(activeType.value, row.id)
    ElMessage.success('删除成功')
    loadItems()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '删除失败')
  }
}

onMounted(async () => {
  await loadTypes()
  loadItems()
})
</script>

<style scoped>
.page { padding: 0; }
.card { background: var(--color-card); border-radius: 8px; padding: 20px; margin-bottom: 16px; }
.card-title { font-size: 16px; font-weight: 500; margin-bottom: 16px; }
.type-list .el-menu { border: none; }
.toolbar { margin-bottom: 16px; }
</style>
