import api from '../../services/api'
import type {
  ManagedUser,
  UserCreate,
  UserUpdate,
} from './users.types'

export const usersService = {
  async getAll(
    tenantId: string,
    includeInactive = false,
  ): Promise<ManagedUser[]> {
    const response = await api.get<ManagedUser[]>('/users/', {
      params: {
        tenant_id: tenantId,
        include_inactive: includeInactive,
      },
    })

    return response.data
  },

  async create(payload: UserCreate): Promise<ManagedUser> {
    const response = await api.post<ManagedUser>('/users/', payload)
    return response.data
  },

  async update(
    userId: string,
    tenantId: string,
    payload: UserUpdate,
  ): Promise<ManagedUser> {
    const response = await api.patch<ManagedUser>(
      `/users/${userId}`,
      payload,
      { params: { tenant_id: tenantId } },
    )

    return response.data
  },
}