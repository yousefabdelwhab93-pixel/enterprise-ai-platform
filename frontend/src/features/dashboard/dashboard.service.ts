import api from '../../services/api'
import type { DashboardSummary } from './dashboard.types'

export const dashboardService = {
  async getSummary(): Promise<DashboardSummary> {
    const response = await api.get<DashboardSummary>('/dashboard/summary')
    return response.data
  },
}