import request from './request'

export const carbonApi = {
  getOverview: () => request.get('/carbon/overview'),
  getBySource: (params) => request.get('/carbon/by-source', { params }),
  getByBuilding: (params) => request.get('/carbon/by-building', { params }),
  getTrend: (params) => request.get('/carbon/trend', { params }),
  getRanking: (params) => request.get('/carbon/ranking', { params }),
  calculate: () => request.post('/carbon/calculate'),
}
