import request from './request'

export const energyApi = {
  getRecords: (params) => request.get('/energy/records', { params }),
  createRecord: (data) => request.post('/energy/records', data),
  updateRecord: (id, data) => request.put(`/energy/records/${id}`, data),
  deleteRecord: (id) => request.delete(`/energy/records/${id}`),
  prevalidateImport: (formData) => request.post('/energy/records/import/prevalidate', formData),
  importRecords: (formData) => request.post('/energy/records/import', formData),
}
