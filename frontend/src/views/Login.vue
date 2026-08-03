<template>
  <div class="login-page">
    <div class="login-bg" />
    <div class="login-card">
      <h1 class="title">校园碳足迹监测平台</h1>
      <p class="subtitle">登录</p>
      <el-form ref="formRef" :model="form" :rules="rules" @submit.prevent="onSubmit">
        <el-form-item prop="username">
          <el-input
            v-model="form.username"
            placeholder="用户名"
            size="large"
          />
        </el-form-item>
        <el-form-item prop="password">
          <el-input
            v-model="form.password"
            type="password"
            placeholder="密码"
            size="large"
            show-password
            @keyup.enter="onSubmit"
          />
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            class="login-btn"
            @click="onSubmit"
          >
            登录
          </el-button>
        </el-form-item>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const formRef = ref(null)
const loading = ref(false)
const form = reactive({
  username: '',
  password: '',
})
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function onSubmit() {
  await formRef.value?.validate().catch(() => {})
  loading.value = true
  try {
    const { ok, msg } = await userStore.login(form.username, form.password)
    if (ok) {
      ElMessage.success('登录成功')
      router.push(route.query.redirect || '/')
    } else {
      ElMessage.error(msg || '用户名或密码错误，请重试')
    }
  } catch (e) {
    ElMessage.error('登录异常，请稍后重试')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  overflow: hidden;
}
.login-bg {
  position: absolute;
  inset: 0;
  background: url('https://images.unsplash.com/photo-1562774053-701939374585?w=1920&q=80') center/cover no-repeat;
}
.login-bg::after {
  content: '';
  position: absolute;
  inset: 0;
  background: rgba(245, 247, 250, 0.78);
}
.login-card {
  position: relative;
  z-index: 1;
  width: 380px;
  padding: 40px;
  background: var(--color-card);
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}
.title {
  font-size: 22px;
  color: var(--color-text-primary);
  text-align: center;
  margin: 0 0 8px;
}
.subtitle {
  font-size: 14px;
  color: var(--color-text-regular);
  text-align: center;
  margin: 0 0 28px;
}
.login-btn {
  width: 100%;
}
</style>
