import React, { useEffect, useState } from 'react';
import { FlaskConical, Play, Layers, AlertCircle, Loader2 } from 'lucide-react';
import {
  fetchProVoices,
  generateMultiTakeTTS,
  generateTTS,
  previewTTSChunks,
} from '../services/api';
import AudioPlayerCard from '../components/AudioPlayerCard';

const FMCG_SAMPLES = [
  { label: 'Surf Excel (Hi)', lang: 'hi-IN', text: '<happy>श्री मुरुगन स्टोर्स के लिए दो केस Surf Excel 1kg कन्फर्म हो गया है।</happy>' },
  { label: 'Parle-G & Maggi (Hi)', lang: 'hi-IN', text: 'पांच बॉक्स Parle-G और दस पैकेट Maggi कल सुबह डिलीवर होंगे।' },
  { label: 'Aashirvaad & Tata Salt (Ta)', lang: 'ta-IN', text: '<happy>காவேரி சூப்பர் மார்ட்: Aashirvaad Atta 5kg மற்றும் Tata Salt 1kg ஆர்டர் தயார்.</happy>' },
  { label: 'Britannia Good Day (En)', lang: 'en-IN', text: '<happy>Confirmed 5 boxes of Britannia Good Day Cashew 100g. [LAUGH] Dispatching today!</happy>' },
];

