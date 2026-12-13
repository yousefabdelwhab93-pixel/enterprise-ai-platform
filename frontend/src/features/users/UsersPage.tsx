
import { useCallback, useEffect, useMemo, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { usersService } from './users.service'
import type {
  ManagedUser,
  UserCreate,
  UserRole,
  UserUpdate,
} from './users.types'
import './UsersPage.css'

type UserFormMode = 'create' | 'edit'

interface UserFormState {
  full_name: string
  email: string
  password: string
  role: UserRole
}

const EMPTY_FORM: UserFormState = {
  full_name: '',
  email: '',
  password: '',
  role: 'user',
}

const ROLE_LABELS: Record<UserRole, string> = {
  admin: 'Admin',
  manager: 'Manager',
  agent: 'Agent',
  user: 'User',
}

function getErrorMessage(error: unknown): string {
  const apiError = error as {
    response?: {
      data?: {
        detail?: string | { msg?: string }[]
      }
    }
  }

  const detail = apiError.response?.data?.detail

  if (typeof detail === 'string') return detail

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).filter(Boolean).join(', ')
  }

  return 'Something went wrong. Please try again.'
}

function UsersPage() {
  const { user } = useAuth()

  const isAdmin = user?.role === 'admin'
  const isManager = user?.role === 'manager'
  const canManageUsers = isAdmin

  const [users, setUsers] = useState<ManagedUser[]>([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const [search, setSearch] = useState('')
  const [roleFilter, setRoleFilter] = useState<'all' | UserRole>('all')
  const [includeInactive, setIncludeInactive] = useState(false)

  const [modalOpen, setModalOpen] = useState(false)
  const [modalMode, setModalMode] = useState<UserFormMode>('create')
  const [selectedUser, setSelectedUser] = useState<ManagedUser | null>(null)
  const [form, setForm] = useState<UserFormState>(EMPTY_FORM)

  const [updatingUserId, setUpdatingUserId] = useState<string | null>(null)

  const loadUsers = useCallback(async () => {
    if (!user?.tenant_id) return

    try {
      setLoading(true)
      setError('')

      const data = await usersService.getAll(
        user.tenant_id,
        canManageUsers && includeInactive,
      )

      setUsers(data)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [user?.tenant_id, canManageUsers, includeInactive])

  useEffect(() => {
    void loadUsers()
  }, [loadUsers])

  const filteredUsers = useMemo(() => {
    const normalizedSearch = search.trim().toLowerCase()

    return users.filter((item) => {
      const matchesSearch =
        !normalizedSearch ||
        item.full_name.toLowerCase().includes(normalizedSearch) ||
        item.email.toLowerCase().includes(normalizedSearch)

      const matchesRole =
        roleFilter === 'all' || item.role === roleFilter

      return matchesSearch && matchesRole
    })
  }, [users, search, roleFilter])

  const stats = useMemo(() => {
    return {
      total: users.length,
      active: users.filter((item) => item.is_active).length,
      inactive: users.filter((item) => !item.is_active).length,
    }
  }, [users])

  const openCreateModal = () => {
    setModalMode('create')
    setSelectedUser(null)
    setForm(EMPTY_FORM)
    setError('')
    setSuccess('')
    setModalOpen(true)
  }

  const openEditModal = (selected: ManagedUser) => {
    setModalMode('edit')
    setSelectedUser(selected)
    setForm({
      full_name: selected.full_name,
      email: selected.email,
      password: '',
      role: selected.role,
    })
    setError('')
    setSuccess('')
    setModalOpen(true)
  }

  const closeModal = () => {
    if (saving) return

    setModalOpen(false)
    setSelectedUser(null)
    setForm(EMPTY_FORM)
  }

  const handleCreate = async () => {
    if (!user?.tenant_id) return

    if (
      !form.full_name.trim() ||
      !form.email.trim() ||
      !form.password
    ) {
      setError('Please fill in all required fields.')
      return
    }

    if (form.password.length < 8) {
      setError('Password must contain at least 8 characters.')
      return
    }

    const payload: UserCreate = {
      tenant_id: user.tenant_id,
      full_name: form.full_name.trim(),
      email: form.email.trim(),
      password: form.password,
      role: form.role,
    }

    try {
      setSaving(true)
      setError('')

      await usersService.create(payload)

      setModalOpen(false)
      setForm(EMPTY_FORM)
      setSuccess('User created successfully.')

      await loadUsers()
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const handleUpdate = async () => {
    if (!user?.tenant_id || !selectedUser) return

    if (!form.full_name.trim() || !form.email.trim()) {
      setError('Name and email are required.')
      return
    }

    const payload: UserUpdate = {
      full_name: form.full_name.trim(),
      email: form.email.trim(),
    }

    if (selectedUser.id !== user.id) {
      payload.role = form.role
    }

    try {
      setSaving(true)
      setError('')

      await usersService.update(
        selectedUser.id,
        user.tenant_id,
        payload,
      )

      setModalOpen(false)
      setSelectedUser(null)
      setForm(EMPTY_FORM)
      setSuccess('User updated successfully.')

      await loadUsers()
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()

    if (!canManageUsers) return

    if (modalMode === 'create') {
      await handleCreate()
    } else {
      await handleUpdate()
    }
  }

  const handleToggleStatus = async (target: ManagedUser) => {
    if (!user?.tenant_id || !canManageUsers) return

    if (target.id === user.id) {
      setError('You cannot deactivate your own account.')
      return
    }

    const nextStatus = !target.is_active
    const action = nextStatus ? 'activate' : 'deactivate'

    const confirmed = window.confirm(
      `Are you sure you want to ${action} ${target.full_name}?`,
    )

    if (!confirmed) return

    try {
      setUpdatingUserId(target.id)
      setError('')
      setSuccess('')

      const payload: UserUpdate = {
        is_active: nextStatus,
      }

      await usersService.update(
        target.id,
        user.tenant_id,
        payload,
      )

      setSuccess(
        `User ${nextStatus ? 'activated' : 'deactivated'} successfully.`,
      )

      await loadUsers()
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setUpdatingUserId(null)
    }
  }

  if (!user || (!isAdmin && !isManager)) {
    return <Navigate to="/dashboard" replace />
  }

  return (
    <div className="users-page">
      <div className="users-header">
        <div>
          <span className="users-eyebrow">WORKSPACE MANAGEMENT</span>
          <h1>Users Management</h1>
          <p>Manage workspace members, roles, and account status.</p>
        </div>

        {canManageUsers && (
          <button
            type="button"
            className="users-primary-button"
            onClick={openCreateModal}
          >
            <span>+</span>
            Add User
          </button>
        )}
      </div>

      {isManager && (
        <div className="users-info-banner">
          You have read-only access to workspace users.
        </div>
      )}

      {error && (
        <div className="users-alert users-alert-error">
          <span>{error}</span>
          <button type="button" onClick={() => setError('')}>
            ×
          </button>
        </div>
      )}

      {success && (
        <div className="users-alert users-alert-success">
          <span>{success}</span>
          <button type="button" onClick={() => setSuccess('')}>
            ×
          </button>
        </div>
      )}

      <div className="users-stats">
        <div className="users-stat-card">
          <span className="users-stat-label">Total Users</span>
          <strong>{stats.total}</strong>
          <span className="users-stat-description">
            Workspace members
          </span>
        </div>

        <div className="users-stat-card">
          <span className="users-stat-label">Active Users</span>
          <strong>{stats.active}</strong>
          <span className="users-stat-description">
            Currently active
          </span>
        </div>

        <div className="users-stat-card">
          <span className="users-stat-label">Inactive Users</span>
          <strong>{stats.inactive}</strong>
          <span className="users-stat-description">
            Deactivated accounts
          </span>
        </div>
      </div>

      <section className="users-content">
        <div className="users-toolbar">
          <div className="users-search">
            <span>⌕</span>
            <input
              type="search"
              placeholder="Search by name or email..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </div>

          <div className="users-filters">
            <select
              value={roleFilter}
              onChange={(event) =>
                setRoleFilter(event.target.value as 'all' | UserRole)
              }
              aria-label="Filter by role"
            >
              <option value="all">All Roles</option>
              <option value="admin">Admin</option>
              <option value="manager">Manager</option>
              <option value="agent">Agent</option>
              <option value="user">User</option>
            </select>

            {canManageUsers && (
              <label className="users-checkbox">
                <input
                  type="checkbox"
                  checked={includeInactive}
                  onChange={(event) =>
                    setIncludeInactive(event.target.checked)
                  }
                />
                Include inactive
              </label>
            )}

            <button
              type="button"
              className="users-refresh-button"
              onClick={() => void loadUsers()}
              disabled={loading}
              title="Refresh users"
            >
              ↻
            </button>
          </div>
        </div>

        <div className="users-table-wrapper">
          <table className="users-table">
            <thead>
              <tr>
                <th>User</th>
                <th>Role</th>
                <th>Status</th>
                <th>Joined</th>
                {canManageUsers && <th>Actions</th>}
              </tr>
            </thead>

            <tbody>
              {loading ? (
                <tr>
                  <td
                    colSpan={canManageUsers ? 5 : 4}
                    className="users-empty-state"
                  >
                    Loading users...
                  </td>
                </tr>
              ) : filteredUsers.length === 0 ? (
                <tr>
                  <td
                    colSpan={canManageUsers ? 5 : 4}
                    className="users-empty-state"
                  >
                    No users found.
                  </td>
                </tr>
              ) : (
                filteredUsers.map((item) => {
                  const isCurrentUser = item.id === user.id
                  const isUpdating = updatingUserId === item.id

                  return (
                    <tr key={item.id}>
                      <td>
                        <div className="users-user-cell">
                          <div className="users-avatar">
                            {item.full_name
                              .trim()
                              .charAt(0)
                              .toUpperCase()}
                          </div>

                          <div className="users-user-details">
                            <strong>
                              {item.full_name}
                              {isCurrentUser && (
                                <span className="users-you-label">
                                  You
                                </span>
                              )}
                            </strong>
                            <span>{item.email}</span>
                          </div>
                        </div>
                      </td>

                      <td>
                        <span
                          className={`users-role-badge users-role-${item.role}`}
                        >
                          {ROLE_LABELS[item.role]}
                        </span>
                      </td>

                      <td>
                        <span
                          className={`users-status-badge ${
                            item.is_active ? 'is-active' : 'is-inactive'
                          }`}
                        >
                          <span className="users-status-dot" />
                          {item.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>

                      <td>
                        {new Date(item.created_at).toLocaleDateString()}
                      </td>

                      {canManageUsers && (
                        <td>
                          <div className="users-actions">
                            <button
                              type="button"
                              className="users-action-button"
                              onClick={() => openEditModal(item)}
                              title="Edit user"
                            >
                              Edit
                            </button>

                            <button
                              type="button"
                              className={`users-action-button ${
                                item.is_active
                                  ? 'users-deactivate-button'
                                  : 'users-activate-button'
                              }`}
                              onClick={() => void handleToggleStatus(item)}
                              disabled={isCurrentUser || isUpdating}
                              title={
                                isCurrentUser
                                  ? 'You cannot deactivate yourself'
                                  : item.is_active
                                    ? 'Deactivate user'
                                    : 'Activate user'
                              }
                            >
                              {isUpdating
                                ? 'Updating...'
                                : item.is_active
                                  ? 'Deactivate'
                                  : 'Activate'}
                            </button>
                          </div>
                        </td>
                      )}
                    </tr>
                  )
                })
              )}
            </tbody>
          </table>
        </div>

        <div className="users-table-footer">
          Showing {filteredUsers.length} of {users.length} users
        </div>
      </section>

      {modalOpen && (
        <div
          className="users-modal-overlay"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) closeModal()
          }}
        >
          <div
            className="users-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="users-modal-title"
          >
            <div className="users-modal-header">
              <div>
                <span className="users-eyebrow">
                  {modalMode === 'create' ? 'NEW MEMBER' : 'MEMBER DETAILS'}
                </span>
                <h2 id="users-modal-title">
                  {modalMode === 'create' ? 'Add New User' : 'Edit User'}
                </h2>
              </div>

              <button
                type="button"
                className="users-modal-close"
                onClick={closeModal}
                disabled={saving}
                aria-label="Close dialog"
              >
                ×
              </button>
            </div>

            <form onSubmit={handleSubmit}>
              <div className="users-form-group">
                <label htmlFor="user-full-name">Full Name</label>
                <input
                  id="user-full-name"
                  type="text"
                  value={form.full_name}
                  onChange={(event) =>
                    setForm((previous) => ({
                      ...previous,
                      full_name: event.target.value,
                    }))
                  }
                  placeholder="Enter full name"
                  minLength={2}
                  maxLength={150}
                  required
                />
              </div>

              <div className="users-form-group">
                <label htmlFor="user-email">Email Address</label>
                <input
                  id="user-email"
                  type="email"
                  value={form.email}
                  onChange={(event) =>
                    setForm((previous) => ({
                      ...previous,
                      email: event.target.value,
                    }))
                  }
                  placeholder="name@company.com"
                  required
                />
              </div>

              {modalMode === 'create' && (
                <div className="users-form-group">
                  <label htmlFor="user-password">Password</label>
                  <input
                    id="user-password"
                    type="password"
                    value={form.password}
                    onChange={(event) =>
                      setForm((previous) => ({
                        ...previous,
                        password: event.target.value,
                      }))
                    }
                    placeholder="At least 8 characters"
                    minLength={8}
                    required
                  />
                </div>
              )}

              {(!selectedUser || selectedUser.id !== user.id) && (
                <div className="users-form-group">
                  <label htmlFor="user-role">Role</label>
                  <select
                    id="user-role"
                    value={form.role}
                    onChange={(event) =>
                      setForm((previous) => ({
                        ...previous,
                        role: event.target.value as UserRole,
                      }))
                    }
                  >
                    <option value="user">User</option>
                    <option value="agent">Agent</option>
                    <option value="manager">Manager</option>
                    <option value="admin">Admin</option>
                  </select>
                </div>
              )}

              <div className="users-modal-footer">
                <button
                  type="button"
                  className="users-secondary-button"
                  onClick={closeModal}
                  disabled={saving}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="users-primary-button"
                  disabled={saving}
                >
                  {saving
                    ? 'Saving...'
                    : modalMode === 'create'
                      ? 'Create User'
                      : 'Save Changes'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

export default UsersPage
