<template>
  <div class="page">
    <div class="toolbar">
      <el-button v-permission="'admin'" type="primary" @click="openDialog()">新增院系</el-button>
    </div>
    <el-table :data="list" stripe>
      <el-table-column prop="name" label="院系名称" />
      <el-table-column prop="code" label="编码" width="120" />
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{ row }">
          <el-button v-permission="'admin'" type="primary" link @click="openDialog(row)">编辑</el-button>
          <el-button v-permission="'admin'" type="danger" link @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑院系' : '新增院系'" width="400px" @close="resetForm">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" placeholder="院系名称" />
        </el-form-item>
        <el-form-item label="编码" prop="code">
          <el-input v-model="form.code" placeholder="院系编码" />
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

const list = ref([])
const dialogVisible = ref(false)
const editing = ref(false)
const submitting = ref(false)
const formRef = ref(null)
const form = reactive({ id: null, name: '', code: '' })
const rules = {
  name: [{ required: true, message: '请输入院系名称', trigger: 'blur' }],
}

async function load() {
  const res = await campusApi.getDepartments()
  if (res.data.code === 0) list.value = res.data.data
}

function openDialog(row) {
  editing.value = !!row
  if (row) {
    form.id = row.id
    form.name = row.name
    form.code = row.code || ''
  }
  dialogVisible.value = true
}

function resetForm() {
  form.id = null
  form.name = ''
  form.code = ''
}

async function submitForm() {
  await formRef.value?.validate().catch(() => {})
  submitting.value = true
  try {
    if (editing.value) {
      await campusApi.updateDepartment(form.id, { name: form.name, code: form.code })
      ElMessage.success('更新成功')
    } else {
      await campusApi.createDepartment({ name: form.name, code: form.code })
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
  await ElMessageBox.confirm('确定删除该院系吗？', '提示', { type: 'warning' })
  try {
    await campusApi.deleteDepartment(row.id)
    ElMessage.success('删除成功')
    load()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '删除失败')
  }
}

onMounted(load)
</script>

<style scoped>
.page { padding: 0; }
.toolbar { margin-bottom: 16px; }
</style>
