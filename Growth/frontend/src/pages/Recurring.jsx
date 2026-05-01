import { useState, useEffect } from 'react'
import { Plus, Trash2, Play } from 'lucide-react'
import { recurring, categories as catApi } from '../api'

const fmt = n => '$' + Number(n || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

export default function Recurring() {
  const [rows, setRows] = useState([])
  const [cats, setCats] = useState([])
  const [modal, setModal] = useState(false)
  const [msg, setMsg] = useState(null)
  const [form, setForm] = useState({ description: '', amount: '', type: 'expense', category_id: '', frequency: 'monthly', start_date: '' })

  const load = () => recurring.getAll().then(setRows).catch(() => {})
  useEffect(() => { load(); catApi.getAll().then(setCats) }, [])

  const save = async () => {
    try {
      await recurring.create({ ...form, amount: parseFloat(form.amount), category_id: form.category_id ? parseInt(form.category_id) : null })
      setModal(false); load()
    } catch (e) { setMsg({ type: 'error', text: e.response?.data?.detail || 'Failed' }) }
  }
  const del = async id => { await recurring.delete(id); load() }
  const generate = async () => {
    const r = await recurring.generate()
    setMsg({ type: 'success', text: `Generated ${r.generated} transactions` }); load()
  }

  return (
    <>
      <div className="page-header"><h1>Recurring Transactions</h1>
        <div style={{ display: 'flex', gap: '.5rem' }}>
          <button className="btn btn-success" onClick={generate}><Play size={16} /> Generate Due</button>
          <button className="btn btn-primary" onClick={() => { setForm({ description: '', amount: '', type: 'expense', category_id: '', frequency: 'monthly', start_date: new Date().toISOString().split('T')[0] }); setModal(true) }}><Plus size={16} /> Add</button>
        </div>
      </div>
      {msg && <div className={`alert alert-${msg.type}`}>{msg.text} <button onClick={() => setMsg(null)} style={{ float: 'right', background: 'none', border: 'none', cursor: 'pointer' }}>✕</button></div>}
      <div className="card">
        <table className="data-table">
          <thead><tr><th>Description</th><th>Amount</th><th>Type</th><th>Frequency</th><th>Next Due</th><th></th></tr></thead>
          <tbody>
            {rows.length === 0 ? <tr><td colSpan={6} className="empty">No recurring transactions. Add rent, subscriptions, etc.</td></tr> : rows.map(r => (
              <tr key={r.id}>
                <td>{r.description}</td>
                <td className={r.type === 'income' ? 'amount-income' : 'amount-expense'}>{fmt(r.amount)}</td>
                <td><span className={`badge badge-${r.type === 'income' ? 'paid' : 'overdue'}`}>{r.type}</span></td>
                <td>{r.frequency}</td>
                <td>{r.next_due}</td>
                <td><button className="btn btn-sm btn-danger" onClick={() => del(r.id)}><Trash2 size={14} /></button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {modal && (
        <div className="modal-overlay" onClick={() => setModal(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <h2>Add Recurring Transaction</h2>
            <div className="form-group"><label>Description</label><input value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} placeholder="e.g., Office rent, Adobe subscription..." /></div>
            <div className="form-row">
              <div className="form-group"><label>Amount</label><input type="number" step="0.01" value={form.amount} onChange={e => setForm({ ...form, amount: e.target.value })} /></div>
              <div className="form-group"><label>Type</label><select value={form.type} onChange={e => setForm({ ...form, type: e.target.value })}><option value="expense">Expense</option><option value="income">Income</option></select></div>
            </div>
            <div className="form-row">
              <div className="form-group"><label>Frequency</label><select value={form.frequency} onChange={e => setForm({ ...form, frequency: e.target.value })}><option value="weekly">Weekly</option><option value="monthly">Monthly</option><option value="quarterly">Quarterly</option><option value="yearly">Yearly</option></select></div>
              <div className="form-group"><label>Start Date</label><input type="date" value={form.start_date} onChange={e => setForm({ ...form, start_date: e.target.value })} /></div>
            </div>
            <div className="form-group"><label>Category</label><select value={form.category_id} onChange={e => setForm({ ...form, category_id: e.target.value })}><option value="">None</option>{cats.filter(c => c.type === form.type).map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</select></div>
            <div className="modal-actions"><button className="btn" onClick={() => setModal(false)}>Cancel</button><button className="btn btn-primary" onClick={save}>Save</button></div>
          </div>
        </div>
      )}
    </>
  )
}
