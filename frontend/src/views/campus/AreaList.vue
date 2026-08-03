<template>
  <div class="page">
    <div class="toolbar">
      <el-button v-permission="'admin'" type="primary" @click="openDialog()">新增区域</el-button>
      <el-select v-model="filterAreaType" placeholder="区域类型" clearable style="width:140px;margin-left:12px" @change="load">
        <el-option v-for="t in areaTypes" :key="t.id" :label="t.name" :value="t.id" />
      </el-select>
    </div>
    <el-table :data="list" stripe>
      <el-table-column prop="name" label="区域名称" />
      <el-table-column prop="code" label="编码" width="120" />
      <el-table-column prop="area_type_name" label="类型" width="100" />
      <el-table-column label="封面图" width="80">
        <template #default="{ row }">
          <el-image v-if="row.cover_image" :src="imageUrl(row.cover_image)" style="width:40px;height:40px" fit="cover" />
          <span v-else class="text-muted">-</span>
        </template>
      </el-table-column>
      <el-table-column prop="description" label="描述" show-overflow-tooltip />
      <el-table-column label="操作" width="260" fixed="right">
        <template #default="{ row }">
          <el-button v-permission="'edit'" type="primary" link @click="openBuildingsDialog(row)">关联楼栋</el-button>
          <el-button v-permission="'admin'" type="primary" link @click="openDialog(row)">编辑</el-button>
          <el-button v-permission="'admin'" type="danger" link @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <div class="pagination-center">
      <el-pagination
        :current-page="page"
        :page-size="perPage"
        :total="total"
        @current-change="page = $event; load()"
        @size-change="perPage = $event; load()"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next"
      />
    </div>

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑区域' : '新增区域'" width="500px" @close="resetForm">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" placeholder="区域名称" />
        </el-form-item>
        <el-form-item label="编码" prop="code">
          <el-input v-model="form.code" placeholder="区域编码" />
        </el-form-item>
        <el-form-item label="类型" prop="area_type_id">
          <el-select v-model="form.area_type_id" placeholder="区域类型" style="width:100%">
            <el-option v-for="t in areaTypes" :key="t.id" :label="t.name" :value="t.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="封面图">
          <el-upload
            :http-request="handleUpload"
            :show-file-list="false"
            accept="image/*"
          >
            <el-button v-if="!form.cover_image" type="primary" plain>上传图片</el-button>
            <div v-else class="cover-preview">
              <el-image :src="imageUrl(form.cover_image)" style="width:80px;height:60px" fit="cover" />
              <el-button type="danger" link size="small" @click.stop="form.cover_image = ''">移除</el-button>
            </div>
          </el-upload>
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" rows="2" placeholder="区域描述" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitForm">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="buildingsDialogVisible" title="关联楼栋" width="520px" @open="loadAreaBuildings">
      <div v-if="currentArea">
        <p class="dialog-tip">已关联：{{ areaBuildings.length }} 栋</p>
        <el-table :data="areaBuildings" size="small" max-height="200">
          <el-table-column prop="name" label="楼栋" />
          <el-table-column label="操作" width="80">
            <template #default="{ row }">
              <el-button type="danger" link @click="removeBuilding(row)">移除</el-button>
            </template>
          </el-table-column>
        </el-table>
        <el-divider>添加楼栋</el-divider>
        <el-select v-model="addBuildingId" placeholder="选择楼栋" filterable style="width:100%">
          <el-option v-for="b in availableBuildings" :key="b.id" :label="b.name" :value="b.id" />
        </el-select>
        <el-button type="primary" style="margin-top:12px" @click="addBuilding">添加</el-button>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '@/api/request'
import { campusApi } from '@/api/campus'
import { uploadApi } from '@/api/upload'

