import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts'
import { Plus, Upload, Calculator, TrendingUp, TrendingDown, DollarSign, Activity } from 'lucide-react'
import { transactions, reports } from '../api'

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#06b6d4', '#84cc16']
const fmt = n => '$' + Number(n || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

export default function Dashboard() {
  const nav = useNavigate()
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [summary, setSummary] = useState({ income: 0, expenses: 0, net_profit: 0 })
  const [trend, setTrend] = useState([])
  const [breakdown, setBreakdown] = useState([])
  const [recent, setRecent] = useState([])

  useEffect(() => {
    const year = new Date().getFullYear()
    const start = `${year}-01-01`, end = `${year}-12-31`
    setLoading(true)
    Promise.all([
      transactions.getSummary({ start_date: start, end_date: end }),
      transactions.getMonthlyTrend(12),
      reports.expenseBreakdown({ start_date: start, end_date: end }),
      transactions.getAll({ limit: 10 }),
    ]).then(([s, t, b, r]) => {
      setSummary(s); setTrend(t); setBreakdown(b); setRecent(r)
    }).catch(e => setError('Failed to load dashboard data. Is the backend running?'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="loading">Loading dashboard...</div>
  if (error) return <div className="alert alert-error">{error}</div>

  return (
    <>
      <div className="page-header"><h1>Dashboard</h1>
        <div style={{ display: 'flex', gap: '.5rem' }}>
          <button className="btn btn-primary" onClick={() => nav('/transactions')}><Plus size={16} /> Add Transaction</button>
          <button className="btn" onClick={() => nav('/import')}><Upload size={16} /> Import CSV</button>
          <button className="btn" onClick={() => nav('/tax')}><Calculator size={16} /> Tax Summary</button>
        </div>
      </div>
      <div className="stat-grid">
        <div className="stat-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div><div className="label">Total Income (YTD)</div><div className="value green">{fmt(summary.income)}</div></div>
            <TrendingUp size={24} color="#10b981" />
          </div>
        </div>
        <div className="stat-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div><div className="label">Total Expenses (YTD)</div><div className="value red">{fmt(summary.expenses)}</div></div>
            <TrendingDown size={24} color="#ef4444" />
          </div>
        </div>
        <div className="stat-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div><div className="label">Net Profit</div><div className={`value ${summary.net_profit >= 0 ? 'green' : 'red'}`}>{fmt(summary.net_profit)}</div></div>
            <DollarSign size={24} color={summary.net_profit >= 0 ? '#10b981' : '#ef4444'} />
          </div>
        </div>
        <div className="stat-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div><div className="label">Profit Margin</div><div className="value blue">{summary.income > 0 ? Math.round(summary.net_profit / summary.income * 100) : 0}%</div></div>
            <Activity size={24} color="#3b82f6" />
          </div>
        </div>
      </div>
      <div className="grid-2">
        <div className="card">
          <h3>Income vs Expenses</h3>
          {trend.length === 0 ? <p className="empty">No data yet. Add transactions or import a CSV to see trends.</p> : (
            <div className="chart-container">
              <ResponsiveContainer>
                <LineChart data={trend}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} tickFormatter={v => `$${(v/1000).toFixed(0)}k`} />
                  <Tooltip formatter={v => fmt(v)} />
                  <Legend />
                  <Line type="monotone" dataKey="income" stroke="#10b981" strokeWidth={2} name="Income" />
                  <Line type="monotone" dataKey="expenses" stroke="#ef4444" strokeWidth={2} name="Expenses" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
        <div className="card">
          <h3>Expense Breakdown</h3>
          {breakdown.length === 0 ? <p className="empty">No expenses recorded yet.</p> : (
            <div className="chart-container">
              <ResponsiveContainer>
                <PieChart>
                  <Pie data={breakdown} dataKey="amount" nameKey="category" cx="50%" cy="50%" outerRadius={100} label={({ category, percent }) => percent > 0.05 ? `${category} ${(percent * 100).toFixed(0)}%` : ''}>
                    {breakdown.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                  </Pie>
                  <Tooltip formatter={v => fmt(v)} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>
      <div className="card">
        <h3>Recent Transactions</h3>
        {recent.length === 0 ? (
          <div className="empty">
            <p style={{ fontSize: '1.1rem', marginBottom: '.5rem' }}>No transactions yet</p>
            <p>Get started by <button className="btn btn-primary btn-sm" onClick={() => nav('/import')}>importing a CSV</button> or <button className="btn btn-sm" onClick={() => nav('/transactions')}>adding one manually</button></p>
          </div>
        ) : (
          <table className="data-table">
            <thead><tr><th>Date</th><th>Description</th><th>Category</th><th style={{ textAlign: 'right' }}>Amount</th></tr></thead>
            <tbody>
              {recent.map(t => (
                <tr key={t.id}>
                  <td>{new Date(t.date).toLocaleDateString()}</td>
                  <td>{t.description}</td>
                  <td>{t.category_name || <span style={{ color: '#94a3b8' }}>Uncategorized</span>}</td>
                  <td className={t.type === 'income' ? 'amount-income' : 'amount-expense'} style={{ textAlign: 'right' }}>{t.type === 'income' ? '+' : '-'}{fmt(t.amount)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  )
}
