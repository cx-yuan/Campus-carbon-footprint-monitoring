<template>
  <div class="page">
    <el-card class="form-card">
      <template #header>减排方案模拟</template>
      <el-form :model="form" label-width="100px" style="max-width:480px">
        <el-form-item label="减排方案">
          <el-select v-model="form.template_id" placeholder="请选择" style="width:100%">
            <el-option
              v-for="t in templates"
              :key="t.id"
              :label="t.name"
              :value="t.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="目标楼栋">
          <el-select v-model="form.building_id" placeholder="请选择" filterable style="width:100%">
            <el-option
              v-for="b in buildings"
              :key="b.id"
              :label="`${b.name} (${b.code})`"
              :value="b.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="节能率(%)">
          <el-input-number v-model="form.save_rate" :min="1" :max="100" :precision="1" style="width:100%" />
        </el-form-item>
        <el-form-item label="改造面积(㎡)">
          <el-input-number v-model="form.area_sqm" :min="0" :precision="0" placeholder="可选" style="width:100%" />
        </el-form-item>
        <el-form-item label="投资额(元)">
          <el-input-number v-model="form.investment" :min="0" :precision="0" placeholder="可选，用于计算回收期" style="width:100%" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="simulating" @click="runSim">模拟计算</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card v-if="result" class="result-card">
      <template #header>模拟结果</template>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="方案">{{ result.template_name }}</el-descriptions-item>
        <el-descriptions-item label="节能率">{{ result.save_rate }}%</el-descriptions-item>
        <el-descriptions-item label="年节约能耗">{{ result.annual_energy_saved }} {{ result.energy_unit || 'kWh' }}</el-descriptions-item>
        <el-descriptions-item label="年碳减排">{{ result.annual_carbon_reduction }} kgCO₂</el-descriptions-item>
        <el-descriptions-item v-if="result.payback_years" label="投资回收期">{{ result.payback_years }} 年</el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { analysisApi } from '@/api/analysis'
import request from '@/api/request'

const templates = ref([])
const buildings = ref([])
const form = ref({
  template_id: null,
  building_id: null,
  save_rate: 30,
  area_sqm: null,
  investment: null,
})
const simulating = ref(false)
const result = ref(null)

async function loadTemplates() {
  const res = await analysisApi.getTemplates()
  if (res.data.code === 0) {
    templates.value = res.data.data || []
    if (templates.value.length && !form.value.template_id) {
      form.value.template_id = templates.value[0].id
      form.value.save_rate = templates.value[0].default_save_rate || 30
    }
  }
}

async function loadBuildings() {
  const res = await request.get('/campus/buildings', { params: { per_page: 200 } })
  if (res.data.code === 0) {
    buildings.value = res.data.data?.items || []
  }
}

async function runSim() {
  if (!form.value.template_id || !form.value.building_id) {
    ElMessage.warning('请选择减排方案和目标楼栋')
    return
  }
  simulating.value = true
  result.value = null
  try {
    const res = await analysisApi.runSimulation({
      template_id: form.value.template_id,
      building_id: form.value.building_id,
      save_rate: form.value.save_rate,
      area_sqm: form.value.area_sqm || undefined,
      investment: form.value.investment || undefined,
    })
    if (res.data.code === 0) {
      result.value = res.data.data
      ElMessage.success('模拟完成')
    } else {
      ElMessage.error(res.data.msg || '模拟失败')
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.msg || '请求失败')
  } finally {
    simulating.value = false
  }
}

onMounted(() => {
  loadTemplates()
  loadBuildings()
})
</script>

<style scoped>
.page { padding: 0; }
.form-card { margin-bottom: 20px; }
.result-card { margin-top: 20px; }
</style>
