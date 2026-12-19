import { useEffect, useState } from 'react'
import {
  Package,
  Warehouse,
  ShoppingCart,
  IndianRupee,
  AlertTriangle,
  RefreshCw,
  TrendingUp,
  TrendingDown,
  Activity,
  ShieldAlert,
} from 'lucide-react'

import { useAuth } from '../context/AuthContext'
import { dashboardAPI, forecastAPI } from '../services/api'
import './Dashboard.css'

function Dashboard() {
  const { user } = useAuth()

  const [dashboardData, setDashboardData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    async function loadDashboard() {
      try {
        setLoading(true)
        setError('')

        const [
  products,
  inventory,
  lowStock,
  salesSummary,
  reorderRecommendations,
  forecasts,
] = await Promise.all([
  dashboardAPI.getProducts(),
  dashboardAPI.getInventory(),
  dashboardAPI.getLowStock(),
  dashboardAPI.getSalesSummary(),
  dashboardAPI.getReorderRecommendations(),
  forecastAPI.getAll(),
])

        const inventoryItems = inventory.inventory || []

        // Get existing forecast records
const forecastItems = forecasts.forecasts || []

// Calculate the next 7 days' date range
const today = new Date()

const formatLocalDate = (date) => {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')

  return `${year}-${month}-${day}`
}

const startDate = formatLocalDate(today)

const endDateObject = new Date(today)
endDateObject.setDate(endDateObject.getDate() + 7)

const endDate = formatLocalDate(endDateObject)

// Keep only forecasts for the next 7 days
const upcomingForecasts = forecastItems.filter(
  (forecast) =>
    forecast.forecast_date > startDate &&
    forecast.forecast_date <= endDate
)

// Calculate expected demand for each product
const demandByProduct = {}

upcomingForecasts.forEach((forecast) => {
  const productId = forecast.product_id

  demandByProduct[productId] =
    (demandByProduct[productId] || 0) +
    Number(forecast.predicted_demand || 0)
})

// Compare forecast demand with available inventory
const demandWarnings = inventoryItems
  .map((item) => {
    const expectedDemand =
      demandByProduct[item.product_id] || 0

    const currentStock = Number(item.current_stock || 0)
    const minimumStock = Number(item.minimum_stock || 0)

    const projectedStock = currentStock - expectedDemand

    return {
      product_id: item.product_id,
      product_name: item.product_name,
      current_stock: currentStock,
      expected_demand: expectedDemand,
      projected_stock: projectedStock,
      minimum_stock: minimumStock,
    }
  })
  .filter(
    (item) =>
      item.expected_demand > 0 &&
      item.projected_stock < item.minimum_stock
  )

// Calculate how many days current stock is expected to last
const demandCoverage = inventoryItems
  .map((item) => {
    const expectedDemand =
      demandByProduct[item.product_id] || 0

    const currentStock = Number(item.current_stock || 0)

    // Average daily demand based on the 7-day forecast
    const averageDailyDemand = expectedDemand / 7

    // Estimated number of days the stock will last
    const coverageDays =
      averageDailyDemand > 0
        ? currentStock / averageDailyDemand
        : null

    let coverageStatus = 'No Forecast'

    if (coverageDays !== null) {
      if (coverageDays <= 2) {
        coverageStatus = 'Critical'
      } else if (coverageDays <= 5) {
        coverageStatus = 'Low'
      } else if (coverageDays <= 10) {
        coverageStatus = 'Moderate'
      } else {
        coverageStatus = 'Healthy'
      }
    }

    return {
      product_id: item.product_id,
      product_name: item.product_name,
      current_stock: currentStock,
      average_daily_demand: averageDailyDemand,
      coverage_days: coverageDays,
      coverage_status: coverageStatus,
    }
  })

  .filter((item) => item.coverage_days !== null)

        const totalStock = inventoryItems.reduce(
          (total, item) =>
            total + Number(item.current_stock || 0),
          0
        )

        // Identify products with critical or low stock coverage
const coverageWarnings = demandCoverage.filter(
  (item) =>
    item.coverage_status === 'Critical' ||
    item.coverage_status === 'Low'
)

        // Calculate total maximum storage capacity
        const configuredItems = inventoryItems.filter(
          (item) => Number(item.maximum_stock) > 0
        )

        const totalCapacity = configuredItems.reduce(
          (total, item) =>
            total + Number(item.maximum_stock),
          0
        )

        // Stock utilization percentage
        const stockUtilization =
          totalCapacity > 0
            ? (configuredItems.reduce(
                (total, item) =>
                  total + Number(item.current_stock || 0),
                0
              ) / totalCapacity) * 100
            : 0

        // Products exceeding maximum stock
        const overstockedItems = inventoryItems.filter(
          (item) =>
            Number(item.maximum_stock) > 0 &&
            Number(item.current_stock) >
              Number(item.maximum_stock)
        )

        // Products approaching minimum stock
        // Defined as stock above minimum but within 20% of it
        const approachingMinimumItems = inventoryItems.filter(
          (item) => {
            const current = Number(item.current_stock)
            const minimum = Number(item.minimum_stock)

            return (
              minimum > 0 &&
              current > minimum &&
              current <= minimum * 1.2
            )
          }
        )

        setDashboardData({
          totalProducts: products.total_products || 0,
          totalStock,

          totalTransactions:
            salesSummary.summary.total_transactions || 0,

          totalRevenue:
            Number(salesSummary.summary.total_revenue) || 0,

          lowStockItems: lowStock.total_alerts || 0,

          reorderItems:
            reorderRecommendations.total_recommendations || 0,

          stockUtilization,
          overstockedItems,
          approachingMinimumItems,
          configuredItems: configuredItems.length,
          totalInventoryItems: inventoryItems.length,

          demandWarnings,
          demandCoverage,
          coverageWarnings,
        })

      } catch (err) {
        setError(
          err.message || 'Unable to load dashboard information.'
        )
      } finally {
        setLoading(false)
      }
    }

    loadDashboard()
  }, [])

  const cards = dashboardData
    ? [
        {
          title: 'Total Products',
          value: dashboardData.totalProducts,
          description: 'Products in your business',
          icon: Package,
        },
        {
          title: 'Available Stock',
          value: dashboardData.totalStock,
          description: 'Total units currently available',
          icon: Warehouse,
        },
        {
          title: 'Sales Transactions',
          value: dashboardData.totalTransactions,
          description: 'Total recorded sales',
          icon: ShoppingCart,
        },
        {
          title: 'Total Revenue',
          value: `₹${dashboardData.totalRevenue.toLocaleString(
            'en-IN',
            {
              minimumFractionDigits: 2,
              maximumFractionDigits: 2,
            }
          )}`,
          description: 'Money earned from sales',
          icon: IndianRupee,
        },
        {
          title: 'Low Stock Items',
          value: dashboardData.lowStockItems,
          description: 'Products that need attention',
          icon: AlertTriangle,
        },
        {
          title: 'Reorder Suggestions',
          value: dashboardData.reorderItems,
          description: 'Suggested purchase orders',
          icon: RefreshCw,
        },
      ]
    : []

  if (loading) {
    return (
      <div className="dashboard-loading">
        Loading your business information...
      </div>
    )
  }

  if (error) {
    return (
      <div className="dashboard-error">
        <h3>Unable to load dashboard</h3>
        <p>{error}</p>
        <button onClick={() => window.location.reload()}>
          Try Again
        </button>
      </div>
    )
  }

  return (
    <div className="dashboard-page">

      {/* Dashboard Heading */}

      <div className="dashboard-heading">
        <div>
          <h1>Dashboard</h1>
          <p>
            Welcome to {user?.business_name || 'your business'}!
            Here's how your business is doing.
          </p>
        </div>
      </div>

      {/* Business Overview */}

      <div className="dashboard-section-heading">
        <h2>Business Overview</h2>
        <p>A quick look at your business activities.</p>
      </div>

      <div className="dashboard-stats-grid">
        {cards.map((card) => {
          const Icon = card.icon

          return (
            <div
              className="dashboard-stat-card"
              key={card.title}
            >
              <div className="stat-card-top">
                <div className="stat-icon">
                  <Icon size={22} />
                </div>
              </div>

              <h3>{card.title}</h3>

              <div className="stat-value">
                {card.value}
              </div>

              <p>{card.description}</p>
            </div>
          )
        })}
      </div>

      {/* Inventory Health Overview */}

      {dashboardData.totalProducts > 0 && (
        <section className="inventory-health-section">

          <div className="dashboard-section-heading">
            <h2>Inventory Health Overview</h2>
            <p>
              Understand your current stock levels and storage
              utilization.
            </p>
          </div>

          <div className="inventory-health-grid">

            {/* Stock Utilization */}

            <div className="health-card">
              <div className="health-card-heading">
                <div className="health-icon utilization-icon">
                  <Activity size={21} />
                </div>
                <span>Stock Utilization</span>
              </div>

              <h3>
                {dashboardData.stockUtilization.toFixed(1)}%
              </h3>

              <div className="utilization-progress">
                <div
                  className="utilization-progress-fill"
                  style={{
                    width: `${Math.min(
                      dashboardData.stockUtilization,
                      100
                    )}%`,
                  }}
                />
              </div>

              <p>
                {dashboardData.configuredItems > 0
                  ? `${dashboardData.configuredItems} products with maximum stock configured`
                  : 'Maximum stock limits have not been configured'}
              </p>
            </div>

            {/* Overstocked Products */}

            <div className="health-card">
              <div className="health-card-heading">
                <div className="health-icon overstock-icon">
                  <TrendingUp size={21} />
                </div>
                <span>Overstocked Products</span>
              </div>

              <h3>
                {dashboardData.overstockedItems.length}
              </h3>

              <p>
                Products exceeding their configured maximum
                stock limit.
              </p>
            </div>

            {/* Approaching Minimum */}

            <div className="health-card">
              <div className="health-card-heading">
                <div className="health-icon approaching-icon">
                  <TrendingDown size={21} />
                </div>
                <span>Approaching Minimum Stock</span>
              </div>

              <h3>
                {dashboardData.approachingMinimumItems.length}
              </h3>

              <p>
                Products getting close to their minimum
                stock threshold.
              </p>
            </div>

          </div>

          {/* Demand Coverage Overview */}

<div className="demand-coverage-section">

  <div className="dashboard-section-heading">
    <h2>Demand Coverage Overview</h2>
    <p>
      Estimated number of days your current stock will last
      based on predicted demand.
    </p>
  </div>

  <div className="demand-coverage-table-wrapper">

    <table className="demand-coverage-table">

      <thead>
        <tr>
          <th>Product</th>
          <th>Current Stock</th>
          <th>Daily Demand</th>
          <th>Stock Coverage</th>
          <th>Status</th>
        </tr>
      </thead>

      <tbody>
        {dashboardData.demandCoverage.map((item) => (
          <tr key={item.product_id}>

            <td>{item.product_name}</td>

            <td>{item.current_stock} units</td>

            <td>
              {item.average_daily_demand.toFixed(1)} units
            </td>

            <td>
              {item.coverage_days.toFixed(1)} days
            </td>

            <td>
              <span
                className={`coverage-status ${item.coverage_status
                  .toLowerCase()
                  .replace(' ', '-')}`}
              >
                {item.coverage_status}
              </span>
            </td>

          </tr>
        ))}

        {dashboardData.demandCoverage.length === 0 && (
          <tr>
            <td colSpan="5" className="no-coverage-data">
              No forecast data available for demand coverage.
            </td>
          </tr>
        )}

      </tbody>

    </table>

  </div>

  <p className="coverage-note">
    Coverage is estimated using the next 7 days of saved forecasts.
    Actual stock duration may vary with customer demand.
  </p>

</div>

          {/* Inventory Recommendations */}

          <div className="inventory-recommendations">

            <div className="recommendations-heading">
              <ShieldAlert size={21} />
              <h3>Inventory Attention Required</h3>
            </div>

            {dashboardData.overstockedItems.length === 0 &&
            dashboardData.approachingMinimumItems.length === 0 &&
            dashboardData.lowStockItems === 0 &&
            dashboardData.demandWarnings.length === 0 &&
dashboardData.coverageWarnings.length === 0 ? (

              <div className="healthy-inventory-message">
                <Activity size={19} />
                <span>
                  Your inventory is within the configured
                  stock limits.
                </span>
              </div>

            ) : (

              <div className="inventory-insight-list">

                {dashboardData.overstockedItems.map((item) => (
                  <div
                    className="inventory-insight-item"
                    key={`overstock-${item.inventory_id}`}
                  >
                    <AlertTriangle size={18} />

                    <div>
                      <strong>{item.product_name}</strong>
                      <p>
                        Overstocked by{' '}
                        {Number(item.current_stock) -
                          Number(item.maximum_stock)} units.
                        Consider reviewing your next purchase.
                      </p>
                    </div>


                  </div>
                ))}

                {/* Approaching Minimum Stock */}
                {dashboardData.approachingMinimumItems.map(
                  (item) => (
                    <div
                      className="inventory-insight-item"
                      key={`minimum-${item.inventory_id}`}
                    >
                      <TrendingDown size={18} />

                      <div>
                        <strong>{item.product_name}</strong>
                        <p>
                          Current stock is {item.current_stock}
                          {' '}units, close to the minimum of{' '}
                          {item.minimum_stock} units.
                        </p>
                      </div>
                    </div>
                  )
                )}
                {/* Low Stock Alerts */}
                {dashboardData.lowStockItems > 0 && (
                  <div className="inventory-insight-item">
                    <AlertTriangle size={18} />

                    <div>
                      <strong>Low stock alerts</strong>
                      <p>
                        {dashboardData.lowStockItems}
                        {' '}products are at or below their
                        minimum stock levels. Review your
                        Reorder page.
                      </p>
                    </div>
                  </div>
                )}
                {/* Demand-Based Stock Warnings */}

{dashboardData.demandWarnings.map((item) => (
  <div
    className="inventory-insight-item"
    key={`demand-${item.product_id}`}
  >
    <AlertTriangle size={18} />

    <div>
      <strong>
        {item.product_name} – Forecast Demand Warning
      </strong>

     <p>
        Current stock: {item.current_stock} units.
        Expected 7-day demand: {item.expected_demand.toFixed(1)} units.
        Projected remaining stock:{' '}
        {Math.max(0, item.projected_stock).toFixed(1)} units.
        Potential unmet demand:{' '}
        {Math.max(0, -item.projected_stock).toFixed(1)} units.
        This is below the minimum stock level of{' '}
        {item.minimum_stock} units. Consider arranging a reorder.
        </p>
    </div>
  </div>
))}

              </div>
            )}


          </div>

        </section>
      )}


      {/* Critical and Low Stock Coverage Warnings */}

{dashboardData.coverageWarnings.map((item) => (
  <div
    className="inventory-insight-item"
    key={`coverage-${item.product_id}`}
  >
    <AlertTriangle size={18} />

    <div>
      <strong>
        {item.product_name} – {item.coverage_status} Stock Coverage
      </strong>

      <p>
        Current stock: {item.current_stock} units.
        Average daily demand: {item.average_daily_demand.toFixed(1)} units.
        Estimated stock coverage: {item.coverage_days.toFixed(1)} days.
        Consider reviewing your reorder requirements.
      </p>
    </div>
  </div>
))}

      {/* Empty State */}

      {dashboardData.totalProducts === 0 && (
        <div className="dashboard-empty-state">
          <div className="empty-state-icon">
            <Package size={30} />
          </div>

          <h2>Your business is ready to get started!</h2>

          <p>
            You haven't added any products yet. Start by adding
            your products to manage stock, record sales and receive
            demand forecasts.
          </p>
        </div>
      )}

    </div>
  )
}

export default Dashboard
