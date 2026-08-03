<template>
  <div class="page">
    <div class="card">
      <div class="card-title">系统配置</div>
      <el-form v-loading="loading" :model="form" label-width="140px" style="max-width:560px">
        <el-form-item label="站点名称">
          <el-input v-model="form.site_name" placeholder="校园碳足迹监测平台" />
        </el-form-item>
        <el-form-item label="站点Logo URL">
          <el-input v-model="form.site_logo" placeholder="Logo 图片地址" />
        </el-form-item>
        <el-form-item label="默认分页大小">
          <el-input-number v-model="form.page_size_default" :min="5" :max="100" />
        </el-form-item>
        <el-form-item label="主题主色">
          <el-input v-model="form.theme_primary_color" placeholder="#a8d8ea">
            <template #append>
              <el-color-picker v-model="form.theme_primary_color" />
            </template>
          </el-input>
        </el-form-item>
        <el-form-item label="默认碳排放单位">
          <el-select v-model="form.carbon_unit_default" style="width:100%">
            <el-option label="kgCO₂" value="kgCO2" />
            <el-option label="tCO₂" value="tCO2" />
            <el-option label="gCO₂" value="gCO2" />
          </el-select>
        </el-form-item>
        <el-form-item label="预警默认阈值">
          <el-input v-model="form.alert_threshold_default" placeholder="同比/环比倍数，如 1.3">
            <template #append>倍</template>
          </el-input>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="saving" @click="save">保存配置</el-button>
        </el-form-item>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { systemConfigApi } from '@/api/system'

const loading = ref(false)
const saving = ref(false)
const form = reactive({
  site_name: '',
  site_logo: '',
  page_size_default: 20,
  theme_primary_color: '#a8d8ea',
  carbon_unit_default: 'kgCO2',
  alert_threshold_default: '1.3',
})

async function load() {
  loading.value = true
  try {
    const res = await systemConfigApi.getConfig()
    if (res.data.code === 0) {
      const d = res.data.data || {}
      form.site_name = d.site_name || '校园碳足迹监测平台'
      form.site_logo = d.site_logo || ''
      form.page_size_default = parseInt(d.page_size_default, 10) || 20
      form.theme_primary_color = d.theme_primary_color || '#a8d8ea'
      form.carbon_unit_default = d.carbon_unit_default || 'kgCO2'
      form.alert_threshold_default = d.alert_threshold_default || '1.3'
    }
  } finally {
    loading.value = false
  }
}

async function save() {
  saving.value = true
  try {
    const payload = {
      site_name: form.site_name,
      site_logo: form.site_logo,
      page_size_default: String(form.page_size_default),
      theme_primary_color: form.theme_primary_color,
      carbon_unit_default: form.carbon_unit_default,
      alert_threshold_default: form.alert_threshold_default,
    }
    await systemConfigApi.updateConfig(payload)
    ElMessage.success('保存成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.page { padding: 0; }
.card { background: var(--color-card); border-radius: 8px; padding: 24px; }
.card-title { font-size: 16px; font-weight: 500; margin-bottom: 20px; }
</style>
