import { useState, useEffect } from 'react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts'
import { reports } from '../api'

const fmt = n => '$' + Number(n || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#06b6d4', '#84cc16']

export default function Reports() {
  const [report, setReport] = useState('profit-loss')
  const [startDate, setStartDate] = useState(`${new Date().getFullYear()}-01-01`)
  const [endDate, setEndDate] = useState(new Date().toISOString().split('T')[0])
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      const params = { start_date: startDate, end_date: endDate }
      if (report === 'profit-loss') setData(await reports.profitLoss(params))
      else if (report === 'expense-breakdown') setData(await reports.expenseBreakdown(params))
      else if (report === 'income-trend') setData(await reports.incomeTrend(12))
      else if (report === 'cash-flow') setData(await reports.cashFlow(params))
    } catch { setData(null) }
    setLoading(false)
  }
  useEffect(() => { load() }, [report, startDate, endDate])

  return (
    <>
      <div className="page-header"><h1>Reports</h1></div>
      <div className="filter-bar">
        <div className="form-group"><label>Report</label>
          <select value={report} onChange={e => setReport(e.target.value)}>
            <option value="profit-loss">Profit & Loss</option>
            <option value="expense-breakdown">Expense Breakdown</option>
            <option value="income-trend">Income Trend</option>
            <option value="cash-flow">Cash Flow</option>
          </select>
        </div>
        <div className="form-group"><label>From</label><input type="date" value={startDate} onChange={e => setStartDate(e.target.value)} /></div>
        <div className="form-group"><label>To</label><input type="date" value={endDate} onChange={e => setEndDate(e.target.value)} /></div>
      </div>

      {loading ? <div className="loading">Loading...</div> : !data ? <div className="empty">No data</div> : (
        <>
          {report === 'profit-loss' && (
            <div className="card">
              <h3>Profit & Loss Statement</h3>
              <div className="stat-grid" style={{ marginTop: '1rem' }}>
                <div className="stat-card"><div className="label">Total Income</div><div className="value green">{fmt(data.total_income)}</div></div>
                <div className="stat-card"><div className="label">Total Expenses</div><div className="value red">{fmt(data.total_expenses)}</div></div>
                <div className="stat-card"><div className="label">Net Profit</div><div className={`value ${data.net_profit >= 0 ? 'green' : 'red'}`}>{fmt(data.net_profit)}</div></div>
              </div>
              <div className="grid-2" style={{ marginTop: '1rem' }}>
                <div><h4 style={{ color: '#10b981', marginBottom: '.5rem' }}>Income</h4>
                  <table className="data-table"><tbody>{data.income.map((r, i) => <tr key={i}><td>{r.category}</td><td className="amount-income">{fmt(r.amount)}</td></tr>)}</tbody></table>
                </div>
                <div><h4 style={{ color: '#ef4444', marginBottom: '.5rem' }}>Expenses</h4>
                  <table className="data-table"><tbody>{data.expenses.map((r, i) => <tr key={i}><td>{r.category}</td><td className="amount-expense">{fmt(r.amount)}</td></tr>)}</tbody></table>
                </div>
              </div>
            </div>
          )}

          {report === 'expense-breakdown' && Array.isArray(data) && (
            <div className="grid-2">
              <div className="card">
                <h3>By Category</h3>
                <table className="data-table"><thead><tr><th>Category</th><th>Count</th><th>Amount</th></tr></thead>
                  <tbody>{data.map((r, i) => <tr key={i}><td>{r.category}</td><td>{r.count}</td><td className="amount-expense">{fmt(r.amount)}</td></tr>)}</tbody>
                </table>
              </div>
              <div className="card">
                <h3>Chart</h3>
                <div className="chart-container">
                  <ResponsiveContainer>
                    <PieChart><Pie data={data} dataKey="amount" nameKey="category" cx="50%" cy="50%" outerRadius={100} label={({ category }) => category}>
                      {data.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                    </Pie><Tooltip formatter={v => fmt(v)} /></PieChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          )}

          {report === 'income-trend' && Array.isArray(data) && (
            <div className="card">
              <h3>Monthly Income vs Expenses</h3>
              <div className="chart-container" style={{ height: 400 }}>
                <ResponsiveContainer>
                  <BarChart data={data}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="month" /><YAxis /><Tooltip formatter={v => fmt(v)} />
                    <Bar dataKey="income" fill="#10b981" /><Bar dataKey="expenses" fill="#ef4444" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {report === 'cash-flow' && data.inflows !== undefined && (
            <div className="card">
              <h3>Cash Flow</h3>
              <div className="stat-grid">
                <div className="stat-card"><div className="label">Inflows</div><div className="value green">{fmt(data.inflows)}</div></div>
                <div className="stat-card"><div className="label">Outflows</div><div className="value red">{fmt(data.outflows)}</div></div>
                <div className="stat-card"><div className="label">Net Cash Flow</div><div className={`value ${data.net_cash_flow >= 0 ? 'green' : 'red'}`}>{fmt(data.net_cash_flow)}</div></div>
              </div>
            </div>
          )}
        </>
      )}
    </>
  )
}
