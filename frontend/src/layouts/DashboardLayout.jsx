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
  Lock,
} from 'lucide-react';
import {
  demoLoginAccount,
  fetchCurrentUser,
  fetchHealth,
  getAuthToken,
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
  { to: '/integrations', label: 'Sarvam Integrations', icon: Boxes, subtitle: '11-Product & Languages', roles: ['kirana', 'distributor', 'tester', 'admin'] },
];

export default function DashboardLayout() {
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState(null);
  const [user, setUser] = useState(null);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [authError, setAuthError] = useState(null);

  const loadSession = async () => {
    setCheckingAuth(true);
    try {
      if (getAuthToken()) {
        const u = await fetchCurrentUser();
        setUser(u);
      } else {
        setUser(null);
      }
    } catch {
      setUser(null);
    } finally {
      setCheckingAuth(false);
    }
    fetchHealth().then(setHealth).catch((e) => setHealthError(e?.message || 'Backend unreachable'));
  };

  useEffect(() => {
    loadSession();
    const onExpired = () => setUser(null);
    window.addEventListener('kv-auth-expired', onExpired);
    return () => window.removeEventListener('kv-auth-expired', onExpired);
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
  };

  const role = user?.role || null;
  const visiblePrimary = role ? PRIMARY_TABS.filter((t) => t.roles.includes(role)) : [];
  const visibleWorkspace = role ? WORKSPACE_TABS.filter((t) => t.roles.includes(role)) : [];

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

          {visibleWorkspace.length > 0 && (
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
          )}
        </nav>

        {/* Session & Health Footer */}
        <div className="p-4 border-t border-slate-800 text-xs space-y-2.5">
          {user ? (
            <>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5 text-slate-200 font-semibold">
                  <UserCheck className="h-3.5 w-3.5 text-teal-400" />
                  <span>{user.user_id} ({user.role})</span>
                </div>
                <button type="button" onClick={handleLogout} className="text-slate-400 hover:text-rose-400" title="Logout">
                  <LogOut className="h-3.5 w-3.5" />
                </button>
              </div>
              {health?.demo_mode && (
                <select
                  value={user.user_id}
                  onChange={(e) => e.target.value && handleDemoSwitch(e.target.value)}
                  className="w-full rounded bg-slate-800 border border-slate-700 px-2 py-1.5 text-xs text-slate-200"
                >
                  <option value="kirana_1">kirana_1 (Store #1)</option>
                  <option value="kirana_2">kirana_2 (Store #2)</option>
                  <option value="distributor_1">distributor_1 (Dist #1)</option>
                  <option value="distributor_2">distributor_2 (Dist #2)</option>
                  <option value="tester_1">tester_1 (Beta Tester)</option>
                </select>
              )}
            </>
          ) : (
            <div className="flex items-center gap-1.5 text-amber-300">
              <Lock className="h-3.5 w-3.5" />
              <span>Sign in required</span>
            </div>
          )}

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

      {/* Main Workspace or Login Gate */}
      <main className="flex-1 overflow-y-auto">
        {checkingAuth ? (
          <div className="flex items-center justify-center min-h-screen text-sm text-slate-500">
            Verifying session...
          </div>
        ) : !user ? (
          <div className="flex items-center justify-center min-h-screen p-4">
            <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-sm space-y-5">
              <div className="flex items-center gap-3">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-teal-50 text-teal-600 border border-teal-200">
                  <Lock className="h-5 w-5" />
                </div>
                <div>
                  <h2 className="text-xl font-bold text-slate-900">Sign in to KiranaVaani Pro</h2>
                  <p className="text-xs text-slate-500">Multi-tenant kirana & distributor voice commerce</p>
                </div>
              </div>

              <form onSubmit={handleCredentialLogin} className="space-y-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Username</label>
                  <input
                    type="text"
                    required
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    placeholder="e.g. kirana_1, distributor_1, admin"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Password</label>
                  <input
                    type="password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter password"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <button
                  type="submit"
                  className="w-full rounded-lg bg-indigo-600 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700"
                >
                  Sign In
                </button>
              </form>

              {authError && (
                <div className="rounded-lg border border-rose-200 bg-rose-50 p-2.5 text-xs text-rose-800">
                  {authError}
                </div>
              )}

              {health?.demo_mode && (
                <div className="border-t border-slate-100 pt-4 space-y-2">
                  <div className="text-xs font-semibold text-slate-600">Demo Mode Quick Access (Non-Admin Only):</div>
                  <div className="grid grid-cols-2 gap-2">
                    {[
                      ['kirana_1', 'Kirana Store #1'],
                      ['kirana_2', 'Kirana Store #2'],
                      ['distributor_1', 'Distributor #1'],
                      ['tester_1', 'Beta Tester'],
                    ].map(([id, label]) => (
                      <button
                        key={id}
                        type="button"
                        onClick={() => handleDemoSwitch(id)}
                        className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                      >
                        {label}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="mx-auto max-w-7xl p-4 sm:p-6 lg:p-8">
            <Outlet />
          </div>
        )}
      </main>
    </div>
  );
}
