import { useEffect, useState } from 'react'
import {
  Package,
  Plus,
  Search,
  Pencil,
  X,
  AlertTriangle,
  Warehouse,
  Boxes,
  RefreshCw,
} from 'lucide-react'

import { inventoryAPI, productAPI } from '../services/api'
import './Inventory.css'

function Inventory() {
  const [inventory, setInventory] = useState([])
  const [products, setProducts] = useState([])
  const [lowStock, setLowStock] = useState([])

  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)

  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [search, setSearch] = useState('')

  const [showForm, setShowForm] = useState(false)
  const [editingItem, setEditingItem] = useState(null)

  const emptyForm = {
    product_id: '',
    current_stock: '',
    minimum_stock: '',
    maximum_stock: '',
  }

  const [formData, setFormData] = useState(emptyForm)

// Load inventory, products and low-stock alerts
useEffect(() => {
  const initializeInventory = async () => {
    try {
      setLoading(true)
      setError('')

      const [inventoryData, productData, alertData] =
        await Promise.all([
          inventoryAPI.getAll(),
          productAPI.getAll(),
          inventoryAPI.getLowStock(),
        ])

      setInventory(inventoryData.inventory || [])
      setProducts(productData.products || [])
      setLowStock(alertData.alerts || [])
    } catch (err) {
      setError(err.message || 'Unable to load inventory data.')
    } finally {
      setLoading(false)
    }
  }

  initializeInventory()
}, [])

