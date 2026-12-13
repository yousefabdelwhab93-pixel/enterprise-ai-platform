
import api from '../../services/api'
import type { LoginRequest, TokenResponse, User } from './auth.types'

export const authService = {
  async login(credentials: LoginRequest): Promise<TokenResponse> {
    const response = await api.post<TokenResponse>(
      '/auth/login',
      credentials,
    )

    sessionStorage.setItem('access_token', response.data.access_token)

    return response.data
  },

  async getCurrentUser(): Promise<User> {
    const response = await api.get<User>('/auth/me')

    return response.data
  },

  logout(): void {
    sessionStorage.removeItem('access_token')
  },
}
