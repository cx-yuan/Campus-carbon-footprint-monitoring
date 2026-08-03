import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { public: true },
  },
  {
    path: '/403',
    name: 'Forbidden403',
    component: () => import('@/views/error/Forbidden403.vue'),
    meta: { public: true, title: '无权限' },
  },
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/dashboard/Dashboard.vue'),
        meta: { title: '碳足迹总览', roles: ['admin', 'department', 'user'] },
      },
      {
        path: 'campus/departments',
        name: 'Departments',
        component: () => import('@/views/campus/DepartmentList.vue'),
        meta: { title: '院系管理', roles: ['admin'] },
      },
      {
        path: 'campus/areas',
        name: 'Areas',
        component: () => import('@/views/campus/AreaList.vue'),
        meta: { title: '区域管理', roles: ['admin', 'department', 'user'] },
      },
      {
        path: 'campus/buildings',
        name: 'Buildings',
        component: () => import('@/views/campus/BuildingList.vue'),
        meta: { title: '楼栋管理', roles: ['admin', 'department', 'user'] },
      },
      {
        path: 'buildings/:id/detail',
        name: 'BuildingDetail',
        component: () => import('@/views/campus/BuildingDetail.vue'),
        meta: { title: '楼栋详情', roles: ['admin', 'department', 'user'] },
      },
      {
        path: 'energy/records',
        name: 'EnergyRecords',
        component: () => import('@/views/energy/EnergyRecords.vue'),
        meta: { title: '能耗录入', roles: ['admin', 'department', 'user'] },
      },
      {
        path: 'energy/import',
        name: 'EnergyImport',
        component: () => import('@/views/energy/EnergyImport.vue'),
        meta: { title: '数据导入', roles: ['admin', 'department'] },
      },
      {
        path: 'energy/import/batches/:id',
        name: 'BatchDetail',
        component: () => import('@/views/energy/BatchDetail.vue'),
        meta: { title: '批次详情', roles: ['admin', 'department'] },
      },
      {
        path: 'energy/audit',
        name: 'AuditManagement',
        component: () => import('@/views/energy/AuditManagement.vue'),
        meta: { title: '数据审核', roles: ['admin', 'department'] },
      },
      {
        path: 'analysis/time',
        name: 'TimeAnalysis',
        component: () => import('@/views/analysis/TimeAnalysis.vue'),
        meta: { title: '时间维度分析', roles: ['admin', 'department', 'user'] },
      },
      {
        path: 'analysis/anomaly',
        name: 'AnomalyAnalysis',
        component: () => import('@/views/analysis/AnomalyAnalysis.vue'),
        meta: { title: '异常预警', roles: ['admin', 'department', 'user'] },
      },
      {
        path: 'analysis/warning-rules',
        name: 'WarningRules',
        component: () => import('@/views/analysis/WarningRules.vue'),
        meta: { title: '预警规则', roles: ['admin', 'department', 'user'] },
      },
      {
        path: 'analysis/potential',
        name: 'EnergyPotential',
        component: () => import('@/views/analysis/EnergyPotential.vue'),
        meta: { title: '节能潜力', roles: ['admin', 'department', 'user'] },
      },
      {
        path: 'analysis/simulation',
        name: 'EmissionSimulation',
        component: () => import('@/views/analysis/EmissionSimulation.vue'),
        meta: { title: '减排模拟', roles: ['admin', 'department', 'user'] },
      },
      {
        path: 'ranking',
        name: 'Ranking',
        component: () => import('@/views/ranking/BuildingRanking.vue'),
        meta: { title: '楼栋对标', roles: ['admin', 'department', 'user'] },
      },
      {
        path: 'reports',
        name: 'ReportCenter',
        component: () => import('@/views/reports/ReportCenter.vue'),
        meta: { title: '报表中心', roles: ['admin', 'department', 'user'] },
      },
      {
        path: 'query',
        name: 'DataQuery',
        component: () => import('@/views/query/DataQuery.vue'),
        meta: { title: '数据查询', roles: ['admin', 'department', 'user'] },
      },
      {
        path: 'system/users',
        name: 'UserManagement',
        component: () => import('@/views/system/UserManagement.vue'),
        meta: { title: '用户管理', roles: ['admin'] },
      },
      {
        path: 'system/config',
        name: 'SystemConfig',
        component: () => import('@/views/system/SystemConfig.vue'),
        meta: { title: '系统配置', roles: ['admin'] },
      },
      {
        path: 'system/dicts',
        name: 'DictManage',
        component: () => import('@/views/system/DictManage.vue'),
        meta: { title: '字典管理', roles: ['admin'] },
      },
      {
        path: 'system/factors',
        name: 'FactorList',
        component: () => import('@/views/system/FactorList.vue'),
        meta: { title: '碳排放因子管理', roles: ['admin'] },
      },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to, from, next) => {
  const userStore = useUserStore()
  if (to.meta.public) {
    if (userStore.isLoggedIn && to.path === '/login') {
      next('/')
    } else {
      next()
    }
  } else {
    if (!userStore.isLoggedIn) {
      const ok = await userStore.fetchUser()
      if (ok) {
        const roles = to.meta.roles
        if (roles && roles.length && !roles.includes(userStore.roleCode)) {
          next('/403')
        } else {
          next()
        }
      } else {
        next({ path: '/login', query: { redirect: to.fullPath } })
      }
    } else {
      const roles = to.meta.roles
      if (roles && roles.length && !roles.includes(userStore.roleCode)) {
        next('/403')
      } else {
        next()
      }
    }
  }
})

export default router
