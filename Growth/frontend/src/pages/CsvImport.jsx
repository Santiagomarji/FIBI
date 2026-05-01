import { useState, useEffect, useRef } from 'react'
import { Upload, RotateCcw, CheckCircle, AlertTriangle } from 'lucide-react'
import { csvImport, categories as catApi } from '../api'

export default function CsvImport() {
  const [step, setStep] = useState(0)
  const [cats, setCats] = useState([])
  const [uploadResult, setUploadResult] = useState(null)
  const [mapping, setMapping] = useState({})
  const [processResult, setProcessResult] = useState(null)
  const [history, setHistory] = useState([])
  const [msg, setMsg] = useState(null)
  const fileRef = useRef()

  useEffect(() => { catApi.getAll().then(setCats); csvImport.history().then(setHistory).catch(() => {}) }, [])

  const onUpload = async file => {
    setMsg(null)
    try {
      const res = await csvImport.upload(file)
      setUploadResult(res)
      setMapping(res.suggested_mapping)
      setStep(1)
    } catch { setMsg({ type: 'error', text: 'Failed to parse file' }) }
  }

  const onDrop = e => { e.preventDefault(); e.currentTarget.classList.remove('dragover'); if (e.dataTransfer.files[0]) onUpload(e.dataTransfer.files[0]) }

  const doProcess = async () => {
    try {
      const res = await csvImport.process({ filename: uploadResult.filename, mapping, rows: uploadResult.rows, overrides: {} })
      setProcessResult(res); setStep(3)
      csvImport.history().then(setHistory)
    } catch { setMsg({ type: 'error', text: 'Import failed' }) }
  }

  const undo = async id => {
    await csvImport.undo(id)
    csvImport.history().then(setHistory)
    setMsg({ type: 'success', text: 'Import undone' })
  }

  return (
    <>
      <div className="page-header"><h1>CSV Import</h1></div>
      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}
      <div className="steps">
        <div className={`step ${step === 0 ? 'active' : step > 0 ? 'done' : ''}`}>1. Upload</div>
        <div className={`step ${step === 1 ? 'active' : step > 1 ? 'done' : ''}`}>2. Map Columns</div>
        <div className={`step ${step === 2 ? 'active' : step > 2 ? 'done' : ''}`}>3. Preview</div>
        <div className={`step ${step === 3 ? 'active' : ''}`}>4. Done</div>
      </div>

      {step === 0 && (
        <div className="card">
          <div className="upload-zone" onDrop={onDrop} onDragOver={e => { e.preventDefault(); e.currentTarget.classList.add('dragover') }} onDragLeave={e => e.currentTarget.classList.remove('dragover')} onClick={() => fileRef.current.click()}>
            <Upload size={48} color="#94a3b8" />
            <p>Drag & drop a CSV or Excel file, or click to browse</p>
            <p style={{ fontSize: '.8rem' }}>Supports: CSV, TSV, XLSX</p>
            <input ref={fileRef} type="file" hidden accept=".csv,.tsv,.xlsx,.xls" onChange={e => e.target.files[0] && onUpload(e.target.files[0])} />
          </div>
        </div>
      )}

      {step === 1 && uploadResult && (
        <div className="card">
          <h3>Detected: {uploadResult.file_type} — {uploadResult.row_count} rows</h3>
          <p style={{ margin: '.5rem 0 1rem', color: '#64748b' }}>Map your CSV columns to the right fields:</p>
          <div className="form-row">
            <div className="form-group"><label>Date Column</label><select value={mapping.date_col} onChange={e => setMapping({ ...mapping, date_col: parseInt(e.target.value) })}>{uploadResult.headers.map((h, i) => <option key={i} value={i}>{h}</option>)}</select></div>
            <div className="form-group"><label>Description Column</label><select value={mapping.description_col} onChange={e => setMapping({ ...mapping, description_col: parseInt(e.target.value) })}>{uploadResult.headers.map((h, i) => <option key={i} value={i}>{h}</option>)}</select></div>
          </div>
          <div className="form-row">
            <div className="form-group"><label>Amount Column</label><select value={mapping.amount_col ?? ''} onChange={e => setMapping({ ...mapping, amount_col: e.target.value !== '' ? parseInt(e.target.value) : null })}><option value="">None</option>{uploadResult.headers.map((h, i) => <option key={i} value={i}>{h}</option>)}</select></div>
            <div className="form-group"><label>Default Type</label><select value={mapping.type_default || 'expense'} onChange={e => setMapping({ ...mapping, type_default: e.target.value })}><option value="expense">Expense</option><option value="income">Income</option></select></div>
          </div>
          <div className="modal-actions"><button className="btn" onClick={() => setStep(0)}>Back</button><button className="btn btn-primary" onClick={() => setStep(2)}>Preview →</button></div>
        </div>
      )}

      {step === 2 && uploadResult && (
        <div className="card">
          <h3>Preview — First {Math.min(uploadResult.preview.length, 20)} rows</h3>
          <table className="data-table" style={{ marginTop: '1rem' }}>
            <thead><tr><th>#</th><th>Date</th><th>Description</th><th>Amount</th><th>Category</th></tr></thead>
            <tbody>
              {uploadResult.preview.slice(0, 20).map(p => (
                <tr key={p.index}>
                  <td>{p.index + 1}</td>
                  <td>{p.row[mapping.date_col] || '—'}</td>
                  <td>{p.row[mapping.description_col] || '—'}</td>
                  <td>{mapping.amount_col !== null ? p.row[mapping.amount_col] : '—'}</td>
                  <td>{p.suggested_category_name ? <span className="badge badge-paid">{p.suggested_category_name}</span> : <span className="badge badge-draft">Uncategorized</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="modal-actions"><button className="btn" onClick={() => setStep(1)}>Back</button><button className="btn btn-primary" onClick={doProcess}>Import {uploadResult.row_count} rows</button></div>
        </div>
      )}

      {step === 3 && processResult && (
        <div className="card" style={{ textAlign: 'center', padding: '3rem' }}>
          <CheckCircle size={64} color="#10b981" />
          <h2 style={{ marginTop: '1rem' }}>Import Complete!</h2>
          <p style={{ color: '#64748b', margin: '1rem 0' }}>{processResult.imported} imported · {processResult.duplicates} duplicates skipped · {processResult.skipped} rows skipped</p>
          <button className="btn btn-primary" onClick={() => { setStep(0); setUploadResult(null); setProcessResult(null) }}>Import Another</button>
        </div>
      )}

      <div className="card" style={{ marginTop: '2rem' }}>
        <h3>Import History</h3>
        {history.length === 0 ? <p className="empty">No imports yet</p> : (
          <table className="data-table">
            <thead><tr><th>File</th><th>Type</th><th>Rows</th><th>Date</th><th>Status</th><th></th></tr></thead>
            <tbody>
              {history.map(h => (
                <tr key={h.id}>
                  <td>{h.filename}</td><td>{h.file_type}</td><td>{h.row_count}</td>
                  <td>{h.imported_at ? new Date(h.imported_at).toLocaleString() : '—'}</td>
                  <td><span className={`badge badge-${h.status === 'completed' ? 'paid' : h.status === 'undone' ? 'draft' : 'sent'}`}>{h.status}</span></td>
                  <td>{h.status === 'completed' && <button className="btn btn-sm" onClick={() => undo(h.id)}><RotateCcw size={14} /> Undo</button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  )
}
