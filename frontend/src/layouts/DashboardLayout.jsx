import React, { useEffect, useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import {
  ClipboardList,
  Megaphone,
  FlaskConical,
  Store,
  Truck,
  Boxes,
  CheckCircle2,
  AlertCircle,
  LogOut,
  Menu,
  X,
  UserCheck,
} from 'lucide-react';
import {
  demoLoginAccount,
  ensureDemoAuth,
  fetchCurrentUser,
  fetchHealth,
  loginWithCredentials,
  logoutSession,
} from '../services/api';

const PRIMARY_TABS = [
  { to: '/', label: 'Kirana Order Desk', icon: ClipboardList, subtitle: 'Orders, Docs & Voice', roles: ['kirana', 'admin'] },
  { to: '/broadcast', label: 'Broadcast Studio', icon: Megaphone, subtitle: 'Schemes & Khata Alerts', roles: ['distributor', 'admin'] },
  { to: '/lab', label: 'Bulbul v4 Pro Lab', icon: FlaskConical, subtitle: 'Stress-Test & Multi-Take', roles: ['tester', 'admin'] },
];

const WORKSPACE_TABS = [
  { to: '/distributor', label: 'Distributor Workspace', icon: Truck, subtitle: 'Inbox, Prism & Tickets', roles: ['distributor', 'admin'] },
  { to: '/integrations', label: 'Sarvam Integrations', icon: Boxes, subtitle: '11-Product Registry', roles: ['kirana', 'distributor', 'tester', 'admin'] },
];

export default function DashboardLayout() {
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState(null);
  const [user, setUser] = useState(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [showLogin, setShowLogin] = useState(false);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [authError, setAuthError] = useState(null);

  const loadSession = async () => {
    await ensureDemoAuth('kirana_1');
    try {
      const u = await fetchCurrentUser();
      setUser(u);
    } catch {
      setUser(null);
    }
    fetchHealth().then(setHealth).catch((e) => setHealthError(e?.message || 'Backend unreachable'));
  };

  useEffect(() => {
    loadSession();
  }, []);

  const handleDemoSwitch = async (accountId) => {
    setAuthError(null);
    try {
      const res = await demoLoginAccount(accountId);
      setUser(res.user);
      window.location.reload();
    } catch (err) {
      setAuthError(err?.response?.data?.detail || err.message);
    }
  };

  const handleCredentialLogin = async (e) => {
    e.preventDefault();
    setAuthError(null);
    try {
      const res = await loginWithCredentials(username, password);
      setUser(res.user);
      setShowLogin(false);
      setUsername('');
      setPassword('');
      window.location.reload();
    } catch (err) {
      setAuthError(err?.response?.data?.detail || err.message);
    }
  };

  const handleLogout = async () => {
    await logoutSession();
    setUser(null);
    setShowLogin(true);
  };

  const role = user?.role || 'admin';
  const visiblePrimary = PRIMARY_TABS.filter((t) => t.roles.includes(role));
  const visibleWorkspace = WORKSPACE_TABS.filter((t) => t.roles.includes(role));

  return (
    <div className="flex min-h-screen bg-slate-50 flex-col md:flex-row">
      {/* Mobile Top Bar */}
      <div className="flex items-center justify-between bg-slate-900 text-white px-4 py-3 md:hidden">
        <div className="flex items-center gap-2">
          <Store className="h-5 w-5 text-teal-400" />
          <span className="font-bold">KiranaVaani Pro</span>
        </div>
        <button type="button" onClick={() => setMobileOpen(!mobileOpen)} aria-label="Toggle Menu">
          {mobileOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
        </button>
      </div>

      {/* Dark Navy Sidebar */}
      <aside className={`${mobileOpen ? 'flex' : 'hidden'} md:flex w-full md:w-72 shrink-0 bg-slate-900 text-slate-100 flex-col border-r border-slate-800`}>
        <div className="p-6 border-b border-slate-800 hidden md:block">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-500/20 text-teal-400 border border-teal-500/30">
              <Store className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-white">KiranaVaani Pro</h1>
              <p className="text-xs text-slate-400">Sarvam AI Voice Commerce</p>
            </div>
          </div>
        </div>

        <nav className="flex-1 p-4 space-y-1.5">
          {visiblePrimary.map(({ to, label, icon: Icon, subtitle }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-start gap-3 rounded-xl px-3.5 py-3 transition ${
                  isActive
                    ? 'bg-indigo-600/20 text-white border border-indigo-500/40'
                    : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent'
                }`
              }
            >
              <Icon className="h-5 w-5 mt-0.5 text-teal-400 shrink-0" />
              <div>
                <div className="text-sm font-semibold">{label}</div>
                <div className="text-xs text-slate-400">{subtitle}</div>
              </div>
            </NavLink>
          ))}

          <div className="pt-4 mt-4 border-t border-slate-800 space-y-1">
            <div className="px-2 pb-1 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Workspace
            </div>
            {visibleWorkspace.map(({ to, label, icon: Icon, subtitle }) => (
              <NavLink
                key={to}
                to={to}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `flex items-start gap-3 rounded-xl px-3.5 py-3 transition ${
                    isActive
                      ? 'bg-teal-600/20 text-white border border-teal-500/40'
                      : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent'
                  }`
                }
              >
                <Icon className="h-5 w-5 mt-0.5 text-indigo-400 shrink-0" />
                <div>
                  <div className="text-sm font-semibold">{label}</div>
                  <div className="text-xs text-slate-400">{subtitle}</div>
                </div>
              </NavLink>
            ))}
          </div>
        </nav>

        {/* Auth & Tenant Switcher */}
        <div className="p-4 border-t border-slate-800 text-xs space-y-2.5">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-1.5 text-slate-200 font-semibold">
              <UserCheck className="h-3.5 w-3.5 text-teal-400" />
              <span>{user ? `${user.user_id} (${user.role})` : 'Not signed in'}</span>
            </div>
            {user && (
              <button type="button" onClick={handleLogout} className="text-slate-400 hover:text-rose-400" title="Logout">
                <LogOut className="h-3.5 w-3.5" />
              </button>
            )}
          </div>

          <select
            value={user?.user_id || ''}
            onChange={(e) => e.target.value && handleDemoSwitch(e.target.value)}
            className="w-full rounded bg-slate-800 border border-slate-700 px-2 py-1.5 text-xs text-slate-200"
          >
            <option value="">Switch Demo Tenant...</option>
            <option value="kirana_1">kirana_1 (Store #1)</option>
            <option value="kirana_2">kirana_2 (Store #2)</option>
            <option value="distributor_1">distributor_1 (Dist #1)</option>
            <option value="distributor_2">distributor_2 (Dist #2)</option>
            <option value="tester_1">tester_1 (Beta Tester)</option>
          </select>

          <button
            type="button"
            onClick={() => setShowLogin(!showLogin)}
            className="text-[11px] text-indigo-400 hover:underline"
          >
            {showLogin ? 'Hide Credential Login' : 'Admin / Password Login'}
          </button>

          {showLogin && (
            <form onSubmit={handleCredentialLogin} className="space-y-1.5 pt-1">
              <input
                type="text"
                placeholder="Username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full rounded bg-slate-800 border border-slate-700 px-2 py-1 text-xs"
              />
              <input
                type="password"
                placeholder="Password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded bg-slate-800 border border-slate-700 px-2 py-1 text-xs"
              />
              <button type="submit" className="w-full rounded bg-indigo-600 py-1 text-xs font-semibold text-white">
                Sign In
              </button>
            </form>
          )}
          {authError && <div className="text-[11px] text-rose-400">{authError}</div>}

          <div className="pt-2 border-t border-slate-800">
            {healthError ? (
              <div className="flex items-center gap-1.5 text-rose-400">
                <AlertCircle className="h-3.5 w-3.5" /> <span>API offline</span>
              </div>
            ) : health ? (
              <div className="flex items-center gap-1.5 text-slate-400">
                <CheckCircle2 className="h-3.5 w-3.5 text-teal-400" />
                <span>{health.database?.products_seeded ?? 0} SKUs · {health.sarvam_api_key_configured ? 'Sarvam Ready' : 'Key Missing'}</span>
              </div>
            ) : (
              <div className="text-slate-400">Checking backend...</div>
            )}
          </div>
        </div>
      </aside>

      {/* Main Workspace */}
      <main className="flex-1 overflow-y-auto">
        <div className="mx-auto max-w-7xl p-4 sm:p-6 lg:p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
