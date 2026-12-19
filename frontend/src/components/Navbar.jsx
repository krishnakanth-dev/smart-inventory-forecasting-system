import { Menu, LogOut, UserCircle } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

function Navbar({ toggleSidebar }) {
  const { user, logout } = useAuth()

  return (
    <header className="dashboard-navbar">
      <div className="navbar-left">
        <button className="menu-toggle" onClick={toggleSidebar}>
          <Menu size={23} />
        </button>

        <div>
          <h2>Smart Inventory System</h2>
          <p>Manage your business efficiently</p>
        </div>
      </div>

      <div className="navbar-right">
        <div className="navbar-user">
          <UserCircle size={25} />

          <div className="navbar-user-info">
            <strong>{user?.full_name || 'User'}</strong>
            <span>{user?.role || 'Owner'}</span>
          </div>
        </div>

        <button className="logout-button" onClick={logout}>
          <LogOut size={18} />
          <span>Logout</span>
        </button>
      </div>
    </header>
  )
}

export default Navbar