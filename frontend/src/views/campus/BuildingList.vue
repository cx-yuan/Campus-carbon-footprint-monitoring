<template>
  <div class="page">
    <div class="toolbar">
      <el-button v-permission="'create'" type="primary" @click="openDialog()">新增楼栋</el-button>
      <el-select v-model="filterDept" placeholder="所属院系" clearable style="width:160px;margin-left:12px" @change="load">
        <el-option v-for="d in departments" :key="d.id" :label="d.name" :value="d.id" />
      </el-select>
    </div>
    <el-table :data="list" stripe>
      <el-table-column prop="name" label="楼栋名称" />
      <el-table-column prop="code" label="编码" width="120" />
      <el-table-column prop="department_name" label="所属院系" width="120" />
      <el-table-column label="封面图" width="80">
        <template #default="{ row }">
          <el-image v-if="row.cover_image" :src="imageUrl(row.cover_image)" style="width:40px;height:40px" fit="cover" />
          <span v-else class="text-muted">-</span>
        </template>
      </el-table-column>
      <el-table-column prop="floor_count" label="楼层" width="80" />
      <el-table-column prop="area_sqm" label="建筑面积(㎡)" width="120" />
      <el-table-column label="操作" width="240" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link @click="$router.push(`/buildings/${row.id}/detail`)">详情</el-button>
          <el-button v-permission="'edit'" type="primary" link @click="openDialog(row)">编辑</el-button>
          <el-button v-permission="'delete'" type="danger" link @click="handleDelete(row)">删除</el-button>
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

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑楼栋' : '新增楼栋'" width="500px" @close="resetForm">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="楼栋名称" prop="name">
          <el-input v-model="form.name" placeholder="楼栋名称" />
        </el-form-item>
        <el-form-item label="楼栋编码" prop="code">
          <el-input v-model="form.code" placeholder="楼栋编码" />
        </el-form-item>
        <el-form-item label="所属院系" prop="department_id">
          <el-select v-model="form.department_id" placeholder="请选择院系" style="width:100%">
            <el-option v-for="d in departments" :key="d.id" :label="d.name" :value="d.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="楼层数">
          <el-input-number v-model="form.floor_count" :min="1" :max="99" />
        </el-form-item>
        <el-form-item label="建筑面积(㎡)">
          <el-input-number v-model="form.area_sqm" :min="0" :precision="2" />
        </el-form-item>
        <el-form-item label="封面图">
          <el-upload :http-request="handleUpload" :show-file-list="false" accept="image/*">
            <el-button v-if="!form.cover_image" type="primary" plain>上传图片</el-button>
            <div v-else class="cover-preview">
              <el-image :src="imageUrl(form.cover_image)" style="width:80px;height:60px" fit="cover" />
              <el-button type="danger" link size="small" @click.stop="form.cover_image = ''">移除</el-button>
            </div>
          </el-upload>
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
import { campusApi } from '@/api/campus'
import { uploadApi } from '@/api/upload'

const departments = ref([])
const list = ref([])
const page = ref(1)
const perPage = ref(20)
const total = ref(0)
const filterDept = ref(null)
const dialogVisible = ref(false)
const editing = ref(false)
const submitting = ref(false)
const formRef = ref(null)
const form = reactive({
  id: null, name: '', code: '', department_id: null, floor_count: null, area_sqm: null, cover_image: '',
})
const rules = {
  name: [{ required: true, message: '请输入楼栋名称', trigger: 'blur' }],
  code: [{ required: true, message: '请输入楼栋编码', trigger: 'blur' }],
  department_id: [{ required: true, message: '请选择所属院系', trigger: 'change' }],
}

async function loadDepartments() {
  const res = await campusApi.getDepartments()
  if (res.data.code === 0) departments.value = res.data.data
}

async function load() {
  const res = await campusApi.getBuildings({
    page: page.value,
    per_page: perPage.value,
    department_id: filterDept.value || undefined,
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
    form.name = row.name
    form.code = row.code
    form.department_id = row.department_id
    form.floor_count = row.floor_count
    form.area_sqm = row.area_sqm
    form.cover_image = row.cover_image || ''
  } else {
    form.department_id = departments.value[0]?.id || null
  }
  dialogVisible.value = true
}

function resetForm() {
  form.id = null
  form.name = ''
  form.code = ''
  form.department_id = null
  form.floor_count = null
  form.area_sqm = null
  form.cover_image = ''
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
      await campusApi.updateBuilding(form.id, form)
      ElMessage.success('更新成功')
    } else {
      await campusApi.createBuilding(form)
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
  await ElMessageBox.confirm('确定删除该楼栋吗？', '提示', { type: 'warning' })
  try {
    await campusApi.deleteBuilding(row.id)
    ElMessage.success('删除成功')
    load()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '删除失败')
  }
}

onMounted(() => {
  loadDepartments()
  load()
})
</script>

<style scoped>
.page { padding: 0; }
.toolbar { margin-bottom: 16px; }
.cover-preview { display: flex; align-items: center; gap: 8px; }
.text-muted { color: var(--color-text-placeholder); }
</style>
