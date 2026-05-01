import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export const accounts = {
  getAll: () => api.get('/accounts').then(r => r.data),
  create: d => api.post('/accounts', d).then(r => r.data),
  update: (id, d) => api.put(`/accounts/${id}`, d).then(r => r.data),
  delete: id => api.delete(`/accounts/${id}`),
}

export const categories = {
  getAll: (type) => api.get('/categories', { params: type ? { type } : {} }).then(r => r.data),
  create: d => api.post('/categories', d).then(r => r.data),
  update: (id, d) => api.put(`/categories/${id}`, d).then(r => r.data),
  delete: id => api.delete(`/categories/${id}`),
}

export const transactions = {
  getAll: (params) => api.get('/transactions', { params }).then(r => r.data),
  create: d => api.post('/transactions', d).then(r => r.data),
  update: (id, d) => api.put(`/transactions/${id}`, d).then(r => r.data),
  delete: id => api.delete(`/transactions/${id}`),
  getSummary: (params) => api.get('/transactions/summary', { params }).then(r => r.data),
  getMonthlyTrend: (months) => api.get('/transactions/monthly-trend', { params: { months } }).then(r => r.data),
}

export const expenses = {
  getAll: (params) => api.get('/expenses', { params }).then(r => r.data),
  create: d => api.post('/expenses', d).then(r => r.data),
  update: (id, d) => api.put(`/expenses/${id}`, d).then(r => r.data),
  delete: id => api.delete(`/expenses/${id}`),
  uploadReceipt: (id, file) => { const fd = new FormData(); fd.append('file', file); return api.post(`/expenses/${id}/receipt`, fd).then(r => r.data) },
}

export const invoices = {
  getAll: (params) => api.get('/invoices', { params }).then(r => r.data),
  create: d => api.post('/invoices', d).then(r => r.data),
  update: (id, d) => api.put(`/invoices/${id}`, d).then(r => r.data),
  delete: id => api.delete(`/invoices/${id}`),
  markPaid: id => api.post(`/invoices/${id}/mark-paid`).then(r => r.data),
}

export const reports = {
  profitLoss: (params) => api.get('/reports/profit-loss', { params }).then(r => r.data),
  expenseBreakdown: (params) => api.get('/reports/expense-breakdown', { params }).then(r => r.data),
  incomeTrend: (months) => api.get('/reports/income-trend', { params: { months } }).then(r => r.data),
  cashFlow: (params) => api.get('/reports/cash-flow', { params }).then(r => r.data),
}

export const csvImport = {
  upload: file => { const fd = new FormData(); fd.append('file', file); return api.post('/import/upload', fd).then(r => r.data) },
  process: d => api.post('/import/process', d).then(r => r.data),
  history: () => api.get('/import/history').then(r => r.data),
  undo: id => api.post(`/import/undo/${id}`).then(r => r.data),
}

export const tax = {
  scheduleC: (year) => api.get('/tax/schedule-c', { params: { year } }).then(r => r.data),
  quarterlyEstimate: (year, quarter) => api.get('/tax/quarterly-estimate', { params: { year, quarter } }).then(r => r.data),
  deductions: (year) => api.get('/tax/deductions', { params: { year } }).then(r => r.data),
  summary: (year) => api.get('/tax/summary', { params: { year } }).then(r => r.data),
}

export const drive = {
  status: () => api.get('/drive/status').then(r => r.data),
  authUrl: () => api.get('/drive/auth-url').then(r => r.data),
  callback: code => api.post('/drive/callback', { code }).then(r => r.data),
  files: (folderId) => api.get('/drive/files', { params: { folder_id: folderId } }).then(r => r.data),
  importFile: id => api.post(`/drive/import/${id}`).then(r => r.data),
  backup: () => api.post('/drive/backup').then(r => r.data),
  setupFeed: d => api.post('/drive/feed/setup', d).then(r => r.data),
  listFeeds: () => api.get('/drive/feed/list').then(r => r.data),
  removeFeed: id => api.delete(`/drive/feed/${id}`),
  scanFeed: id => api.post(`/drive/feed/${id}/scan`).then(r => r.data),
  importAllFeed: id => api.post(`/drive/feed/${id}/import-all`).then(r => r.data),
  feedHistory: id => api.get(`/drive/feed/${id}/history`).then(r => r.data),
}

export const growth = {
  revenueGrowth: (year) => api.get('/growth/revenue-growth', { params: { year } }).then(r => r.data),
  margins: (year) => api.get('/growth/margins', { params: { year } }).then(r => r.data),
  breakEven: (year) => api.get('/growth/break-even', { params: { year } }).then(r => r.data),
  runway: () => api.get('/growth/runway').then(r => r.data),
  yoy: (y1, y2) => api.get('/growth/yoy', { params: { year1: y1, year2: y2 } }).then(r => r.data),
}

export const recurring = {
  getAll: () => api.get('/recurring').then(r => r.data),
  create: d => api.post('/recurring', d).then(r => r.data),
  delete: id => api.delete(`/recurring/${id}`),
  generate: () => api.post('/recurring/generate').then(r => r.data),
}
