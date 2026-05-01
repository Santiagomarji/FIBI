import { useState, useEffect } from 'react'
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import { TrendingUp, DollarSign, Target, Clock } from 'lucide-react'
import { growth } from '../api'

const fmt = n => '$' + Number(n || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const MONTHS = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

export default function GrowthDashboard() {
  const [year, setYear] = useState(new Date().getFullYear())
  const [rev, setRev] = useState(null)
  const [mar, setMar] = useState(null)
  const [be, setBe] = useState(null)
  const [run, setRun] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    Promise.all([growth.revenueGrowth(year), growth.margins(year), growth.breakEven(year), growth.runway()])
      .then(([r, m, b, rn]) => { setRev(r); setMar(m); setBe(b); setRun(rn) })
      .finally(() => setLoading(false))
  }, [year])

  if (loading) return <div className="loading">Loading growth data...</div>

  return (
    <>
      <div className="page-header"><h1>Growth Analytics</h1>
        <select value={year} onChange={e => setYear(parseInt(e.target.value))} style={{ padding: '.5rem', borderRadius: 8, border: '1px solid #e2e8f0' }}>
          {[2024, 2025, 2026, 2027].map(y => <option key={y}>{y}</option>)}
        </select>
      </div>

      <div className="stat-grid">
        <div className="stat-card"><div style={{ display: 'flex', justifyContent: 'space-between' }}><div><div className="label">YTD Revenue</div><div className="value green">{fmt(rev?.ytd_income)}</div></div><TrendingUp size={24} color="#10b981" /></div></div>
        <div className="stat-card"><div style={{ display: 'flex', justifyContent: 'space-between' }}><div><div className="label">YTD Profit</div><div className="value blue">{fmt(rev?.ytd_profit)}</div></div><DollarSign size={24} color="#3b82f6" /></div></div>
        <div className="stat-card"><div style={{ display: 'flex', justifyContent: 'space-between' }}><div><div className="label">Gross Margin</div><div className="value purple">{mar?.gross_margin || 0}%</div></div><Target size={24} color="#8b5cf6" /></div></div>
        <div className="stat-card"><div style={{ display: 'flex', justifyContent: 'space-between' }}><div><div className="label">Cash Runway</div><div className="value">{run?.runway_months ? `${run.runway_months} mo` : '∞'}</div></div><Clock size={24} color="#f59e0b" /></div></div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3>Monthly Revenue & Growth</h3>
          {rev?.months?.length ? (
            <div className="chart-container">
              <ResponsiveContainer>
                <BarChart data={rev.months.map(m => ({ ...m, name: MONTHS[m.month] }))}>
                  <CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="name" /><YAxis /><Tooltip formatter={v => typeof v === 'number' && v > 100 ? fmt(v) : `${v}%`} /><Legend />
                  <Bar dataKey="income" fill="#10b981" name="Income" /><Bar dataKey="expenses" fill="#ef4444" name="Expenses" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : <p className="empty">No data for {year}</p>}
        </div>
        <div className="card">
          <h3>Profit Margin Trend</h3>
          {mar?.months?.length ? (
            <div className="chart-container">
              <ResponsiveContainer>
                <LineChart data={mar.months.map(m => ({ ...m, name: MONTHS[m.month] }))}>
                  <CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="name" /><YAxis unit="%" /><Tooltip formatter={v => `${v}%`} />
                  <Line type="monotone" dataKey="margin" stroke="#8b5cf6" strokeWidth={2} name="Margin %" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : <p className="empty">No data</p>}
        </div>
      </div>

      <div className="card">
        <h3>Break-Even Analysis</h3>
        {be?.cumulative?.length ? (
          <>
            {be.break_even_month && <p style={{ color: '#10b981', fontWeight: 600, marginBottom: '1rem' }}>Break-even reached in {MONTHS[be.break_even_month]}</p>}
            <div className="chart-container">
              <ResponsiveContainer>
                <LineChart data={be.cumulative.map(c => ({ ...c, name: MONTHS[c.month] }))}>
                  <CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="name" /><YAxis /><Tooltip formatter={v => fmt(v)} />
                  <Line type="monotone" dataKey="cumulative_profit" stroke="#3b82f6" strokeWidth={2} name="Cumulative Profit" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </>
        ) : <p className="empty">No data</p>}
      </div>

      {run && (
        <div className="card">
          <h3>Cash Position</h3>
          <div className="stat-grid">
            <div className="stat-card"><div className="label">Cash Balance</div><div className={`value ${run.cash_balance >= 0 ? 'green' : 'red'}`}>{fmt(run.cash_balance)}</div></div>
            <div className="stat-card"><div className="label">Avg Monthly Burn</div><div className="value red">{fmt(run.avg_monthly_burn)}</div></div>
            <div className="stat-card"><div className="label">Runway</div><div className="value blue">{run.runway_months ? `${run.runway_months} months` : 'Infinite'}</div></div>
          </div>
        </div>
      )}
    </>
  )
}
