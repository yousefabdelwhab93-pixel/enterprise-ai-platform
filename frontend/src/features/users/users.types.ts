export type UserRole = 'admin' | 'manager' | 'agent' | 'user'

export interface ManagedUser {
  id: string
  tenant_id: string
  full_name: string
  email: string
  role: UserRole
  is_active: boolean
  created_at: string
}

export interface UserCreate {
  tenant_id: string
  full_name: string
  email: string
  password: string
  role: UserRole
}

export interface UserUpdate {
  full_name?: string
  email?: string
  role?: UserRole
  is_active?: boolean
}