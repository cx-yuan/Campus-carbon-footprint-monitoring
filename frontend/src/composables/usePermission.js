import { computed } from 'vue'
import { useUserStore } from '@/stores/user'

/**
 * 权限组合式函数
 * @returns {Object} hasRole, canWrite, canCreate, canEdit, canDelete, canImport, canExport, canRecalc
 */
export function usePermission() {
  const userStore = useUserStore()

  const canWrite = computed(() => userStore.canWrite)
  const isAdmin = computed(() => userStore.isAdmin)
  const isViewer = computed(() => userStore.isViewer)

  const canCreate = canWrite
  const canEdit = canWrite
  const canDelete = canWrite
  const canImport = canWrite
  const canExport = computed(() => true) // 导出只读也可用
  const canRecalc = canWrite

  function hasRole(...roles) {
    return userStore.hasRole(...roles)
  }

  return {
    hasRole,
    canWrite,
    canCreate,
    canEdit,
    canDelete,
    canImport,
    canExport,
    canRecalc,
    isAdmin,
    isViewer,
  }
}