const areaTypes = ref([])
const list = ref([])
const page = ref(1)
const perPage = ref(20)
const total = ref(0)
const filterAreaType = ref(null)
const dialogVisible = ref(false)
const editing = ref(false)
const submitting = ref(false)
const formRef = ref(null)
const form = reactive({ id: null, name: '', code: '', area_type_id: 1, cover_image: '', description: '' })
const rules = {
  name: [{ required: true, message: '请输入区域名称', trigger: 'blur' }],
  code: [{ required: true, message: '请输入区域编码', trigger: 'blur' }],
}

async function loadAreaTypes() {
  const res = await request.get('/dict/area-types')
  if (res.data.code === 0) areaTypes.value = res.data.data
}

async function load() {
  const res = await campusApi.getAreas({ page: page.value, per_page: perPage.value, area_type_id: filterAreaType.value || undefined })
  if (res.data.code === 0) {
    list.value = res.data.data.items
    total.value = res.data.data.total
  }
}

function openDialog(row) {
  editing.value = !!row
  if (row) {
    form.id = row.id
    form.name = row.name
    form.code = row.code
    form.area_type_id = row.area_type_id
    form.cover_image = row.cover_image || ''
    form.description = row.description || ''
  } else {
    form.area_type_id = areaTypes.value[0]?.id || 1
  }
  dialogVisible.value = true
}

function resetForm() {
  form.id = null
  form.name = ''
  form.code = ''
  form.area_type_id = 1
  form.cover_image = ''
  form.description = ''
}

async function handleUpload({ file }) {
  const res = await uploadApi.uploadImage(file)
  if (res.data?.code === 0) form.cover_image = res.data.data.path
}

function imageUrl(path) {
  if (!path) return ''
  return path.startsWith('http') ? path : `/api/upload/file/${path}`
}

async function submitForm() {
  await formRef.value?.validate().catch(() => {})
  submitting.value = true
  try {
    if (editing.value) {
      await campusApi.updateArea(form.id, form)
      ElMessage.success('更新成功')
    } else {
      await campusApi.createArea(form)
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

async function handleDelete(row) {
  await ElMessageBox.confirm('确定删除该区域吗？', '提示', { type: 'warning' })
  try {
    await campusApi.deleteArea(row.id)
    ElMessage.success('删除成功')
    load()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '删除失败')
  }
}

const buildingsDialogVisible = ref(false)
const currentArea = ref(null)
const areaBuildings = ref([])
const allBuildings = ref([])
const addBuildingId = ref(null)

async function loadAreaBuildings() {
  if (!currentArea.value) return
  const res = await campusApi.getAreaBuildings(currentArea.value.id)
  if (res.data.code === 0) areaBuildings.value = res.data.data
  const bRes = await campusApi.getBuildings({ per_page: 500 })
  if (bRes.data.code === 0) {
    allBuildings.value = bRes.data.data.items
    updateAvailableBuildings()
  }
}

const availableBuildings = ref([])
function updateAvailableBuildings() {
  const linkedIds = new Set(areaBuildings.value.map((b) => b.id))
  availableBuildings.value = allBuildings.value.filter((b) => !linkedIds.has(b.id))
}

function openBuildingsDialog(row) {
  currentArea.value = row
  buildingsDialogVisible.value = true
}

async function addBuilding() {
  if (!addBuildingId.value || !currentArea.value) return
  try {
    await campusApi.addAreaBuilding(currentArea.value.id, addBuildingId.value)
    ElMessage.success('添加成功')
    loadAreaBuildings()
    updateAvailableBuildings()
    addBuildingId.value = null
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '添加失败')
  }
}

async function removeBuilding(row) {
  try {
    await campusApi.removeAreaBuilding(currentArea.value.id, row.id)
    ElMessage.success('已移除')
    loadAreaBuildings()
    updateAvailableBuildings()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '移除失败')
  }
}

onMounted(() => {
  loadAreaTypes()
  load()
})
</script>

<style scoped>
.page { padding: 0; }
.toolbar { margin-bottom: 16px; }
.dialog-tip { margin-bottom: 12px; font-size: 13px; color: var(--color-text-regular); }
.cover-preview { display: flex; align-items: center; gap: 8px; }
.text-muted { color: var(--color-text-placeholder); }
</style>
