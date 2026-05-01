import { useState, useEffect } from 'react'
import { Plus, Trash2, CheckCircle } from 'lucide-react'
import { invoices } from '../api'

const fmt = n => '$' + Number(n || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

export default function Invoices() {
  const [rows, setRows] = useState([])
  const [statusFilter, setStatusFilter] = useState('')
  const [modal, setModal] = useState(false)
  const [form, setForm] = useState({ number: '', customer_name: '', customer_email: '', date: '', due_date: '', tax_rate: 0, notes: '', items: [{ description: '', quantity: 1, unit_price: 0 }] })

  const load = () => invoices.getAll(statusFilter ? { status: statusFilter } : {}).then(setRows).catch(() => {})
  useEffect(load, [statusFilter])

  const addItem = () => setForm({ ...form, items: [...form.items, { description: '', quantity: 1, unit_price: 0 }] })
  const removeItem = i => setForm({ ...form, items: form.items.filter((_, idx) => idx !== i) })
  const updateItem = (i, field, val) => { const items = [...form.items]; items[i] = { ...items[i], [field]: val }; setForm({ ...form, items }) }

  const save = async () => {
    const data = { ...form, tax_rate: parseFloat(form.tax_rate) || 0, items: form.items.map(it => ({ description: it.description, quantity: parseFloat(it.quantity) || 1, unit_price: parseFloat(it.unit_price) || 0 })) }
    await invoices.create(data)
    setModal(false); load()
  }
  const markPaid = async id => { await invoices.markPaid(id); load() }
  const del = async id => { if (confirm('Delete invoice?')) { await invoices.delete(id); load() } }

  return (
    <>
      <div className="page-header"><h1>Invoices</h1>
        <button className="btn btn-primary" onClick={() => { setForm({ number: `INV-${Date.now().toString().slice(-6)}`, customer_name: '', customer_email: '', date: new Date().toISOString().split('T')[0], due_date: '', tax_rate: 0, notes: '', items: [{ description: '', quantity: 1, unit_price: 0 }] }); setModal(true) }}><Plus size={16} /> New Invoice</button>
      </div>
      <div className="filter-bar">
        <div className="form-group"><label>Status</label><select value={statusFilter} onChange={e => setStatusFilter(e.target.value)}><option value="">All</option><option value="draft">Draft</option><option value="sent">Sent</option><option value="paid">Paid</option><option value="overdue">Overdue</option></select></div>
      </div>
      <div className="card">
        <table className="data-table">
          <thead><tr><th>#</th><th>Customer</th><th>Date</th><th>Due</th><th>Status</th><th>Total</th><th></th></tr></thead>
          <tbody>
            {rows.length === 0 ? <tr><td colSpan={7} className="empty">No invoices</td></tr> : rows.map(inv => (
              <tr key={inv.id}>
                <td>{inv.number}</td>
                <td>{inv.customer_name}</td>
                <td>{new Date(inv.date).toLocaleDateString()}</td>
                <td>{inv.due_date ? new Date(inv.due_date).toLocaleDateString() : '—'}</td>
                <td><span className={`badge badge-${inv.status}`}>{inv.status}</span></td>
                <td style={{ fontWeight: 600 }}>{fmt(inv.total)}</td>
                <td>
                  {inv.status !== 'paid' && <button className="btn btn-sm btn-success" onClick={() => markPaid(inv.id)}><CheckCircle size={14} /> Paid</button>}
                  {' '}<button className="btn btn-sm btn-danger" onClick={() => del(inv.id)}><Trash2 size={14} /></button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {modal && (
        <div className="modal-overlay" onClick={() => setModal(false)}>
          <div className="modal" onClick={e => e.stopPropagation()} style={{ maxWidth: 700 }}>
            <h2>New Invoice</h2>
            <div className="form-row">
              <div className="form-group"><label>Invoice #</label><input value={form.number} onChange={e => setForm({ ...form, number: e.target.value })} /></div>
              <div className="form-group"><label>Customer</label><input value={form.customer_name} onChange={e => setForm({ ...form, customer_name: e.target.value })} /></div>
            </div>
            <div className="form-row">
              <div className="form-group"><label>Date</label><input type="date" value={form.date} onChange={e => setForm({ ...form, date: e.target.value })} /></div>
              <div className="form-group"><label>Due Date</label><input type="date" value={form.due_date} onChange={e => setForm({ ...form, due_date: e.target.value })} /></div>
            </div>
            <div className="form-group"><label>Tax Rate (%)</label><input type="number" step="0.01" value={form.tax_rate} onChange={e => setForm({ ...form, tax_rate: e.target.value })} /></div>
            <h3 style={{ margin: '1rem 0 .5rem' }}>Line Items</h3>
            {form.items.map((it, i) => (
              <div key={i} style={{ display: 'grid', gridTemplateColumns: '2fr 1fr 1fr auto', gap: '.5rem', marginBottom: '.5rem' }}>
                <input placeholder="Description" value={it.description} onChange={e => updateItem(i, 'description', e.target.value)} />
                <input type="number" placeholder="Qty" value={it.quantity} onChange={e => updateItem(i, 'quantity', e.target.value)} />
                <input type="number" step="0.01" placeholder="Price" value={it.unit_price} onChange={e => updateItem(i, 'unit_price', e.target.value)} />
                <button className="btn btn-sm btn-danger" onClick={() => removeItem(i)}><Trash2 size={14} /></button>
              </div>
            ))}
            <button className="btn btn-sm" onClick={addItem}><Plus size={14} /> Add Item</button>
            <div className="form-group" style={{ marginTop: '1rem' }}><label>Notes</label><textarea value={form.notes} onChange={e => setForm({ ...form, notes: e.target.value })} rows={2} /></div>
            <div className="modal-actions"><button className="btn" onClick={() => setModal(false)}>Cancel</button><button className="btn btn-primary" onClick={save}>Create Invoice</button></div>
          </div>
        </div>
      )}
    </>
  )
}
