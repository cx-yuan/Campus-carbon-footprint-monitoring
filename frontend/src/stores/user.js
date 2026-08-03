import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authApi } from '@/api/auth'

export const useUserStore = defineStore('user', () => {
  const user = ref(null)

  const isLoggedIn = computed(() => !!user.value)
  const roleCode = computed(() => user.value?.role_code || '')
  const departmentId = computed(() => user.value?.department_id ?? null)

  /** 是否为 admin */
  const isAdmin = computed(() => roleCode.value === 'admin')
  /** 是否为院系管理员 */
  const isDeptAdmin = computed(() => roleCode.value === 'department')
  /** 是否为普通用户（只读） */
  const isViewer = computed(() => roleCode.value === 'user')

  /** 是否有写权限（新增、编辑、删除、导入、重算） */
  const canWrite = computed(() => roleCode.value === 'admin' || roleCode.value === 'department')

  function hasRole(...roles) {
    return roles.includes(roleCode.value)
  }

  async function fetchUser() {
    const res = await authApi.me()
    if (res.data.code === 0) {
      user.value = res.data.data
      return true
    }
    user.value = null
    return false
  }

  async function login(username, password) {
    try {
      const res = await authApi.login({ username, password })
      if (res.data.code === 0) {
        user.value = res.data.data
        return { ok: true }
      }
      return { ok: false, msg: res.data.msg || '登录失败' }
    } catch (err) {
      const msg = err.response?.data?.msg || err.message || '网络错误，请稍后重试'
      return { ok: false, msg }
    }
  }

  async function logout() {
    await authApi.logout()
    user.value = null
  }

  return {
    user,
    isLoggedIn,
    roleCode,
    departmentId,
    isAdmin,
    isDeptAdmin,
    isViewer,
    canWrite,
    hasRole,
    fetchUser,
    login,
    logout,
  }
})
