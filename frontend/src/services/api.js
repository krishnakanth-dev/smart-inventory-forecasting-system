const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:5000/api'

// Automatically refresh expired access tokens
let refreshPromise = null

async function refreshAccessToken() {
  if (!refreshPromise) {
    refreshPromise = (async () => {
      const refreshToken = localStorage.getItem('refresh_token')

      if (!refreshToken) {
        throw new Error('Session expired. Please log in again.')
      }

      const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${refreshToken}`,
          'Content-Type': 'application/json',
        },
      })

      const data = await response.json().catch(() => ({}))

      if (
        !response.ok ||
        !data.access_token ||
        !data.refresh_token
      ) {
        throw new Error(
          data.message || 'Session expired. Please log in again.'
        )
      }

      // Save both rotated tokens
      localStorage.setItem('access_token', data.access_token)
      localStorage.setItem('refresh_token', data.refresh_token)

      return data.access_token
    })().finally(() => {
      refreshPromise = null
    })
  }

  return refreshPromise
}


// Common authenticated request function
async function authenticatedFetch(endpoint, options = {}) {
  const headers = {
    ...options.headers,
  }

  const token = localStorage.getItem('access_token')

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  let response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  })

  // Attempt refresh when an authenticated request returns 401
  if (
    response.status === 401 &&
    token &&
    ![
    '/auth/login',
    '/auth/register',
    '/auth/refresh',
    '/auth/forgot-password',
    '/auth/reset-password',
    '/auth/logout',
].includes(endpoint)
  ) {
    try {
      const newToken = await refreshAccessToken()

      headers.Authorization = `Bearer ${newToken}`

      response = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...options,
        headers,
      })

      if (response.status === 401) {
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        window.dispatchEvent(new Event('auth:session-expired'))
      }
    } catch (error) {
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      window.dispatchEvent(new Event('auth:session-expired'))

      throw error
    }
  }

  return response
}


// Common function for communicating with Flask APIs
async function apiRequest(endpoint, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...options.headers,
  }

  const response = await authenticatedFetch(endpoint, {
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
  const response = await authenticatedFetch(endpoint, {
    method: 'POST',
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
  const response = await authenticatedFetch(endpoint, {
    method: 'GET',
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
  logout: async (accessToken, refreshToken) => {
    const response = await fetch(`${API_BASE_URL}/auth/logout`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${refreshToken}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        access_token: accessToken,
      }),
    })

    const data = await response.json().catch(() => ({}))

    if (!response.ok) {
      throw new Error(data.message || 'Unable to log out.')
    }

    return data
  },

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