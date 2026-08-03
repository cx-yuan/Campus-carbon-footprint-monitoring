<template>
  <div class="page">
    <div class="toolbar">
      <el-button type="primary" @click="openDialog()">新增用户</el-button>
    </div>
    <el-table :data="list" stripe>
      <el-table-column prop="username" label="用户名" width="120" />
      <el-table-column prop="real_name" label="姓名" width="100" />
      <el-table-column prop="role_name" label="角色" width="100" />
      <el-table-column prop="department_name" label="院系" width="120" />
      <el-table-column prop="email" label="邮箱" show-overflow-tooltip />
      <el-table-column prop="is_active" label="状态" width="80">
        <template #default="{ row }">{{ row.is_active ? '启用' : '禁用' }}</template>
      </el-table-column>
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link @click="openDialog(row)">编辑</el-button>
          <el-button type="danger" link :disabled="row.id === currentUserId" @click="handleDelete(row)">删除</el-button>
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

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑用户' : '新增用户'" width="480px" @close="resetForm">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" :disabled="editing" placeholder="用户名" />
        </el-form-item>
        <el-form-item label="密码" :prop="editing ? '' : 'password'">
          <el-input v-model="form.password" type="password" :placeholder="editing ? '留空则不修改' : '密码'" show-password />
        </el-form-item>
        <el-form-item label="姓名">
          <el-input v-model="form.real_name" placeholder="真实姓名" />
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="form.role_id" placeholder="请选择" style="width:100%">
            <el-option v-for="r in roles" :key="r.id" :label="r.name" :value="r.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="院系">
          <el-select v-model="form.department_id" placeholder="请选择" clearable style="width:100%">
            <el-option v-for="d in departments" :key="d.id" :label="d.name" :value="d.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="form.email" placeholder="邮箱" />
        </el-form-item>
        <el-form-item label="状态" v-if="editing">
          <el-switch v-model="form.is_active" :active-value="1" :inactive-value="0" />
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
import request from '@/api/request'
import { useUserStore } from '@/stores/user'

const list = ref([])
const page = ref(1)
const perPage = ref(20)
const total = ref(0)
const roles = ref([])
const departments = ref([])
const dialogVisible = ref(false)
const editing = ref(false)
const submitting = ref(false)
const formRef = ref(null)
const userStore = useUserStore()
const currentUserId = ref(null)

const form = reactive({
  id: null, username: '', password: '', real_name: '', role_id: 2, department_id: null, email: '', is_active: 1,
})
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
}

async function load() {
  const res = await request.get('/users/', { params: { page: page.value, per_page: perPage.value } })
  if (res.data.code === 0) {
    list.value = res.data.data.items || []
    total.value = res.data.data.total || 0
  }
}

async function loadOptions() {
  const [rRes, dRes] = await Promise.all([
    request.get('/dict/roles'),
    request.get('/campus/departments'),
  ])
  if (rRes.data.code === 0) roles.value = rRes.data.data || []
  if (dRes.data.code === 0) departments.value = dRes.data.data || []
}

function openDialog(row) {
  editing.value = !!row
  if (row) {
    form.id = row.id
    form.username = row.username
    form.password = ''
    form.real_name = row.real_name || ''
    form.role_id = row.role_id
    form.department_id = row.department_id
    form.email = row.email || ''
    form.is_active = row.is_active
  } else {
    form.role_id = roles.value[0]?.id || 2
  }
  dialogVisible.value = true
}

function resetForm() {
  form.id = null
  form.username = ''
  form.password = ''
  form.real_name = ''
  form.role_id = 2
  form.department_id = null
  form.email = ''
  form.is_active = 1
}

async function submitForm() {
  if (!editing.value && !form.password) {
    ElMessage.warning('请输入密码')
    return
  }
  await formRef.value?.validate().catch(() => {})
  submitting.value = true
  try {
    if (editing.value) {
      const data = { ...form }
      if (!data.password) delete data.password
      delete data.id
      await request.put(`/users/${form.id}`, data)
      ElMessage.success('更新成功')
    } else {
      await request.post('/users/', form)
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
  await ElMessageBox.confirm('确定删除该用户吗？', '提示', { type: 'warning' })
  try {
    await request.delete(`/users/${row.id}`)
    ElMessage.success('删除成功')
    load()
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '删除失败')
  }
}

onMounted(() => {
  currentUserId.value = userStore.user?.id
  loadOptions()
  load()
})
</script>

<style scoped>
.page { padding: 0; }
.toolbar { margin-bottom: 16px; }
</style>
