import { useEffect, useState } from 'react'
import {
  BrainCircuit,
  CalendarDays,
  TrendingUp,
  Package,
  RefreshCw,
  Sparkles,
  BarChart3,
  ShieldCheck,
  ShieldAlert,
  CheckCircle2,
  Clock3,
} from 'lucide-react'

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts'

import { forecastAPI, productAPI } from '../services/api'
import './Forecasts.css'

function Forecasts() {
  const [products, setProducts] = useState([])
  const [forecasts, setForecasts] = useState([])

  const [selectedProduct, setSelectedProduct] = useState('')
  const [forecastDays, setForecastDays] = useState(7)

  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [forecastUnavailable, setForecastUnavailable] = useState(false)

  const [readiness, setReadiness] = useState(null)
  const [readinessError, setReadinessError] = useState('')


  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  // Load products and existing forecasts
  const loadForecastData = async () => {
    try {
      setLoading(true)
      setError('')

      const [productResponse, forecastResponse] = await Promise.all([
        productAPI.getAll(),
        forecastAPI.getAll(),
      ])

      const productList = productResponse.products || []
      const forecastList = forecastResponse.forecasts || []

      setProducts(productList)
      setForecasts(forecastList)

      // Load verified sales-data readiness separately.
try {
  const readinessResponse = await forecastAPI.getReadiness()

  setReadiness(readinessResponse)
  setReadinessError('')
} catch (readinessErr) {
  setReadiness(null)
  setReadinessError(
    readinessErr.message || 'Unable to load sales-data readiness.'
  )
}

      // Select the first product automatically
      if (productList.length > 0) {
        setSelectedProduct((current) => {
          if (
            current &&
            productList.some(
              (product) => String(product.product_id) === current
            )
          ) {
            return current
          }

          return String(productList[0].product_id)
        })
      }
    } catch (err) {
      setError(err.message || 'Unable to load forecasting data.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    const initializeForecastData = async () => {
      try {
        setLoading(true)
        setError('')

        const [productResponse, forecastResponse] = await Promise.all([
          productAPI.getAll(),
          forecastAPI.getAll(),
        ])

        const productList = productResponse.products || []
        const forecastList = forecastResponse.forecasts || []

        setProducts(productList)
        setForecasts(forecastList)

        // Load verified sales-data readiness separately.
        try {
          const readinessResponse = await forecastAPI.getReadiness()

          setReadiness(readinessResponse)
          setReadinessError('')
        } catch (readinessErr) {
          setReadiness(null)
          setReadinessError(
            readinessErr.message || 'Unable to load sales-data readiness.'
          )
        }

        // Select the first product automatically.
        if (productList.length > 0) {
          setSelectedProduct((current) => {
            if (
              current &&
              productList.some(
                (product) => String(product.product_id) === current
              )
            ) {
              return current
            }

            return String(productList[0].product_id)
          })
        }
      } catch (err) {
        setError(err.message || 'Unable to load forecasting data.')
      } finally {
        setLoading(false)
      }
    }

    initializeForecastData()
  }, [])

  // Generate forecasts
  const handleGenerateForecast = async (event) => {
    event.preventDefault()

    if (!selectedProduct) {
      setError('Please select a product.')
      return
    }

    try {
      setGenerating(true)
      setError('')
      setSuccess('')

      const response = await forecastAPI.generate(
        Number(selectedProduct),
        Number(forecastDays)
      )

      setSuccess(
        `${response.forecast_days} days of forecasts generated successfully for ${response.product_name}.`
      )

      setForecastUnavailable(false)

      // Reload saved forecasts
      const forecastResponse = await forecastAPI.getAll()

      setForecasts(forecastResponse.forecasts || [])

      const readinessResponse = await forecastAPI.getReadiness()
setReadiness(readinessResponse)
setReadinessError('')

    } catch (err) {
      setError(err.message || 'Unable to generate forecasts.')
      setSuccess('')

    } finally {
      setGenerating(false)
    }
  }

  const handleGenerateAllForecasts = async () => {
  setGenerating(true)
  setError('')
  setSuccess('')

  try {
    const response = await forecastAPI.generateAll(Number(forecastDays))

    await loadForecastData()

    if (response.status === 'success') {
      setSuccess(
        `Forecasts generated successfully for all ${response.successful_products} products.`
      )
    } else if (response.status === 'partial_success') {
      setSuccess(
        `Forecasts generated for ${response.successful_products} out of ${response.total_products} products.`
      )
      const errorDetails = response.errors
  .map((item) => `${item.product_name}: ${item.message}`)
  .join(' | ')

setError(errorDetails)
    } else {
      setError(response.message || 'Unable to generate forecasts.')
    }
  } catch (error) {
    setError(error.message || 'Unable to generate forecasts for all products.')
  } finally {
    setGenerating(false)
  }
}

 // Format dates
const formatDate = (dateString) => {
  if (!dateString) return '-'

  const date = new Date(`${dateString}T00:00:00`)

  return date.toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  })
}

