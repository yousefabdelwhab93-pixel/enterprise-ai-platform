
import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
})

// Add JWT token automatically to every request
api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem('access_token')

  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }

  return config
})

// Handle API errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      sessionStorage.removeItem('access_token')
    }

    return Promise.reject(error)
  },
)

export default api
