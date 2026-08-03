import axios from 'axios'
import { ElMessage } from 'element-plus'

const request = axios.create({
  baseURL: '/api',
  timeout: 10000,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
})

request.interceptors.response.use(
  (res) => res,
  (err) => {
    const isLoginApi = err.config?.url?.includes('/auth/login')
    if (err.response?.status === 401 && !isLoginApi) {
      window.location.href = '/login'
    }
    if (err.response?.status === 403) {
      ElMessage.error(err.response?.data?.msg || '无权限执行此操作')
    }
    return Promise.reject(err)
  }
)

export default request
