import { useEffect, useRef, useState } from 'react'
import {
  ShoppingCart,
  IndianRupee,
  Package,
  TrendingUp,
  Plus,
  Search,
  X,
  RefreshCw,
  Trophy,
  FileSpreadsheet,
  Upload,
  Download,
  CheckCircle,
  AlertCircle,
} from 'lucide-react'

import { salesAPI, productAPI, inventoryAPI } from "../services/api";
import './Sales.css'

function Sales() {
  const [sales, setSales] = useState([])
  const [products, setProducts] = useState([])
  const [inventory, setInventory] = useState([])
  const [summary, setSummary] = useState(null)

  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const saleSubmissionInProgress = useRef(false)

  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [search, setSearch] = useState('')

  const [showForm, setShowForm] = useState(false)

  // Historical sales import states
  const [showImport, setShowImport] = useState(false)
  const [importFile, setImportFile] = useState(null)
  const [importPreview, setImportPreview] = useState(null)
  const [importErrors, setImportErrors] = useState([])
  const [importLoading, setImportLoading] = useState(false)
  const [importSaving, setImportSaving] = useState(false)
  // Sales data verification states
const [verificationDate, setVerificationDate] = useState(() => getYesterdayDate())
const [verificationRecords, setVerificationRecords] = useState([])
const [verificationLoading, setVerificationLoading] = useState(false)
const [verificationSaving, setVerificationSaving] = useState(false)


  const emptyForm = {
    product_id: '',
    quantity_sold: '',
    unit_price: '',
    sale_date: new Date().toISOString().split('T')[0],
  }

  const [formData, setFormData] = useState(emptyForm)


// Get yesterday's date using local time
function getYesterdayDate() {
  const yesterday = new Date()
  yesterday.setDate(yesterday.getDate() - 1)

  const year = yesterday.getFullYear()
  const month = String(yesterday.getMonth() + 1).padStart(2, '0')
  const day = String(yesterday.getDate()).padStart(2, '0')

  return `${year}-${month}-${day}`
}

// Load sales data verification history
const loadVerificationData = async () => {
  try {
    setVerificationLoading(true)

    const result = await salesAPI.getCompleteness()

    setVerificationRecords(
      result.records ||
      result.completeness ||
      result.completeness_records ||
      []
    )
  } catch (err) {
    console.error('Unable to load verification history:', err)
  } finally {
    setVerificationLoading(false)
  }
}

// Confirm that a day's sales data is complete
const handleVerifySalesData = async () => {
  if (!verificationDate) {
    setError('Please select a date to verify.')
    return
  }

  if (verificationDate > getYesterdayDate()) {
    setError('You can only verify completed dates up to yesterday.')
    return
  }

  const alreadyVerified = verificationRecords.some(
    (record) =>
      record.sales_date === verificationDate &&
      record.is_complete === true
  )

  if (alreadyVerified) {
    setError('Sales data for this date is already verified.')
    return
  }

  const confirmed = window.confirm(
    `Have you recorded all sales for ${verificationDate}, including confirming zero sales if none occurred?`
  )

  if (!confirmed) return

  try {
    setError('')
    setSuccess('')
    setVerificationSaving(true)

    const result = await salesAPI.updateCompleteness(
      verificationDate,
      true
    )

    await loadVerificationData()

    setSuccess(
      result.message || `Sales data for ${verificationDate} verified successfully.`
    )
  } catch (err) {
    setError(err.message || 'Unable to verify sales data.')
  } finally {
    setVerificationSaving(false)
  }
}

// Calculate consecutive verified days ending yesterday
const getConsecutiveVerifiedDays = () => {
  const verifiedDates = new Set(
    verificationRecords
      .filter((record) => record.is_complete === true)
      .map((record) => record.sales_date)
  )

  let currentDate = new Date(`${getYesterdayDate()}T00:00:00`)
  let count = 0

  while (true) {
    const year = currentDate.getFullYear()
    const month = String(currentDate.getMonth() + 1).padStart(2, '0')
    const day = String(currentDate.getDate()).padStart(2, '0')

    const dateString = `${year}-${month}-${day}`

    if (!verifiedDates.has(dateString)) {
      break
    }

    count++
    currentDate.setDate(currentDate.getDate() - 1)
  }

  return count
}

  // Load sales, products, inventory and summary
  const loadSalesData = async () => {
    try {
      setLoading(true)
      setError('')

      const [
        salesData,
        productData,
        inventoryData,
        summaryData,
      ] = await Promise.all([
        salesAPI.getAll(),
        productAPI.getAll(),
        inventoryAPI.getAll(),
        salesAPI.getSummary(),
      ])

      setSales(salesData.sales || [])
      setProducts(productData.products || [])
      setInventory(inventoryData.inventory || [])
      setSummary(summaryData.summary || null)
    } catch (err) {
      setError(err.message || 'Unable to load sales data.')
    } finally {
      setLoading(false)
    }
  }
  // Download historical sales Excel template
const handleDownloadTemplate = async () => {
  try {
    setError('')
    const blob = await salesAPI.downloadImportTemplate()

    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')

    link.href = url
    link.download = 'historical_sales_template.xlsx'

    document.body.appendChild(link)
    link.click()
    link.remove()

    window.URL.revokeObjectURL(url)
  } catch (err) {
    setError(err.message || 'Unable to download Excel template.')
  }
}

// Preview and validate uploaded Excel file
const handlePreviewImport = async () => {
  if (!importFile) {
    setError('Please select an Excel file first.')
    return
  }

  try {
    setError('')
    setSuccess('')
    setImportLoading(true)
    setImportPreview(null)
    setImportErrors([])

    const result = await salesAPI.previewImport(importFile)

    setImportPreview(result)
    setImportErrors(result.errors || [])

  } catch (err) {
    setError(err.message || 'Unable to validate the Excel file.')
  } finally {
    setImportLoading(false)
  }
}

// Confirm historical sales import
const handleConfirmImport = async () => {
  if (!importPreview?.can_import || !importPreview?.preview?.length) {
    setError('Please upload and validate a valid Excel file first.')
    return
  }

  const confirmed = window.confirm(
    `Are you sure you want to import ${importPreview.valid_rows} historical sales records? This will not change current inventory.`
  )

  if (!confirmed) return

  try {
    setError('')
    setSuccess('')
    setImportSaving(true)

    const result = await salesAPI.confirmImport(
      importPreview.preview
    )

    setShowImport(false)
    setImportFile(null)
    setImportPreview(null)
    setImportErrors([])

    await loadSalesData()
    await loadVerificationData()

    setSuccess(
      `${result.message} ${result.imported_rows} historical sales records imported successfully. Current inventory was not changed.`
    )

  } catch (err) {
    setError(err.message || 'Historical sales import failed.')
  } finally {
    setImportSaving(false)
  }
}

// Reset import form
const handleCancelImport = () => {
  setShowImport(false)
  setImportFile(null)
  setImportPreview(null)
  setImportErrors([])
  setError('')
}

useEffect(() => {
  const initializeSalesData = async () => {
    try {
      setLoading(true)
      setError('')

      const [
        salesData,
        productData,
        inventoryData,
        summaryData,
      ] = await Promise.all([
        salesAPI.getAll(),
        productAPI.getAll(),
        inventoryAPI.getAll(),
        salesAPI.getSummary(),
      ])

      setSales(salesData.sales || [])
      setProducts(productData.products || [])
      setInventory(inventoryData.inventory || [])
      setSummary(summaryData.summary || null)
    } catch (err) {
      setError(err.message || 'Unable to load sales data.')
    } finally {
      setLoading(false)
    }
  }

  const initializeVerificationData = async () => {
    try {
      setVerificationLoading(true)

      const result = await salesAPI.getCompleteness()

      setVerificationRecords(
        result.records ||
        result.completeness ||
        result.completeness_records ||
        []
      )
    } catch (err) {
      console.error('Unable to load verification history:', err)
    } finally {
      setVerificationLoading(false)
    }
  }

  initializeSalesData()
  initializeVerificationData()
}, [])

  // Get selected product
  const selectedProduct = products.find(
    (product) =>
      product.product_id === Number(formData.product_id)
  )

  // Get selected product inventory
  const selectedInventory = inventory.find(
    (item) =>
      item.product_id === Number(formData.product_id)
  )

  // Handle form changes
  const handleChange = (event) => {
    const { name, value } = event.target

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }))

    if (name === 'product_id') {
      const product = products.find(
        (item) => item.product_id === Number(value)
      )

      setFormData((previous) => ({
        ...previous,
        product_id: value,
        unit_price: product ? String(product.unit_price) : '',
      }))
    }
  }

  // Calculate total sale amount
  const totalAmount =
    Number(formData.quantity_sold) > 0 &&
    Number(formData.unit_price) >= 0
      ? Number(formData.quantity_sold) *
        Number(formData.unit_price)
      : 0

  // Record a new sale
  const handleSubmit = async (event) => {
  event.preventDefault()

  if (saleSubmissionInProgress.current) {
    return
  }

    setError('')
    setSuccess('')

    if (!formData.product_id) {
      setError('Please select a product.')
      return
    }

    const quantity = Number(formData.quantity_sold)
    const price = Number(formData.unit_price)

    if (!Number.isInteger(quantity) || quantity <= 0) {
      setError('Quantity must be a positive whole number.')
      return
    }

    if (
      !Number.isFinite(price) ||
      price < 0 ||
      !/^\d+(\.\d{1,2})?$/.test(formData.unit_price)
    ) {
      setError('Enter a valid price with up to 2 decimal places.')
      return
    }

    if (!formData.sale_date) {
      setError('Please select a sale date.')
      return
    }

    if (!selectedInventory) {
      setError('Inventory record not found for this product.')
      return
    }

    if (quantity > selectedInventory.current_stock) {
      setError(
        `Insufficient stock. Available stock: ${selectedInventory.current_stock}.`
      )
      return
    }
    saleSubmissionInProgress.current = true
    try {
      setSaving(true)

 await salesAPI.add({
  product_id: Number(formData.product_id),
  quantity_sold: quantity,
  unit_price: Number(price.toFixed(2)),
  sale_date: formData.sale_date,
})
      setShowForm(false)
      setFormData(emptyForm)

      await loadSalesData()
      await loadVerificationData()

      setSuccess('Sale recorded successfully! Inventory has been updated.')
    } catch (err) {
      setError(err.message || 'Unable to record sale.')
    } finally {
      saleSubmissionInProgress.current = false
      setSaving(false)
    }
  }

  // Search sales history
  const filteredSales = sales.filter((sale) =>
    sale.product_name
      .toLowerCase()
      .includes(search.toLowerCase())
  )

  // Format currency
  const formatCurrency = (amount) =>
    `₹${Number(amount || 0).toLocaleString('en-IN', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}`

  // Products with inventory available
  const sellableProducts = products.filter((product) =>
    inventory.some(
      (item) =>
        item.product_id === product.product_id &&
        item.current_stock > 0
    )
  )

  return (
    <div className="sales-page">
      <div className="sales-header">
        <div>
          <h1>Sales</h1>
          <p>Record sales and track your business revenue.</p>
        </div>

        <div className="sales-header-actions">

  <button
    className="sales-import-btn"
    onClick={() => {
      setError('')
      setSuccess('')
      setShowImport(true)
    }}
  >
    <FileSpreadsheet size={18} />
    Import Historical Sales
  </button>

  <button
    className="sales-add-btn"
    onClick={() => {
      setError('')
      setSuccess('')
      setFormData(emptyForm)
      setShowForm(true)
    }}
  >
    <Plus size={19} />
    Record Sale
  </button>

</div>

      </div>

      {error && !showForm && !showImport && (
  <div className="sales-message error-message">
    {error}
  </div>
)}

      {success && (
        <div className="sales-message success-message">
          {success}
        </div>
      )}

      {/* Historical Sales Import */}
{showImport && (
  <div className="sales-import-card">

    <div className="sales-import-header">
      <div>
        <h2>
          <FileSpreadsheet size={21} />
          Import Historical Sales
        </h2>
        <p>
          Upload your previous sales records using an Excel template.
        </p>
      </div>

      <button
        className="sales-modal-close"
        onClick={handleCancelImport}
        disabled={importLoading || importSaving}
      >
        <X size={20} />
      </button>
    </div>

    <div className="sales-import-instructions">
      <h3>Step 1: Download the Excel template</h3>

      <p>
        Use the provided template and enter your historical sales.
        Keep the column headings unchanged.
      </p>

      <button
        type="button"
        className="sales-template-btn"
        onClick={handleDownloadTemplate}
      >
        <Download size={17} />
        Download Excel Template
      </button>
    </div>

    <div className="sales-import-upload">
      <h3>Step 2: Upload your completed Excel file</h3>

      <p>
        Supported format: .xlsx | Maximum file size: 5 MB |
        Maximum 500 records.
      </p>

      <input
        type="file"
        accept=".xlsx"
        onChange={(event) => {
          setImportFile(event.target.files?.[0] || null)
          setImportPreview(null)
          setImportErrors([])
          setError('')
        }}
      />

      {importFile && (
        <p className="sales-selected-file">
          <FileSpreadsheet size={17} />
          {importFile.name}
        </p>
      )}

      <button
        type="button"
        className="sales-preview-btn"
        onClick={handlePreviewImport}
        disabled={!importFile || importLoading || importSaving}
      >
        <Upload size={17} />
        {importLoading ? 'Validating...' : 'Preview and Validate'}
      </button>
    </div>

    {importPreview && (
      <div className="sales-import-results">

        <h3>Step 3: Review validation results</h3>

        <div className="sales-import-summary">

          <div>
            <span>Total Records</span>
            <strong>{importPreview.total_rows}</strong>
          </div>

          <div>
            <span>Valid Records</span>
            <strong>{importPreview.valid_rows}</strong>
          </div>

          <div>
            <span>Invalid Records</span>
            <strong>{importPreview.invalid_rows}</strong>
          </div>

        </div>

        <div
          className={`sales-import-status ${
            importPreview.can_import ? 'valid' : 'invalid'
          }`}
        >
          {importPreview.can_import ? (
            <>
              <CheckCircle size={19} />
              All records passed validation. Review them before importing.
            </>
          ) : (
            <>
              <X size={19} />
              Please correct the errors before importing.
            </>
          )}
        </div>

        {importPreview.preview?.length > 0 && (
          <div className="sales-import-table-wrapper">
            <table className="sales-import-table">
              <thead>
                <tr>
                  <th>Product SKU</th>
                  <th>Product Name</th>
                  <th>Quantity</th>
                  <th>Unit Price</th>
                  <th>Sale Date</th>
                </tr>
              </thead>

              <tbody>
                {importPreview.preview.map((row, index) => (
                  <tr key={index}>
                    <td>{row.product_sku}</td>
                    <td>{row.product_name}</td>
                    <td>{row.quantity_sold}</td>
                    <td>{formatCurrency(row.unit_price)}</td>
                    <td>{row.sale_date}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {importErrors.length > 0 && (
          <div className="sales-import-errors">
            <h4>Validation Errors</h4>

            {importErrors.map((item, index) => (
              <p key={index}>
                Row {item.row}: {item.error}
              </p>
            ))}
          </div>
        )}

        <div className="sales-import-note">
          <strong>Important:</strong> Historical sales will be added
          to your sales records without deducting current inventory.
        </div>

        <div className="sales-import-actions">
          <button
            type="button"
            className="sales-cancel-btn"
            onClick={handleCancelImport}
            disabled={importSaving}
          >
            Cancel
          </button>

          <button
            type="button"
            className="sales-submit-btn"
            onClick={handleConfirmImport}
            disabled={
              !importPreview.can_import ||
              importSaving ||
              importLoading
            }
          >
            {importSaving ? 'Importing...' : 'Confirm Import'}
          </button>
        </div>

      </div>
    )}

          {/* Import operation error message */}
      {error && showImport && (
        <div className="sales-import-operation-error">
          <AlertCircle size={19} />
          <span>{error}</span>
        </div>
      )}

  </div>
)}


{/* Sales Data Verification */}
<div className="sales-verification-card">

  <div className="sales-verification-header">
    <h2>Sales Data Verification</h2>

    <p>
      Confirm that all sales records for a completed day have been
      entered. Verified dates are used by the demand forecasting
      system.
    </p>
  </div>

  <div className="sales-verification-info">
    <AlertCircle size={19} />

    <span>
      Only verify a date after recording all its sales. If no sales
      occurred, confirm that the day had zero sales. Unverified
      dates will not be treated as zero demand.
    </span>
  </div>

  <div className="sales-verification-controls">

    <div className="sales-verification-date">
      <label htmlFor="verification-date">
        Select completed sales date
      </label>

      <input
        id="verification-date"
        type="date"
        value={verificationDate}
        max={getYesterdayDate()}
        onChange={(event) => setVerificationDate(event.target.value)}
      />
    </div>

    <button
      type="button"
      className="sales-verify-btn"
      onClick={handleVerifySalesData}
      disabled={
        verificationSaving ||
        verificationLoading ||
        !verificationDate
      }
    >
      <CheckCircle size={18} />

      {verificationSaving ? 'Verifying...' : 'Confirm Sales Data'}
    </button>

  </div>

  {/* Verification Statistics */}
  <div className="sales-verification-stats">

    <div className="sales-verification-stat">
      <span>Verified Dates</span>
      <strong>
        {
          verificationRecords.filter(
            (record) => record.is_complete === true
          ).length
        }
      </strong>
    </div>

    <div className="sales-verification-stat">
      <span>Consecutive Verified Days</span>
      <strong>{getConsecutiveVerifiedDays()}</strong>
    </div>

    <div className="sales-verification-stat">
      <span>Training Requirement</span>
      <strong>35 Days</strong>
    </div>

  </div>

  {/* ML Training Readiness */}
  <div
    className={`sales-readiness ${
      getConsecutiveVerifiedDays() >= 35
        ? 'ready'
        : 'not-ready'
    }`}
  >
    <h3>
      {getConsecutiveVerifiedDays() >= 35
        ? 'Verified history requirement reached'
        : 'More verified sales history needed'}
    </h3>

    <p>
      {getConsecutiveVerifiedDays() >= 35
        ? 'The business has at least 35 consecutive verified days. The historical data requirement for model training is satisfied.'
        : `You currently have ${getConsecutiveVerifiedDays()} consecutive verified days. At least 35 consecutive days are needed to generate more than 20 training records after the forecasting features are prepared.`}
    </p>
  </div>

  {/* Verification History */}
  <div className="sales-verification-history">

    <h3>Verification History</h3>

    {verificationLoading ? (
      <div className="sales-verification-empty">
        Loading verification history...
      </div>
    ) : verificationRecords.length === 0 ? (
      <div className="sales-verification-empty">
        No sales dates have been verified yet.
      </div>
    ) : (
      <div className="sales-verification-table-wrapper">

        <table className="sales-verification-table">

          <thead>
            <tr>
              <th>Sales Date</th>
              <th>Verification Status</th>
              <th>Last Updated</th>
            </tr>
          </thead>

          <tbody>
            {[...verificationRecords]
              .sort((a, b) =>
                b.sales_date.localeCompare(a.sales_date)
              )
              .map((record) => (
                <tr key={record.completeness_id || record.sales_date}>

                  <td>
                    {new Date(
                      `${record.sales_date}T00:00:00`
                    ).toLocaleDateString('en-IN')}
                  </td>

                  <td>
                    <span
                      className={`sales-verification-badge ${
                        record.is_complete
                          ? 'verified'
                          : 'unverified'
                      }`}
                    >
                      {record.is_complete ? (
                        <CheckCircle size={14} />
                      ) : (
                        <AlertCircle size={14} />
                      )}

                      {record.is_complete
                        ? 'Verified'
                        : 'Unverified'}
                    </span>
                  </td>

                  <td>
  {record.updated_at
    ? new Date(
        record.updated_at.endsWith('Z')
          ? record.updated_at
          : `${record.updated_at}Z`
      ).toLocaleString('en-IN', {
        timeZone: 'Asia/Kolkata',
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: 'numeric',
        minute: '2-digit',
        second: '2-digit',
        hour12: true
      }) + ' IST'
    : '-'}
</td>

                </tr>
              ))}
          </tbody>

        </table>

      </div>
    )}

  </div>

</div>

      {/* Summary Cards */}
      <div className="sales-summary-grid">
        <div className="sales-summary-card">
          <div className="sales-summary-icon revenue-icon">
            <IndianRupee size={22} />
          </div>
          <div>
            <p>Total Revenue</p>
            <h2>
              {formatCurrency(summary?.total_revenue)}
            </h2>
          </div>
        </div>

        <div className="sales-summary-card">
          <div className="sales-summary-icon transactions-icon">
            <ShoppingCart size={22} />
          </div>
          <div>
            <p>Sales Transactions</p>
            <h2>{summary?.total_transactions || 0}</h2>
          </div>
        </div>

        <div className="sales-summary-card">
          <div className="sales-summary-icon units-icon">
            <Package size={22} />
          </div>
          <div>
            <p>Units Sold</p>
            <h2>{summary?.total_units_sold || 0}</h2>
          </div>
        </div>

        <div className="sales-summary-card">
          <div className="sales-summary-icon average-icon">
            <TrendingUp size={22} />
          </div>
          <div>
            <p>Average Sale Value</p>
            <h2>
              {formatCurrency(summary?.average_sale_value)}
            </h2>
          </div>
        </div>
      </div>

      {/* Best Selling Product */}
      {summary?.best_selling_product && (
        <div className="best-selling-card">
          <div className="best-selling-icon">
            <Trophy size={23} />
          </div>

          <div>
            <span>Best-Selling Product</span>
            <h3>
              {summary.best_selling_product.product_name}
            </h3>
            <p>
              {summary.best_selling_product.total_quantity_sold}{' '}
              units sold
            </p>
          </div>
        </div>
      )}

      {/* Sales History */}
      <div className="sales-table-card">
        <div className="sales-table-header">
          <div>
            <h2>Sales History</h2>
            <p>{filteredSales.length} transactions</p>
          </div>

          <div className="sales-table-actions">
            <div className="sales-search">
              <Search size={18} />
              <input
                type="text"
                placeholder="Search products..."
                value={search}
                onChange={(event) =>
                  setSearch(event.target.value)
                }
              />
            </div>

            <button
              className="sales-refresh-btn"
              onClick={loadSalesData}
              title="Refresh sales"
            >
              <RefreshCw size={18} />
            </button>
          </div>
        </div>

        {loading ? (
          <div className="sales-empty-state">
            Loading sales...
          </div>
        ) : filteredSales.length === 0 ? (
          <div className="sales-empty-state">
            <ShoppingCart size={42} />
            <h3>No sales recorded yet</h3>
            <p>
              Record your first sale to start tracking revenue.
            </p>
          </div>
        ) : (
          <div className="sales-table-wrapper">
            <table className="sales-table">
              <thead>
                <tr>
                  <th>Sale ID</th>
                  <th>Product Name</th>
                  <th>Quantity</th>
                  <th>Unit Price</th>
                  <th>Total Amount</th>
                  <th>Sale Date</th>
                </tr>
              </thead>

              <tbody>
                {filteredSales.map((sale) => (
                  <tr key={sale.sale_id}>
                    <td>#{sale.sale_id}</td>
                    <td>
                      <strong>{sale.product_name}</strong>
                    </td>
                    <td>{sale.quantity_sold}</td>
                    <td>{formatCurrency(sale.unit_price)}</td>
                    <td className="sale-total">
                      {formatCurrency(sale.total_amount)}
                    </td>
                    <td>
                      {new Date(
                        `${sale.sale_date}T00:00:00`
                      ).toLocaleDateString('en-IN')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Record Sale Modal */}
      {showForm && (
        <div
          className="sales-modal-overlay"
          onClick={() => setShowForm(false)}
        >
          <div
            className="sales-modal"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="sales-modal-header">
              <div>
                <h2>Record New Sale</h2>
                <p>Enter the details of your sale.</p>
              </div>

              <button
                className="sales-modal-close"
                onClick={() => setShowForm(false)}
              >
                <X size={21} />
              </button>
            </div>

            {error && (
              <div className="sales-message error-message">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit}>
              <div className="sales-form-group">
                <label>Product *</label>
                <select
                  name="product_id"
                  value={formData.product_id}
                  onChange={handleChange}
                  required
                >
                  <option value="">Select a product</option>

                  {sellableProducts.map((product) => (
                    <option
                      key={product.product_id}
                      value={product.product_id}
                    >
                      {product.product_name}
                    </option>
                  ))}
                </select>

                {sellableProducts.length === 0 && (
                  <small>
                    No products with available stock. Add inventory first.
                  </small>
                )}
              </div>

              {selectedProduct && (
                <div className="sales-stock-info">
                  <Package size={18} />
                  <span>
                    Available stock:{' '}
                    <strong>
                      {selectedInventory?.current_stock ?? 0} units
                    </strong>
                  </span>
                </div>
              )}

              <div className="sales-form-row">
                <div className="sales-form-group">
                  <label>Quantity Sold *</label>
                  <input
                    type="number"
                    name="quantity_sold"
                    min="1"
                    step="1"
                    placeholder="Enter quantity"
                    value={formData.quantity_sold}
                    onChange={handleChange}
                    required
                  />
                </div>

                <div className="sales-form-group">
                  <label>Selling Price (₹) *</label>
                  <input
                    type="number"
                    name="unit_price"
                    min="0"
                    step="0.01"
                    placeholder="Enter price"
                    value={formData.unit_price}
                    onChange={handleChange}
                    required
                  />
                </div>
              </div>

              <div className="sales-form-group">
                <label>Sale Date *</label>
                <input
                  type="date"
                  name="sale_date"
                  value={formData.sale_date}
                  onChange={handleChange}
                  required
                />
              </div>

              <div className="sales-total-preview">
                <span>Total Sale Amount</span>
                <strong>{formatCurrency(totalAmount)}</strong>
              </div>

              <div className="sales-modal-actions">
                <button
                  type="button"
                  className="sales-cancel-btn"
                  onClick={() => setShowForm(false)}
                  disabled={saving}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="sales-submit-btn"
                  disabled={saving || sellableProducts.length === 0}
                >
                  {saving ? 'Recording...' : 'Record Sale'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

export default Sales