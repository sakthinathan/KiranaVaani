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
} from 'lucide-react';
import { ensureDemoAuth, fetchHealth } from '../services/api';

const NAV_ITEMS = [
  {
    to: '/',
    label: 'Kirana Order Desk',
    icon: ClipboardList,
    subtitle: 'Orders, Docs & Voice',
  },
  {
    to: '/broadcast',
    label: 'Broadcast Studio',
    icon: Megaphone,
    subtitle: 'Schemes & Khata Alerts',
  },
  {
    to: '/lab',
    label: 'Bulbul v4 Pro Lab',
    icon: FlaskConical,
    subtitle: 'Stress-Test & Multi-Take',
  },
];

export default function DashboardLayout() {
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState(null);

  useEffect(() => {
    let mounted = true;
    ensureDemoAuth('admin').then(() => {
      fetchHealth()
        .then((data) => {
          if (mounted) setHealth(data);
        })
        .catch((err) => {
          if (mounted) setHealthError(err?.message || 'Backend unreachable');
        });
    });
    return () => {
      mounted = false;
    };
  }, []);

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Dark Navy Sidebar */}
      <aside className="w-72 shrink-0 bg-slate-900 text-slate-100 flex flex-col border-r border-slate-800">
        <div className="p-6 border-b border-slate-800">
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
          {NAV_ITEMS.map(({ to, label, icon: Icon, subtitle }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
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

          <div className="pt-4 mt-4 border-t border-slate-800">
            <div className="px-2 pb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Workspace Switch
            </div>
            <NavLink
              to="/distributor"
              className={({ isActive }) =>
                `flex items-start gap-3 rounded-xl px-3.5 py-3 transition ${
                  isActive
                    ? 'bg-teal-600/20 text-white border border-teal-500/40'
                    : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent'
                }`
              }
            >
              <Truck className="h-5 w-5 mt-0.5 text-indigo-400 shrink-0" />
              <div>
                <div className="text-sm font-semibold">Distributor Workspace</div>
                <div className="text-xs text-slate-400">Inbox, Prism & Tickets</div>
              </div>
            </NavLink>
            <NavLink
              to="/integrations"
              className={({ isActive }) =>
                `flex items-start gap-3 rounded-xl px-3.5 py-3 transition mt-1 ${
                  isActive
                    ? 'bg-indigo-600/20 text-white border border-indigo-500/40'
                    : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent'
                }`
              }
            >
              <Boxes className="h-5 w-5 mt-0.5 text-teal-400 shrink-0" />
              <div>
                <div className="text-sm font-semibold">Sarvam Integrations</div>
                <div className="text-xs text-slate-400">11-Product Registry</div>
              </div>
            </NavLink>
          </div>
        </nav>

        {/* Real Backend & Key Status */}
        <div className="p-4 border-t border-slate-800 text-xs space-y-2">
          <div className="font-semibold uppercase tracking-wider text-slate-400 text-[11px]">
            System Status
          </div>
          {healthError ? (
            <div className="flex items-center gap-2 text-rose-400">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>API offline: {healthError}</span>
            </div>
          ) : health ? (
            <div className="space-y-1.5 text-slate-300">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-teal-400 shrink-0" />
                <span>Backend Connected</span>
              </div>
              <div className="flex items-center gap-2">
                {health.sarvam_api_key_configured ? (
                  <CheckCircle2 className="h-4 w-4 text-teal-400 shrink-0" />
                ) : (
                  <AlertCircle className="h-4 w-4 text-amber-400 shrink-0" />
                )}
                <span>
                  Sarvam Key:{' '}
                  <strong className={health.sarvam_api_key_configured ? 'text-teal-300' : 'text-amber-300'}>
                    {health.sarvam_api_key_configured ? 'Configured' : 'Missing (.env)'}
                  </strong>
                </span>
              </div>
              <div className="text-slate-400 pt-1">
                {health.database?.products_seeded ?? 0} SKUs · {health.database?.stores_seeded ?? 0} Stores
              </div>
            </div>
          ) : (
            <div className="text-slate-400">Checking backend...</div>
          )}
        </div>
      </aside>

      {/* Main Workspace */}
      <main className="flex-1 overflow-y-auto">
        <div className="mx-auto max-w-7xl p-6 lg:p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
