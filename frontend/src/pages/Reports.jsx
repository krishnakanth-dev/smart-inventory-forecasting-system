
import { useEffect, useMemo, useState } from 'react'
import {
  RefreshCw,
  IndianRupee,
  ShoppingCart,
  Package,
  AlertTriangle,
  TrendingUp,
  Boxes,
  CalendarDays,
  FileText,
} from 'lucide-react'

import {
  salesAPI,
  productAPI,
  inventoryAPI,
  forecastAPI,
  reorderAPI,
} from '../services/api'

import './Reports.css'




function Reports() {
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [sales, setSales] = useState([])
  const [salesSummary, setSalesSummary] = useState({})
  const [products, setProducts] = useState([])
  const [inventory, setInventory] = useState([])
  const [lowStock, setLowStock] = useState([])
  const [forecasts, setForecasts] = useState([])
  const [recommendations, setRecommendations] = useState([])

  const loadReports = async () => {
    setLoading(true)
    setError('')

    try {
      const [
        salesResponse,
        summaryResponse,
        productsResponse,
        inventoryResponse,
        lowStockResponse,
        forecastResponse,
        reorderResponse,
      ] = await Promise.all([
        salesAPI.getAll(),
        salesAPI.getSummary(),
        productAPI.getAll(),
        inventoryAPI.getAll(),
        inventoryAPI.getLowStock(),
        forecastAPI.getAll(),
        reorderAPI.getAll(),
      ])

      setSales(salesResponse.sales || [])
      setSalesSummary(summaryResponse.summary || {})
      setProducts(productsResponse.products || [])
      setInventory(inventoryResponse.inventory || [])
      setLowStock(lowStockResponse.alerts || [])
      setForecasts(forecastResponse.forecasts || [])
      setRecommendations(reorderResponse.recommendations || [])
    } catch (err) {
      console.error('Reports loading error:', err)
      setError(err.message || 'Unable to load reports.')
    } finally {
      setLoading(false)
    }
  }

useEffect(() => {
  const initializeReports = async () => {
    setError('')

    try {
      const [
        salesResponse,
        summaryResponse,
        productsResponse,
        inventoryResponse,
        lowStockResponse,
        forecastResponse,
        reorderResponse,
      ] = await Promise.all([
        salesAPI.getAll(),
        salesAPI.getSummary(),
        productAPI.getAll(),
        inventoryAPI.getAll(),
        inventoryAPI.getLowStock(),
        forecastAPI.getAll(),
        reorderAPI.getAll(),
      ])

      setSales(salesResponse.sales || [])
      setSalesSummary(summaryResponse.summary || {})
      setProducts(productsResponse.products || [])
      setInventory(inventoryResponse.inventory || [])
      setLowStock(lowStockResponse.alerts || [])
      setForecasts(forecastResponse.forecasts || [])
      setRecommendations(reorderResponse.recommendations || [])
    } catch (err) {
      console.error('Reports loading error:', err)
      setError(err.message || 'Unable to load reports.')
    } finally {
      setLoading(false)
    }
  }

  initializeReports()
}, [])

  const totalRevenue = Number(salesSummary.total_revenue || 0)
  const totalUnitsSold = Number(salesSummary.total_units_sold || 0)
  const totalTransactions = Number(salesSummary.total_transactions || 0)
  const averageSaleValue = Number(salesSummary.average_sale_value || 0)

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      maximumFractionDigits: 2,
    }).format(Number(value || 0))
  }

  const formatDate = (value) => {
    if (!value) return '-'

    return new Date(`${value}T00:00:00`).toLocaleDateString('en-IN', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
    })
  }

// Format dates for the PDF report
const formatPDFDate = (value) => {
  if (!value) return '-'

  const date = new Date(`${value}T00:00:00`)

  return date.toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'long',
    year: 'numeric',
  })
}