// Reload inventory after adding or updating stock
const loadInventoryData = async () => {
  try {
    setLoading(true)
    setError('')

    const [inventoryData, productData, alertData] =
      await Promise.all([
        inventoryAPI.getAll(),
        productAPI.getAll(),
        inventoryAPI.getLowStock(),
      ])

    setInventory(inventoryData.inventory || [])
    setProducts(productData.products || [])
    setLowStock(alertData.alerts || [])
  } catch (err) {
    setError(err.message || 'Unable to load inventory data.')
  } finally {
    setLoading(false)
  }
}

  // Products that do not have an inventory record
  const availableProducts = products.filter(
    (product) =>
      !inventory.some(
        (item) => item.product_id === product.product_id
      )
  )

  // Open add inventory form
  const openAddForm = () => {
    setEditingItem(null)
    setFormData(emptyForm)
    setError('')
    setSuccess('')
    setShowForm(true)
  }

  // Open update inventory form
  const openEditForm = (item) => {
    setEditingItem(item)

    setFormData({
      product_id: String(item.product_id),
      current_stock: String(item.current_stock),
      minimum_stock: String(item.minimum_stock),
      maximum_stock: String(item.maximum_stock ?? ''),
    })

    setError('')
    setSuccess('')
    setShowForm(true)
  }

  // Handle form changes
  const handleChange = (event) => {
    const { name, value } = event.target

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }))
  }

  // Validate integer stock values
  const isValidStockValue = (value) =>
    value.trim() !== '' &&
    Number.isInteger(Number(value)) &&
    Number(value) >= 0

  // Add or update inventory
  const handleSubmit = async (event) => {
    event.preventDefault()

    setError('')
    setSuccess('')

    if (!editingItem && !formData.product_id) {
      setError('Please select a product.')
      return
    }

    if (
      !isValidStockValue(formData.current_stock) ||
      !isValidStockValue(formData.minimum_stock) ||
      !isValidStockValue(formData.maximum_stock)
    ) {
      setError('All stock values must be non-negative whole numbers.')
      return
    }

    const currentStock = Number(formData.current_stock)
    const minimumStock = Number(formData.minimum_stock)
    const maximumStock = Number(formData.maximum_stock)

    if (minimumStock > maximumStock) {
      setError('Minimum stock cannot exceed maximum stock.')
      return
    }

    const inventoryData = {
      current_stock: currentStock,
      minimum_stock: minimumStock,
      maximum_stock: maximumStock,
    }

    try {
      setSaving(true)

      if (editingItem) {
        await inventoryAPI.update(
          editingItem.product_id,
          inventoryData
        )
      } else {
        await inventoryAPI.add({
          ...inventoryData,
          product_id: Number(formData.product_id),
        })
      }

      const wasEditing = Boolean(editingItem)

      setShowForm(false)
      setFormData(emptyForm)
      setEditingItem(null)

      await loadInventoryData()

      setSuccess(
        wasEditing
          ? 'Inventory updated successfully!'
          : 'Inventory record added successfully!'
      )
    } catch (err) {
      setError(err.message || 'Unable to save inventory.')
    } finally {
      setSaving(false)
    }
  }

  // Search inventory
  const filteredInventory = inventory.filter((item) => {
    const searchText = search.toLowerCase()

    return item.product_name
      .toLowerCase()
      .includes(searchText)
  })

  // Calculate total available stock
  const totalStock = inventory.reduce(
    (total, item) => total + item.current_stock,
    0
  )

  return (
    <div className="inventory-page">

      {/* Page Heading */}

      <div className="inventory-heading">
        <div>
          <h1>Inventory</h1>
          <p>Track your products and manage available stock.</p>
        </div>

        <button
          className="add-inventory-btn"
          onClick={openAddForm}
          disabled={availableProducts.length === 0}
        >
          <Plus size={18} />
          Add Inventory
        </button>
       {availableProducts.length === 0 && (
  <div className="inventory-info">
    <span className="inventory-info-icon">ⓘ</span>

    <div className="inventory-info-content">
      <h4>Inventory is up to date</h4>
      <p>
        All products already have inventory records.
        To update stock quantities or limits, select the
        Edit button next to the product.
      </p>
    </div>
  </div>
)}
      </div>

      {/* Summary Cards */}

      <div className="inventory-summary">

        <div className="inventory-summary-card">
          <div className="inventory-summary-icon">
            <Package size={23} />
          </div>

          <div>
            <p>Products Tracked</p>
            <h2>{inventory.length}</h2>
          </div>
        </div>

        <div className="inventory-summary-card">
          <div className="inventory-summary-icon">
            <Warehouse size={23} />
          </div>

          <div>
            <p>Available Stock</p>
            <h2>{totalStock.toLocaleString('en-IN')}</h2>
          </div>
        </div>

        <div className="inventory-summary-card">
          <div className="inventory-summary-icon low-stock-icon">
            <AlertTriangle size={23} />
          </div>

          <div>
            <p>Low Stock Items</p>
            <h2>{lowStock.length}</h2>
          </div>
        </div>

      </div>

      {/* Success Message */}

      {success && (
        <div className="inventory-success">
          {success}
        </div>
      )}

      {/* Error Message */}

      {error && (
        <div className="inventory-error">
          {error}
        </div>
      )}

      {/* Low Stock Alerts */}

      {lowStock.length > 0 && (
        <div className="inventory-alert-section">

          <div className="inventory-alert-heading">
            <AlertTriangle size={20} />
            <h2>Products Running Low on Stock</h2>
          </div>

          <div className="inventory-alert-list">
            {lowStock.map((item) => (
              <div
                className="inventory-alert-item"
                key={item.inventory_id}
              >
                <div>
                  <strong>{item.product_name}</strong>
                  <p>
                    Available: {item.current_stock} |
                    Minimum needed: {item.minimum_stock}
                  </p>
                </div>

                <span>
                  Short by {item.shortage_quantity}
                </span>
              </div>
            ))}
          </div>

        </div>
      )}

      {/* Search */}

      <div className="inventory-toolbar">
        <div className="inventory-search">
          <Search size={19} />

          <input
            type="text"
            placeholder="Search by product name..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>

        <button
          className="refresh-inventory-btn"
          onClick={loadInventoryData}
          disabled={loading}
          title="Refresh inventory"
        >
          <RefreshCw size={17} />
          Refresh
        </button>
      </div>

      {/* Inventory Table */}

      <div className="inventory-table-container">

        <div className="inventory-table-heading">
          <h2>Stock Overview</h2>
          <span>{filteredInventory.length} records</span>
        </div>

        {loading ? (
          <div className="inventory-message">
            Loading inventory...
          </div>
        ) : filteredInventory.length === 0 ? (
          <div className="inventory-empty">

            <div className="inventory-empty-icon">
              <Boxes size={35} />
            </div>

            <h3>
              {search
                ? 'No matching inventory found'
                : inventory.length === 0
                  ? 'No inventory records yet'
                  : 'No matching inventory found'}
            </h3>

            <p>
              {search
                ? 'Try searching with another product name.'
                : products.length === 0
                  ? 'Add a product first, then create its inventory record.'
                  : 'Add inventory for your products to start tracking stock.'}
            </p>

            {!search && products.length > 0 && (
              <button
                className="add-inventory-btn"
                onClick={openAddForm}
                disabled={availableProducts.length === 0}
              >
                <Plus size={18} />
                Add Inventory
              </button>
            )}

          </div>
        ) : (
          <div className="inventory-table-scroll">

            <table className="inventory-table">

              <thead>
                <tr>
                  <th>Product Name</th>
                  <th>Current Stock</th>
                  <th>Minimum Stock</th>
                  <th>Maximum Stock</th>
                  <th>Status</th>
                  <th>Last Updated</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {filteredInventory.map((item) => {
                  const isLowStock =
                    item.current_stock <= item.minimum_stock

                  return (
                    <tr key={item.inventory_id}>

                      <td className="inventory-product-name">
                        {item.product_name}
                      </td>

                      <td>{item.current_stock}</td>

                      <td>{item.minimum_stock}</td>

                      <td>{item.maximum_stock}</td>

                      <td>
                        <span
                          className={
                            isLowStock
                              ? 'stock-status low'
                              : 'stock-status normal'
                          }
                        >
                          {isLowStock ? 'Low Stock' : 'In Stock'}
                        </span>
                      </td>

                      <td>
                        {item.last_updated
                          ? new Date(item.last_updated).toLocaleDateString('en-IN')
                          : 'Not available'}
                      </td>

                      <td>
                        <button
                          className="edit-inventory-btn"
                          title="Update inventory"
                          onClick={() => openEditForm(item)}
                        >
                          <Pencil size={17} />
                        </button>
                      </td>

                    </tr>
                  )
                })}
              </tbody>

            </table>

          </div>
        )}

      </div>

      {/* Add / Update Inventory Modal */}

      {showForm && (
        <div className="inventory-modal-overlay">

          <div className="inventory-modal">

            <div className="inventory-modal-heading">

              <div>
                <h2>
                  {editingItem
                    ? 'Update Inventory'
                    : 'Add Inventory'}
                </h2>

                <p>
                  Enter the stock details below.
                </p>
              </div>

              <button
                className="close-inventory-modal"
                onClick={() => setShowForm(false)}
                disabled={saving}
              >
                <X size={21} />
              </button>

            </div>

            <form onSubmit={handleSubmit}>

              {!editingItem && (
                <div className="inventory-form-group">
                  <label>Select Product *</label>

                  <select
                    name="product_id"
                    value={formData.product_id}
                    onChange={handleChange}
                    required
                  >
                    <option value="">Choose a product</option>

                    {availableProducts.map((product) => (
                      <option
                        key={product.product_id}
                        value={product.product_id}
                      >
                        {product.product_name} ({product.sku})
                      </option>
                    ))}

                  </select>
                </div>
              )}

              {editingItem && (
                <div className="inventory-selected-product">
                  <span>Product</span>
                  <strong>{editingItem.product_name}</strong>
                </div>
              )}

              <div className="inventory-form-group">
                <label>Current Stock *</label>

                <input
                  type="number"
                  name="current_stock"
                  value={formData.current_stock}
                  onChange={handleChange}
                  min="0"
                  step="1"
                  placeholder="Example: 100"
                  required
                />
              </div>

              <div className="inventory-form-group">
                <label>Minimum Stock *</label>

                <input
                  type="number"
                  name="minimum_stock"
                  value={formData.minimum_stock}
                  onChange={handleChange}
                  min="0"
                  step="1"
                  placeholder="Example: 20"
                  required
                />
                <small>
                  Stock at or below this level will trigger an alert.
                </small>
              </div>

              <div className="inventory-form-group">
                <label>Maximum Stock *</label>

                <input
                  type="number"
                  name="maximum_stock"
                  value={formData.maximum_stock}
                  onChange={handleChange}
                  min="0"
                  step="1"
                  placeholder="Example: 200"
                  required
                />
              </div>

              {error && (
                <div className="inventory-form-error">
                  {error}
                </div>
              )}

              <div className="inventory-modal-actions">

                <button
                  type="button"
                  className="cancel-inventory-btn"
                  onClick={() => setShowForm(false)}
                  disabled={saving}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="save-inventory-btn"
                  disabled={saving}
                >
                  {saving
                    ? 'Saving...'
                    : editingItem
                      ? 'Update Inventory'
                      : 'Save Inventory'}
                </button>

              </div>

            </form>

          </div>

        </div>
      )}

    </div>
  )
}

export default Inventory