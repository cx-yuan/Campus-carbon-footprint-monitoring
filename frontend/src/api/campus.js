import request from './request'

export const campusApi = {
  getDepartments: () => request.get('/campus/departments'),
  createDepartment: (data) => request.post('/campus/departments', data),
  updateDepartment: (id, data) => request.put(`/campus/departments/${id}`, data),
  deleteDepartment: (id) => request.delete(`/campus/departments/${id}`),

  getAreas: (params) => request.get('/campus/areas', { params }),
  createArea: (data) => request.post('/campus/areas', data),
  updateArea: (id, data) => request.put(`/campus/areas/${id}`, data),
  deleteArea: (id) => request.delete(`/campus/areas/${id}`),
  getAreaBuildings: (id) => request.get(`/campus/areas/${id}/buildings`),
  addAreaBuilding: (id, buildingId) => request.post(`/campus/areas/${id}/buildings`, { building_id: buildingId }),
  removeAreaBuilding: (areaId, buildingId) => request.delete(`/campus/areas/${areaId}/buildings/${buildingId}`),

  getBuildings: (params) => request.get('/campus/buildings', { params }),
  createBuilding: (data) => request.post('/campus/buildings', data),
  updateBuilding: (id, data) => request.put(`/campus/buildings/${id}`, data),
  deleteBuilding: (id) => request.delete(`/campus/buildings/${id}`),

  getBuildingDetail: (id) => request.get(`/campus/buildings/${id}/detail`),
  getBuildingTrend: (id, params) => request.get(`/campus/buildings/${id}/trend`, { params }),
  getBuildingBreakdown: (id, params) => request.get(`/campus/buildings/${id}/breakdown`, { params }),
  getBuildingRankingHistory: (id, params) => request.get(`/campus/buildings/${id}/ranking-history`, { params }),
  getBuildingAlerts: (id, params) => request.get(`/campus/buildings/${id}/alerts`, { params }),
  getBuildingRecords: (id, params) => request.get(`/campus/buildings/${id}/records`, { params }),
  getBuildingPotential: (id) => request.get(`/campus/buildings/${id}/potential`),
}
