import React, { useEffect, useState } from 'react';
import { ClipboardList, Package, Store } from 'lucide-react';
import { fetchProducts, fetchStores } from '../services/api';

export default function OrderDeskPage() {
  const [stores, setStores] = useState([]);
  const [products, setProducts] = useState([]);
  const [disclaimer, setDisclaimer] = useState('');

  useEffect(() => {
    fetchStores().then(setStores).catch(() => {});
    fetchProducts()
      .then((res) => {
        setProducts(res.products || []);
        setDisclaimer(res.price_disclaimer || '');
      })
      .catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Kirana Order Desk</h2>
          <p className="text-sm text-slate-600">
            Process handwritten chits, regional voice orders, credit checks, warehouse tickets, and Bulbul v4 Pro confirmations.
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700 border border-indigo-200">
          <ClipboardList className="h-3.5 w-3.5" />
          Day 1 Foundation Ready · Day 2-3 Order Pipeline Next
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center gap-2 mb-3">
            <Store className="h-5 w-5 text-teal-600" />
            <h3 className="font-semibold text-slate-900">Seeded Kirana Stores ({stores.length})</h3>
          </div>
          <div className="divide-y divide-slate-100 text-sm">
            {stores.map((s) => (
              <div key={s.id} className="py-2.5 flex items-center justify-between">
                <div>
                  <div className="font-medium text-slate-900">{s.name}</div>
                  <div className="text-xs text-slate-500">
                    {s.owner_name} · {s.city} · Lang: {s.preferred_language}
                  </div>
                </div>
                <div className="text-right text-xs">
                  <div className="font-semibold text-slate-800">
                    Bal: ₹{s.outstanding_balance.toLocaleString()}
                  </div>
                  <div className="text-slate-500">Limit: ₹{s.credit_limit.toLocaleString()}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Package className="h-5 w-5 text-indigo-600" />
              <h3 className="font-semibold text-slate-900">FMCG Catalog ({products.length} SKUs)</h3>
            </div>
            {disclaimer && <span className="text-[11px] text-slate-400">{disclaimer}</span>}
          </div>
          <div className="max-h-72 overflow-y-auto divide-y divide-slate-100 text-sm">
            {products.map((p) => (
              <div key={p.id} className="py-2 flex items-center justify-between">
                <div>
                  <div className="font-medium text-slate-900">{p.name}</div>
                  <div className="text-xs text-slate-500">
                    {p.sku_code} · {p.pack_size} · GST {p.gst_rate}%
                  </div>
                </div>
                <div className="text-xs font-semibold text-slate-700">₹{p.unit_price} / {p.base_unit}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
