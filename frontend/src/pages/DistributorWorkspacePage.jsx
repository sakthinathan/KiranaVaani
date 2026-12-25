import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardCheck,
  Loader2,
  MessageSquare,
  Send,
  ShieldAlert,
  Truck,
} from 'lucide-react';
import {
  fetchWarehouseTicketDetail,
  fetchWarehouseTickets,
  postDistributorResponse,
  updateWarehouseTicketStatus,
} from '../services/api';
import AudioPlayerCard from '../components/AudioPlayerCard';

const FILTERS = [
  { id: 'all', label: 'All Tickets' },
  { id: 'PENDING_REVIEW', label: 'Pending Review', param: { status: 'PENDING_REVIEW' } },
  { id: 'high_urgency', label: 'High Urgency', param: { urgency: 'high' } },
  { id: 'credit_review', label: 'Credit Review', param: { credit_status: 'high' } },
  { id: 'ACCEPTED', label: 'Accepted', param: { status: 'ACCEPTED' } },
  { id: 'DISPATCHED', label: 'Dispatched', param: { status: 'DISPATCHED' } },
];

export default function DistributorWorkspacePage() {
  const [activeFilter, setActiveFilter] = useState('all');
  const [tickets, setTickets] = useState([]);
  const [selectedTicket, setSelectedTicket] = useState(null);
  const [loading, setLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState(null);

  const [replyText, setReplyText] = useState('');
  const [replyAction, setReplyAction] = useState('accept');
  const [generateAudio, setGenerateAudio] = useState(true);

  const loadTickets = async (filterId = activeFilter) => {
    setLoading(true);
    setError(null);
    try {
      const f = FILTERS.find((x) => x.id === filterId);
      const list = await fetchWarehouseTickets(f?.param || {});
      setTickets(list);
      if (list.length > 0 && !selectedTicket) {
        const detail = await fetchWarehouseTicketDetail(list[0].id);
        setSelectedTicket(detail);
      }
    } catch (err) {
      setError(err?.response?.data?.detail?.message || err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTickets('all');
  }, []);

  const handleSelectTicket = async (id) => {
    setError(null);
    try {
      const detail = await fetchWarehouseTicketDetail(id);
      setSelectedTicket(detail);
    } catch (err) {
      setError(err?.response?.data?.detail?.message || err.message);
    }
  };

  const handleStatusChange = async (newStatus) => {
    if (!selectedTicket) return;
    setActionLoading(true);
    setError(null);
    try {
      const updated = await updateWarehouseTicketStatus(
        selectedTicket.id,
        newStatus,
        selectedTicket.distributor_id
      );
      setSelectedTicket(updated);
      await loadTickets(activeFilter);
    } catch (err) {
      setError(err?.response?.data?.detail?.message || err.message);
    } finally {
      setActionLoading(false);
    }
  };

  const handleSendResponse = async () => {
    if (!selectedTicket || !replyText.trim()) return;
    setActionLoading(true);
    setError(null);
    try {
      const updated = await postDistributorResponse(selectedTicket.id, {
        distributor_id: selectedTicket.distributor_id,
        action: replyAction,
        response_text: replyText,
        translate_to_store_lang: true,
        generate_audio: generateAudio,
      });
      setSelectedTicket(updated);
      setReplyText('');
      await loadTickets(activeFilter);
    } catch (err) {
      setError(err?.response?.data?.detail?.message || err.message);
    } finally {
      setActionLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Distributor Workspace</h2>
          <p className="text-sm text-slate-600">
            Review translated warehouse tickets, Sarvam Prism credit/urgency assessments, and send Bulbul v4 Pro replies.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {FILTERS.map((f) => (
            <button
              key={f.id}
              type="button"
              onClick={() => {
                setActiveFilter(f.id);
                loadTickets(f.id);
              }}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold border transition ${
                activeFilter === f.id
                  ? 'bg-indigo-600 text-white border-indigo-600'
                  : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">
          <AlertTriangle className="h-4 w-4 mt-0.5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Inbox List */}
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm space-y-3">
          <h3 className="text-sm font-semibold text-slate-900">
            Warehouse Order Inbox ({tickets.length})
          </h3>
          {loading ? (
            <div className="flex items-center gap-2 text-xs text-slate-500 py-4">
              <Loader2 className="h-4 w-4 animate-spin" /> Loading tickets...
            </div>
          ) : tickets.length === 0 ? (
            <div className="text-xs text-slate-500 py-4">
              No warehouse tickets match this filter. Confirm an order in Kirana Order Desk and click "Create Warehouse Ticket".
            </div>
          ) : (
            <div className="divide-y divide-slate-100">
              {tickets.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => handleSelectTicket(t.id)}
                  className={`w-full text-left py-3 px-2 rounded-lg transition ${
                    selectedTicket?.id === t.id ? 'bg-indigo-50/70' : 'hover:bg-slate-50'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs font-bold text-slate-900">{t.ticket_number}</span>
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-700">
                      {t.status}
                    </span>
                  </div>
                  <div className="text-xs font-medium text-slate-800 mt-1">{t.store_name}</div>
                  <div className="flex items-center justify-between text-[11px] text-slate-500 mt-1">
                    <span>₹{Number(t.total_order_value).toFixed(2)}</span>
                    <span className={t.credit_status === 'high' ? 'text-rose-600 font-semibold' : 'text-teal-700'}>
                      Credit: {t.credit_status} · Urgency: {t.urgency_level}
                    </span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Ticket Detail */}
        <div className="lg:col-span-2 space-y-4">
          {!selectedTicket ? (
            <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
              Select a warehouse ticket from the inbox to inspect details.
            </div>
          ) : (
            <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-base font-bold text-slate-900">
                      {selectedTicket.ticket_number}
                    </span>
                    <span className="rounded-full bg-indigo-100 px-2.5 py-0.5 text-xs font-semibold text-indigo-800">
                      {selectedTicket.status}
                    </span>
                  </div>
                  <div className="text-xs text-slate-500 mt-1">
                    Order: {selectedTicket.order_number} · Store: <strong>{selectedTicket.store_name}</strong> ({selectedTicket.store_language})
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-lg font-bold text-slate-900">
                    ₹{Number(selectedTicket.grand_total).toFixed(2)}
                  </div>
                  <div className="text-[11px] text-slate-500">
                    Subtotal ₹{Number(selectedTicket.subtotal).toFixed(2)} + GST ₹{Number(selectedTicket.gst_total).toFixed(2)}
                  </div>
                </div>
              </div>

              {/* Prism Assessment */}
              {selectedTicket.prism_assessment && (
                <div className="rounded-lg border border-amber-200 bg-amber-50/60 p-3.5 text-xs space-y-1">
                  <div className="flex items-center gap-1.5 font-semibold text-amber-900">
                    <ShieldAlert className="h-4 w-4 text-amber-600" />
                    Sarvam Prism Assessment — Risk: {selectedTicket.prism_assessment.risk_classification.toUpperCase()}
                    {selectedTicket.prism_assessment.credit_risk_prob != null &&
                      ` (${Math.round(selectedTicket.prism_assessment.credit_risk_prob * 100)}%)`}
                  </div>
                  <div className="text-amber-800">
                    Strategy: <strong>{selectedTicket.prism_assessment.recommended_tone}</strong> — {selectedTicket.prism_assessment.explanation}
                  </div>
                </div>
              )}

              {/* Original vs Translated Notes */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <div className="font-semibold text-slate-700 mb-1">
                    Original Kirana Notes ({selectedTicket.store_language})
                  </div>
                  <div className="text-slate-800 whitespace-pre-wrap">{selectedTicket.original_notes || '—'}</div>
                </div>
                <div className="rounded-lg border border-teal-200 bg-teal-50/50 p-3">
                  <div className="font-semibold text-teal-900 mb-1">
                    Translated Warehouse Ticket ({selectedTicket.target_language})
                  </div>
                  <div className="text-slate-800 whitespace-pre-wrap">{selectedTicket.translated_notes || '—'}</div>
                </div>
              </div>

              {/* Line Items */}
              <div className="overflow-x-auto border border-slate-200 rounded-lg">
                <table className="min-w-full divide-y divide-slate-200 text-xs">
                  <thead className="bg-slate-50 text-slate-600">
                    <tr>
                      <th className="px-3 py-2 text-left">SKU</th>
                      <th className="px-3 py-2 text-left">Product</th>
                      <th className="px-3 py-2 text-right">Ordered</th>
                      <th className="px-3 py-2 text-right">Base Units</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {selectedTicket.items?.map((it) => (
                      <tr key={it.id}>
                        <td className="px-3 py-2 font-mono">{it.sku_code}</td>
                        <td className="px-3 py-2">{it.product_name}</td>
                        <td className="px-3 py-2 text-right">{it.quantity} {it.unit}</td>
                        <td className="px-3 py-2 text-right font-semibold">{it.normalized_units}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Status Actions */}
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={actionLoading}
                  onClick={() => handleStatusChange('ACCEPTED')}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-2 text-xs font-semibold text-white hover:bg-teal-700 disabled:opacity-50"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" /> Accept Order
                </button>
                <button
                  type="button"
                  disabled={actionLoading}
                  onClick={() => handleStatusChange('DISPATCHED')}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
                >
                  <Truck className="h-3.5 w-3.5" /> Mark Dispatched
                </button>
                <button
                  type="button"
                  disabled={actionLoading}
                  onClick={() => handleStatusChange('COMPLETED')}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                >
                  <ClipboardCheck className="h-3.5 w-3.5" /> Mark Completed
                </button>
              </div>

              {/* Distributor Reply Editor */}
              <div className="border-t border-slate-200 pt-4 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                    <MessageSquare className="h-4 w-4 text-indigo-600" />
                    Send Distributor Reply (Mayura + Bulbul v4 Pro)
                  </div>
                  <select
                    value={replyAction}
                    onChange={(e) => setReplyAction(e.target.value)}
                    className="rounded border border-slate-300 px-2.5 py-1 text-xs"
                  >
                    <option value="accept">Accept & Confirm</option>
                    <option value="clarify">Request Clarification</option>
                    <option value="reject">Reject with Reason</option>
                  </select>
                </div>
                <textarea
                  rows={2}
                  value={replyText}
                  onChange={(e) => setReplyText(e.target.value)}
                  placeholder="Write reply in distributor language (will auto-translate to kirana store language)..."
                  className="w-full rounded-lg border border-slate-300 p-2.5 text-xs"
                />
                <div className="flex items-center justify-between">
                  <label className="inline-flex items-center gap-2 text-xs text-slate-700">
                    <input
                      type="checkbox"
                      checked={generateAudio}
                      onChange={(e) => setGenerateAudio(e.target.checked)}
                    />
                    Also generate Bulbul v4 Pro voice reply
                  </label>
                  <button
                    type="button"
                    disabled={actionLoading || !replyText.trim()}
                    onClick={handleSendResponse}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
                  >
                    <Send className="h-3.5 w-3.5" /> Send Reply
                  </button>
                </div>
              </div>

              {/* Response History */}
              {selectedTicket.responses?.length > 0 && (
                <div className="space-y-2 border-t border-slate-100 pt-3">
                  <div className="text-xs font-semibold text-slate-700">Communication Audit Trail</div>
                  {selectedTicket.responses.map((r) => (
                    <div key={r.id} className="rounded-lg bg-slate-50 p-3 text-xs space-y-2 border border-slate-200">
                      <div className="flex justify-between">
                        <span className="font-semibold uppercase text-indigo-700">{r.action}</span>
                        <span className="text-slate-400">{r.created_at}</span>
                      </div>
                      <div className="text-slate-700">Original: {r.response_text}</div>
                      {r.translated_response_text && (
                        <div className="text-teal-800 font-medium">
                          Translated ({r.target_language}): {r.translated_response_text}
                        </div>
                      )}
                      {r.audio_url && (
                        <AudioPlayerCard
                          title="Distributor Voice Reply"
                          audioUrl={r.audio_url}
                          requestId={r.tts_request_id}
                        />
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
