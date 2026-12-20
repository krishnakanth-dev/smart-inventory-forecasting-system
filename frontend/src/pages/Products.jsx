
import { useEffect, useState } from 'react'
import {
  Package,
  Plus,
  Search,
  Pencil,
  Trash2,
  X,
  Boxes,
  FileSpreadsheet,
  Upload,
  Download,
  CheckCircle2,
  AlertCircle,
} from 'lucide-react'

import { productAPI } from '../services/api'
import './Products.css'

function Products() {
  const [products, setProducts] = useState([])
 const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [search, setSearch] = useState('')

  const [showForm, setShowForm] = useState(false)
  const [editingProduct, setEditingProduct] = useState(null)
  const [saving, setSaving] = useState(false)

  // Bulk import states
  const [showImport, setShowImport] = useState(false)
  const [importFile, setImportFile] = useState(null)
  const [importPreview, setImportPreview] = useState(null)
  const [importErrors, setImportErrors] = useState([])
  const [importLoading, setImportLoading] = useState(false)
  const [importMessage, setImportMessage] = useState('')
  const [importError, setImportError] = useState('')

  const emptyForm = {
    product_name: '',
    category: '',
    sku: '',
    unit_price: '',
    supplier_name: '',
    supplier_lead_time: '',
  }

  const [formData, setFormData] = useState(emptyForm)

  // Load products
  const loadProducts = async () => {
    try {
      setLoading(true)
      setError('')

      const data = await productAPI.getAll()
      setProducts(data.products || [])
    } catch (err) {
      setError(err.message || 'Unable to load products.')
    } finally {
      setLoading(false)
    }
  }

useEffect(() => {
  const initializeProducts = async () => {
    try {
      setLoading(true)
      setError('')

      const data = await productAPI.getAll()
      setProducts(data.products || [])
    } catch (err) {
      setError(err.message || 'Unable to load products.')
    } finally {
      setLoading(false)
    }
  }

  initializeProducts()
}, [])

  // Open add product form
  const openAddForm = () => {
    setEditingProduct(null)
    setFormData(emptyForm)
    setShowForm(true)
    setError('')
    setSuccess('')
  }

  // Open edit product form
  const openEditForm = (product) => {
    setEditingProduct(product)

    setFormData({
      product_name: product.product_name || '',
      category: product.category || '',
      sku: product.sku || '',
      unit_price: String(product.unit_price ?? ''),
      supplier_name: product.supplier_name || '',
      supplier_lead_time:
        product.supplier_lead_time == null
          ? ''
          : String(product.supplier_lead_time),
    })

    setShowForm(true)
    setError('')
    setSuccess('')
  }

  // Handle input changes
  const handleChange = (event) => {
    const { name, value } = event.target

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }))
  }

  // Add or update product
  const handleSubmit = async (event) => {
    event.preventDefault()

    setError('')
    setSuccess('')

    if (!formData.product_name.trim()) {
      setError('Please enter a product name.')
      return
    }

    if (!formData.sku.trim()) {
      setError('Please enter a product SKU.')
      return
    }

    if (
      formData.unit_price.trim() === '' ||
      !Number.isFinite(Number(formData.unit_price)) ||
      Number(formData.unit_price) < 0
    ) {
      setError('Please enter a valid non-negative price.')
      return
    }

    let leadTime = null

    if (formData.supplier_lead_time.trim() !== '') {
      leadTime = Number(formData.supplier_lead_time)

      if (!Number.isInteger(leadTime) || leadTime < 0) {
        setError('Delivery time must be a non-negative whole number.')
        return
      }
    }

    const productData = {
      product_name: formData.product_name.trim(),
      category: formData.category.trim() || null,
      sku: formData.sku.trim(),
      unit_price: Number(formData.unit_price),
      supplier_name: formData.supplier_name.trim() || null,
      supplier_lead_time: leadTime,
    }

    try {
      setSaving(true)

      if (editingProduct) {
        await productAPI.update(
          editingProduct.product_id,
          productData
        )
      } else {
        await productAPI.add(productData)
      }

      const wasEditing = Boolean(editingProduct)

      setShowForm(false)
      setFormData(emptyForm)
      setEditingProduct(null)

      await loadProducts()

      setSuccess(
        wasEditing
          ? 'Product updated successfully!'
          : 'Product added successfully!'
      )

    } catch (err) {
      setError(err.message || 'Unable to save product.')
    } finally {
      setSaving(false)
    }
  }

  // Delete product
  const handleDelete = async (product) => {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${product.product_name}"?`
    )

    if (!confirmed) return

    try {
      setError('')
      setSuccess('')

      await productAPI.delete(product.product_id)

      await loadProducts()

      setSuccess('Product deleted successfully!')

    } catch (err) {
      setError(err.message || 'Unable to delete product.')
    }
  }

  // Open bulk import modal
  const openImportModal = () => {
    setShowImport(true)
    setImportFile(null)
    setImportPreview(null)
    setImportErrors([])
    setImportMessage('')
    setImportError('')
    setError('')
    setSuccess('')
  }

  // Close bulk import modal
  const closeImportModal = () => {
    if (importLoading) return

    setShowImport(false)
    setImportFile(null)
    setImportPreview(null)
    setImportErrors([])
    setImportMessage('')
    setImportError('')
  }

  // Download Excel template
  const handleDownloadTemplate = async () => {
    try {
      setImportError('')
      setImportMessage('')

      const blob = await productAPI.downloadImportTemplate()

      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')

      link.href = url
      link.download = 'product_import_template.xlsx'

      document.body.appendChild(link)
      link.click()
      link.remove()

      window.URL.revokeObjectURL(url)

      setImportMessage('Excel template downloaded successfully.')

    } catch (err) {
      setImportError(
        err.message || 'Unable to download the Excel template.'
      )
    }
  }

  // Select Excel file
  const handleImportFileChange = (event) => {
    const file = event.target.files?.[0]

    setImportFile(file || null)
    setImportPreview(null)
    setImportErrors([])
    setImportMessage('')
    setImportError('')

    if (!file) return

    if (!file.name.toLowerCase().endsWith('.xlsx')) {
      setImportFile(null)
      setImportError('Please select an Excel .xlsx file.')
      event.target.value = ''
      return
    }

    if (file.size > 5 * 1024 * 1024) {
      setImportFile(null)
      setImportError('File size must not exceed 5 MB.')
      event.target.value = ''
    }
  }

  // Preview and validate Excel file
  const handlePreviewImport = async () => {
    if (!importFile) {
      setImportError('Please select an Excel file first.')
      return
    }

    try {
      setImportLoading(true)
      setImportError('')
      setImportMessage('')
      setImportPreview(null)
      setImportErrors([])

      const result = await productAPI.previewImport(importFile)

      setImportPreview(result)
      setImportErrors(result.errors || [])

      if (result.can_import) {
        setImportMessage(
          'All products passed validation. You can review and confirm the import.'
        )
      } else {
        setImportError(
          'Some rows contain errors. Correct them in Excel and upload the file again.'
        )
      }

    } catch (err) {
      setImportError(err.message || 'Unable to preview the Excel file.')
    } finally {
      setImportLoading(false)
    }
  }

  // Confirm and import products
  const handleConfirmImport = async () => {
    if (
      !importPreview ||
      !importPreview.can_import ||
      !importPreview.preview?.length
    ) {
      setImportError('Please upload and validate a correct Excel file first.')
      return
    }

    const confirmed = window.confirm(
      `Import ${importPreview.preview.length} products into your business? This will also create their opening inventory records.`
    )

    if (!confirmed) return

    try {
      setImportLoading(true)
      setImportError('')
      setImportMessage('')

      const result = await productAPI.confirmImport(
        importPreview.preview
      )

      await loadProducts()

      setSuccess(
        `${result.imported_count} products imported successfully, including their opening inventory records.`
      )

      setShowImport(false)
      setImportFile(null)
      setImportPreview(null)
      setImportErrors([])

    } catch (err) {
      setImportError(err.message || 'Unable to import products.')
    } finally {
      setImportLoading(false)
    }
  }

  // Search products
  const filteredProducts = products.filter((product) => {
    const searchText = search.toLowerCase()

    return (
      product.product_name.toLowerCase().includes(searchText) ||
      (product.category || '').toLowerCase().includes(searchText) ||
      product.sku.toLowerCase().includes(searchText)
    )
  })

  return (
    <div className="products-page">

      {/* Page Heading */}

      <div className="products-heading">
        <div>
          <h1>Products</h1>
          <p>Manage the products available in your business.</p>
        </div>

        <div className="products-heading-actions">

          <button
            className="import-products-btn"
            onClick={openImportModal}
          >
            <FileSpreadsheet size={18} />
            Import Products
          </button>

          <button
            className="add-product-btn"
            onClick={openAddForm}
          >
            <Plus size={18} />
            Add Product
          </button>

        </div>
      </div>

      {/* Product Summary */}

      <div className="products-summary">
        <div className="products-summary-icon">
          <Package size={24} />
        </div>

        <div>
          <h3>Total Products</h3>
          <strong>{products.length}</strong>
          <p>Products in your business</p>
        </div>
      </div>

      {/* Search */}

      <div className="products-toolbar">
        <div className="product-search">
          <Search size={19} />

          <input
            type="text"
            placeholder="Search by product name, category or SKU..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>
      </div>

      {/* Success Message */}

      {success && (
        <div className="products-success">
          {success}
        </div>
      )}

      {/* Error Message */}

      {error && (
        <div className="products-error">
          {error}
        </div>
      )}

      {/* Products Table */}

      <div className="products-table-container">

        <div className="products-table-heading">
          <h2>All Products</h2>
          <span>{filteredProducts.length} products</span>
        </div>

        {loading ? (
          <div className="products-message">
            Loading products...
          </div>
        ) : filteredProducts.length === 0 ? (
          <div className="products-empty">

            <div className="products-empty-icon">
              <Boxes size={34} />
            </div>

            <h3>
              {search
                ? 'No matching products found'
                : 'No products added yet'}
            </h3>

            <p>
              {search
                ? 'Try searching with another product name or SKU.'
                : 'Add your first product to start managing your inventory.'}
            </p>

            {!search && (
              <button
                className="add-product-btn"
                onClick={openAddForm}
              >
                <Plus size={18} />
                Add Your First Product
              </button>
            )}

          </div>
        ) : (
          <div className="products-table-scroll">
            <table className="products-table">
              <thead>
                <tr>
                  <th>Product Name</th>
                  <th>Category</th>
                  <th>SKU</th>
                  <th>Price</th>
                  <th>Supplier</th>
                  <th>Delivery Time</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {filteredProducts.map((product) => (
                  <tr key={product.product_id}>
                    <td className="product-name-cell">
                      {product.product_name}
                    </td>

                    <td>{product.category || 'Not specified'}</td>

                    <td>{product.sku}</td>

                    <td>
                      ₹{Number(product.unit_price).toLocaleString('en-IN', {
                        minimumFractionDigits: 2,
                        maximumFractionDigits: 2,
                      })}
                    </td>

                    <td>{product.supplier_name || 'Not specified'}</td>

                    <td>
                      {product.supplier_lead_time == null
                        ? 'Not specified'
                        : `${product.supplier_lead_time} ${product.supplier_lead_time === 1 ? 'day' : 'days'}`}
                    </td>

                    <td>
                      <div className="product-actions">
                        <button
                          className="edit-product-btn"
                          title="Edit product"
                          onClick={() => openEditForm(product)}
                        >
                          <Pencil size={17} />
                        </button>

                        <button
                          className="delete-product-btn"
                          title="Delete product"
                          onClick={() => handleDelete(product)}
                        >
                          <Trash2 size={17} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

      </div>

      {/* Bulk Product Import Modal */}

      {showImport && (
        <div className="product-modal-overlay">

          <div className="product-modal import-product-modal">

            <div className="product-modal-heading">
              <div>
                <h2>Import Products from Excel</h2>
                <p>
                  Add multiple products and their opening stock at once.
                </p>
              </div>

              <button
                className="close-modal-btn"
                onClick={closeImportModal}
                disabled={importLoading}
              >
                <X size={21} />
              </button>
            </div>

            <div className="import-instructions">

              <h3>Step 1: Download the template</h3>

              <p>
                Use our Excel template to enter your product information.
                Keep the column headings unchanged.
              </p>

              <button
                type="button"
                className="import-download-btn"
                onClick={handleDownloadTemplate}
                disabled={importLoading}
              >
                <Download size={17} />
                Download Excel Template
              </button>

              <h3>Step 2: Upload your completed file</h3>

              <p>
                Select your completed .xlsx file. Maximum file size: 5 MB.
              </p>

              <div className="import-file-input">

                <input
                  type="file"
                  accept=".xlsx"
                  onChange={handleImportFileChange}
                  disabled={importLoading}
                />

                {importFile && (
                  <p className="import-selected-file">
                    <FileSpreadsheet size={16} />
                    {importFile.name}
                  </p>
                )}

              </div>

              <button
                type="button"
                className="import-preview-btn"
                onClick={handlePreviewImport}
                disabled={!importFile || importLoading}
              >
                <Upload size={17} />
                {importLoading ? 'Processing...' : 'Preview and Validate'}
              </button>

            </div>

            {/* Import feedback */}

            {importMessage && (
              <div className="products-success import-feedback">
                <CheckCircle2 size={18} />
                {importMessage}
              </div>
            )}

            {importError && (
              <div className="products-error import-feedback">
                <AlertCircle size={18} />
                {importError}
              </div>
            )}

            {/* Preview summary */}

            {importPreview && (
              <div className="import-preview-section">

                <h3>Import Validation Summary</h3>

                <div className="import-summary-grid">

                  <div>
                    <span>Total Rows</span>
                    <strong>{importPreview.total_rows}</strong>
                  </div>

                  <div>
                    <span>Valid Rows</span>
                    <strong>{importPreview.valid_rows}</strong>
                  </div>

                  <div>
                    <span>Invalid Rows</span>
                    <strong>{importPreview.invalid_rows}</strong>
                  </div>

                </div>

                {/* Valid product preview */}

                {importPreview.preview?.length > 0 && (
                  <>
                    <h3>Product Preview</h3>

                    <div className="products-table-scroll import-preview-table">
                      <table className="products-table">
                        <thead>
                          <tr>
                            <th>Product</th>
                            <th>SKU</th>
                            <th>Price</th>
                            <th>Opening Stock</th>
                            <th>Minimum Stock</th>
                            <th>Maximum Stock</th>
                          </tr>
                        </thead>

                        <tbody>
                          {importPreview.preview.map((product, index) => (
                            <tr key={`${product.sku}-${index}`}>
                              <td>{product.product_name}</td>
                              <td>{product.sku}</td>
                              <td>₹{Number(product.unit_price).toFixed(2)}</td>
                              <td>{product.current_stock}</td>
                              <td>{product.minimum_stock}</td>
                              <td>{product.maximum_stock}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </>
                )}

                {/* Validation errors */}

                {importErrors.length > 0 && (
                  <div className="import-validation-errors">

                    <h3>
                      <AlertCircle size={18} />
                      Rows Requiring Correction
                    </h3>

                    {importErrors.map((item, index) => (
                      <p key={index}>
                        <strong>Row {item.row}:</strong> {item.message}
                      </p>
                    ))}

                  </div>
                )}

                {/* Confirm import */}

                <div className="product-modal-actions">

                  <button
                    type="button"
                    className="cancel-product-btn"
                    onClick={closeImportModal}
                    disabled={importLoading}
                  >
                    Cancel
                  </button>

                  <button
                    type="button"
                    className="save-product-btn"
                    onClick={handleConfirmImport}
                    disabled={
                      importLoading ||
                      !importPreview.can_import ||
                      !importPreview.preview?.length
                    }
                  >
                    {importLoading
                      ? 'Importing...'
                      : 'Confirm and Import'}
                  </button>

                </div>

              </div>
            )}

          </div>

        </div>
      )}

      {/* Add / Edit Product Modal */}

      {showForm && (
        <div className="product-modal-overlay">

          <div className="product-modal">

            <div className="product-modal-heading">
              <div>
                <h2>
                  {editingProduct ? 'Edit Product' : 'Add New Product'}
                </h2>

                <p>
                  Enter the details of your product below.
                </p>
              </div>

              <button
                className="close-modal-btn"
                onClick={() => setShowForm(false)}
              >
                <X size={21} />
              </button>
            </div>

            <form onSubmit={handleSubmit}>

              <div className="product-form-grid">

                <div className="product-form-group">
                  <label>Product Name *</label>

                  <input
                    type="text"
                    name="product_name"
                    placeholder="Example: Rice"
                    value={formData.product_name}
                    onChange={handleChange}
                    maxLength={150}
                    required
                  />
                </div>

                <div className="product-form-group">
                  <label>Category</label>

                  <input
                    type="text"
                    name="category"
                    placeholder="Example: Grocery"
                    value={formData.category}
                    onChange={handleChange}
                  />
                </div>

                <div className="product-form-group">
                  <label>Product SKU *</label>

                  <input
                    type="text"
                    name="sku"
                    placeholder="Example: RIC001"
                    value={formData.sku}
                    onChange={handleChange}
                    maxLength={100}
                    required
                  />
                </div>

                <div className="product-form-group">
                  <label>Unit Price (₹) *</label>

                  <input
                    type="number"
                    name="unit_price"
                    placeholder="Example: 60"
                    value={formData.unit_price}
                    onChange={handleChange}
                    min="0"
                    max="99999999.99"
                    step="0.01"
                    required
                  />
                </div>

                <div className="product-form-group">
                  <label>Supplier Name</label>

                  <input
                    type="text"
                    name="supplier_name"
                    placeholder="Example: ABC Traders"
                    value={formData.supplier_name}
                    onChange={handleChange}
                  />
                </div>

                <div className="product-form-group">
                  <label>Delivery Time (Days)</label>

                  <input
                    type="number"
                    name="supplier_lead_time"
                    placeholder="Example: 3"
                    value={formData.supplier_lead_time}
                    onChange={handleChange}
                    min="0"
                    step="1"
                  />
                </div>

              </div>

              <p className="required-note">
                * Required fields
              </p>

              <div className="product-modal-actions">

                <button
                  type="button"
                  className="cancel-product-btn"
                  onClick={() => setShowForm(false)}
                  disabled={saving}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="save-product-btn"
                  disabled={saving}
                >
                  {saving
                    ? 'Saving...'
                    : editingProduct
                      ? 'Update Product'
                      : 'Save Product'}
                </button>

              </div>

            </form>

          </div>

        </div>
      )}

    </div>

  )
}
export default Products