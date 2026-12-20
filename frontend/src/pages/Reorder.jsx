import { useEffect, useState } from 'react'
import {
  RefreshCw,
  Package,
  ShoppingCart,
  TrendingUp,
  AlertTriangle,
  CheckCircle,
} from 'lucide-react'

import { reorderAPI, productAPI } from '../services/api'
import './Reorder.css'

function Reorder() {
  const [products, setProducts] = useState([])
  const [recommendations, setRecommendations] = useState([])
  const [selectedProduct, setSelectedProduct] = useState('')
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [updating, setUpdating] = useState(null)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const loadData = async (showLoader = true) => {
    try {
      if (showLoader) setLoading(true)

      setError('')

      const [productResponse, reorderResponse] = await Promise.all([
        productAPI.getAll(),
        reorderAPI.getAll(),
      ])

      setProducts(productResponse.products || [])
      setRecommendations(reorderResponse.recommendations || [])

    } catch (err) {
      setError(err.message || 'Unable to load reorder information.')
    } finally {
      setLoading(false)
    }
  }

 useEffect(() => {
  const initializeReorderData = async () => {
    try {
      setLoading(true)
      setError('')

      const [productResponse, reorderResponse] = await Promise.all([
        productAPI.getAll(),
        reorderAPI.getAll(),
      ])

      setProducts(productResponse.products || [])
      setRecommendations(reorderResponse.recommendations || [])
    } catch (err) {
      setError(err.message || 'Unable to load reorder information.')
    } finally {
      setLoading(false)
    }
  }

  initializeReorderData()
}, [])

  const handleGenerate = async (event) => {
    event.preventDefault()

    if (!selectedProduct) {
      setError('Please select a product.')
      return
    }

    try {
      setGenerating(true)
      setError('')
      setSuccess('')

      const response = await reorderAPI.generate(
        Number(selectedProduct)
      )

      if (response.storage?.saved) {
        setSuccess(
          `Purchase ${response.recommendation.recommended_quantity} units of ${response.recommendation.product_name}. Recommendation saved successfully.`
        )
      } else {
        setSuccess(
          `${response.recommendation.product_name} has sufficient stock. No reorder is required.`
        )
      }

      await loadData(false)

    } catch (err) {
      setError(err.message || 'Unable to generate recommendation.')
    } finally {
      setGenerating(false)
    }
  }

  const handleStatusUpdate = async (id, status) => {
    try {
      setUpdating(id)
      setError('')
      setSuccess('')

      await reorderAPI.updateStatus(id, status)

      setSuccess('Recommendation status updated successfully.')

      await loadData(false)

    } catch (err) {
      setError(err.message || 'Unable to update recommendation.')
    } finally {
      setUpdating(null)
    }
  }

  const pendingRecommendations = recommendations.filter(
    (item) => item.recommendation_status === 'pending'
  )

  const pendingCount = pendingRecommendations.length

  const totalRecommended = pendingRecommendations.reduce(
    (sum, item) => sum + Number(item.recommended_quantity),
    0
  )

  if (loading) {
    return (
      <div className="reorder-loading">
        Loading reorder recommendations...
      </div>
    )
  }

  return (
    <div className="reorder-page">

      {/* PAGE HEADER */}

      <div className="reorder-header">
        <div>
          <h1>Smart Reorder Recommendations</h1>
          <p>
            Know what products to restock and how much to purchase.
          </p>
        </div>

        <button
          className="reorder-refresh"
          onClick={() => loadData()}
          disabled={loading}
        >
          <RefreshCw size={17} />
          Refresh
        </button>
      </div>

      {/* ALERTS */}

      {error && (
        <div className="reorder-alert error">
          {error}
        </div>
      )}

      {success && (
        <div className="reorder-alert success">
          <CheckCircle size={18} />
          {success}
        </div>
      )}

      {/* SUMMARY */}

      <div className="reorder-summary">

        <div className="reorder-summary-card">
          <Package />
          <div>
            <p>Total Recommendations</p>
            <h2>{recommendations.length}</h2>
          </div>
        </div>

        <div className="reorder-summary-card">
          <AlertTriangle />
          <div>
            <p>Pending Recommendations</p>
            <h2>{pendingCount}</h2>
          </div>
        </div>

        <div className="reorder-summary-card">
          <ShoppingCart />
          <div>
            <p>Units to Reorder</p>
            <h2>{totalRecommended}</h2>
          </div>
        </div>

      </div>

      {/* GENERATE RECOMMENDATION */}

      <div className="reorder-generator">

        <div>
          <h2>
            <TrendingUp size={20} />
            Generate Recommendation
          </h2>

          <p>
            Select a product to find out whether you need to restock it.
          </p>
        </div>

        {products.length === 0 ? (
          <p>Add products before generating recommendations.</p>
        ) : (
          <form onSubmit={handleGenerate}>

            <select
              value={selectedProduct}
              onChange={(e) => setSelectedProduct(e.target.value)}
              required
            >
              <option value="">Select a product</option>

              {products.map((product) => (
                <option
                  key={product.product_id}
                  value={product.product_id}
                >
                  {product.product_name}
                </option>
              ))}
            </select>

            <button type="submit" disabled={generating}>
              {generating
                ? 'Calculating...'
                : 'Generate Recommendation'}
            </button>

          </form>
        )}

      </div>

      {/* RECOMMENDATION HISTORY */}

      <div className="reorder-table-card">

        <div className="reorder-table-header">
          <div>
            <h2>Reorder History</h2>
            <p>
              Review and manage your purchase recommendations.
            </p>
          </div>
        </div>

        {recommendations.length === 0 ? (

          <div className="reorder-empty">
            <Package size={38} />

            <h3>No recommendations yet</h3>

            <p>
              Select a product above to check whether it needs restocking.
            </p>
          </div>

        ) : (

          <div className="reorder-table-wrapper">

            <table className="reorder-table">

              <thead>
  <tr>
    <th>Product</th>
    <th>Current Stock</th>
    <th>Stock at Recommendation</th>
    <th>Maximum Stock</th>
    <th>Supplier Lead Time</th>
    <th>Expected Demand</th>
    <th>Suggested Purchase</th>
    <th>Status</th>
    <th>Action</th>
  </tr>
</thead>

              <tbody>

                {recommendations.map((item) => (

                  <tr key={item.recommendation_id}>

                    <td>
                      <strong>{item.product_name}</strong>
                      <small>
                        {item.category || 'Uncategorized'}
                      </small>
                    </td>

                    <td>{item.current_stock ?? 'N/A'} units</td>

<td>
  {item.stock_at_recommendation ?? 'N/A'} units
</td>

<td>
  {item.maximum_stock ?? 'N/A'} units
</td>

<td>
  {item.supplier_lead_time ?? 'N/A'} days
</td>

<td>
  {Number(item.predicted_demand).toFixed(2)} units
</td>

                    <td>
                      <strong className="reorder-quantity">
                        {item.recommended_quantity} units
                      </strong>
                    </td>

                    <td>
                      <span
                        className={`reorder-status ${item.recommendation_status}`}
                      >
                        {item.recommendation_status}
                      </span>
                    </td>

                    <td>

                      <select
                        value={item.recommendation_status}
                        disabled={updating === item.recommendation_id}
                        onChange={(e) =>
                          handleStatusUpdate(
                            item.recommendation_id,
                            e.target.value
                          )
                        }
                      >

                        <option value="pending">Pending</option>
                        <option value="ordered">Ordered</option>
                        <option value="completed">Completed</option>
                        <option value="dismissed">Dismissed</option>

                      </select>

                    </td>

                  </tr>

                ))}

              </tbody>

            </table>

          </div>

        )}

      </div>

      {/* INFORMATION */}

      <div className="reorder-info">
        <AlertTriangle size={21} />

        <div>
          <h3>About reorder recommendations</h3>

          <p>
            Recommendations consider expected product demand,
            available stock and supplier delivery time to help
            estimate how much stock your business should purchase.
            Always review quantities before placing supplier orders.
          </p>
        </div>
      </div>

    </div>
  )
}

export default Reorder