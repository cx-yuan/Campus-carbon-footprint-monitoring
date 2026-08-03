import request from './request'

export const importBatchesApi = {
  getList: (params) => request.get('/import-batches/', { params }),
  getDetail: (id) => request.get(`/import-batches/${id}`),
}
