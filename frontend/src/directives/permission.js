/**
 * 按钮权限指令 v-permission
 * 用法：v-permission="'create'" | v-permission="['edit','delete']"
 * 权限码：create, edit, delete, import, export, recalc
 */
import { useUserStore } from '@/stores/user'

const permissionMap = {
  create: (store) => store.canWrite,
  edit: (store) => store.canWrite,
  delete: (store) => store.canWrite,
  import: (store) => store.canWrite,
  export: () => true,
  recalc: (store) => store.canWrite,
  admin: (store) => store.isAdmin,  // 仅 admin 可见（如院系管理、区域管理的增删改）
}

export default {
  mounted(el, binding) {
    const store = useUserStore()
    const value = binding.value
    let hasPermission = false
    if (typeof value === 'string') {
      const fn = permissionMap[value]
      hasPermission = fn ? fn(store) : false
    } else if (Array.isArray(value)) {
      hasPermission = value.some((p) => {
        const fn = permissionMap[p]
        return fn ? fn(store) : false
      })
    }
    if (!hasPermission) {
      el.style.display = 'none'
      el.setAttribute('data-permission-hidden', 'true')
    }
  },
  updated(el, binding) {
    const store = useUserStore()
    const value = binding.value
    let hasPermission = false
    if (typeof value === 'string') {
      const fn = permissionMap[value]
      hasPermission = fn ? fn(store) : false
    } else if (Array.isArray(value)) {
      hasPermission = value.some((p) => {
        const fn = permissionMap[p]
        return fn ? fn(store) : false
      })
    }
    if (hasPermission) {
      el.style.display = ''
      el.removeAttribute('data-permission-hidden')
    } else {
      el.style.display = 'none'
      el.setAttribute('data-permission-hidden', 'true')
    }
  },
}
