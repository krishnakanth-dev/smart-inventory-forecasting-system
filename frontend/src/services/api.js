const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:5000/api'

// Common function for communicating with Flask APIs
async function apiRequest(endpoint, options = {}) {
  const token = localStorage.getItem('access_token')

  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  }

  // Attach JWT token when available
  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  })

  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    throw new Error(data.message || data.msg || 'Something went wrong')
  }

  return data
}


// Upload files to Flask APIs using JWT authentication
async function apiUpload(endpoint, formData) {
  const token = localStorage.getItem('access_token')

  const headers = {}

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    method: 'POST',
    headers,
    body: formData,
  })

  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    throw new Error(data.message || data.msg || 'File upload failed.')
  }

  return data
}

// Download files from Flask APIs using JWT authentication
async function apiDownload(endpoint) {
  const token = localStorage.getItem('access_token')

  const headers = {}

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    method: 'GET',
    headers,
  })

  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    throw new Error(data.message || 'File download failed.')
  }

  return response.blob()
}

// Authentication APIs
export const authAPI = {
  login: (credentials) =>
    apiRequest('/auth/login', {
      method: 'POST',
      body: JSON.stringify(credentials),
    }),

  register: (userData) =>
    apiRequest('/auth/register', {
      method: 'POST',
      body: JSON.stringify(userData),
    }),

  getProfile: () => apiRequest('/auth/profile'),
}

// Health check
export const healthAPI = {
  check: () => apiRequest('/health'),
}

export const dashboardAPI = {
  getProducts: () => apiRequest('/products/'),

  getInventory: () => apiRequest('/inventory/'),

  getLowStock: () => apiRequest('/inventory/alerts'),

  getSalesSummary: () => apiRequest('/sales/summary'),

  getSales: () => apiRequest('/sales/'),

  getForecasts: () => apiRequest('/forecasts/'),

  getReorderRecommendations: () => apiRequest('/reorder/'),
}

// Product Management APIs
export const productAPI = {
  getAll: () => apiRequest('/products/'),

  add: (productData) =>
    apiRequest('/products/', {
      method: 'POST',
      body: JSON.stringify(productData),
    }),

  update: (productId, productData) =>
    apiRequest(`/products/${productId}`, {
      method: 'PUT',
      body: JSON.stringify(productData),
    }),

  delete: (productId) =>
    apiRequest(`/products/${productId}`, {
      method: 'DELETE',
    }),

      // Download Excel import template
  downloadImportTemplate: () =>
    apiDownload('/products/import/template'),

  // Preview uploaded Excel file
  previewImport: (file) => {
    const formData = new FormData()
    formData.append('file', file)

    return apiUpload('/products/import/preview', formData)
  },

  // Confirm product import
  confirmImport: (products) =>
    apiRequest('/products/import/confirm', {
      method: 'POST',
      body: JSON.stringify({ products }),
    }),
}


// Inventory Management APIs
export const inventoryAPI = {
  getAll: () => apiRequest('/inventory/'),

  add: (inventoryData) =>
    apiRequest('/inventory/', {
      method: 'POST',
      body: JSON.stringify(inventoryData),
    }),

  update: (productId, inventoryData) =>
    apiRequest(`/inventory/${productId}`, {
      method: 'PUT',
      body: JSON.stringify(inventoryData),
    }),

  getLowStock: () => apiRequest('/inventory/alerts'),
}

// Sales Management APIs
export const salesAPI = {
  getAll: () => apiRequest('/sales/'),

  getSummary: () => apiRequest('/sales/summary'),

  add: (saleData) =>
    apiRequest('/sales/', {
      method: 'POST',
      body: JSON.stringify(saleData),
    }),

  getById: (saleId) =>
    apiRequest(`/sales/${saleId}`),

  // Download historical sales Excel template
  downloadImportTemplate: () =>
    apiDownload('/sales/import/template'),

  // Preview and validate uploaded Excel file
  previewImport: (file) => {
    const formData = new FormData()
    formData.append('file', file)

    return apiUpload('/sales/import/preview', formData)
  },

  // Confirm historical sales import
  confirmImport: (sales) =>
    apiRequest('/sales/import/confirm', {
      method: 'POST',
      body: JSON.stringify({ sales }),
    }),

      // Retrieve sales data verification history
  getCompleteness: () =>
    apiRequest('/sales/completeness'),

  // Confirm whether a day's sales data is complete
  updateCompleteness: (salesDate, isComplete = true) =>
    apiRequest('/sales/completeness', {
      method: 'POST',
      body: JSON.stringify({
        sales_date: salesDate,
        is_complete: isComplete,
      }),
    }),
}


// Forecast Management APIs
export const forecastAPI = {
    // Retrieve verified sales-data readiness
    getReadiness: () => apiRequest('/forecasts/readiness'),
    // Retrieve all forecasts
    getAll: () => apiRequest('/forecasts/'),

    // Retrieve forecasts for a particular product
    getByProduct: (productId) =>
        apiRequest(`/forecasts/${productId}`),

  // Generate and save forecasts
  generate: (productId, forecastDays) =>
    apiRequest(`/forecasts/generate/${productId}`, {
      method: 'POST',
      body: JSON.stringify({
        forecast_days: forecastDays,
      }),
    }),

      // Generate and save forecasts for all business products
  generateAll: (forecastDays) =>
    apiRequest('/forecasts/generate-all', {
      method: 'POST',
      body: JSON.stringify({
        forecast_days: forecastDays,
      }),
    }),
}


// Reorder Recommendation APIs
export const reorderAPI = {
  getAll: () => apiRequest('/reorder/'),

  getById: (recommendationId) =>
    apiRequest(`/reorder/${recommendationId}`),

  generate: (productId) =>
    apiRequest(`/reorder/generate/${productId}`, {
      method: 'POST',
    }),

  updateStatus: (recommendationId, status) =>
    apiRequest(`/reorder/${recommendationId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({
        recommendation_status: status,
      }),
    }),
}