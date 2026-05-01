import { useState, useEffect } from 'react'
import { Plus, Pencil, Trash2, AlertCircle } from 'lucide-react'
import { transactions, categories as catApi } from '../api'

const fmt = n => '$' + Number(n || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

export default function Transactions() {
  const [rows, setRows] = useState([])
  const [cats, setCats] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [saving, setSaving] = useState(false)
  const [filters, setFilters] = useState({ start_date: '', end_date: '', category_id: '', type: '', search: '' })
  const [modal, setModal] = useState(null)
  const [form, setForm] = useState({ date: '', description: '', amount: '', type: 'expense', category_id: '' })
  const [formError, setFormError] = useState(null)

  const load = () => {
    setLoading(true)
    const p = {}
    Object.entries(filters).forEach(([k, v]) => { if (v) p[k] = v })
    transactions.getAll(p).then(setRows).catch(() => setError('Failed to load')).finally(() => setLoading(false))
  }
  useEffect(() => { catApi.getAll().then(setCats).catch(() => {}); load() }, [])
  useEffect(load, [filters])

  const save = async () => {
    setFormError(null)
    if (!form.date || !form.description.trim() || !form.amount) {
      setFormError('Please fill in date, description, and amount'); return
    }
    if (parseFloat(form.amount) <= 0) { setFormError('Amount must be greater than 0'); return }
    setSaving(true)
    try {
      const data = { ...form, amount: parseFloat(form.amount), category_id: form.category_id ? parseInt(form.category_id) : null }
      if (modal === 'add') await transactions.create(data)
      else await transactions.update(modal, data)
      setModal(null); load()
    } catch (e) {
      setFormError(e.response?.data?.detail || 'Failed to save')
    }
    setSaving(false)
  }

  const del = async id => {
    if (!confirm('Delete this transaction? This cannot be undone.')) return
    try { await transactions.delete(id); load() } catch { setError('Failed to delete') }
  }

  const edit = t => {
    setForm({ date: t.date, description: t.description, amount: t.amount, type: t.type, category_id: t.category_id || '' })
    setFormError(null); setModal(t.id)
  }

  const openAdd = () => {
    setForm({ date: new Date().toISOString().split('T')[0], description: '', amount: '', type: 'expense', category_id: '' })
    setFormError(null); setModal('add')
  }

  const total = rows.reduce((s, r) => s + (r.type === 'income' ? r.amount : -r.amount), 0)

  return (
    <>
      <div className="page-header"><h1>Transactions</h1>
        <button className="btn btn-primary" onClick={openAdd}><Plus size={16} /> Add</button>
      </div>
      {error && <div className="alert alert-error">{error} <button onClick={() => setError(null)} style={{ float: 'right', background: 'none', border: 'none', cursor: 'pointer' }}>✕</button></div>}
      <div className="filter-bar">
        <div className="form-group"><label>From</label><input type="date" value={filters.start_date} onChange={e => setFilters({ ...filters, start_date: e.target.value })} /></div>
        <div className="form-group"><label>To</label><input type="date" value={filters.end_date} onChange={e => setFilters({ ...filters, end_date: e.target.value })} /></div>
        <div className="form-group"><label>Type</label><select value={filters.type} onChange={e => setFilters({ ...filters, type: e.target.value })}><option value="">All</option><option value="income">Income</option><option value="expense">Expense</option></select></div>
        <div className="form-group"><label>Category</label><select value={filters.category_id} onChange={e => setFilters({ ...filters, category_id: e.target.value })}><option value="">All</option>{cats.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></div>
        <div className="form-group"><label>Search</label><input placeholder="Search..." value={filters.search} onChange={e => setFilters({ ...filters, search: e.target.value })} /></div>
      </div>
      <div className="card">
        {loading ? <div className="loading">Loading transactions...</div> : (
          <>
            <table className="data-table">
              <thead><tr><th>Date</th><th>Description</th><th>Category</th><th>Type</th><th style={{ textAlign: 'right' }}>Amount</th><th></th></tr></thead>
              <tbody>
                {rows.length === 0 ? <tr><td colSpan={6} className="empty">No transactions found. {!filters.start_date && 'Try adding one or importing a CSV.'}</td></tr> : rows.map(t => (
                  <tr key={t.id}>
                    <td>{new Date(t.date).toLocaleDateString()}</td>
                    <td>{t.description}</td>
                    <td>{t.category_name || <span style={{ color: '#94a3b8' }}>—</span>}</td>
                    <td><span className={`badge badge-${t.type === 'income' ? 'paid' : 'overdue'}`}>{t.type}</span></td>
                    <td className={t.type === 'income' ? 'amount-income' : 'amount-expense'} style={{ textAlign: 'right' }}>{fmt(t.amount)}</td>
                    <td style={{ whiteSpace: 'nowrap' }}><button className="btn btn-sm" onClick={() => edit(t)} title="Edit"><Pencil size={14} /></button> <button className="btn btn-sm btn-danger" onClick={() => del(t.id)} title="Delete"><Trash2 size={14} /></button></td>
                  </tr>
                ))}
                {rows.length > 0 && (
                  <tr style={{ fontWeight: 700, background: '#f8fafc' }}>
                    <td colSpan={4}>Net Total ({rows.length} transactions)</td>
                    <td className={total >= 0 ? 'amount-income' : 'amount-expense'} style={{ textAlign: 'right' }}>{fmt(Math.abs(total))}</td>
                    <td></td>
                  </tr>
                )}
              </tbody>
            </table>
          </>
        )}
      </div>
      {modal !== null && (
        <div className="modal-overlay" onClick={() => setModal(null)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <h2>{modal === 'add' ? 'Add Transaction' : 'Edit Transaction'}</h2>
            {formError && <div className="alert alert-error" style={{ marginBottom: '1rem' }}><AlertCircle size={16} style={{ verticalAlign: 'middle' }} /> {formError}</div>}
            <div className="form-row">
              <div className="form-group"><label>Date *</label><input type="date" value={form.date} onChange={e => setForm({ ...form, date: e.target.value })} /></div>
              <div className="form-group"><label>Type *</label><select value={form.type} onChange={e => setForm({ ...form, type: e.target.value })}><option value="income">Income</option><option value="expense">Expense</option><option value="transfer">Transfer</option></select></div>
            </div>
            <div className="form-group"><label>Description *</label><input value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} placeholder="e.g., Client payment, Office supplies..." /></div>
            <div className="form-row">
              <div className="form-group"><label>Amount *</label><input type="number" step="0.01" min="0.01" value={form.amount} onChange={e => setForm({ ...form, amount: e.target.value })} placeholder="0.00" /></div>
              <div className="form-group"><label>Category</label><select value={form.category_id} onChange={e => setForm({ ...form, category_id: e.target.value })}><option value="">None</option>{cats.filter(c => c.type === form.type || form.type === 'transfer').map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></div>
            </div>
            <div className="modal-actions">
              <button className="btn" onClick={() => setModal(null)}>Cancel</button>
              <button className="btn btn-primary" onClick={save} disabled={saving}>{saving ? 'Saving...' : 'Save'}</button>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
