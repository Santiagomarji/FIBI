import { useState, useEffect } from 'react'
import { Plus, Pencil, Trash2 } from 'lucide-react'
import { categories as catApi, accounts as acctApi } from '../api'

export default function Settings() {
  const [tab, setTab] = useState('categories')
  const [cats, setCats] = useState([])
  const [accts, setAccts] = useState([])
  const [modal, setModal] = useState(null)
  const [catForm, setCatForm] = useState({ name: '', type: 'expense', schedule_c_line: '', keywords: [] })
  const [acctForm, setAcctForm] = useState({ name: '', type: 'expense', schedule_c_line: '', is_active: true })

  const loadCats = () => catApi.getAll().then(setCats)
  const loadAccts = () => acctApi.getAll().then(setAccts)
  useEffect(() => { loadCats(); loadAccts() }, [])

  const saveCat = async () => {
    const data = { ...catForm, keywords: typeof catForm.keywords === 'string' ? catForm.keywords.split(',').map(k => k.trim()).filter(Boolean) : catForm.keywords }
    if (modal === 'add-cat') await catApi.create(data)
    else await catApi.update(modal, data)
    setModal(null); loadCats()
  }
  const delCat = async id => { if (confirm('Delete?')) { await catApi.delete(id); loadCats() } }

  const saveAcct = async () => {
    if (modal === 'add-acct') await acctApi.create(acctForm)
    else await acctApi.update(modal, acctForm)
    setModal(null); loadAccts()
  }
  const delAcct = async id => { if (confirm('Delete?')) { await acctApi.delete(id); loadAccts() } }

  return (
    <>
      <div className="page-header"><h1>Settings</h1></div>
      <div style={{ display: 'flex', gap: '.5rem', marginBottom: '1.5rem' }}>
        <button className={`btn ${tab === 'categories' ? 'btn-primary' : ''}`} onClick={() => setTab('categories')}>Categories</button>
        <button className={`btn ${tab === 'accounts' ? 'btn-primary' : ''}`} onClick={() => setTab('accounts')}>Accounts</button>
      </div>

      {tab === 'categories' && (
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '1rem' }}>
            <h3>Categories ({cats.length})</h3>
            <button className="btn btn-primary btn-sm" onClick={() => { setCatForm({ name: '', type: 'expense', schedule_c_line: '', keywords: [] }); setModal('add-cat') }}><Plus size={14} /> Add</button>
          </div>
          <table className="data-table">
            <thead><tr><th>Name</th><th>Type</th><th>Schedule C Line</th><th>Keywords</th><th></th></tr></thead>
            <tbody>
              {cats.map(c => (
                <tr key={c.id}>
                  <td>{c.name}</td>
                  <td><span className={`badge badge-${c.type === 'income' ? 'paid' : 'overdue'}`}>{c.type}</span></td>
                  <td>{c.schedule_c_line || '—'}</td>
                  <td style={{ fontSize: '.8rem', maxWidth: 200, overflow: 'hidden', textOverflow: 'ellipsis' }}>{(c.keywords || []).join(', ') || '—'}</td>
                  <td>
                    <button className="btn btn-sm" onClick={() => { setCatForm({ name: c.name, type: c.type, schedule_c_line: c.schedule_c_line || '', keywords: c.keywords || [] }); setModal(c.id) }}><Pencil size={14} /></button>
                    {' '}<button className="btn btn-sm btn-danger" onClick={() => delCat(c.id)}><Trash2 size={14} /></button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'accounts' && (
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '1rem' }}>
            <h3>Accounts ({accts.length})</h3>
            <button className="btn btn-primary btn-sm" onClick={() => { setAcctForm({ name: '', type: 'expense', schedule_c_line: '', is_active: true }); setModal('add-acct') }}><Plus size={14} /> Add</button>
          </div>
          <table className="data-table">
            <thead><tr><th>Name</th><th>Type</th><th>Schedule C Line</th><th></th></tr></thead>
            <tbody>
              {accts.map(a => (
                <tr key={a.id}>
                  <td>{a.name}</td>
                  <td><span className="badge badge-sent">{a.type}</span></td>
                  <td>{a.schedule_c_line || '—'}</td>
                  <td>
                    <button className="btn btn-sm" onClick={() => { setAcctForm({ name: a.name, type: a.type, schedule_c_line: a.schedule_c_line || '', is_active: a.is_active }); setModal(a.id) }}><Pencil size={14} /></button>
                    {' '}<button className="btn btn-sm btn-danger" onClick={() => delAcct(a.id)}><Trash2 size={14} /></button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {modal !== null && (modal === 'add-cat' || (modal !== 'add-acct' && tab === 'categories') || typeof modal === 'number' && tab === 'categories') && (
        <div className="modal-overlay" onClick={() => setModal(null)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <h2>{modal === 'add-cat' ? 'Add Category' : 'Edit Category'}</h2>
            <div className="form-group"><label>Name</label><input value={catForm.name} onChange={e => setCatForm({ ...catForm, name: e.target.value })} /></div>
            <div className="form-row">
              <div className="form-group"><label>Type</label><select value={catForm.type} onChange={e => setCatForm({ ...catForm, type: e.target.value })}><option value="income">Income</option><option value="expense">Expense</option></select></div>
              <div className="form-group"><label>Schedule C Line</label><input value={catForm.schedule_c_line} onChange={e => setCatForm({ ...catForm, schedule_c_line: e.target.value })} /></div>
            </div>
            <div className="form-group"><label>Keywords (comma-separated)</label><input value={Array.isArray(catForm.keywords) ? catForm.keywords.join(', ') : catForm.keywords} onChange={e => setCatForm({ ...catForm, keywords: e.target.value })} /></div>
            <div className="modal-actions"><button className="btn" onClick={() => setModal(null)}>Cancel</button><button className="btn btn-primary" onClick={saveCat}>Save</button></div>
          </div>
        </div>
      )}

      {modal !== null && (modal === 'add-acct' || tab === 'accounts') && modal !== 'add-cat' && (
        <div className="modal-overlay" onClick={() => setModal(null)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <h2>{modal === 'add-acct' ? 'Add Account' : 'Edit Account'}</h2>
            <div className="form-group"><label>Name</label><input value={acctForm.name} onChange={e => setAcctForm({ ...acctForm, name: e.target.value })} /></div>
            <div className="form-row">
              <div className="form-group"><label>Type</label><select value={acctForm.type} onChange={e => setAcctForm({ ...acctForm, type: e.target.value })}><option value="asset">Asset</option><option value="liability">Liability</option><option value="equity">Equity</option><option value="revenue">Revenue</option><option value="expense">Expense</option></select></div>
              <div className="form-group"><label>Schedule C Line</label><input value={acctForm.schedule_c_line} onChange={e => setAcctForm({ ...acctForm, schedule_c_line: e.target.value })} /></div>
            </div>
            <div className="modal-actions"><button className="btn" onClick={() => setModal(null)}>Cancel</button><button className="btn btn-primary" onClick={saveAcct}>Save</button></div>
          </div>
        </div>
      )}
    </>
  )
}
