import { useState, useEffect } from 'react'
import { Plus, Pencil, Trash2, Paperclip } from 'lucide-react'
import { expenses, categories as catApi } from '../api'

const fmt = n => '$' + Number(n || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

export default function Expenses() {
  const [rows, setRows] = useState([])
  const [cats, setCats] = useState([])
  const [filters, setFilters] = useState({ start_date: '', end_date: '', category_id: '', vendor: '' })
  const [modal, setModal] = useState(null)
  const [form, setForm] = useState({ date: '', vendor: '', description: '', amount: '', category_id: '', is_deductible: true })

  const load = () => {
    const p = {}; Object.entries(filters).forEach(([k, v]) => { if (v) p[k] = v })
    expenses.getAll(p).then(setRows).catch(() => {})
  }
  useEffect(() => { catApi.getAll('expense').then(setCats); load() }, [])
  useEffect(load, [filters])

  const save = async () => {
    const data = { ...form, amount: parseFloat(form.amount), category_id: form.category_id ? parseInt(form.category_id) : null }
    if (modal === 'add') await expenses.create(data)
    else await expenses.update(modal, data)
    setModal(null); load()
  }
  const del = async id => { if (confirm('Delete?')) { await expenses.delete(id); load() } }
  const receipt = async (id, file) => { await expenses.uploadReceipt(id, file); load() }
  const total = rows.reduce((s, r) => s + r.amount, 0)

  return (
    <>
      <div className="page-header"><h1>Expenses</h1>
        <button className="btn btn-primary" onClick={() => { setForm({ date: new Date().toISOString().split('T')[0], vendor: '', description: '', amount: '', category_id: '', is_deductible: true }); setModal('add') }}><Plus size={16} /> Add</button>
      </div>
      <div className="filter-bar">
        <div className="form-group"><label>From</label><input type="date" value={filters.start_date} onChange={e => setFilters({ ...filters, start_date: e.target.value })} /></div>
        <div className="form-group"><label>To</label><input type="date" value={filters.end_date} onChange={e => setFilters({ ...filters, end_date: e.target.value })} /></div>
        <div className="form-group"><label>Category</label><select value={filters.category_id} onChange={e => setFilters({ ...filters, category_id: e.target.value })}><option value="">All</option>{cats.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></div>
        <div className="form-group"><label>Vendor</label><input placeholder="Search vendor..." value={filters.vendor} onChange={e => setFilters({ ...filters, vendor: e.target.value })} /></div>
      </div>
      <div className="card">
        <table className="data-table">
          <thead><tr><th>Date</th><th>Vendor</th><th>Description</th><th>Category</th><th>Deductible</th><th>Amount</th><th></th></tr></thead>
          <tbody>
            {rows.length === 0 ? <tr><td colSpan={7} className="empty">No expenses</td></tr> : rows.map(e => (
              <tr key={e.id}>
                <td>{new Date(e.date).toLocaleDateString()}</td>
                <td>{e.vendor || '—'}</td>
                <td>{e.description}</td>
                <td>{e.category_name || '—'}</td>
                <td>{e.is_deductible ? '✓' : '—'}</td>
                <td className="amount-expense">{fmt(e.amount)}</td>
                <td>
                  <label className="btn btn-sm" style={{ cursor: 'pointer' }}><Paperclip size={14} /><input type="file" hidden onChange={ev => ev.target.files[0] && receipt(e.id, ev.target.files[0])} /></label>
                  {' '}<button className="btn btn-sm" onClick={() => { setForm({ date: e.date, vendor: e.vendor || '', description: e.description, amount: e.amount, category_id: e.category_id || '', is_deductible: e.is_deductible }); setModal(e.id) }}><Pencil size={14} /></button>
                  {' '}<button className="btn btn-sm btn-danger" onClick={() => del(e.id)}><Trash2 size={14} /></button>
                </td>
              </tr>
            ))}
            {rows.length > 0 && <tr><td colSpan={5} style={{ fontWeight: 700 }}>Total</td><td className="amount-expense" style={{ fontWeight: 700 }}>{fmt(total)}</td><td></td></tr>}
          </tbody>
        </table>
      </div>
      {modal !== null && (
        <div className="modal-overlay" onClick={() => setModal(null)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <h2>{modal === 'add' ? 'Add Expense' : 'Edit Expense'}</h2>
            <div className="form-row">
              <div className="form-group"><label>Date</label><input type="date" value={form.date} onChange={e => setForm({ ...form, date: e.target.value })} /></div>
              <div className="form-group"><label>Vendor</label><input value={form.vendor} onChange={e => setForm({ ...form, vendor: e.target.value })} /></div>
            </div>
            <div className="form-group"><label>Description</label><input value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} /></div>
            <div className="form-row">
              <div className="form-group"><label>Amount</label><input type="number" step="0.01" value={form.amount} onChange={e => setForm({ ...form, amount: e.target.value })} /></div>
              <div className="form-group"><label>Category</label><select value={form.category_id} onChange={e => setForm({ ...form, category_id: e.target.value })}><option value="">None</option>{cats.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></div>
            </div>
            <div className="form-group"><label><input type="checkbox" checked={form.is_deductible} onChange={e => setForm({ ...form, is_deductible: e.target.checked })} /> Tax Deductible</label></div>
            <div className="modal-actions"><button className="btn" onClick={() => setModal(null)}>Cancel</button><button className="btn btn-primary" onClick={save}>Save</button></div>
          </div>
        </div>
      )}
    </>
  )
}
