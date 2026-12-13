
import { useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'

import { useAuth } from '../features/auth/AuthContext'
import './AppLayout.css'

const navigationItems = [
  { label: 'Dashboard', icon: '◫', path: '/dashboard' },
  { label: 'Knowledge Chat', icon: '✧', path: '/knowledge' },
  { label: 'Documents', icon: '▤', path: '/documents' },
  {
    label: 'Users',
    icon: '♙',
    path: '/users',
    roles: ['admin', 'manager'],
  },
  { label: 'Retrieval Explorer', icon: '⌕', path: '/retrieval' },
  { label: 'Evaluation', icon: '◎', path: '/evaluation' },
]

const pageTitles: Record<string, string> = {
  '/dashboard': 'Dashboard',
  '/knowledge': 'Knowledge Assistant',
  '/documents': 'Documents',
  '/users': 'User Management',
  '/retrieval': 'Retrieval Explorer',
  '/evaluation': 'RAG Evaluation',
}

export default function AppLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const [collapsed, setCollapsed] = useState(
    () => localStorage.getItem('nexora-sidebar-collapsed') === 'true',
  )

  const toggleSidebar = () => {
    const nextState = !collapsed
    setCollapsed(nextState)
    localStorage.setItem('nexora-sidebar-collapsed', String(nextState))
  }

  const handleLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

  const pageTitle = pageTitles[location.pathname] || 'Workspace'

  const visibleNavigationItems = navigationItems.filter((item) => {
    if (!('roles' in item) || !item.roles) return true
    return item.roles.includes(user?.role || '')
  })

  const formattedRole = user?.role
    ? user.role.charAt(0).toUpperCase() + user.role.slice(1)
    : 'User'

  return (
    <div className={`app-layout ${collapsed ? 'sidebar-collapsed' : ''}`}>
      <aside className="app-sidebar">
        <div className="app-brand">
          <div className="app-logo">N</div>
          <div className="app-brand-text">
            <h2>NEXORA</h2>
            <span>Knowledge Platform</span>
          </div>
        </div>

        <div className="app-sidebar-label">WORKSPACE</div>

        <nav className="app-navigation">
          {visibleNavigationItems.map((item) =>
            'disabled' in item && item.disabled ? (
              <div
                key={item.label}
                className="app-nav-item disabled"
                aria-disabled="true"
                title={collapsed ? `${item.label} — Coming soon` : undefined}
              >
                <span className="app-nav-icon">{item.icon}</span>
                <span className="app-nav-label">{item.label}</span>
                <span className="app-coming-soon">Soon</span>
              </div>
            ) : (
              <NavLink
                key={item.path}
                to={item.path || '/'}
                end
                title={collapsed ? item.label : undefined}
                className={({ isActive }) =>
                  `app-nav-item ${isActive ? 'active' : ''}`
                }
              >
                <span className="app-nav-icon">{item.icon}</span>
                <span className="app-nav-label">{item.label}</span>
              </NavLink>
            ),
          )}
        </nav>

        <div className="app-sidebar-bottom">
          <div className="app-platform-status">
            <span className="app-status-dot" />
            <span className="app-nav-label">Platform workspace</span>
          </div>

          <button
            className="app-logout"
            type="button"
            onClick={handleLogout}
            title={collapsed ? 'Sign out' : undefined}
          >
            <span className="app-nav-icon">↪</span>
            <span className="app-nav-label">Sign out</span>
          </button>
        </div>
      </aside>

      <main className="app-main">
        <header className="app-topbar">
          <div className="app-topbar-left">
            <button
              className="sidebar-toggle"
              type="button"
              onClick={toggleSidebar}
              aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              <span>☰</span>
            </button>

            <div className="app-page-heading">
              <span className="app-breadcrumb">
                Workspace / {pageTitle}
              </span>
              <h1>{pageTitle}</h1>
            </div>
          </div>

          <div className="app-user">
            <div className="app-user-avatar">
              {user?.full_name?.charAt(0).toUpperCase() || 'U'}
            </div>
            <div className="app-user-details">
              <strong>{user?.full_name || 'User'}</strong>
              <span>{formattedRole}</span>
            </div>
          </div>
        </header>

        <div className="app-page-container" key={location.pathname}>
          <Outlet />
        </div>
      </main>
    </div>
  )
}
