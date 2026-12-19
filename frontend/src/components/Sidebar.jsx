import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  Package,
  Warehouse,
  ShoppingCart,
  TrendingUp,
  RefreshCw,
  FileText,
  Boxes,
  X,
} from 'lucide-react'

function Sidebar({ isOpen, closeSidebar }) {
  const menuItems = [
    { name: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
    { name: 'Products', path: '/products', icon: Package },
    { name: 'Inventory', path: '/inventory', icon: Warehouse },
    { name: 'Sales', path: '/sales', icon: ShoppingCart },
    { name: 'Forecasting', path: '/forecasts', icon: TrendingUp },
    { name: 'Reorder', path: '/reorder', icon: RefreshCw },
    { name: 'Reports', path: '/reports', icon: FileText },
  ]

  return (
    <>
      {isOpen && (
        <div className="sidebar-overlay" onClick={closeSidebar}></div>
      )}

      <aside className={`sidebar ${isOpen ? 'sidebar-open' : ''}`}>
        <div className="sidebar-header">
          <div className="sidebar-logo">
            <Boxes size={27} />
            <span>SmartInventory</span>
          </div>

          <button className="sidebar-close" onClick={closeSidebar}>
            <X size={22} />
          </button>
        </div>

        <div className="sidebar-menu">
          <p className="sidebar-label">MAIN MENU</p>

          {menuItems.map((item) => {
            const Icon = item.icon

            return (
              <NavLink
                key={item.name}
                to={item.path}
                end={item.path === '/dashboard'}
                className={({ isActive }) =>
                  `sidebar-link ${isActive ? 'active' : ''}`
                }
                onClick={closeSidebar}
              >
                <Icon size={20} />
                <span>{item.name}</span>
              </NavLink>
            )
          })}
        </div>

        <div className="sidebar-footer">
          <div className="sidebar-footer-icon">
            <Package size={19} />
          </div>

          <div>
            <strong>SmartInventory</strong>
            <p>Inventory Management</p>
          </div>
        </div>
      </aside>
    </>
  )
}

export default Sidebar