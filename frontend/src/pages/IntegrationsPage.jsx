import React, { useEffect, useState } from 'react';
import { Boxes, ExternalLink, CheckCircle2, Clock, AlertCircle, Globe, Languages, Volume2, Loader2 } from 'lucide-react';
import { fetchLanguageMatrix, fetchSarvamIntegrations, generateTTS, translateText } from '../services/api';
import AudioPlayerCard from '../components/AudioPlayerCard';

const STATUS_BADGE = {
  LIVE_VERIFIED: 'bg-teal-100 text-teal-800 border-teal-200',
  IMPLEMENTED_NOT_LIVE_VERIFIED: 'bg-indigo-100 text-indigo-800 border-indigo-200',
  DISCOVERY: 'bg-amber-100 text-amber-800 border-amber-200',
  PLANNED: 'bg-slate-100 text-slate-700 border-slate-200',
  DISABLED: 'bg-rose-100 text-rose-700 border-rose-200',
};

export default function IntegrationsPage() {
  const [products, setProducts] = useState([]);
  const [languages, setLanguages] = useState([]);
  const [demoLang, setDemoLang] = useState('ta-IN');
  const [demoInput, setDemoInput] = useState('Store: Sri Murugan Stores | 2 case Surf Excel 1kg (FMCG-001), 5 box Parle-G (FMCG-002)');
  const [demoTranslated, setDemoTranslated] = useState(null);
  const [demoAudio, setDemoAudio] = useState(null);
  const [demoLoading, setDemoLoading] = useState(false);
  const [demoError, setDemoError] = useState(null);

  useEffect(() => {
    fetchSarvamIntegrations().then(setProducts).catch(() => {});
    fetchLanguageMatrix().then(setLanguages).catch(() => {});
  }, []);

  const selectedLangMeta = languages.find((l) => l.code === demoLang);

  const handleRunLangDemo = async () => {
    setDemoLoading(true);
    setDemoError(null);
    setDemoTranslated(null);
    setDemoAudio(null);
    try {
      const tr = await translateText({
        text: demoInput,
        source_language: 'en-IN',
        target_language: demoLang,
        scenario: 'language_matrix_demo',
      });
      setDemoTranslated(tr);
      if (selectedLangMeta?.bulbul_v4_pro && selectedLangMeta?.verified_pro_voices?.length) {
        const tts = await generateTTS({
          text: tr.translated_text.slice(0, 480),
          language_code: demoLang,
          speaker: selectedLangMeta.verified_pro_voices[0],
          output_format: 'wav',
          context_type: 'language_demo',
        });
        setDemoAudio(tts);
      }
    } catch (err) {
      setDemoError(err?.response?.data?.detail?.message || err?.response?.data?.detail || err.message);
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Sarvam AI Ecosystem Registry</h2>
          <p className="text-sm text-slate-600">
            6 active KiranaVaani Pro integrations and 5 planned Sarvam ecosystem products.
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-900 px-3 py-1 text-xs font-semibold text-white">
          <Boxes className="h-3.5 w-3.5 text-teal-400" />
          {products.length} Sarvam Products Tracked
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {products.map((p) => (
          <div key={p.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm flex flex-col justify-between space-y-3">
            <div className="space-y-2">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="text-sm font-bold text-slate-900">{p.name}</div>
                  <div className="text-[11px] text-slate-500">{p.category}</div>
                </div>
                <span className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${STATUS_BADGE[p.status] || STATUS_BADGE.PLANNED}`}>
                  {p.status}
                </span>
              </div>

              <p className="text-xs text-slate-600">{p.purpose}</p>

              <div className="text-[11px] space-y-1 pt-1 text-slate-600">
                <div className="flex items-center gap-1.5">
                  {p.enabled ? <CheckCircle2 className="h-3.5 w-3.5 text-teal-600" /> : <Clock className="h-3.5 w-3.5 text-slate-400" />}
                  <span>{p.enabled ? 'Enabled' : 'Disabled'} · {p.planned_phase}</span>
                </div>
                {p.sdk_method && (
                  <div className="font-mono text-[10px] bg-slate-50 rounded px-2 py-1 border border-slate-200 truncate">
                    {p.sdk_method}
                  </div>
                )}
                {p.metrics?.total_calls > 0 && (
                  <div className="text-teal-700 font-medium">
                    Calls: {p.metrics.total_calls} ({p.metrics.success_calls} ok) · Avg {p.metrics.avg_latency_ms} ms
                  </div>
                )}
                {p.known_limitations && (
                  <div className="flex items-start gap-1 text-[10px] text-amber-700">
                    <AlertCircle className="h-3 w-3 mt-0.5 shrink-0" />
                    <span>{p.known_limitations}</span>
                  </div>
                )}
              </div>
            </div>

            <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-[11px]">
              <span className="text-slate-400">Live Verified: {p.live_verified ? 'Yes' : 'No'}</span>
              <a
                href={p.docs_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 font-semibold text-indigo-600 hover:underline"
              >
                Docs <ExternalLink className="h-3 w-3" />
              </a>
            </div>
          </div>
        ))}
      </div>

      {/* Interactive 10-Language Demo */}
      <div className="rounded-xl border border-indigo-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex items-center gap-2">
          <Languages className="h-5 w-5 text-teal-600" />
          <h3 className="text-sm font-bold text-slate-900">Interactive 10+ Language Demonstration (Mayura + Verified Bulbul)</h3>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Target Indian Language</label>
            <select
              value={demoLang}
              onChange={(e) => setDemoLang(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {languages.map((l) => (
                <option key={l.code} value={l.code}>{l.name} ({l.code})</option>
              ))}
            </select>
          </div>
          <div className="md:col-span-2">
            <label className="block text-xs font-semibold text-slate-700 mb-1">Order Text (SKU & Brand Preservation)</label>
            <input
              type="text"
              value={demoInput}
              onChange={(e) => setDemoInput(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <span className="text-xs text-slate-500">
            {selectedLangMeta?.bulbul_v4_pro
              ? `Verified Bulbul v4 Pro voice: ${selectedLangMeta.verified_pro_voices[0]}`
              : 'Mayura translation verified; Bulbul v4 Pro voice not yet verified for this language.'}
          </span>
          <button
            type="button"
            onClick={handleRunLangDemo}
            disabled={demoLoading}
            className="inline-flex items-center gap-2 rounded-lg bg-teal-600 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-700 disabled:opacity-50"
          >
            {demoLoading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Volume2 className="h-3.5 w-3.5" />}
            Run Language Demo
          </button>
        </div>
        {demoError && <div className="text-xs text-rose-700 bg-rose-50 border border-rose-200 rounded p-2.5">{demoError}</div>}
        {demoTranslated && (
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-xs space-y-1">
            <div className="font-semibold text-slate-700">Mayura Output ({demoTranslated.target_language} · {demoTranslated.latency_ms} ms):</div>
            <div className="text-slate-900 font-medium">{demoTranslated.translated_text}</div>
          </div>
        )}
        {demoAudio?.chunks?.[0] && (
          <AudioPlayerCard
            title={`Bulbul v4 Pro (${demoLang})`}
            audioUrl={demoAudio.chunks[0].audio_url}
            speaker={demoAudio.speaker}
            requestId={demoAudio.chunks[0].request_id}
            latencyMs={demoAudio.chunks[0].latency_ms}
          />
        )}
      </div>

      {/* Verified 11-Language Capability Matrix */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
        <div className="flex items-center gap-2">
          <Globe className="h-5 w-5 text-indigo-600" />
          <h3 className="text-sm font-bold text-slate-900">
            Multilingual Capability Matrix (Verified Live Capabilities Only)
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 text-slate-600">
              <tr>
                <th className="px-3 py-2 text-left">Language</th>
                <th className="px-3 py-2 text-center">Saaras STT</th>
                <th className="px-3 py-2 text-center">Mayura Translate</th>
                <th className="px-3 py-2 text-center">Sarvam 105B</th>
                <th className="px-3 py-2 text-center">Bulbul v4 Pro</th>
                <th className="px-3 py-2 text-center">Verified E2E</th>
                <th className="px-3 py-2 text-left">Verified Pro Voices</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {languages.map((l) => (
                <tr key={l.code}>
                  <td className="px-3 py-2 font-semibold text-slate-800">{l.name} ({l.code})</td>
                  <td className="px-3 py-2 text-center">{l.saaras_stt ? '✅' : '—'}</td>
                  <td className="px-3 py-2 text-center">{l.mayura_translate ? '✅' : '—'}</td>
                  <td className="px-3 py-2 text-center">{l.sarvam_105b ? '✅' : '—'}</td>
                  <td className="px-3 py-2 text-center">{l.bulbul_v4_pro ? '✅' : '—'}</td>
                  <td className="px-3 py-2 text-center">{l.verified_e2e ? '✅' : '—'}</td>
                  <td className="px-3 py-2 font-mono text-[11px] text-slate-600">
                    {l.verified_pro_voices?.length ? l.verified_pro_voices.join(', ') : 'None verified yet'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
