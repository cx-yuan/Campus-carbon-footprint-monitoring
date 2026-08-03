import request from './request'

export const auditApi = {
  getPending: (params) => request.get('/audit/pending', { params }),
  batchApprove: (data) => request.post('/audit/approve', data),
  batchReject: (data) => request.post('/audit/reject', data),
  singleApprove: (id, data) => request.put(`/audit/${id}/approve`, data || {}),
  singleReject: (id, data) => request.put(`/audit/${id}/reject`, data || {}),
}