// Format demand values
const formatDemand = (value) => {
  return Number(value).toFixed(2)
}



// Get today's date in YYYY-MM-DD format using local time
const getLocalDateString = (date) => {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')

  return `${year}-${month}-${day}`
}

// Calculate the selected forecast period
const today = new Date()
const todayString = getLocalDateString(today)

const forecastEndDate = new Date(today)
forecastEndDate.setDate(
  forecastEndDate.getDate() + Number(forecastDays)
)

const forecastEndDateString = getLocalDateString(forecastEndDate)

// Include only upcoming forecasts within the selected period
const forecastWindow = forecasts.filter(
  (forecast) =>
    forecast.forecast_date > todayString &&
    forecast.forecast_date <= forecastEndDateString
)

// Forecasts for the selected product within the selected period
const selectedForecasts = forecastUnavailable
  ? []
  : forecastWindow
      .filter(
        (forecast) =>
          String(forecast.product_id) === String(selectedProduct)
      )
      .sort((a, b) =>
        a.forecast_date.localeCompare(b.forecast_date)
      )

// Chart data
const chartData = selectedForecasts.map((forecast) => ({
  date: formatDate(forecast.forecast_date),
  demand: Number(forecast.predicted_demand),
}))

// Unique products with forecasts in the selected period
const forecastedProducts = new Set(
  forecastWindow.map((forecast) => forecast.product_id)
).size



// Total predicted demand for the selected product
const totalPredictedDemand = selectedForecasts.reduce(
  (total, forecast) =>
    total + Number(forecast.predicted_demand),
  0
)