export default function BulbulLabPage() {
  const [voices, setVoices] = useState([]);
  const [emotionTags, setEmotionTags] = useState([]);
  const [soundTags, setSoundTags] = useState([]);
  const [text, setText] = useState(FMCG_SAMPLES[0].text);
  const [languageCode, setLanguageCode] = useState('hi-IN');
  const [speaker, setSpeaker] = useState('ritu_hi_customer_warm');
  const [outputFormat, setOutputFormat] = useState('wav');
  const [useDictId, setUseDictId] = useState(false);
  const [dictId, setDictId] = useState('');
  const [takes, setTakes] = useState(2);

  const [chunkPreview, setChunkPreview] = useState(null);
  const [status, setStatus] = useState('idle');
  const [error, setError] = useState(null);
  const [singleResult, setSingleResult] = useState(null);
  const [multiResult, setMultiResult] = useState(null);

  useEffect(() => {
    fetchProVoices()
      .then((data) => {
        setVoices(data.voices || []);
        setEmotionTags(data.emotion_tags || []);
        setSoundTags(data.sound_tags || []);
      })
      .catch(() => {});
  }, []);

  const insertTag = (tag) => setText((prev) => `${prev} ${tag}`.trim());

  const handlePreviewChunks = async () => {
    setError(null);
    try {
      const data = await previewTTSChunks({
        text,
        language_code: languageCode,
        speaker,
        output_format: outputFormat,
      });
      setChunkPreview(data);
    } catch (err) {
      setError(err?.response?.data?.detail || err.message);
    }
  };

  const handleSingleRun = async () => {
    setStatus('generating');
    setError(null);
    setMultiResult(null);
    setSingleResult(null);
    try {
      const data = await generateTTS({
        text,
        language_code: languageCode,
        speaker,
        output_format: outputFormat,
        dict_id: useDictId ? dictId : null,
        context_type: 'lab_single',
      });
      setSingleResult(data);
      setStatus('completed');
    } catch (err) {
      setError(err?.response?.data?.detail?.message || err?.response?.data?.message || err.message);
      setStatus('failed');
    }
  };

  const handleMultiTakeRun = async () => {
    setStatus('generating');
    setError(null);
    setSingleResult(null);
    setMultiResult(null);
    try {
      const data = await generateMultiTakeTTS({
        text,
        language_code: languageCode,
        speaker,
        takes,
        output_format: outputFormat,
        dict_id: useDictId ? dictId : null,
      });
      setMultiResult(data);
      setStatus('completed');
    } catch (err) {
      setError(err?.response?.data?.detail?.message || err?.response?.data?.message || err.message);
      setStatus('failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Bulbul v4 Pro Stress-Test Lab</h2>
          <p className="text-sm text-slate-600">
            Test <code className="bg-slate-200 px-1.5 py-0.5 rounded text-xs">bulbul:v4-pro</code> chunking, emotion tags, FMCG pronunciation, and multi-take latency.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {FMCG_SAMPLES.map((s) => (
            <button
              key={s.label}
              type="button"
              onClick={() => {
                setText(s.text);
                setLanguageCode(s.lang);
              }}
              className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              {s.label}
            </button>
          ))}
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Language</label>
            <select
              value={languageCode}
              onChange={(e) => setLanguageCode(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="hi-IN">hi-IN (Hindi)</option>
              <option value="ta-IN">ta-IN (Tamil)</option>
              <option value="en-IN">en-IN (English)</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Pro Speaker</label>
            <select
              value={speaker}
              onChange={(e) => setSpeaker(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {voices.map((v) => (
                <option key={v.id} value={v.id}>{v.label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Format</label>
            <select
              value={outputFormat}
              onChange={(e) => setOutputFormat(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="wav">WAV</option>
              <option value="mp3">MP3</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Multi-Take Count</label>
            <select
              value={takes}
              onChange={(e) => setTakes(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value={2}>2 Takes</option>
              <option value={3}>3 Takes</option>
            </select>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-4 pt-1">
          <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={useDictId}
              onChange={(e) => setUseDictId(e.target.checked)}
              className="rounded border-slate-300 text-teal-600"
            />
            Enable <code className="bg-slate-100 px-1 rounded">dict_id</code>
          </label>
          {useDictId && (
            <input
              type="text"
              placeholder="Enter Sarvam Dictionary ID..."
              value={dictId}
              onChange={(e) => setDictId(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs w-64"
            />
          )}
        </div>

        {/* Tag Pills */}
        <div className="flex flex-wrap gap-1.5">
          {emotionTags.map((tag) => (
            <button
              key={tag}
              type="button"
              onClick={() => insertTag(`<${tag}>...</${tag}>`)}
              className="rounded bg-indigo-50 px-2 py-1 text-xs font-mono text-indigo-700 hover:bg-indigo-100"
            >
              &lt;{tag}&gt;
            </button>
          ))}
          {soundTags.map((tag) => (
            <button
              key={tag}
              type="button"
              onClick={() => insertTag(`[${tag}]`)}
              className="rounded bg-teal-50 px-2 py-1 text-xs font-mono text-teal-700 hover:bg-teal-100"
            >
              [{tag}]
            </button>
          ))}
        </div>

        <div>
          <div className="flex justify-between text-xs mb-1">
            <span className="font-semibold text-slate-700">Test Script</span>
            <span className={text.length > 500 ? 'font-semibold text-amber-600' : 'text-slate-500'}>
              {text.length} / 500 chars {text.length > 500 ? '(will auto-chunk)' : ''}
            </span>
          </div>
          <textarea
            rows={4}
            value={text}
            onChange={(e) => setText(e.target.value)}
            className="w-full rounded-lg border border-slate-300 p-3 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </div>

        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={handlePreviewChunks}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <Layers className="h-4 w-4" />
            Preview Chunks
          </button>
          <button
            type="button"
            onClick={handleSingleRun}
            disabled={status === 'generating'}
            className="inline-flex items-center gap-2 rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-700 disabled:opacity-50"
          >
            {status === 'generating' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            Run Single Take
          </button>
          <button
            type="button"
            onClick={handleMultiTakeRun}
            disabled={status === 'generating'}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            <FlaskConical className="h-4 w-4" />
            Generate {takes} Takes
          </button>
        </div>

        {error && (
          <div className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">
            <AlertCircle className="h-4 w-4 mt-0.5 shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </div>

      {chunkPreview && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-2">
          <h3 className="text-sm font-semibold text-slate-900">
            Chunk Preview ({chunkPreview.chunk_count} chunks, max {chunkPreview.max_chars} chars)
          </h3>
          {chunkPreview.chunks.map((c) => (
            <div key={c.index} className="rounded-lg bg-slate-50 p-3 text-xs border border-slate-200">
              <div className="font-semibold text-slate-600 mb-1">
                Chunk #{c.index + 1} · {c.char_count} chars
              </div>
              <div className="font-mono text-slate-800 break-words">{c.text}</div>
            </div>
          ))}
        </div>
      )}

      {singleResult && (
        <div className="space-y-3">
          <h3 className="text-sm font-semibold text-slate-700">
            Single Take Result — Total Latency: {singleResult.total_latency_ms} ms
          </h3>
          {singleResult.chunks.map((c) => (
            <AudioPlayerCard
              key={c.chunk_index}
              title="Bulbul v4 Pro Output"
              audioUrl={c.audio_url}
              speaker={singleResult.speaker}
              requestId={c.request_id}
              warnings={c.warnings}
              latencyMs={c.latency_ms}
              chunkIndex={c.chunk_index}
            />
          ))}
        </div>
      )}

      {multiResult && (
        <div className="space-y-4">
          <h3 className="text-sm font-semibold text-slate-700">
            Multi-Take Comparison ({multiResult.takes_requested} Takes)
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {multiResult.takes.map((t) => (
              <div key={t.take_number} className="space-y-2">
                {t.chunks.map((c) => (
                  <AudioPlayerCard
                    key={`${t.take_number}-${c.chunk_index}`}
                    title={`Take #${t.take_number}`}
                    audioUrl={c.audio_url}
                    speaker={t.speaker}
                    requestId={c.request_id}
                    warnings={c.warnings}
                    latencyMs={c.latency_ms}
                    chunkIndex={c.chunk_index}
                  />
                ))}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