// Format the PDF generation date
const formatPDFGeneratedDate = () => {
  return new Date().toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'long',
    year: 'numeric',
  })
}

  // Group sales by product
  const productSales = useMemo(() => {
    const grouped = {}

    sales.forEach((sale) => {
      const name = sale.product_name || 'Unknown Product'

      if (!grouped[name]) {
        grouped[name] = {
          product_name: name,
          quantity: 0,
          revenue: 0,
        }
      }

      grouped[name].quantity += Number(sale.quantity_sold || 0)
      grouped[name].revenue += Number(sale.total_amount || 0)
    })

    return Object.values(grouped).sort(
      (a, b) => b.revenue - a.revenue
    )
  }, [sales])

  const maximumRevenue = Math.max(
    ...productSales.map((item) => item.revenue),
    1
  )

  // Keep only the latest forecast for each product and date
  const latestForecasts = useMemo(() => {
    const sortedForecasts = [...forecasts].sort((a, b) => {
      const dateComparison = String(a.forecast_date).localeCompare(
        String(b.forecast_date)
      )

      if (dateComparison !== 0) {
        return dateComparison
      }

      const productComparison =
        Number(a.product_id) - Number(b.product_id)

      if (productComparison !== 0) {
        return productComparison
      }

      const generatedComparison = String(b.generated_at || '').localeCompare(
        String(a.generated_at || '')
      )

      if (generatedComparison !== 0) {
        return generatedComparison
      }

      return Number(b.forecast_id) - Number(a.forecast_id)
    })

    const seen = new Set()

    return sortedForecasts.filter((item) => {
      const key = `${item.product_id}_${item.forecast_date}`

      if (seen.has(key)) {
        return false
      }

      seen.add(key)
      return true
    })
  }, [forecasts])

  // Group the latest forecasts by product
  const forecastSummary = useMemo(() => {
    const grouped = {}

    latestForecasts.forEach((forecast) => {
      const key = forecast.product_id
      const name = forecast.product_name || 'Unknown Product'

      if (!grouped[key]) {
        grouped[key] = {
          product_name: name,
          total_demand: 0,
          records: 0,
          model_name: forecast.model_name || '-',
          latest_date: forecast.forecast_date,
        }
      }

      grouped[key].total_demand += Number(
        forecast.predicted_demand || 0
      )

      grouped[key].records += 1

      // Keep the model used for the most recent forecast date
      if (
        forecast.forecast_date >= grouped[key].latest_date
      ) {
        grouped[key].latest_date = forecast.forecast_date
        grouped[key].model_name = forecast.model_name || '-'
      }
    })

    return Object.values(grouped).map((item) => ({
      ...item,
      total_demand: Number(item.total_demand.toFixed(2)),
    }))
  }, [latestForecasts])

  // Total demand without duplicate product/date forecasts
  const totalExpectedDemand = latestForecasts.reduce(
    (total, item) => total + Number(item.predicted_demand || 0),
    0
  )

  const pendingRecommendations = recommendations.filter(
    (item) => item.recommendation_status === 'pending'
  )

  const pendingPurchaseQuantity = pendingRecommendations.reduce(
    (total, item) => total + Number(item.recommended_quantity || 0),
    0
  )

  const getStatusClass = (status) => {
    return `report-status ${String(status || 'pending').toLowerCase()}`
  }

  const exportExcel = async () => {
  try {
    const XLSX = await import('xlsx')

    const workbook = XLSX.utils.book_new()

    // Indian Rupee format with two decimal places
    const currencyFormat = '₹#,##,##0.00'

    // Apply currency formatting based on column headers
    const formatCurrencyColumns = (worksheet) => {
      if (!worksheet['!ref']) return

      const range = XLSX.utils.decode_range(worksheet['!ref'])

      for (let col = range.s.c; col <= range.e.c; col++) {
        const headerCell = worksheet[
          XLSX.utils.encode_cell({ r: 0, c: col })
        ]

        const header = String(headerCell?.v || '').toLowerCase()

        const isCurrencyColumn =
          /revenue|amount|price|cost|value/.test(header)

        if (!isCurrencyColumn) continue

        for (let row = 1; row <= range.e.r; row++) {
          const cellAddress = XLSX.utils.encode_cell({
            r: row,
            c: col,
          })

          const cell = worksheet[cellAddress]

          if (cell && typeof cell.v === 'number') {
            cell.z = currencyFormat
          }
        }
      }
    }

    // Business Overview
    const overview = [
      ['Business Overview', 'Value'],
      ['Total Revenue', totalRevenue],
      ['Units Sold', totalUnitsSold],
      ['Total Transactions', totalTransactions],
      ['Average Sale Value', averageSaleValue],
      ['Total Products', products.length],
      ['Low Stock Products', lowStock.length],
    ]

    const overviewSheet = XLSX.utils.aoa_to_sheet(overview)

// Set column widths to prevent values from appearing as #######
overviewSheet['!cols'] = [
  { wch: 28 },
  { wch: 20 },
]

// Format monetary values in the Overview sheet
overviewSheet.B2.z = currencyFormat
overviewSheet.B5.z = currencyFormat
    XLSX.utils.book_append_sheet(
      workbook,
      overviewSheet,
      'Overview'
    )

    // Sales Report
    const salesSheet = XLSX.utils.json_to_sheet(sales)
    formatCurrencyColumns(salesSheet)

    XLSX.utils.book_append_sheet(
      workbook,
      salesSheet,
      'Sales'
    )

    // Product-wise Sales
    const productSalesSheet = XLSX.utils.json_to_sheet(productSales)
    formatCurrencyColumns(productSalesSheet)

    XLSX.utils.book_append_sheet(
      workbook,
      productSalesSheet,
      'Product Sales'
    )

    // Inventory
    const inventorySheet = XLSX.utils.json_to_sheet(inventory)
    formatCurrencyColumns(inventorySheet)

    XLSX.utils.book_append_sheet(
      workbook,
      inventorySheet,
      'Inventory'
    )

    // Low Stock
    const lowStockSheet = XLSX.utils.json_to_sheet(lowStock)
    formatCurrencyColumns(lowStockSheet)

    XLSX.utils.book_append_sheet(
      workbook,
      lowStockSheet,
      'Low Stock'
    )

    // Forecast Summary
    const forecastSummarySheet = XLSX.utils.json_to_sheet(forecastSummary)
    formatCurrencyColumns(forecastSummarySheet)

    XLSX.utils.book_append_sheet(
      workbook,
      forecastSummarySheet,
      'Forecast Summary'
    )

    // Latest Forecast Records
    const forecastHistorySheet = XLSX.utils.json_to_sheet(latestForecasts)
    formatCurrencyColumns(forecastHistorySheet)

    XLSX.utils.book_append_sheet(
      workbook,
      forecastHistorySheet,
      'Forecast History'
    )

    // Reorder Recommendations
    const reorderSheet = XLSX.utils.json_to_sheet(recommendations)
    formatCurrencyColumns(reorderSheet)

    XLSX.utils.book_append_sheet(
      workbook,
      reorderSheet,
      'Reorder Report'
    )

    XLSX.writeFile(
      workbook,
      'Smart_Inventory_Business_Report.xlsx'
    )
  } catch (err) {
    console.error('Excel export error:', err)
    setError(err.message || 'Unable to generate Excel report.')
  }
}
const exportPDF = async () => {
  try {
    const { jsPDF } = await import('jspdf')
    const autoTableModule = await import('jspdf-autotable')
    const autoTable = autoTableModule.default || autoTableModule

    await import('../assets/fonts/NotoSans-normal.js')

    const doc = new jsPDF()
    doc.setFont('NotoSans', 'normal')


    // PDF Header
    doc.setFontSize(20)
    doc.text('Smart Inventory Forecasting System', 14, 18)

    doc.setFontSize(11)
    doc.text('Business Performance Report', 14, 27)

    doc.setFontSize(9)
    doc.text(
      `Generated on: ${formatPDFGeneratedDate()}`,
      14,
      34
    )

    let currentY = 42

    // Common function for adding report sections
    const addSection = (title, headers, rows) => {
      if (currentY > 255) {
        doc.addPage()
        currentY = 20
      }

      doc.setFont('NotoSans')



      doc.setFontSize(13)
      doc.text(title, 14, currentY)

      autoTable(doc, {
        startY: currentY + 5,

        head: [headers],

        body: rows.length
          ? rows
          : [['No records available']],

        theme: 'grid',

        styles: {
          font: 'NotoSans',
          fontStyle: 'normal',
          fontSize: 8,
          cellPadding: 3,
        },

        headStyles: {
          font: 'NotoSans',
          fontStyle: 'normal',
          fillColor: [45, 75, 120],
        },

        margin: {
          left: 14,
          right: 14,
        },
      })

      currentY = doc.lastAutoTable.finalY + 12
    }

    // Business Overview
    addSection(
      'Business Overview',
      ['Metric', 'Value'],
      [
        ['Total Revenue', formatCurrency(totalRevenue)],
        ['Units Sold', totalUnitsSold],
        ['Total Transactions', totalTransactions],
        ['Average Sale Value', formatCurrency(averageSaleValue)],
        ['Total Products', products.length],
        ['Low Stock Products', lowStock.length],
      ]
    )

    // Product-wise Sales
    addSection(
      'Product-wise Sales',
      ['Product', 'Quantity Sold', 'Revenue'],
      productSales.map((item) => [
        item.product_name,
        item.quantity,
        formatCurrency(item.revenue),
      ])
    )

    // Inventory
    addSection(
      'Inventory Report',
      [
        'Product',
        'Current Stock',
        'Minimum Stock',
        'Maximum Stock',
      ],
      inventory.map((item) => [
        item.product_name,
        item.current_stock,
        item.minimum_stock,
        item.maximum_stock ?? 'Not set',
      ])
    )

    // Low Stock
    addSection(
      'Low Stock Products',
      [
        'Product',
        'Current Stock',
        'Minimum Stock',
        'Shortage',
      ],
      lowStock.map((item) => [
        item.product_name,
        item.current_stock,
        item.minimum_stock,
        item.shortage_quantity,
      ])
    )

    // Demand Forecast
    addSection(
      'Demand Forecast Summary',
      [
        'Product',
        'Expected Demand',
        'Records',
        'Model',
      ],
      forecastSummary.map((item) => [
        item.product_name,
        `${item.total_demand.toFixed(2)} units`,
        item.records,
        item.model_name,
      ])
    )

    // Forecast History
    addSection(
      'Latest Forecast History',
      [
        'Date',
        'Product',
        'Expected Demand',
        'Model',
      ],
      latestForecasts.map((item) => [
        formatPDFDate(item.forecast_date),
        item.product_name,
        `${Number(item.predicted_demand).toFixed(2)} units`,
        item.model_name,
      ])
    )

    // Reorder Report
    addSection(
      'Reorder Recommendations',
      [
        'Product',
        'Current Stock',
        'Stock When Recommended',
        'Expected Demand',
        'Suggested Purchase',
        'Status',
      ],
      recommendations.map((item) => [
        item.product_name,
        item.current_stock ?? '-',
        item.stock_at_recommendation ?? '-',
        item.predicted_demand,
        item.recommended_quantity,
        item.recommendation_status,
      ])
    )

    // Save PDF
    doc.save('Smart_Inventory_Business_Report.pdf')

  } catch (err) {
    console.error('PDF export error:', err)
    setError(err.message || 'Unable to generate PDF report.')
  }
}

  if (loading) {
    return (
      <div className="reports-loading">
        <RefreshCw className="loading-icon" size={25} />
        <p>Preparing your business reports...</p>
      </div>
    )
  }

  return (
    <div className="reports-page">

      {/* PAGE HEADER */}

      <div className="reports-header">
  <div>
    <h1>Business Reports</h1>
    <p>
      Understand your sales, stock levels and expected product demand.
    </p>
  </div>

  <div className="reports-header-actions">

    <button
      className="reports-export-btn"
      onClick={exportExcel}
      disabled={loading || !!error}
    >
      Export Excel
    </button>

    <button
      className="reports-export-btn"
      onClick={exportPDF}
      disabled={loading || !!error}
    >
      Export PDF
    </button>

    <button
      className="reports-refresh-btn"
      onClick={loadReports}
      disabled={loading}
    >
      <RefreshCw size={17} />
      Refresh Reports
    </button>

  </div>
</div>
      {error && (
        <div className="reports-error">
          <AlertTriangle size={19} />
          <span>{error}</span>
          <button onClick={loadReports}>Try Again</button>
        </div>
      )}

      {!error && (
        <>

          {/* BUSINESS OVERVIEW */}

          <section className="report-section">
            <div className="report-section-heading">
              <div>
                <h2>Business Overview</h2>
                <p>Your overall business performance</p>
              </div>
            </div>

            <div className="report-summary-grid">

              <div className="report-summary-card">
                <div className="report-card-icon revenue-icon">
                  <IndianRupee size={22} />
                </div>
                <div>
                  <p>Total Revenue</p>
                  <h3>{formatCurrency(totalRevenue)}</h3>
                </div>
              </div>

              <div className="report-summary-card">
                <div className="report-card-icon sales-icon">
                  <ShoppingCart size={22} />
                </div>
                <div>
                  <p>Units Sold</p>
                  <h3>{totalUnitsSold.toLocaleString('en-IN')}</h3>
                </div>
              </div>

              <div className="report-summary-card">
                <div className="report-card-icon products-icon">
                  <Package size={22} />
                </div>
                <div>
                  <p>Total Products</p>
                  <h3>{products.length}</h3>
                </div>
              </div>

              <div className="report-summary-card">
                <div className="report-card-icon warning-icon">
                  <AlertTriangle size={22} />
                </div>
                <div>
                  <p>Low Stock Products</p>
                  <h3>{lowStock.length}</h3>
                </div>
              </div>

            </div>
          </section>

          {/* SALES REPORT */}

          <section className="report-section">
            <div className="report-section-heading">
              <div>
                <h2>
                  <TrendingUp size={21} />
                  Sales Report
                </h2>
                <p>Understand how your products are performing</p>
              </div>
            </div>

            <div className="report-sales-overview">

              <div className="report-small-card">
                <span>Total Transactions</span>
                <strong>{totalTransactions.toLocaleString('en-IN')}</strong>
              </div>

              <div className="report-small-card">
                <span>Average Sale Value</span>
                <strong>{formatCurrency(averageSaleValue)}</strong>
              </div>

              <div className="report-small-card">
                <span>Total Revenue</span>
                <strong>{formatCurrency(totalRevenue)}</strong>
              </div>

            </div>

            <div className="report-panel">
              <h3>Product-wise Sales Performance</h3>
              <p className="report-panel-description">
                Compare the revenue generated by each product.
              </p>

              {productSales.length === 0 ? (
                <div className="report-empty">
                  No sales records available.
                </div>
              ) : (
                <div className="sales-chart">
                  {productSales.map((item) => (
                    <div className="sales-chart-row" key={item.product_name}>
                      <div className="sales-chart-label">
                        <span>{item.product_name}</span>
                        <strong>{formatCurrency(item.revenue)}</strong>
                      </div>

                      <div className="sales-chart-track">
                        <div
                          className="sales-chart-bar"
                          style={{
                            width: `${(item.revenue / maximumRevenue) * 100}%`,
                          }}
                        />
                      </div>

                      <small>{item.quantity} units sold</small>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="report-panel">
              <h3>Recent Sales</h3>

              <div className="report-table-wrapper">
                <table className="report-table">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Product</th>
                      <th>Quantity</th>
                      <th>Unit Price</th>
                      <th>Total Amount</th>
                    </tr>
                  </thead>

                  <tbody>
                    {sales.length === 0 ? (
                      <tr>
                        <td colSpan="5" className="report-empty-cell">
                          No sales records available.
                        </td>
                      </tr>
                    ) : (
                      [...sales]
                        .sort((a, b) =>
                          String(b.sale_date).localeCompare(
                            String(a.sale_date)
                          )
                        )
                        .slice(0, 10)
                        .map((sale) => (
                          <tr key={sale.sale_id}>
                            <td>{formatDate(sale.sale_date)}</td>
                            <td>{sale.product_name}</td>
                            <td>{sale.quantity_sold}</td>
                            <td>{formatCurrency(sale.unit_price)}</td>
                            <td className="report-amount">
                              {formatCurrency(sale.total_amount)}
                            </td>
                          </tr>
                        ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </section>

          {/* INVENTORY REPORT */}

          <section className="report-section">
            <div className="report-section-heading">
              <div>
                <h2>
                  <Boxes size={21} />
                  Inventory Report
                </h2>
                <p>Check available stock and identify products that need attention</p>
              </div>
            </div>

            <div className="report-panel">
              <h3>Current Stock Levels</h3>

              <div className="report-table-wrapper">
                <table className="report-table">
                  <thead>
                    <tr>
                      <th>Product</th>
                      <th>Current Stock</th>
                      <th>Minimum Stock</th>
                      <th>Maximum Stock</th>
                      <th>Stock Status</th>
                    </tr>
                  </thead>

                  <tbody>
                    {inventory.length === 0 ? (
                      <tr>
                        <td colSpan="5" className="report-empty-cell">
                          No inventory records available.
                        </td>
                      </tr>
                    ) : (
                      inventory.map((item) => {
                        const isLow =
                          Number(item.current_stock) <=
                          Number(item.minimum_stock)

                        return (
                          <tr key={item.inventory_id}>
                            <td>{item.product_name}</td>
                            <td>{item.current_stock} units</td>
                            <td>{item.minimum_stock} units</td>
                            <td>
                              {item.maximum_stock ?? 'Not set'}
                            </td>
                            <td>
                              <span
                                className={`report-status ${
                                  isLow ? 'low' : 'good'
                                }`}
                              >
                                {isLow ? 'Low Stock' : 'Available'}
                              </span>
                            </td>
                          </tr>
                        )
                      })
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="report-panel">
              <h3>
                <AlertTriangle size={19} />
                Products Requiring Attention
              </h3>

              <div className="report-table-wrapper">
                <table className="report-table">
                  <thead>
                    <tr>
                      <th>Product</th>
                      <th>Current Stock</th>
                      <th>Minimum Stock</th>
                      <th>Shortage</th>
                    </tr>
                  </thead>

                  <tbody>
                    {lowStock.length === 0 ? (
                      <tr>
                        <td colSpan="4" className="report-empty-cell">
                          All products have sufficient stock.
                        </td>
                      </tr>
                    ) : (
                      lowStock.map((item) => (
                        <tr key={item.inventory_id}>
                          <td>{item.product_name}</td>
                          <td>{item.current_stock} units</td>
                          <td>{item.minimum_stock} units</td>
                          <td className="report-shortage">
                            {item.shortage_quantity} units
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </section>

          {/* DEMAND FORECAST REPORT */}

          <section className="report-section">
            <div className="report-section-heading">
              <div>
                <h2>
                  <CalendarDays size={21} />
                  Demand Forecast Report
                </h2>
                <p>See how much stock your business may need in the coming days</p>
              </div>
            </div>

            <div className="report-sales-overview">
              <div className="report-small-card">
                <span>Latest Forecast Records</span>
                <strong>{latestForecasts.length}</strong>
              </div>

              <div className="report-small-card">
                <span>Expected Demand</span>
                <strong>
                  {totalExpectedDemand.toFixed(2)} units
                </strong>
              </div>

              <div className="report-small-card">
                <span>Products Forecasted</span>
                <strong>{forecastSummary.length}</strong>
              </div>
            </div>

            <div className="report-panel">
              <h3>Expected Demand by Product</h3>
              <p className="report-panel-description">
                Expected demand from the latest forecast for each product and date.
              </p>

              <div className="report-table-wrapper">
                <table className="report-table">
                  <thead>
                    <tr>
                      <th>Product</th>
                      <th>Expected Demand</th>
                      <th>Forecast Records</th>
                      <th>Model Used</th>
                    </tr>
                  </thead>

                  <tbody>
                    {forecastSummary.length === 0 ? (
                      <tr>
                        <td colSpan="4" className="report-empty-cell">
                          No forecasts available. Generate a forecast first.
                        </td>
                      </tr>
                    ) : (
                      forecastSummary.map((item) => (
                        <tr key={item.product_name}>
                          <td>{item.product_name}</td>
                          <td className="report-amount">
                            {item.total_demand.toFixed(2)} units
                          </td>
                          <td>{item.records}</td>
                          <td>{item.model_name}</td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="report-panel">
              <h3>Latest Forecast History</h3>

              <div className="report-table-wrapper">
                <table className="report-table">
                  <thead>
                    <tr>
                      <th>Forecast Date</th>
                      <th>Product</th>
                      <th>Expected Demand</th>
                      <th>Model Used</th>
                    </tr>
                  </thead>

                  <tbody>
                    {latestForecasts.length === 0 ? (
                      <tr>
                        <td colSpan="4" className="report-empty-cell">
                          No forecast history available.
                        </td>
                      </tr>
                    ) : (
                      [...latestForecasts]
                        .sort((a, b) => {
                          const dateComparison = String(
                            b.forecast_date
                          ).localeCompare(String(a.forecast_date))

                          if (dateComparison !== 0) {
                            return dateComparison
                          }

                          return String(a.product_name).localeCompare(
                            String(b.product_name)
                          )
                        })
                        .slice(0, 15)
                        .map((item) => (
                          <tr key={item.forecast_id}>
                            <td>{formatDate(item.forecast_date)}</td>
                            <td>{item.product_name}</td>
                            <td>
                              {Number(item.predicted_demand).toFixed(2)} units
                            </td>
                            <td>{item.model_name}</td>
                          </tr>
                        ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </section>

          {/* REORDER REPORT */}

          <section className="report-section">
            <div className="report-section-heading">
              <div>
                <h2>
                  <ShoppingCart size={21} />
                  Reorder Report
                </h2>
                <p>Review products that may need to be purchased again</p>
              </div>
            </div>

            <div className="report-sales-overview">
              <div className="report-small-card">
                <span>Total Recommendations</span>
                <strong>{recommendations.length}</strong>
              </div>

              <div className="report-small-card">
                <span>Pending Recommendations</span>
                <strong>{pendingRecommendations.length}</strong>
              </div>

              <div className="report-small-card">
                <span>Pending Purchase Quantity</span>
                <strong>{pendingPurchaseQuantity} units</strong>
              </div>
            </div>

            <div className="report-panel">
              <h3>Reorder Recommendations</h3>

              <div className="report-table-wrapper">
                <table className="report-table">
                  <thead>
                    <tr>
                      <th>Product</th>
                      <th>Current Stock</th>
                      <th>Stock When Recommended</th>
                      <th>Expected Demand</th>
                      <th>Suggested Purchase</th>
                      <th>Status</th>
                    </tr>
                  </thead>

                  <tbody>
                    {recommendations.length === 0 ? (
                      <tr>
                        <td colSpan="6" className="report-empty-cell">
                          No reorder recommendations available.
                        </td>
                      </tr>
                    ) : (
                      recommendations.map((item) => (
                        <tr key={item.recommendation_id}>
                          <td>{item.product_name}</td>

                          <td>
                            {item.current_stock ?? '-'} units
                          </td>

                          <td>
                            {item.stock_at_recommendation ?? '-'} units
                          </td>

                          <td>
                            {Number(item.predicted_demand || 0).toFixed(2)} units
                          </td>

                          <td className="report-amount">
                            {item.recommended_quantity} units
                          </td>

                          <td>
                            <span className={getStatusClass(item.recommendation_status)}>
                              {item.recommendation_status || 'Pending'}
                            </span>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </section>

          {/* REPORT FOOTER */}

          <div className="reports-footer">
            <FileText size={18} />
            <span>
              These reports are based on the available records in your business account.
            </span>
          </div>

        </>
      )}
    </div>
  )
}

export default Reports
