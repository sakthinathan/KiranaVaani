import React, { useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardList,
  FileImage,
  Loader2,
  Mic,
  Plus,
  RefreshCw,
  Square,
  Trash2,
  Upload,
  Volume2,
} from 'lucide-react';
import {
  createOrder,
  assessOrderWithPrism,
  createWarehouseTicket,
  extractDocument,
  fetchDemoSamples,
  fetchOrders,
  fetchProducts,
  fetchStores,
  generateTTS,
  resolveOrder,
  transcribeAudio,
} from '../services/api';
import AudioPlayerCard from '../components/AudioPlayerCard';

const STEPS = ['1. Input', '2. Extraction', '3. SKU Matching', '4. Order Review', '5. Confirmation'];
const UNIT_OPTIONS = ['packet', 'piece', 'box', 'case', 'bag', 'bottle', 'jar', 'tube', 'bar', 'pouch'];

export default function OrderDeskPage() {
  const [stores, setStores] = useState([]);
  const [products, setProducts] = useState([]);
  const [samples, setSamples] = useState([]);
  const [recentOrders, setRecentOrders] = useState([]);
  const [disclaimer, setDisclaimer] = useState('');

  const [storeId, setStoreId] = useState(1);
  const [sourceLanguage, setSourceLanguage] = useState('ta-IN');
  const [sourceType, setSourceType] = useState('manual');
  const [rawText, setRawText] = useState('');
  const [useSarvam105b, setUseSarvam105b] = useState(false);

  const [docFile, setDocFile] = useState(null);
  const [audioFile, setAudioFile] = useState(null);
  const [recording, setRecording] = useState(false);
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);

  const [activeStep, setActiveStep] = useState(0);
  const [processingState, setProcessingState] = useState('idle');
  const [errorMsg, setErrorMsg] = useState(null);

  const [resolvedItems, setResolvedItems] = useState([]);
  const [totals, setTotals] = useState({ subtotal: 0, gst_total: 0, grand_total: 0 });
  const [reviewReasons, setReviewReasons] = useState([]);
  const [needsReview, setNeedsReview] = useState(false);
  const [savedOrder, setSavedOrder] = useState(null);
  const [prismResult, setPrismResult] = useState(null);
  const [warehouseTicket, setWarehouseTicket] = useState(null);
  const [ttsResult, setTtsResult] = useState(null);

  useEffect(() => {
    fetchStores().then((s) => {
      setStores(s);
      if (s.length) setStoreId(s[0].id);
    }).catch(() => {});
    fetchProducts().then((res) => {
      setProducts(res.products || []);
      setDisclaimer(res.price_disclaimer || '');
    }).catch(() => {});
    fetchDemoSamples().then((res) => setSamples(res.samples || [])).catch(() => {});
    fetchOrders().then(setRecentOrders).catch(() => {});
  }, []);

  const handleLoadSample = (sample) => {
    setErrorMsg(null);
    setSavedOrder(null);
    setTtsResult(null);
    setStoreId(sample.store_id);
    setSourceLanguage(sample.source_language);
    setSourceType(sample.source_type);
    setRawText(sample.raw_text);
    setActiveStep(1);
  };

  const handleExtractDocument = async () => {
    if (!docFile) return;
    setProcessingState('extracting');
    setErrorMsg(null);
    setSavedOrder(null);
    try {
      const res = await extractDocument(docFile, sourceLanguage);
      setSourceType('handwritten');
      setRawText(res.raw_text || '');
      setActiveStep(2);
      await runResolve(res.raw_text || '', res.items);
    } catch (err) {
      setErrorMsg(err?.response?.data?.detail?.message || err?.response?.data?.detail || err.message);
      setProcessingState('failed');
    }
  };

  const handleTranscribeAudio = async (fileToUse) => {
    const targetFile = fileToUse || audioFile;
    if (!targetFile) return;
    setProcessingState('transcribing');
    setErrorMsg(null);
    setSavedOrder(null);
    try {
      const res = await transcribeAudio(targetFile, sourceLanguage, 'codemix');
      setSourceType('voice');
      setRawText(res.transcript || '');
      setActiveStep(1);
      setProcessingState('idle');
    } catch (err) {
      setErrorMsg(err?.response?.data?.detail?.message || err?.response?.data?.detail || err.message);
      setProcessingState('failed');
    }
  };

  const startRecording = async () => {
    setErrorMsg(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      audioChunksRef.current = [];
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) audioChunksRef.current.push(e.data);
      };
      recorder.onstop = () => {
        const blob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
        const recordedFile = new File([blob], 'voice_order.webm', { type: 'audio/webm' });
        setAudioFile(recordedFile);
        stream.getTracks().forEach((t) => t.stop());
      };
      recorder.start();
      mediaRecorderRef.current = recorder;
      setRecording(true);
    } catch (err) {
      setErrorMsg('Microphone permission denied or unavailable: ' + err.message);
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && recording) {
      mediaRecorderRef.current.stop();
      setRecording(false);
    }
  };

  const runResolve = async (textOverride = null, itemsOverride = null) => {
    setProcessingState('resolving');
    setErrorMsg(null);
    setSavedOrder(null);
    try {
      const res = await resolveOrder({
        store_id: Number(storeId),
        distributor_id: 1,
        source_type: sourceType,
        source_language: sourceLanguage,
        raw_text: itemsOverride ? null : (textOverride ?? rawText),
        items: itemsOverride || null,
        use_sarvam_105b: useSarvam105b && !itemsOverride,
      });
      setResolvedItems(res.items || []);
      setTotals({ subtotal: res.subtotal, gst_total: res.gst_total, grand_total: res.grand_total });
      setReviewReasons(res.review_reasons || []);
      setNeedsReview(Boolean(res.needs_manual_review));
      setActiveStep(3);
      setProcessingState('idle');
    } catch (err) {
      setErrorMsg(err?.response?.data?.detail?.message || err?.response?.data?.detail || err.message);
      setProcessingState('failed');
    }
  };

  const updateRow = (idx, field, value) => {
    setResolvedItems((prev) =>
      prev.map((item, i) => (i === idx ? { ...item, [field]: value } : item))
    );
  };

  const addEmptyRow = () => {
    const first = products[0];
    setResolvedItems((prev) => [
      ...prev,
      {
        sku_code: first?.sku_code || '',
        product_name: first?.name || '',
        raw_text: 'Manual item',
        quantity: 1,
        unit: first?.base_unit || 'packet',
      },
    ]);
  };

  const removeRow = (idx) => {
    setResolvedItems((prev) => prev.filter((_, i) => i !== idx));
  };

  const handleRecalculate = async () => {
    const edited = resolvedItems.map((i) => ({
      raw_text: i.raw_text || i.product_name,
      sku_code: i.sku_code || null,
      product_name: i.product_name,
      quantity: i.quantity === '' || i.quantity === null ? null : Number(i.quantity),
      unit: i.unit || null,
      confidence: i.confidence ?? null,
    }));
    await runResolve(null, edited);
  };

  const handleConfirmOrder = async () => {
    setProcessingState('saving');
    setErrorMsg(null);
    try {
      const payload = {
        store_id: Number(storeId),
        distributor_id: 1,
        source_type: sourceType,
        source_language: sourceLanguage,
        raw_input_text: rawText,
        items: resolvedItems.map((i) => ({
          raw_text: i.raw_text || i.product_name,
          sku_code: i.sku_code || null,
          product_name: i.product_name,
          quantity: i.quantity === '' || i.quantity === null ? null : Number(i.quantity),
          unit: i.unit || null,
          confidence: i.confidence ?? null,
        })),
        confirmed: true,
        idempotency_key: `ui-${storeId}-${Date.now()}`,
      };
      const order = await createOrder(payload);
      setSavedOrder(order);
      setActiveStep(4);
      setProcessingState('completed');
      fetchOrders().then(setRecentOrders).catch(() => {});
    } catch (err) {
      const detail = err?.response?.data?.detail;
      setErrorMsg(detail?.message || (typeof detail === 'string' ? detail : err.message));
      setProcessingState('failed');
    }
  };

  const handleAssessPrism = async () => {
    if (!savedOrder) return;
    setProcessingState('assessing');
    setErrorMsg(null);
    try {
      const res = await assessOrderWithPrism({
        store_id: savedOrder.store_id,
        order_id: savedOrder.id,
        order_amount: savedOrder.grand_total,
        order_notes: savedOrder.raw_input_text || savedOrder.warehouse_ticket_text,
      });
      setPrismResult(res);
      setProcessingState('completed');
    } catch (err) {
      setErrorMsg(err?.response?.data?.detail?.message || err.message);
      setProcessingState('failed');
    }
  };

  const handleCreateTicket = async () => {
    if (!savedOrder) return;
    setProcessingState('translating');
    setErrorMsg(null);
    try {
      const targetLang = sourceLanguage === 'ta-IN' ? 'hi-IN' : 'en-IN';
      const ticket = await createWarehouseTicket({
        order_id: savedOrder.id,
        target_language: targetLang,
        translate_notes: true,
        run_prism: false,
      });
      setWarehouseTicket(ticket);
      setProcessingState('completed');
    } catch (err) {
      setErrorMsg(err?.response?.data?.detail?.message || err.message);
      setProcessingState('failed');
    }
  };

  const handleGenerateConfirmationAudio = async () => {
    if (!savedOrder) return;
    setProcessingState('generating_audio');
    setErrorMsg(null);
    try {
      const isTamil = sourceLanguage === 'ta-IN';
      const speaker = isTamil ? 'gokul_ta_narration' : 'ritu_hi_customer_warm';
      const text = isTamil
        ? `<happy>வணக்கம்! உங்கள் ஆர்டர் எண் ${savedOrder.order_number} உறுதி செய்யப்பட்டது. மொத்த தொகை ${savedOrder.grand_total} ரூபாய்.</happy>`
        : `<happy>नमस्ते! आपका ऑर्डर नंबर ${savedOrder.order_number} कन्फर्म हो गया है। कुल राशि ${savedOrder.grand_total} रुपये है।</happy>`;
      const tts = await generateTTS({
        text,
        language_code: sourceLanguage,
        speaker,
        output_format: 'wav',
        context_type: 'order_confirmation',
      });
      setTtsResult(tts);
      setProcessingState('completed');
    } catch (err) {
      setErrorMsg(err?.response?.data?.detail?.message || err.message);
      setProcessingState('failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Kirana Order Desk</h2>
          <p className="text-sm text-slate-600">
            Convert handwritten chits and regional voice orders into validated, GST-calculated FMCG orders.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {samples.map((s) => (
            <button
              key={s.id}
              type="button"
              onClick={() => handleLoadSample(s)}
              className="rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
            >
              {s.label}
            </button>
          ))}
        </div>
      </div>

      {/* Stepper */}
      <div className="grid grid-cols-5 gap-2">
        {STEPS.map((label, idx) => (
          <div
            key={label}
            className={`rounded-lg px-3 py-2 text-xs font-semibold text-center border ${
              idx === activeStep
                ? 'bg-teal-600 text-white border-teal-600'
                : idx < activeStep
                ? 'bg-teal-50 text-teal-800 border-teal-200'
                : 'bg-white text-slate-500 border-slate-200'
            }`}
          >
            {label}
          </div>
        ))}
      </div>

      {errorMsg && (
        <div className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-sm text-rose-800">
          <AlertTriangle className="h-4 w-4 mt-0.5 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Step 1 & 2: Input & Extraction */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
          <h3 className="text-sm font-semibold text-slate-900">Order Source & Store</h3>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Kirana Store</label>
            <select
              value={storeId}
              onChange={(e) => setStoreId(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {stores.map((s) => (
                <option key={s.id} value={s.id}>{s.name} ({s.city})</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Order Language</label>
            <select
              value={sourceLanguage}
              onChange={(e) => setSourceLanguage(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="ta-IN">Tamil (ta-IN)</option>
              <option value="hi-IN">Hindi (hi-IN)</option>
              <option value="en-IN">English (en-IN)</option>
            </select>
          </div>

          {/* Document AI Upload */}
          <div className="border-t border-slate-100 pt-3 space-y-2">
            <label className="block text-xs font-semibold text-slate-700">Handwritten Chit (Document AI)</label>
            <input
              type="file"
              accept=".jpg,.jpeg,.png,.webp,.pdf"
              onChange={(e) => setDocFile(e.target.files?.[0] || null)}
              className="block w-full text-xs text-slate-600"
            />
            <button
              type="button"
              onClick={handleExtractDocument}
              disabled={!docFile || processingState === 'extracting'}
              className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              {processingState === 'extracting' ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FileImage className="h-3.5 w-3.5" />}
              Extract Document
            </button>
          </div>

          {/* Saaras Voice */}
          <div className="border-t border-slate-100 pt-3 space-y-2">
            <label className="block text-xs font-semibold text-slate-700">Voice Order (Saaras)</label>
            <div className="flex gap-2">
              {!recording ? (
                <button
                  type="button"
                  onClick={startRecording}
                  className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-300 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  <Mic className="h-3.5 w-3.5 text-rose-600" /> Record Voice
                </button>
              ) : (
                <button
                  type="button"
                  onClick={stopRecording}
                  className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg bg-rose-600 px-3 py-2 text-xs font-semibold text-white"
                >
                  <Square className="h-3.5 w-3.5" /> Stop
                </button>
              )}
            </div>
            <input
              type="file"
              accept="audio/*"
              onChange={(e) => setAudioFile(e.target.files?.[0] || null)}
              className="block w-full text-xs text-slate-600"
            />
            <button
              type="button"
              onClick={() => handleTranscribeAudio()}
              disabled={!audioFile || processingState === 'transcribing'}
              className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-teal-600 px-3 py-2 text-xs font-semibold text-white hover:bg-teal-700 disabled:opacity-50"
            >
              {processingState === 'transcribing' ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Upload className="h-3.5 w-3.5" />}
              Transcribe Voice
            </button>
          </div>
        </div>

        {/* Text / Transcript + Resolve */}
        <div className="lg:col-span-2 rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900">Order Text / Editable Transcript</h3>
            <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700">
              <input
                type="checkbox"
                checked={useSarvam105b}
                onChange={(e) => setUseSarvam105b(e.target.checked)}
                className="rounded border-slate-300 text-indigo-600"
              />
              Use Sarvam 105B Intelligence
            </label>
          </div>
          <textarea
            rows={4}
            placeholder="Type order or load a sample, e.g.: 2 case Surf Excel 1kg, 5 box Parle-G, 3 bag Aashirvaad Atta 5kg"
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            className="w-full rounded-lg border border-slate-300 p-3 text-sm focus:border-teal-500 focus:outline-none"
          />
          <div className="flex items-center justify-between">
            <span className="text-xs text-slate-500">
              Source: <strong>{sourceType}</strong> · Status: <strong className="capitalize">{processingState}</strong>
            </span>
            <button
              type="button"
              onClick={() => runResolve()}
              disabled={!rawText.trim() || processingState === 'resolving'}
              className="inline-flex items-center gap-2 rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-700 disabled:opacity-50"
            >
              {processingState === 'resolving' ? <Loader2 className="h-4 w-4 animate-spin" /> : <ClipboardList className="h-4 w-4" />}
              Resolve SKUs & Calculate GST
            </button>
          </div>

          {/* Editable Order Table */}
          {resolvedItems.length > 0 && (
            <div className="pt-2 space-y-3">
              <div className="flex items-center justify-between">
                <h4 className="text-sm font-semibold text-slate-900">
                  Resolved Order Items ({resolvedItems.length})
                </h4>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={addEmptyRow}
                    className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    <Plus className="h-3.5 w-3.5" /> Add Item
                  </button>
                  <button
                    type="button"
                    onClick={handleRecalculate}
                    className="inline-flex items-center gap-1 rounded border border-indigo-300 bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700 hover:bg-indigo-100"
                  >
                    <RefreshCw className="h-3.5 w-3.5" /> Re-calculate
                  </button>
                </div>
              </div>

              {needsReview && (
                <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900 space-y-1">
                  <div className="font-semibold flex items-center gap-1.5">
                    <AlertTriangle className="h-4 w-4 text-amber-600" />
                    Manual Review Required Before Confirmation
                  </div>
                  <ul className="list-disc pl-5">
                    {reviewReasons.map((r, i) => <li key={i}>{r}</li>)}
                  </ul>
                </div>
              )}

              <div className="overflow-x-auto border border-slate-200 rounded-lg">
                <table className="min-w-full divide-y divide-slate-200 text-xs">
                  <thead className="bg-slate-50 text-slate-600">
                    <tr>
                      <th className="px-3 py-2 text-left">Catalog SKU</th>
                      <th className="px-3 py-2 text-left">Qty</th>
                      <th className="px-3 py-2 text-left">Unit</th>
                      <th className="px-3 py-2 text-right">Base Units</th>
                      <th className="px-3 py-2 text-right">GST %</th>
                      <th className="px-3 py-2 text-right">Total (₹)</th>
                      <th className="px-3 py-2 text-center">Status</th>
                      <th className="px-3 py-2"></th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-white">
                    {resolvedItems.map((item, idx) => (
                      <tr key={idx} className={item.needs_review ? 'bg-amber-50/40' : ''}>
                        <td className="px-3 py-2">
                          <select
                            value={item.sku_code || ''}
                            onChange={(e) => {
                              const p = products.find((pr) => pr.sku_code === e.target.value);
                              updateRow(idx, 'sku_code', e.target.value);
                              if (p) updateRow(idx, 'product_name', p.name);
                            }}
                            className="w-48 rounded border border-slate-300 px-2 py-1 text-xs"
                          >
                            <option value="">-- Unmatched ({item.product_name}) --</option>
                            {products.map((p) => (
                              <option key={p.sku_code} value={p.sku_code}>
                                {p.sku_code}: {p.name}
                              </option>
                            ))}
                          </select>
                        </td>
                        <td className="px-3 py-2">
                          <input
                            type="number"
                            min="0"
                            step="1"
                            value={item.quantity ?? ''}
                            onChange={(e) => updateRow(idx, 'quantity', e.target.value)}
                            className="w-16 rounded border border-slate-300 px-2 py-1 text-xs"
                          />
                        </td>
                        <td className="px-3 py-2">
                          <select
                            value={item.unit || 'packet'}
                            onChange={(e) => updateRow(idx, 'unit', e.target.value)}
                            className="rounded border border-slate-300 px-2 py-1 text-xs"
                          >
                            {UNIT_OPTIONS.map((u) => (
                              <option key={u} value={u}>{u}</option>
                            ))}
                          </select>
                        </td>
                        <td className="px-3 py-2 text-right font-mono">{item.normalized_units ?? 0}</td>
                        <td className="px-3 py-2 text-right">{item.gst_rate ?? 0}%</td>
                        <td className="px-3 py-2 text-right font-semibold">₹{(item.line_total ?? 0).toFixed(2)}</td>
                        <td className="px-3 py-2 text-center">
                          <span
                            className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                              item.match_status === 'matched' && !item.needs_review
                                ? 'bg-teal-50 text-teal-700'
                                : 'bg-amber-100 text-amber-800'
                            }`}
                          >
                            {item.match_status}
                            {item.confidence != null ? ` (${Math.round(item.confidence * 100)}%)` : ''}
                          </span>
                        </td>
                        <td className="px-3 py-2 text-right">
                          <button type="button" onClick={() => removeRow(idx)} className="text-slate-400 hover:text-rose-600">
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Totals & Confirm */}
              <div className="flex flex-wrap items-center justify-between gap-4 rounded-lg bg-slate-50 p-4 border border-slate-200">
                <div className="text-xs space-y-1 text-slate-600">
                  <div>Subtotal: <strong>₹{totals.subtotal.toFixed(2)}</strong></div>
                  <div>GST Total: <strong>₹{totals.gst_total.toFixed(2)}</strong></div>
                  <div className="text-sm font-bold text-slate-900">Grand Total: ₹{totals.grand_total.toFixed(2)}</div>
                  {disclaimer && <div className="text-[11px] text-slate-400">{disclaimer}</div>}
                </div>

                <div className="flex gap-3">
                  <button
                    type="button"
                    onClick={handleConfirmOrder}
                    disabled={needsReview || processingState === 'saving'}
                    className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
                  >
                    <CheckCircle2 className="h-4 w-4" />
                    Confirm & Save Order
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Confirmation, Prism, Warehouse Ticket & Bulbul Audio */}
          {savedOrder && (
            <div className="rounded-xl border border-teal-200 bg-teal-50/60 p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="text-sm font-semibold text-teal-900">
                  Order Confirmed: {savedOrder.order_number} (₹{savedOrder.grand_total})
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={handleAssessPrism}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-amber-600 px-3 py-2 text-xs font-semibold text-white hover:bg-amber-700"
                  >
                    Assess Prism Credit/Urgency
                  </button>
                  <button
                    type="button"
                    onClick={handleCreateTicket}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
                  >
                    Create & Translate Ticket
                  </button>
                  <button
                    type="button"
                    onClick={handleGenerateConfirmationAudio}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-2 text-xs font-semibold text-white hover:bg-teal-700"
                  >
                    <Volume2 className="h-4 w-4" />
                    Bulbul Confirmation
                  </button>
                </div>
              </div>
              <div className="text-xs text-slate-700 font-mono bg-white rounded p-2 border border-teal-100">
                {savedOrder.warehouse_ticket_text}
              </div>

              {prismResult && (
                <div className="rounded-lg border border-amber-200 bg-white p-3 text-xs space-y-1">
                  <div className="font-semibold text-amber-900">
                    Sarvam Prism: Credit Risk = {prismResult.credit_risk?.classification?.toUpperCase()}
                    {prismResult.credit_risk?.probability != null && ` (${Math.round(prismResult.credit_risk.probability * 100)}%)`}
                    {' · '}Urgency = {prismResult.urgency?.classification?.toUpperCase()}
                    {prismResult.urgency?.probability != null && ` (${Math.round(prismResult.urgency.probability * 100)}%)`}
                  </div>
                  <div className="text-slate-700">
                    Recommended Strategy: <strong>{prismResult.recommended_strategy}</strong> ({prismResult.recommended_voice})
                  </div>
                  <div className="text-slate-500">{prismResult.credit_risk?.reason}</div>
                </div>
              )}

              {warehouseTicket && (
                <div className="rounded-lg border border-indigo-200 bg-white p-3 text-xs space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-indigo-900">
                      Warehouse Ticket {warehouseTicket.ticket_number} ({warehouseTicket.status})
                    </span>
                    <button
                      type="button"
                      onClick={() => navigator.clipboard?.writeText(warehouseTicket.translated_notes || '')}
                      className="rounded border border-slate-200 px-2 py-0.5 text-[11px] font-medium text-slate-700 hover:bg-slate-50"
                    >
                      Copy Translated Ticket
                    </button>
                  </div>
                  <div className="text-slate-500">Original ({warehouseTicket.store_language}): {warehouseTicket.original_notes}</div>
                  <div className="text-slate-900 font-medium">
                    Translated ({warehouseTicket.target_language}): {warehouseTicket.translated_notes}
                  </div>
                </div>
              )}

              {ttsResult?.chunks?.[0] && (
                <AudioPlayerCard
                  title="Order Confirmation Audio"
                  audioUrl={ttsResult.chunks[0].audio_url}
                  speaker={ttsResult.speaker}
                  requestId={ttsResult.chunks[0].request_id}
                  warnings={ttsResult.chunks[0].warnings}
                  latencyMs={ttsResult.chunks[0].latency_ms}
                />
              )}
            </div>
          )}
        </div>
      </div>

      {/* Recent Orders & Catalog Quick Stock */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-slate-900 mb-3">Order History & Lifecycle ({recentOrders.length})</h3>
          {recentOrders.length === 0 ? (
            <div className="text-xs text-slate-500">No orders yet for your store.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-xs">
                <thead className="bg-slate-50 text-slate-600">
                  <tr>
                    <th className="px-3 py-2 text-left">Order #</th>
                    <th className="px-3 py-2 text-left">Store</th>
                    <th className="px-3 py-2 text-right">Grand Total</th>
                    <th className="px-3 py-2 text-center">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {recentOrders.slice(0, 8).map((o) => (
                    <tr key={o.id}>
                      <td className="px-3 py-2 font-mono font-semibold text-slate-800">{o.order_number}</td>
                      <td className="px-3 py-2">{o.store_name}</td>
                      <td className="px-3 py-2 text-right font-semibold">₹{Number(o.grand_total).toFixed(2)}</td>
                      <td className="px-3 py-2 text-center">
                        <span className="rounded bg-teal-50 border border-teal-200 px-2 py-0.5 font-semibold text-teal-800">{o.status}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-slate-900">FMCG Catalog & Live Stock ({products.length} SKUs)</h3>
            {disclaimer && <span className="text-[11px] text-slate-400">{disclaimer}</span>}
          </div>
          <div className="max-h-60 overflow-y-auto divide-y divide-slate-100 text-xs">
            {products.map((p) => (
              <div key={p.id} className="py-2 flex items-center justify-between">
                <div>
                  <div className="font-medium text-slate-900">{p.name}</div>
                  <div className="text-slate-500">{p.sku_code} · {p.pack_size} · GST {p.gst_rate}%</div>
                </div>
                <div className="text-right">
                  <div className="font-semibold text-slate-800">₹{p.unit_price} / {p.base_unit}</div>
                  <div className={p.stock_qty < 300 ? 'text-amber-600 font-semibold' : 'text-teal-700'}>
                    Stock: {p.stock_qty}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
