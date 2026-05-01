import { Routes, Route, NavLink } from 'react-router-dom'
import { LayoutDashboard, ArrowLeftRight, Receipt, FileText, Upload, Calculator, BarChart3, HardDrive, Settings, DollarSign, TrendingUp, Repeat } from 'lucide-react'
import Dashboard from './pages/Dashboard'
import Transactions from './pages/Transactions'
import Expenses from './pages/Expenses'
import Invoices from './pages/Invoices'
import CsvImport from './pages/CsvImport'
import TaxCenter from './pages/TaxCenter'
import Reports from './pages/Reports'
import GoogleDrive from './pages/GoogleDrive'
import GrowthDashboard from './pages/GrowthDashboard'
import Recurring from './pages/Recurring'
import SettingsPage from './pages/Settings'

const NAV = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/growth', icon: TrendingUp, label: 'Growth' },
  { to: '/transactions', icon: ArrowLeftRight, label: 'Transactions' },
  { to: '/recurring', icon: Repeat, label: 'Recurring' },
  { to: '/expenses', icon: Receipt, label: 'Expenses' },
  { to: '/invoices', icon: FileText, label: 'Invoices' },
  { to: '/import', icon: Upload, label: 'CSV Import' },
  { to: '/tax', icon: Calculator, label: 'Tax Center' },
  { to: '/reports', icon: BarChart3, label: 'Reports' },
  { to: '/drive', icon: HardDrive, label: 'Google Drive' },
  { to: '/settings', icon: Settings, label: 'Settings' },
]

export default function App() {
  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="sidebar-logo"><DollarSign /> SmallBiz Finance</div>
        <nav>
          {NAV.map(n => (
            <NavLink key={n.to} to={n.to} end={n.to === '/'} className={({ isActive }) => isActive ? 'active' : ''}>
              <n.icon /> {n.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="main-content">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/growth" element={<GrowthDashboard />} />
          <Route path="/transactions" element={<Transactions />} />
          <Route path="/recurring" element={<Recurring />} />
          <Route path="/expenses" element={<Expenses />} />
          <Route path="/invoices" element={<Invoices />} />
          <Route path="/import" element={<CsvImport />} />
          <Route path="/tax" element={<TaxCenter />} />
          <Route path="/reports" element={<Reports />} />
          <Route path="/drive" element={<GoogleDrive />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Routes>
      </main>
    </div>
  )
}
