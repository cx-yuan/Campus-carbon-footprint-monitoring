import request from './request'

export const reportsApi = {
  /** 查询报表数据 */
  query: (params) => request.post('/reports', params),
  /** 导出 Excel（返回 blob，需前端处理下载） */
  exportExcel: (params) => request.post('/reports/export', params, { responseType: 'blob' }),
}
