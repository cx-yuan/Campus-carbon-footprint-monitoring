import request from './request'

export const systemConfigApi = {
  getConfig: () => request.get('/system/config'),
  updateConfig: (data) => request.put('/system/config', data),
}

export const dictManageApi = {
  getTypes: () => request.get('/system/dicts/types'),
  getItems: (code, params) => request.get(`/system/dicts/types/${code}/items`, { params }),
  createItem: (code, data) => request.post(`/system/dicts/types/${code}/items`, data),
  updateItem: (code, id, data) => request.put(`/system/dicts/types/${code}/items/${id}`, data),
  deleteItem: (code, id) => request.delete(`/system/dicts/types/${code}/items/${id}`),
  toggleItem: (code, id) => request.put(`/system/dicts/types/${code}/items/${id}/toggle`),
}
