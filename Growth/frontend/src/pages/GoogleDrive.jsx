import { useState, useEffect } from 'react'
import { HardDrive, FolderOpen, FileText, Download, Upload, RefreshCw, Rss, Trash2, Play } from 'lucide-react'
import { drive } from '../api'

export default function GoogleDrive() {
  const [status, setStatus] = useState(null)
  const [authUrl, setAuthUrl] = useState('')
  const [code, setCode] = useState('')
  const [files, setFiles] = useState([])
  const [folder, setFolder] = useState('root')
  const [folderStack, setFolderStack] = useState([{ id: 'root', name: 'My Drive' }])
  const [feeds, setFeeds] = useState([])
  const [scanResult, setScanResult] = useState(null)
  const [msg, setMsg] = useState(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => { drive.status().then(setStatus).catch(() => {}); drive.listFeeds().then(setFeeds).catch(() => {}) }, [])

  const connect = async () => { try { setAuthUrl((await drive.authUrl()).auth_url) } catch (e) { setMsg({ type: 'error', text: e.response?.data?.detail || 'Failed' }) } }
  const submitCode = async () => { try { await drive.callback(code); setMsg({ type: 'success', text: 'Connected!' }); setAuthUrl(''); drive.status().then(setStatus); loadFiles('root') } catch (e) { setMsg({ type: 'error', text: e.response?.data?.detail || 'Auth failed' }) } }
  const loadFiles = async (fid) => { setLoading(true); try { setFiles(await drive.files(fid)); setFolder(fid) } catch { setFiles([]) } setLoading(false) }
  const openFolder = (id, name) => { setFolderStack([...folderStack, { id, name }]); loadFiles(id) }
  const goBack = (i) => { const s = folderStack.slice(0, i + 1); setFolderStack(s); loadFiles(s[s.length - 1].id) }
  const importFile = async (id, name) => { try { await drive.importFile(id); setMsg({ type: 'success', text: `Imported ${name}` }) } catch (e) { setMsg({ type: 'error', text: e.response?.data?.detail || 'Failed' }) } }
  const backup = async () => { setLoading(true); try { const r = await drive.backup(); setMsg({ type: 'success', text: `Backup: ${r.name}` }) } catch (e) { setMsg({ type: 'error', text: 'Backup failed' }) } setLoading(false) }

  // Feed functions
  const setupFeed = async (folderId, folderName) => {
    try { await drive.setupFeed({ folder_id: folderId, folder_name: folderName, auto_import: false, default_type: 'expense' }); setMsg({ type: 'success', text: `Feed set up for ${folderName}` }); setFeeds(await drive.listFeeds()) } catch (e) { setMsg({ type: 'error', text: 'Failed to set up feed' }) }
  }
  const scanFeed = async (feedId) => { try { const r = await drive.scanFeed(feedId); setScanResult(r); setMsg({ type: 'success', text: `Found ${r.new_files} new files` }) } catch (e) { setMsg({ type: 'error', text: e.response?.data?.detail || 'Scan failed' }) } }
  const importAllFeed = async (feedId) => { setLoading(true); try { const r = await drive.importAllFeed(feedId); setMsg({ type: 'success', text: `Imported ${r.processed} files` }); setScanResult(null) } catch (e) { setMsg({ type: 'error', text: 'Import failed' }) } setLoading(false) }
  const removeFeed = async (feedId) => { await drive.removeFeed(feedId); setFeeds(await drive.listFeeds()) }

  useEffect(() => { if (status?.connected) loadFiles('root') }, [status])

  return (
    <>
      <div className="page-header"><h1>Google Drive</h1></div>
      {msg && <div className={`alert alert-${msg.type}`}>{msg.text} <button onClick={() => setMsg(null)} style={{ float: 'right', background: 'none', border: 'none', cursor: 'pointer' }}>✕</button></div>}

      <div className="card">
        <h3><HardDrive size={18} style={{ verticalAlign: 'middle' }} /> Connection</h3>
        {!status ? <p>Checking...</p> : status.connected ? (
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginTop: '.5rem' }}>
            <span className="badge badge-paid">Connected</span>
            <button className="btn btn-primary" onClick={backup} disabled={loading}><Upload size={16} /> Backup DB</button>
          </div>
        ) : (
          <div style={{ marginTop: '.5rem' }}>
            <p style={{ color: '#64748b', marginBottom: '1rem' }}>{!status.credentials_file_exists ? 'Place google_credentials.json in data/ first.' : 'Not connected.'}</p>
            {!authUrl ? <button className="btn btn-primary" onClick={connect} disabled={!status.credentials_file_exists}>Connect</button> : (
              <div>
                <p>1. Open and authorize:</p>
                <input value={authUrl} readOnly style={{ width: '100%', padding: '.5rem', marginBottom: '.5rem', fontSize: '.8rem' }} onClick={e => { e.target.select(); navigator.clipboard?.writeText(authUrl) }} />
                <p>2. Paste code:</p>
                <div style={{ display: 'flex', gap: '.5rem' }}><input value={code} onChange={e => setCode(e.target.value)} placeholder="Code" style={{ flex: 1, padding: '.5rem' }} /><button className="btn btn-primary" onClick={submitCode} disabled={!code}>Submit</button></div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* === DRIVE FEED === */}
      <div className="card">
        <h3><Rss size={18} style={{ verticalAlign: 'middle' }} /> Drive Feed — Auto-Import from Folders</h3>
        <p style={{ color: '#64748b', marginBottom: '1rem', fontSize: '.85rem' }}>Watch a Google Drive folder. Scan for new CSV/Excel files and import them into your finance data.</p>
        {feeds.length === 0 ? <p className="empty">No feeds configured. Browse to a folder below and click "Watch this folder".</p> : (
          <table className="data-table">
            <thead><tr><th>Folder</th><th>Type</th><th></th></tr></thead>
            <tbody>{feeds.map(f => (
              <tr key={f.id}>
                <td><FolderOpen size={14} style={{ verticalAlign: 'middle' }} /> {f.folder_name || f.folder_id}</td>
                <td><span className="badge badge-sent">{f.default_type}</span></td>
                <td style={{ whiteSpace: 'nowrap' }}>
                  <button className="btn btn-sm btn-primary" onClick={() => scanFeed(f.id)}><RefreshCw size={14} /> Scan</button>{' '}
                  <button className="btn btn-sm btn-success" onClick={() => importAllFeed(f.id)} disabled={loading}><Play size={14} /> Import All</button>{' '}
                  <button className="btn btn-sm btn-danger" onClick={() => removeFeed(f.id)}><Trash2 size={14} /></button>
                </td>
              </tr>
            ))}</tbody>
          </table>
        )}
        {scanResult && scanResult.new_files > 0 && (
          <div style={{ marginTop: '1rem', padding: '1rem', background: '#f0fdf4', borderRadius: 8 }}>
            <strong>{scanResult.new_files} new files found:</strong>
            <ul style={{ margin: '.5rem 0', paddingLeft: '1.5rem' }}>{scanResult.files.map(f => <li key={f.id}>{f.name}</li>)}</ul>
          </div>
        )}
      </div>

      {/* === FILE BROWSER === */}
      {status?.connected && (
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h3>Browse Files</h3>
            <div style={{ display: 'flex', gap: '.5rem' }}>
              <button className="btn btn-sm" onClick={() => loadFiles(folder)}><RefreshCw size={14} /></button>
              <button className="btn btn-sm btn-primary" onClick={() => setupFeed(folder, folderStack[folderStack.length - 1].name)}><Rss size={14} /> Watch this folder</button>
            </div>
          </div>
          <div style={{ display: 'flex', gap: '.25rem', margin: '.5rem 0', flexWrap: 'wrap' }}>
            {folderStack.map((f, i) => <span key={i}>{i > 0 && ' / '}<button className="btn btn-sm" onClick={() => goBack(i)}>{f.name}</button></span>)}
          </div>
          {loading ? <div className="loading">Loading...</div> : files.length === 0 ? <p className="empty">No files</p> : (
            <table className="data-table">
              <thead><tr><th>Name</th><th>Modified</th><th></th></tr></thead>
              <tbody>{files.map(f => (
                <tr key={f.id}>
                  <td style={{ display: 'flex', alignItems: 'center', gap: '.5rem' }}>
                    {f.type === 'application/vnd.google-apps.folder' ? <FolderOpen size={16} /> : <FileText size={16} />}
                    {f.type === 'application/vnd.google-apps.folder' ? <button className="btn btn-sm" onClick={() => openFolder(f.id, f.name)}>{f.name}</button> : f.name}
                  </td>
                  <td>{f.modified ? new Date(f.modified).toLocaleDateString() : '—'}</td>
                  <td>{f.type !== 'application/vnd.google-apps.folder' && <button className="btn btn-sm btn-primary" onClick={() => importFile(f.id, f.name)}><Download size={14} /> Import</button>}</td>
                </tr>
              ))}</tbody>
            </table>
          )}
        </div>
      )}
    </>
  )
}