// Average daily demand for the selected product
const averageDemand =
  selectedForecasts.length > 0
    ? totalPredictedDemand / selectedForecasts.length
    : 0

  if (loading) {
    return (
      <div className="forecast-loading">
        <RefreshCw size={24} className="loading-icon" />
        <p>Loading forecasting data...</p>
      </div>
    )
  }

  return (
    <div className="forecasts-page">

      {/* Page Header */}
      <div className="forecast-page-header">
        <div>
          <h1>Demand Forecasting</h1>
          <p>
            Estimate future product demand using your previous sales.
          </p>
        </div>

        <button
          className="forecast-refresh-btn"
          onClick={loadForecastData}
          disabled={generating}
        >
          <RefreshCw size={17} />
          Refresh
        </button>
      </div>


    {/* Verified Sales Data Readiness */}
<div className="forecast-readiness-card">

  <div className="forecast-readiness-header">
    <div className="forecast-readiness-title">
      <div className="forecast-readiness-icon">
        {readiness?.is_ready ? (
          <ShieldCheck size={23} />
        ) : (
          <ShieldAlert size={23} />
        )}
      </div>

      <div>
        <h2>Sales Data Readiness</h2>
        <p>
          Check whether your verified sales history is sufficient
          for machine-learning model training.
        </p>
      </div>
    </div>

    <button
      className="forecast-readiness-refresh"
      onClick={loadForecastData}
      disabled={generating}
    >
      <RefreshCw size={15} />
      Refresh Status
    </button>
  </div>

  {readinessError ? (
    <div className="readiness-message readiness-warning">
      <ShieldAlert size={18} />
      {readinessError}
    </div>
  ) : readiness ? (
    <>
      <div className="forecast-readiness-stats">

        <div className="readiness-stat">
          <span>Consecutive Verified Days</span>
          <strong>
            {readiness.consecutive_verified_days}
          </strong>
        </div>

        <div className="readiness-stat">
          <span>Required Days</span>
          <strong>
            {readiness.minimum_required_days}
          </strong>
        </div>

        <div className="readiness-stat">
          <span>Products Ready</span>
          <strong>
            {readiness.ready_products} / {readiness.total_products}
          </strong>
        </div>

        <div className="readiness-stat">
          <span>Yesterday's Sales</span>
          <strong className={
            readiness.yesterday_verified ? 'status-ready' : 'status-pending'
          }>
            {readiness.yesterday_verified ? 'Verified' : 'Pending'}
          </strong>
        </div>

      </div>

      <div className={`readiness-message ${
        readiness.is_ready ? 'readiness-success' : 'readiness-warning'
      }`}>
        {readiness.is_ready ? (
          <CheckCircle2 size={19} />
        ) : (
          <Clock3 size={19} />
        )}

        <span>{readiness.message}</span>
      </div>

      <div className="forecast-product-readiness">

        <h3>Product-wise Training Readiness</h3>

        <div className="readiness-product-list">

          {readiness.products.map((product) => (
            <div
              key={product.product_id}
              className="readiness-product-row"
            >

              <div className="readiness-product-name">
                <strong>{product.product_name}</strong>
                <span>
                  {product.verified_days} verified days
                  {' · '}
                  {product.estimated_feature_records} estimated feature records
                </span>
              </div>

              <div className="readiness-product-status">

                <span className={
                  product.is_ready
                    ? 'readiness-badge ready'
                    : 'readiness-badge pending'
                }>
                  {product.is_ready ? 'Ready' : 'More Data Needed'}
                </span>

                <small>{product.message}</small>

              </div>

            </div>
          ))}

        </div>

      </div>
    </>
  ) : (
    <div className="readiness-message readiness-warning">
      <RefreshCw size={18} />
      Loading sales-data readiness...
    </div>
  )}

</div>


      {/* Success Message */}
      {success && (
        <div className="forecast-alert forecast-success">
          {success}
        </div>
      )}

      {/* Summary Cards */}
      <div className="forecast-summary-grid">

        <div className="forecast-summary-card">
          <div className="forecast-card-icon purple">
            <BarChart3 size={23} />
          </div>

          <div>
            <p>Upcoming Forecast Records</p>
            <h2>{forecastWindow.length}</h2>
          </div>
        </div>

        <div className="forecast-summary-card">
          <div className="forecast-card-icon blue">
            <Package size={23} />
          </div>

          <div>
            <p>Products Forecasted</p>
            <h2>{forecastedProducts}</h2>
          </div>
        </div>

        <div className="forecast-summary-card">
          <div className="forecast-card-icon green">
            <TrendingUp size={23} />
          </div>

          <div>
            <p>Average Daily Demand</p>
            <h2>{formatDemand(averageDemand)}</h2>
          </div>
        </div>

        <div className="forecast-summary-card">
          <div className="forecast-card-icon orange">
            <CalendarDays size={23} />
          </div>

          <div>
            <p>Selected Forecast Period</p>
            <h2>{forecastDays} Days</h2>
          </div>
        </div>

      </div>

      {/* Generate Forecast Section */}
      <div className="forecast-generator">

        <div className="forecast-section-heading">
          <div className="forecast-heading-icon">
            <Sparkles size={21} />
          </div>

          <div>
            <h2>Generate New Forecast</h2>
            <p>
              Select a product and choose how far ahead you want
              to estimate demand.
            </p>
          </div>
        </div>

        {products.length === 0 ? (
          <div className="forecast-empty">
            <Package size={35} />
            <h3>No products available</h3>
            <p>Add products before generating forecasts.</p>
          </div>
        ) : (
          <form
            className="forecast-form"
            onSubmit={handleGenerateForecast}
          >

            <div className="forecast-form-group">
              <label htmlFor="forecast-product">
                Select Product *
              </label>

              <select
                id="forecast-product"
                value={selectedProduct}
                onChange={(event) => {
                    setSelectedProduct(event.target.value)
                    setForecastUnavailable(false)
                    }}
                required
              >
                {products.map((product) => (
                  <option
                    key={product.product_id}
                    value={product.product_id}
                  >
                    {product.product_name}
                  </option>
                ))}
              </select>
            </div>

            <div className="forecast-form-group">
              <label htmlFor="forecast-days">
                Forecast Period *
              </label>

              <select
                id="forecast-days"
                value={forecastDays}
                onChange={(event) =>
                  setForecastDays(Number(event.target.value))
                }
              >
                <option value={7}>Next 7 Days</option>
                <option value={14}>Next 14 Days</option>
                <option value={30}>Next 30 Days</option>
              </select>
            </div>

            <button
              type="submit"
              className="generate-forecast-btn"
              disabled={generating}
            >
              {generating ? (
                <>
                  <RefreshCw size={18} className="loading-icon" />
                  Generating...
                </>
              ) : (
                <>
                  <BrainCircuit size={18} />
                  Generate Forecast
                </>
              )}
            </button>

            <button
  type="button"
  className="generate-forecast-btn"
  onClick={handleGenerateAllForecasts}
  disabled={generating}
>
  <Sparkles size={18} />
  Generate for All Products
</button>

          </form>
        )}

      </div>

      {/* Forecast Chart */}
      <div className="forecast-chart-card">

        <div className="forecast-chart-header">
          <div>
            <h2>Predicted Product Demand</h2>
            <p>
              Expected daily sales for the selected product.
            </p>
          </div>

          <span className="forecast-product-label">
            {products.find(
              (product) =>
                String(product.product_id) === String(selectedProduct)
            )?.product_name || 'Select a product'}
          </span>
        </div>

        {selectedForecasts.length === 0 ? (
          <div className="forecast-empty chart-empty">
            <TrendingUp size={38} />
            <h3>No forecast available</h3>
            <p>
              Generate a forecast to see the expected demand here.
            </p>
          </div>
        ) : (
          <>
            <div className="forecast-chart-container">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart
                  data={chartData}
                  margin={{
                    top: 15,
                    right: 20,
                    left: 5,
                    bottom: 10,
                  }}
                >
                  <CartesianGrid strokeDasharray="3 3" />

                  <XAxis
                    dataKey="date"
                    tick={{ fontSize: 11 }}
                    interval="preserveStartEnd"
                  />

                  <YAxis
                    tick={{ fontSize: 12 }}
                    allowDecimals={true}
                  />

                  <Tooltip
                    formatter={(value) => [
                      `${Number(value).toFixed(2)} units`,
                      'Expected Demand',
                    ]}
                  />

                  <Line
                    type="monotone"
                    dataKey="demand"
                    stroke="#6366f1"
                    strokeWidth={3}
                    dot={{ r: 4 }}
                    activeDot={{ r: 7 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>

            <div className="forecast-chart-note">
              <TrendingUp size={17} />
              Total expected demand:{' '}
              <strong>
                {formatDemand(totalPredictedDemand)} units
              </strong>
            </div>
          </>
        )}

      </div>

      {/* Forecast History */}
      <div className="forecast-history-card">

        <div className="forecast-history-header">
          <div>
            <h2>Forecast History</h2>
            <p>Previously generated demand predictions.</p>
          </div>

          <span className="forecast-record-count">
            {forecasts.length} records
          </span>
        </div>

        {forecasts.length === 0 ? (
          <div className="forecast-empty">
            <CalendarDays size={38} />
            <h3>No forecast history</h3>
            <p>
              Your generated forecasts will appear here.
            </p>
          </div>
        ) : (
          <div className="forecast-table-wrapper">
            <table className="forecast-table">
              <thead>
                <tr>
                  <th>Product Name</th>
                  <th>Forecast Date</th>
                  <th>Expected Demand</th>
                  <th>Model Used</th>
                  <th>Forecast Source</th>
                  <th>Last Generated</th>
                </tr>
              </thead>

              <tbody>
                {forecasts.map((forecast) => (
                  <tr key={forecast.forecast_id}>
                    <td>
                      <strong>{forecast.product_name}</strong>
                    </td>

                    <td>
                      {formatDate(forecast.forecast_date)}
                    </td>

                    <td>
                      {formatDemand(forecast.predicted_demand)} units
                    </td>

                    <td>
                      <span className="forecast-model-badge">
                        {forecast.model_name}
                      </span>
                    </td>
    <td>
  <span
  className={`forecast-source-badge ${
    forecast.data_source === 'verified_ml'
      ? 'verified-ml'
      : forecast.data_source === 'verified_baseline'
        ? 'verified-baseline'
        : forecast.data_source === 'verified_similar_products'
          ? 'verified-similar'
          : 'legacy-forecast'
  }`}
>
  {forecast.data_source === 'verified_ml'
    ? 'Verified ML'
    : forecast.data_source === 'verified_baseline'
      ? 'Verified Baseline'
      : forecast.data_source === 'verified_similar_products'
        ? 'Similar Product Estimate'
        : 'Legacy Forecast'}
</span>
</td>
<td>
 {forecast.generated_at
  ? new Date(
      forecast.generated_at.endsWith('Z')
        ? forecast.generated_at
        : `${forecast.generated_at}Z`
    ).toLocaleString('en-IN', {
      timeZone: 'Asia/Kolkata',
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
      hour12: true
    })
  : '—'}
</td>

                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

      </div>

      {/* Technical Information */}
      <div className="forecast-info-card">
        <div className="forecast-info-icon">
          <BrainCircuit size={22} />
        </div>

        <div>
          <h3>How does forecasting work?</h3>
          <p>
            The system studies previous sales patterns and uses a
            trained machine-learning model to estimate future demand.
            Predictions are saved so you can review them later.
          </p>
        </div>
      </div>

    {/* Error Message - Bottom of Page */}
      {error && (
        <div className="forecast-alert forecast-error">
          {error}
        </div>
      )}

    </div>
  )
}

export default Forecasts
