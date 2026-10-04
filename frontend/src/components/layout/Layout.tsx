import { Outlet, Link, useNavigate } from 'react-router-dom'
import { useAuthStore } from '../../store/authStore'
import { BookOpen, LayoutDashboard, Award, PenSquare, LogOut, Menu, X, Shield } from 'lucide-react'
import { useState } from 'react'

export default function Layout() {
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)

  const handleLogout = () => { logout(); navigate('/login') }

  return (
    <div className="min-h-screen flex flex-col">
      {/* ── Topnav ── */}
      <header className="sticky top-0 z-50 bg-brand-surface/90 backdrop-blur border-b border-brand-border">
        <nav className="max-w-7xl mx-auto px-4 h-14 flex items-center gap-3">
          <Link to="/" className="flex items-baseline gap-1 font-extrabold text-xl no-underline">
            <span className="text-brand-blue">Hi</span>
            <span className="text-brand-green2">CAIN</span>
            <span className="text-brand-muted text-xs font-normal ml-1">LMS</span>
          </Link>

          {/* Desktop nav */}
          <div className="hidden md:flex items-center gap-1 ml-auto">
            <NavLink to="/learn" icon={<BookOpen size={15}/>}>Courses</NavLink>
            {user && <NavLink to="/dashboard" icon={<LayoutDashboard size={15}/>}>Dashboard</NavLink>}
            {user && <NavLink to="/certificates" icon={<Award size={15}/>}>Certificates</NavLink>}
            {(user?.role === 'instructor' || user?.role === 'admin') && (
              <NavLink to="/instructor" icon={<PenSquare size={15}/>}>Teach</NavLink>
            )}
            {user?.role === 'admin' && (
              <NavLink to="/admin" icon={<Shield size={15}/>} highlight>Admin</NavLink>
            )}
            <div className="w-px h-5 bg-brand-border2 mx-1" />
            {user ? (
              <div className="flex items-center gap-2">
                <span className="text-sm text-brand-muted">{user.username}</span>
                <button onClick={handleLogout} className="btn-ghost py-1.5 px-3 text-xs">
                  <LogOut size={14}/> Sign out
                </button>
              </div>
            ) : (
              <>
                <Link to="/login" className="btn-ghost py-1.5 px-3 text-sm">Sign in</Link>
                <Link to="/register" className="btn-primary py-1.5 px-4 text-sm">Get started</Link>
              </>
            )}
          </div>

          {/* Mobile toggle */}
          <button className="md:hidden ml-auto text-brand-muted" onClick={() => setMenuOpen(!menuOpen)}>
            {menuOpen ? <X size={22}/> : <Menu size={22}/>}
          </button>
        </nav>

        {/* Mobile menu */}
        {menuOpen && (
          <div className="md:hidden border-t border-brand-border px-4 py-3 flex flex-col gap-1">
            <MobileLink to="/learn" onClick={() => setMenuOpen(false)}>Courses</MobileLink>
            {user && <MobileLink to="/dashboard" onClick={() => setMenuOpen(false)}>Dashboard</MobileLink>}
            {user && <MobileLink to="/certificates" onClick={() => setMenuOpen(false)}>Certificates</MobileLink>}
            {(user?.role === 'instructor' || user?.role === 'admin') && (
              <MobileLink to="/instructor" onClick={() => setMenuOpen(false)}>Teach</MobileLink>
            )}
            {user?.role === 'admin' && (
              <MobileLink to="/admin" onClick={() => setMenuOpen(false)}>⚙ Admin</MobileLink>
            )}
            {user ? (
              <button onClick={handleLogout} className="text-left text-sm text-brand-muted py-2 px-3">Sign out</button>
            ) : (
              <MobileLink to="/login" onClick={() => setMenuOpen(false)}>Sign in</MobileLink>
            )}
          </div>
        )}
      </header>

      {/* ── Content ── */}
      <main className="flex-1">
        <Outlet />
      </main>

      {/* ── Footer ── */}
      <footer className="border-t border-brand-border bg-brand-surface py-6">
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-brand-muted">
          <span>© 2024–2025 <a href="https://hicain.io" className="text-brand-blue">HiCAIN.io</a> — MIT License</span>
          <div className="flex gap-4">
            <a href="https://hicain.io" className="hover:text-white">Main Site</a>
            <a href="https://hicain.io/supercompat" className="hover:text-white">SuperCompat</a>
            <a href="https://github.com/PacketFive/PacketFive-LMS" target="_blank" rel="noopener" className="hover:text-white">GitHub</a>
          </div>
        </div>
      </footer>
    </div>
  )
}

function NavLink({ to, icon, children, highlight }: { to: string; icon: React.ReactNode; children: React.ReactNode; highlight?: boolean }) {
  return (
    <Link to={to} className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm transition-colors no-underline ${
      highlight
        ? 'text-orange-300 hover:text-orange-200 hover:bg-orange-900/30'
        : 'text-brand-muted hover:text-white hover:bg-brand-surface2'
    }`}>
      {icon}{children}
    </Link>
  )
}

function MobileLink({ to, onClick, children }: { to: string; onClick: () => void; children: React.ReactNode }) {
  return (
    <Link to={to} onClick={onClick} className="text-sm text-brand-muted py-2 px-3 rounded-lg hover:bg-brand-surface2 hover:text-white no-underline">
      {children}
    </Link>
  )
}
