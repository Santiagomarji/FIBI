import { useState, useEffect } from 'react'
import { CheckCircle, AlertTriangle, Info, Calendar } from 'lucide-react'
import { tax } from '../api'

const fmt = n => '$' + Number(n || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const DUE = { 1: 'April 15', 2: 'June 15', 3: 'September 15', 4: 'January 15 (next year)' }

export default function TaxCenter() {
  const [year, setYear] = useState(new Date().getFullYear())
  const [summary, setSummary] = useState(null)
  const [quarters, setQuarters] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    setLoading(true); setError(null)
    Promise.all([
      tax.summary(year),
      ...([1, 2, 3, 4].map(q => tax.quarterlyEstimate(year, q)))
    ]).then(([s, ...qs]) => { setSummary(s); setQuarters(qs) })
      .catch(() => setError('Failed to load tax data'))
      .finally(() => setLoading(false))
  }, [year])

  if (loading) return <div className="loading">Calculating taxes...</div>
  if (error) return <div className="alert alert-error">{error}</div>
  if (!summary) return <div className="empty">No data</div>

  const currentQ = Math.ceil((new Date().getMonth() + 1) / 3)

  return (
    <>
      <div className="page-header"><h1>Tax Center</h1>
        <select value={year} onChange={e => setYear(parseInt(e.target.value))} style={{ padding: '.5rem 1rem', borderRadius: 8, border: '1px solid #e2e8f0', fontSize: '.9rem' }}>
          {[2024, 2025, 2026, 2027].map(y => <option key={y} value={y}>{y}</option>)}
        </select>
      </div>

      {summary.gross_income === 0 && (
        <div className="alert alert-warning"><Info size={16} style={{ verticalAlign: 'middle' }} /> No income recorded for {year}. Add transactions to see tax estimates.</div>
      )}

      <div className="stat-grid">
        <div className="tax-card"><div className="label">Gross Income</div><div className="value">{fmt(summary.gross_income)}</div></div>
        <div className="tax-card"><div className="label">Total Deductions</div><div className="value">{fmt(summary.total_expenses)}</div></div>
        <div className="tax-card"><div className="label">Net Profit</div><div className="value">{fmt(summary.net_profit)}</div></div>
        <div className="tax-card"><div className="label">Effective Tax Rate</div><div className="value">{summary.effective_rate}%</div></div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3>Tax Breakdown</h3>
          <table className="data-table">
            <tbody>
              <tr><td>Self-Employment Tax (15.3%)</td><td style={{ fontWeight: 600, textAlign: 'right' }}>{fmt(summary.se_tax)}</td></tr>
              <tr><td>Estimated Income Tax</td><td style={{ fontWeight: 600, textAlign: 'right' }}>{fmt(summary.income_tax)}</td></tr>
              <tr><td style={{ color: '#10b981' }}>QBI Deduction (20%)</td><td style={{ fontWeight: 600, textAlign: 'right', color: '#10b981' }}>-{fmt(summary.qbi_deduction)}</td></tr>
              <tr style={{ background: '#f8fafc' }}><td style={{ fontWeight: 700, fontSize: '1.05rem' }}>Total Estimated Tax</td><td style={{ fontWeight: 700, fontSize: '1.05rem', textAlign: 'right' }}>{fmt(summary.total_tax)}</td></tr>
              <tr><td style={{ color: '#64748b' }}>Take-home (after tax)</td><td style={{ textAlign: 'right', color: '#64748b' }}>{fmt(summary.net_profit - summary.total_tax)}</td></tr>
            </tbody>
          </table>
        </div>

        <div className="card">
          <h3><Calendar size={18} style={{ verticalAlign: 'middle' }} /> Quarterly Estimated Payments</h3>
          <table className="data-table">
            <thead><tr><th>Quarter</th><th>Due Date</th><th style={{ textAlign: 'right' }}>Amount</th><th></th></tr></thead>
            <tbody>
              {quarters.map((q, i) => (
                <tr key={i} style={q.quarter === currentQ && year === new Date().getFullYear() ? { background: '#eff6ff' } : {}}>
                  <td style={{ fontWeight: q.quarter === currentQ ? 700 : 400 }}>Q{q.quarter}</td>
                  <td>{DUE[q.quarter]}</td>
                  <td style={{ fontWeight: 600, textAlign: 'right' }}>{fmt(q.quarterly_payment)}</td>
                  <td>{q.quarter === currentQ && year === new Date().getFullYear() && <span className="badge badge-sent">Current</span>}</td>
                </tr>
              ))}
              <tr style={{ fontWeight: 700, background: '#f8fafc' }}>
                <td colSpan={2}>Annual Total</td>
                <td style={{ textAlign: 'right' }}>{fmt(summary.total_tax)}</td>
                <td></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      {summary.schedule_c && (
        <div className="card">
          <h3>Schedule C Breakdown</h3>
          <p style={{ color: '#64748b', marginBottom: '1rem', fontSize: '.85rem' }}>These amounts map directly to IRS Schedule C (Form 1040) line items.</p>
          <div className="grid-2">
            <div>
              <h4 style={{ marginBottom: '.5rem', color: '#10b981' }}>Income</h4>
              <table className="data-table">
                <thead><tr><th>Line</th><th>Category</th><th style={{ textAlign: 'right' }}>Amount</th></tr></thead>
                <tbody>
                  {summary.schedule_c.income_lines.length === 0 ? <tr><td colSpan={3} className="empty">No income</td></tr> :
                    summary.schedule_c.income_lines.map((l, i) => <tr key={i}><td>Line {l.line}</td><td>{l.category}</td><td className="amount-income" style={{ textAlign: 'right' }}>{fmt(l.amount)}</td></tr>)}
                  {summary.schedule_c.income_lines.length > 0 && <tr style={{ fontWeight: 700 }}><td colSpan={2}>Total</td><td style={{ textAlign: 'right' }}>{fmt(summary.schedule_c.gross_income)}</td></tr>}
                </tbody>
              </table>
            </div>
            <div>
              <h4 style={{ marginBottom: '.5rem', color: '#ef4444' }}>Expenses</h4>
              <table className="data-table">
                <thead><tr><th>Line</th><th>Category</th><th style={{ textAlign: 'right' }}>Amount</th></tr></thead>
                <tbody>
                  {summary.schedule_c.expense_lines.length === 0 ? <tr><td colSpan={3} className="empty">No expenses</td></tr> :
                    summary.schedule_c.expense_lines.map((l, i) => <tr key={i}><td>Line {l.line}</td><td>{l.category}</td><td className="amount-expense" style={{ textAlign: 'right' }}>{fmt(l.amount)}</td></tr>)}
                  {summary.schedule_c.expense_lines.length > 0 && <tr style={{ fontWeight: 700 }}><td colSpan={2}>Total</td><td style={{ textAlign: 'right' }}>{fmt(summary.schedule_c.total_expenses)}</td></tr>}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {summary.deductions && (
        <div className="card">
          <h3>Deduction Finder</h3>
          <p style={{ color: '#64748b', marginBottom: '1rem' }}>
            <span style={{ color: '#10b981', fontWeight: 600 }}>{summary.deductions_found} found</span> · <span style={{ color: '#f59e0b', fontWeight: 600 }}>{summary.deductions_missing} potentially missing</span>
            {summary.deductions_missing > 0 && ' — you may be leaving money on the table!'}
          </p>
          {summary.deductions.deductions.map((d, i) => (
            <div key={i} className="deduction-item">
              <div style={{ display: 'flex', alignItems: 'center', gap: '.75rem' }}>
                {d.found ? <CheckCircle size={20} className="deduction-found" /> : <AlertTriangle size={20} className="deduction-missing" />}
                <div>
                  <div style={{ fontWeight: 500 }}>{d.name}</div>
                  <div style={{ fontSize: '.8rem', color: '#64748b' }}>{d.tip}</div>
                </div>
              </div>
              <div style={{ fontWeight: 600, textAlign: 'right', minWidth: 80 }}>{d.found ? fmt(d.amount) : <span style={{ color: '#f59e0b' }}>Missing</span>}</div>
            </div>
          ))}
        </div>
      )}
    </>
  )
}
