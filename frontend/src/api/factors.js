import request from './request'

export const factorsApi = {
  getList: (params) => request.get('/factors/', { params }),
  create: (data) => request.post('/factors/', data),
  update: (id, data) => request.put(`/factors/${id}`, data),
  delete: (id) => request.delete(`/factors/${id}`),
  toggle: (id) => request.put(`/factors/${id}/toggle`),
  recalc: (data) => request.post('/factors/recalc', data),
}
