<template>
  <div class="main-layout">
    <aside class="sidebar">
      <div class="logo">碳足迹监测</div>
      <el-menu
        :default-active="activeMenu"
        router
        background-color="transparent"
        text-color="#606266"
        active-text-color="#a8d8ea"
      >
        <el-menu-item index="/dashboard">
          <el-icon><DataLine /></el-icon>
          <span>碳足迹总览</span>
        </el-menu-item>
        <el-sub-menu v-if="canAccess('campus/departments') || canAccess('campus/areas') || canAccess('campus/buildings')" index="campus">
          <template #title>
            <el-icon><OfficeBuilding /></el-icon>
            <span>校园管理</span>
          </template>
          <el-menu-item v-if="canAccess('campus/departments')" index="/campus/departments">院系管理</el-menu-item>
          <el-menu-item v-if="canAccess('campus/areas')" index="/campus/areas">区域管理</el-menu-item>
          <el-menu-item v-if="canAccess('campus/buildings')" index="/campus/buildings">楼栋管理</el-menu-item>
        </el-sub-menu>
        <el-menu-item v-if="canAccess('energy/records')" index="/energy/records">
          <el-icon><Document /></el-icon>
          <span>能耗录入</span>
        </el-menu-item>
        <el-menu-item v-if="canAccess('energy/import')" index="/energy/import">
          <el-icon><Upload /></el-icon>
          <span>数据导入</span>
        </el-menu-item>
        <el-menu-item v-if="canAccess('energy/audit')" index="/energy/audit">
          <el-icon><CircleCheck /></el-icon>
          <span>数据审核</span>
        </el-menu-item>
        <el-sub-menu v-if="canAccess('analysis/time') || canAccess('analysis/anomaly') || canAccess('analysis/warning-rules') || canAccess('analysis/potential') || canAccess('analysis/simulation')" index="analysis">
          <template #title>
            <el-icon><DataAnalysis /></el-icon>
            <span>分析报表</span>
          </template>
          <el-menu-item v-if="canAccess('analysis/time')" index="/analysis/time">时间维度分析</el-menu-item>
          <el-menu-item v-if="canAccess('analysis/anomaly')" index="/analysis/anomaly">异常预警</el-menu-item>
          <el-menu-item v-if="canAccess('analysis/warning-rules')" index="/analysis/warning-rules">预警规则</el-menu-item>
          <el-menu-item v-if="canAccess('analysis/potential')" index="/analysis/potential">节能潜力</el-menu-item>
          <el-menu-item v-if="canAccess('analysis/simulation')" index="/analysis/simulation">减排模拟</el-menu-item>
        </el-sub-menu>
        <el-menu-item v-if="canAccess('ranking')" index="/ranking">
          <el-icon><Trophy /></el-icon>
          <span>楼栋对标</span>
        </el-menu-item>
        <el-menu-item v-if="canAccess('reports')" index="/reports">
          <el-icon><DocumentCopy /></el-icon>
          <span>报表中心</span>
        </el-menu-item>
        <el-menu-item v-if="canAccess('query')" index="/query">
          <el-icon><Search /></el-icon>
          <span>数据查询</span>
        </el-menu-item>
        <el-sub-menu v-if="canAccess('system/users') || canAccess('system/config') || canAccess('system/dicts') || canAccess('system/factors')" index="system">
          <template #title>
            <el-icon><Setting /></el-icon>
            <span>系统管理</span>
          </template>
          <el-menu-item v-if="canAccess('system/users')" index="/system/users">用户管理</el-menu-item>
          <el-menu-item v-if="canAccess('system/config')" index="/system/config">系统配置</el-menu-item>
          <el-menu-item v-if="canAccess('system/dicts')" index="/system/dicts">字典管理</el-menu-item>
          <el-menu-item v-if="canAccess('system/factors')" index="/system/factors">碳排放因子</el-menu-item>
        </el-sub-menu>
      </el-menu>
    </aside>
    <div class="main-content">
      <header class="header">
        <span class="page-title">{{ pageTitle }}</span>
        <div class="header-right">
          <span class="user-name">{{ userStore.user?.real_name || userStore.user?.username }}</span>
          <el-button type="primary" link @click="handleLogout">退出</el-button>
        </div>
      </header>
      <main class="page-content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { DataLine, OfficeBuilding, Document, DocumentCopy, Upload, DataAnalysis, Trophy, Search, Setting, CircleCheck } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const activeMenu = computed(() => route.path)
const pageTitle = computed(() => route.meta?.title || '碳足迹总览')

const routeRoles = {
  'campus/departments': ['admin'],
  'campus/areas': ['admin', 'department', 'user'],
  'campus/buildings': ['admin', 'department', 'user'],
  'energy/records': ['admin', 'department', 'user'],
  'energy/import': ['admin', 'department'],
  'energy/audit': ['admin', 'department'],
  'analysis/time': ['admin', 'department', 'user'],
  'analysis/anomaly': ['admin', 'department', 'user'],
  'analysis/warning-rules': ['admin', 'department', 'user'],
  'analysis/potential': ['admin', 'department', 'user'],
  'analysis/simulation': ['admin', 'department', 'user'],
  'ranking': ['admin', 'department', 'user'],
  'reports': ['admin', 'department', 'user'],
  'query': ['admin', 'department', 'user'],
  'system/users': ['admin'],
  'system/config': ['admin'],
  'system/dicts': ['admin'],
  'system/factors': ['admin'],
}

function canAccess(path) {
  const roles = routeRoles[path]
  if (!roles) return true
  return roles.includes(userStore.roleCode)
}

async function handleLogout() {
  await userStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.main-layout {
  display: flex;
  min-height: 100vh;
  background: var(--color-bg);
}
.sidebar {
  width: 220px;
  background: var(--color-card);
  border-right: 1px solid var(--color-border-light);
}
.logo {
  height: 56px;
  line-height: 56px;
  padding: 0 20px;
  font-size: 16px;
  font-weight: 600;
  color: var(--color-text-primary);
  border-bottom: 1px solid var(--color-border-light);
}
.el-menu {
  border: none;
  padding: 8px 0;
}
.main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.header {
  height: 56px;
  padding: 0 24px;
  background: var(--color-card);
  border-bottom: 1px solid var(--color-border-light);
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.page-title {
  font-size: 16px;
  color: var(--color-text-primary);
}
.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}
.user-name {
  font-size: 14px;
  color: var(--color-text-regular);
}
.page-content {
  flex: 1;
  padding: 24px;
  overflow: auto;
}
</style>
