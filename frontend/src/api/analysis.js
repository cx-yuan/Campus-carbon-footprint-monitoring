import request from './request'

export const analysisApi = {
  getTimeDimension: (params) => request.get('/analysis/time-dimension', { params }),
  getAnomalyList: (params) => request.get('/analysis/anomaly', { params }),
  getAnomalyDetail: (id) => request.get(`/analysis/anomaly/${id}`),
  handleAnomaly: (id, data) => request.put(`/analysis/anomaly/${id}/handle`, data),
  detectAnomaly: (data) => request.post('/analysis/anomaly/detect', data || {}),
  getEnergyPotential: (params) => request.get('/analysis/energy-potential', { params }),
  getTemplates: () => request.get('/analysis/templates'),
  runSimulation: (data) => request.post('/analysis/simulation', data),
}

export const warningRulesApi = {
  getList: (params) => request.get('/analysis/warning-rules', { params }),
  getAll: () => request.get('/analysis/warning-rules/all'),
  getOne: (id) => request.get(`/analysis/warning-rules/${id}`),
  create: (data) => request.post('/analysis/warning-rules', data),
  update: (id, data) => request.put(`/analysis/warning-rules/${id}`, data),
  delete: (id) => request.delete(`/analysis/warning-rules/${id}`),
  toggle: (id) => request.put(`/analysis/warning-rules/${id}/toggle`),
}
