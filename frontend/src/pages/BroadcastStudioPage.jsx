import React, { useEffect, useState } from 'react';
import { Megaphone, Sparkles, Loader2, AlertCircle } from 'lucide-react';
import { fetchProVoices, fetchStores, generateTTS } from '../services/api';
import AudioPlayerCard from '../components/AudioPlayerCard';

const SCENARIOS = [
  {
    id: 'festive',
    label: 'Festive Scheme Promotion',
    defaultLang: 'hi-IN',
    defaultVoice: 'ishita_hi_ads_informal',
    defaultScript:
      '<happy>नमस्ते राजेश जी! दिवाली स्पेशल ऑफर में सर्फ एक्सेल और पारले-जी के कार्टन पर आठ प्रतिशत की अतिरिक्त छूट मिल रही है। आज ही ऑर्डर बुक करें!</happy>',
  },
  {
    id: 'stockout',
    label: 'Stockout Apology',
    defaultLang: 'ta-IN',
    defaultVoice: 'gokul_ta_narration',
    defaultScript:
      '<sad>வணக்கம் கார்த்திக் சார், [SIGH] இன்று ஆசீர்வாத் ஆட்டா ஐந்து கிலோ பைகள் கையிருப்பில் இல்லை. நாளை காலை முதல் பேட்ச் உங்கள் கடைக்கு அனுப்பி வைக்கப்படும்.</sad>',
  },
  {
    id: 'khata',
    label: 'Khata Payment Reminder',
    defaultLang: 'hi-IN',
    defaultVoice: 'roopa_hi_recovery',
    defaultScript:
      'नमस्ते सुरेश जी, महालक्ष्मी प्रोविजन स्टोर का पिछला बकाया अड़तीस हजार पांच सौ रुपये इस सप्ताह देय है। कृपया यूपीआई या एनईएफटी से भुगतान कर दें।',
  },
];

export default function BroadcastStudioPage() {
  const [scenario, setScenario] = useState(SCENARIOS[0].id);
  const [stores, setStores] = useState([]);
  const [selectedStoreId, setSelectedStoreId] = useState('');
  const [voices, setVoices] = useState([]);
  const [languageCode, setLanguageCode] = useState(SCENARIOS[0].defaultLang);
  const [speaker, setSpeaker] = useState(SCENARIOS[0].defaultVoice);
  const [script, setScript] = useState(SCENARIOS[0].defaultScript);
  const [status, setStatus] = useState('idle');
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);

  useEffect(() => {
    fetchStores().then((s) => {
      setStores(s);
      if (s.length) setSelectedStoreId(String(s[0].id));
    }).catch(() => {});
    fetchProVoices().then((v) => setVoices(v.voices || [])).catch(() => {});
  }, []);

  const handleScenarioChange = (id) => {
    setScenario(id);
    const found = SCENARIOS.find((s) => s.id === id);
    if (found) {
      setLanguageCode(found.defaultLang);
      setSpeaker(found.defaultVoice);
      setScript(found.defaultScript);
    }
  };

  const handleGenerate = async () => {
    setStatus('generating');
    setError(null);
    setResult(null);
    try {
      const data = await generateTTS({
        text: script,
        language_code: languageCode,
        speaker,
        output_format: 'wav',
        context_type: `broadcast_${scenario}`,
      });
      setResult(data);
      setStatus('completed');
    } catch (err) {
      setError(err?.response?.data?.detail?.message || err?.response?.data?.message || err.message);
      setStatus('failed');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900">Distributor Broadcast Studio</h2>
        <p className="text-sm text-slate-600">
          Create expressive Bulbul v4 Pro audio campaigns in native Indic scripts for kirana partners.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Scenario</label>
              <select
                value={scenario}
                onChange={(e) => handleScenarioChange(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {SCENARIOS.map((s) => (
                  <option key={s.id} value={s.id}>{s.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Target Store</label>
              <select
                value={selectedStoreId}
                onChange={(e) => setSelectedStoreId(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {stores.map((s) => (
                  <option key={s.id} value={s.id}>{s.name} ({s.city})</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Language</label>
              <select
                value={languageCode}
                onChange={(e) => setLanguageCode(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="hi-IN">Hindi (hi-IN)</option>
                <option value="ta-IN">Tamil (ta-IN)</option>
                <option value="en-IN">English (en-IN)</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Bulbul v4 Pro Voice</label>
            <select
              value={speaker}
              onChange={(e) => setSpeaker(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {voices.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.label} — {v.role}
                </option>
              ))}
            </select>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="text-xs font-semibold text-slate-700">Native-Script Broadcast Script</label>
              <span className="text-xs text-slate-500">{script.length} chars (auto-chunked at 500)</span>
            </div>
            <textarea
              rows={5}
              value={script}
              onChange={(e) => setScript(e.target.value)}
              className="w-full rounded-lg border border-slate-300 p-3 text-sm font-sans focus:border-teal-500 focus:outline-none"
            />
          </div>

          <button
            type="button"
            onClick={handleGenerate}
            disabled={status === 'generating' || !script.trim()}
            className="inline-flex items-center gap-2 rounded-lg bg-teal-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-teal-700 disabled:opacity-50 transition"
          >
            {status === 'generating' ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Megaphone className="h-4 w-4" />
            )}
            {status === 'generating' ? 'Generating Audio...' : 'Generate Broadcast Audio'}
          </button>

          {error && (
            <div className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">
              <AlertCircle className="h-4 w-4 mt-0.5 shrink-0" />
              <span>{error}</span>
            </div>
          )}
        </div>

        <div className="space-y-4">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 mb-2">
              <Sparkles className="h-4 w-4 text-indigo-600" />
              Output Status: <span className="capitalize text-teal-700">{status}</span>
            </div>
            <p className="text-xs text-slate-500">
              Uses <code className="bg-slate-100 px-1 rounded">bulbul:v4-pro</code> strictly with sentence-aware 500-char chunking.
            </p>
          </div>

          {result?.chunks?.map((chunk) => (
            <AudioPlayerCard
              key={chunk.chunk_index}
              title="Broadcast Audio"
              audioUrl={chunk.audio_url}
              speaker={result.speaker}
              requestId={chunk.request_id}
              warnings={chunk.warnings}
              latencyMs={chunk.latency_ms}
              chunkIndex={chunk.chunk_index}
            />
          ))}
        </div>
      </div>
    </div>
  );
}
