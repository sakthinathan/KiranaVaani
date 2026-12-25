import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  Download,
  FlaskConical,
  History,
  Layers,
  Loader2,
  Play,
  Star,
  Trash2,
} from 'lucide-react';
import {
  commentLabSession,
  createLabSession,
  deleteLabSession,
  fetchLabSessionDetail,
  fetchLabSessions,
  fetchProVoices,
  fetchPronunciationCases,
  previewTTSChunks,
  rateLabTake,
  resolveApiUrl,
  runChunkingStressTests,
} from '../services/api';
import AudioPlayerCard from '../components/AudioPlayerCard';

export default function BulbulLabPage() {
  const [voices, setVoices] = useState([]);
  const [emotionTags, setEmotionTags] = useState([]);
  const [soundTags, setSoundTags] = useState([]);
  const [pronCases, setPronCases] = useState([]);

  const [testName, setTestName] = useState('FMCG Pronunciation & Multi-Take');
  const [testCategory, setTestCategory] = useState('pronunciation');
  const [languageCode, setLanguageCode] = useState('hi-IN');
  const [speaker, setSpeaker] = useState('ritu_hi_customer_warm');
  const [outputFormat, setOutputFormat] = useState('wav');
  const [useDictId, setUseDictId] = useState(false);
  const [dictId, setDictId] = useState('');
  const [takesCount, setTakesCount] = useState(2);
  const [text, setText] = useState('<happy>श्री मुरुगन स्टोर्स के लिए दो केस Surf Excel 1kg कन्फर्म हो गया है।</happy>');

  const [chunkPreview, setChunkPreview] = useState(null);
  const [chunkSuite, setChunkSuite] = useState(null);
  const [status, setStatus] = useState('idle');
  const [error, setError] = useState(null);

  const [activeSession, setActiveSession] = useState(null);
  const [sessions, setSessions] = useState([]);

  // Human feedback form state
  const [feedbackExpected, setFeedbackExpected] = useState('');
  const [feedbackObserved, setFeedbackObserved] = useState('');
  const [feedbackSteps, setFeedbackSteps] = useState('');
  const [feedbackSuggestion, setFeedbackSuggestion] = useState('');
  const [feedbackSeverity, setFeedbackSeverity] = useState('medium');
  const [takeComments, setTakeComments] = useState({});

  const loadHistory = () => {
    fetchLabSessions().then(setSessions).catch(() => {});
  };

  useEffect(() => {
    fetchProVoices()
      .then((data) => {
        setVoices(data.voices || []);
        setEmotionTags(data.emotion_tags || []);
        setSoundTags(data.sound_tags || []);
      })
      .catch(() => {});
    fetchPronunciationCases({ run_paired: false })
      .then((res) => setPronCases(res.cases || []))
      .catch(() => {});
    loadHistory();
  }, []);

  const compatibleVoices = voices.filter(
    (v) => v.language === languageCode || (v.id === 'ishita_enhi_customer_expressive' && ['hi-IN', 'en-IN'].includes(languageCode))
  );

  const handleLanguageChange = (newLang) => {
    setLanguageCode(newLang);
    const match = voices.find((v) => v.language === newLang);
    if (match) setSpeaker(match.id);
  };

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

  const handleRunChunkingSuite = async () => {
    setError(null);
    try {
      const res = await runChunkingStressTests(text);
      setChunkSuite(res);
    } catch (err) {
      setError(err?.response?.data?.detail || err.message);
    }
  };

  const handleRunSession = async () => {
    setStatus('generating');
    setError(null);
    try {
      const session = await createLabSession({
        test_name: testName.trim() || 'Bulbul Lab Session',
        test_category: testCategory,
        language_code: languageCode,
        speaker,
        script_text: text,
        dict_id: useDictId && dictId.trim() ? dictId.trim() : null,
        takes_count: takesCount,
        output_format: outputFormat,
      });
      setActiveSession(session);
      setStatus('completed');
      loadHistory();
    } catch (err) {
      setError(err?.response?.data?.detail?.message || err?.response?.data?.detail || err.message);
      setStatus('failed');
    }
  };

  const handleRateTake = async (takeNumber, field, value, markPreferred = false) => {
    if (!activeSession) return;
    try {
      const payload = {
        take_number: takeNumber,
        listened: false,
        mark_preferred: markPreferred,
      };
      if (field) payload[field] = Number(value);
      const updated = await rateLabTake(activeSession.id, payload);
      setActiveSession(updated);
      loadHistory();
    } catch (err) {
      setError(err?.response?.data?.detail?.message || err.message);
    }
  };

  const handleMarkListened = async (takeNumber) => {
    if (!activeSession) return;
    try {
      const updated = await rateLabTake(activeSession.id, {
        take_number: takeNumber,
        listened: true,
        mark_preferred: false,
      });
      setActiveSession(updated);
    } catch {
      // Non-fatal
    }
  };

  const handleSaveTakeComment = async (takeNumber) => {
    if (!activeSession) return;
    try {
      const updated = await commentLabSession(activeSession.id, {
        take_number: takeNumber,
        comment: takeComments[takeNumber] || '',
      });
      setActiveSession(updated);
    } catch (err) {
      setError(err?.response?.data?.detail?.message || err.message);
    }
  };

  const handleSaveFeedback = async () => {
    if (!activeSession) return;
    try {
      const updated = await commentLabSession(activeSession.id, {
        expected_behavior: feedbackExpected,
        observed_behavior: feedbackObserved,
        repro_steps: feedbackSteps,
        suggested_improvement: feedbackSuggestion,
        severity: feedbackSeverity,
      });
      setActiveSession(updated);
      setFeedbackExpected('');
      setFeedbackObserved('');
      setFeedbackSteps('');
      setFeedbackSuggestion('');
    } catch (err) {
      setError(err?.response?.data?.detail?.message || err.message);
    }
  };

  const handleOpenSession = async (id) => {
    setError(null);
    try {
      const detail = await fetchLabSessionDetail(id);
      setActiveSession(detail);
      setTestName(detail.test_name);
      setLanguageCode(detail.language_code);
      setSpeaker(detail.speaker);
      setText(detail.script_text);
    } catch (err) {
      setError(err?.response?.data?.detail?.message || err.message);
    }
  };

  const handleDeleteSession = async (id) => {
    try {
      await deleteLabSession(id);
      if (activeSession?.id === id) setActiveSession(null);
      loadHistory();
    } catch (err) {
      setError(err?.response?.data?.detail?.message || err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Bulbul v4 Pro Stress-Test Lab</h2>
          <p className="text-sm text-slate-600">
            Persistent A/B multi-take comparison, FMCG pronunciation testing, chunking stress suite, and Markdown beta feedback export.
          </p>
        </div>
        {activeSession && (
          <a
            href={resolveApiUrl(`/api/lab/sessions/${activeSession.id}/export`)}
            download
            className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
          >
            <Download className="h-4 w-4 text-teal-400" />
            Export Sarvam Feedback Report (.md)
          </a>
        )}
      </div>

      {/* FMCG 10-Brand Pronunciation Presets */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm space-y-2">
        <div className="text-xs font-semibold text-slate-700">
          FMCG Pronunciation Test Suite ({pronCases.length} Brands — loads into {languageCode}):
        </div>
        <div className="flex flex-wrap gap-1.5">
          {pronCases.map((c) => (
            <button
              key={c.brand}
              type="button"
              onClick={() => {
                setTestName(`Pronunciation: ${c.brand} (${languageCode})`);
                setTestCategory('pronunciation');
                setText(c[languageCode] || c['en-IN']);
              }}
              className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-indigo-50 hover:border-indigo-200"
            >
              {c.brand}
            </button>
          ))}
        </div>
      </div>

      {/* Test Configuration */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Session Name</label>
            <input
              type="text"
              value={testName}
              onChange={(e) => setTestName(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Category</label>
            <select
              value={testCategory}
              onChange={(e) => setTestCategory(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="pronunciation">FMCG Pronunciation</option>
              <option value="chunking">Chunking & Emotion</option>
              <option value="general">General QA</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Takes (A/B)</label>
            <select
              value={takesCount}
              onChange={(e) => setTakesCount(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value={1}>1 Take</option>
              <option value={2}>2 Takes (A/B)</option>
              <option value={3}>3 Takes (A/B/C)</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Language</label>
            <select
              value={languageCode}
              onChange={(e) => handleLanguageChange(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="hi-IN">hi-IN (Hindi)</option>
              <option value="ta-IN">ta-IN (Tamil)</option>
              <option value="en-IN">en-IN (English)</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Verified Pro Speaker</label>
            <select
              value={speaker}
              onChange={(e) => setSpeaker(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {(compatibleVoices.length ? compatibleVoices : voices).map((v) => (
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
        </div>

        <div className="flex flex-wrap items-center gap-4">
          <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={useDictId}
              onChange={(e) => setUseDictId(e.target.checked)}
            />
            Enable real <code className="bg-slate-100 px-1 rounded">dict_id</code>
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
            className="w-full rounded-lg border border-slate-300 p-3 text-sm"
          />
        </div>

        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={handlePreviewChunks}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Layers className="h-4 w-4" /> Preview Chunks
          </button>
          <button
            type="button"
            onClick={handleRunChunkingSuite}
            className="inline-flex items-center gap-2 rounded-lg border border-indigo-200 bg-indigo-50 px-4 py-2 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
          >
            <CheckCircle2 className="h-4 w-4" /> Run Chunking Stress Suite
          </button>
          <button
            type="button"
            onClick={handleRunSession}
            disabled={status === 'generating'}
            className="inline-flex items-center gap-2 rounded-lg bg-teal-600 px-5 py-2 text-xs font-semibold text-white hover:bg-teal-700 disabled:opacity-50"
          >
            {status === 'generating' ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            Run & Save Session ({takesCount} Takes)
          </button>
        </div>

        {error && (
          <div className="flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">
            <AlertCircle className="h-4 w-4 mt-0.5 shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </div>

      {/* Chunk Preview & Stress Suite Results */}
      {chunkPreview && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-2">
          <h3 className="text-sm font-semibold text-slate-900">
            Chunk Preview ({chunkPreview.chunk_count} chunks, max {chunkPreview.max_chars} chars)
          </h3>
          {chunkPreview.chunks.map((c) => (
            <div key={c.index} className="rounded-lg bg-slate-50 p-3 text-xs border border-slate-200">
              <div className="font-semibold text-slate-600 mb-1">Chunk #{c.index + 1} · {c.char_count} chars</div>
              <div className="font-mono text-slate-800 break-words">{c.text}</div>
            </div>
          ))}
        </div>
      )}

      {chunkSuite && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-2">
          <div className="text-sm font-semibold text-slate-900">
            Automated Chunking Stress Suite: {chunkSuite.suite_passed ? 'ALL PASSED (<=500 chars)' : 'FAILED'}
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-2 text-xs">
            {chunkSuite.results.map((r) => (
              <div key={r.case} className="rounded border border-slate-200 p-2.5 bg-slate-50">
                <div className="font-semibold text-slate-800">{r.case}</div>
                <div className="text-slate-600">
                  {r.input_chars} chars → {r.chunk_count} chunk(s), max {r.max_chunk_chars}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Active Session A/B Comparison & Human Ratings */}
      {activeSession && (
        <div className="rounded-xl border border-indigo-200 bg-white p-6 shadow-sm space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
            <div>
              <h3 className="text-base font-bold text-slate-900">
                {activeSession.session_code}: {activeSession.test_name}
              </h3>
              <div className="text-xs text-slate-500">
                {activeSession.model} · {activeSession.language_code} · {activeSession.speaker} · Preferred: {activeSession.preferred_take ? `Take #${activeSession.preferred_take}` : 'None'}
              </div>
            </div>
            <a
              href={resolveApiUrl(`/api/lab/sessions/${activeSession.id}/export`)}
              download
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <Download className="h-3.5 w-3.5" /> Download .md
            </a>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {activeSession.takes?.map((t) => (
              <div key={t.take_number} className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-sm text-slate-900">Take #{t.take_number}</span>
                    <span className={`rounded px-1.5 py-0.5 text-[10px] font-medium ${t.listened ? 'bg-teal-100 text-teal-800' : 'bg-slate-200 text-slate-600'}`}>
                      {t.listened ? 'Listened' : 'Not Listened'}
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleRateTake(t.take_number, null, null, true)}
                    className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                      activeSession.preferred_take === t.take_number
                        ? 'bg-teal-600 text-white'
                        : 'bg-white border border-slate-300 text-slate-700 hover:bg-slate-100'
                    }`}
                  >
                    <Star className="h-3 w-3" />
                    {activeSession.preferred_take === t.take_number ? 'Preferred' : 'Mark Preferred'}
                  </button>
                </div>

                {t.audio_urls?.map((url, idx) => (
                  <AudioPlayerCard
                    key={idx}
                    title={`Take #${t.take_number}`}
                    audioUrl={url}
                    speaker={activeSession.speaker}
                    requestId={t.request_ids?.[idx]}
                    warnings={t.warnings}
                    latencyMs={t.chunk_latencies?.[idx] ?? t.total_latency_ms}
                    chunkIndex={idx}
                    onFirstPlay={() => handleMarkListened(t.take_number)}
                  />
                ))}

                {/* Human 1-5 Rating Controls */}
                <div className="grid grid-cols-2 gap-2 text-[11px]">
                  {[
                    ['pronunciation_score', 'Pronunciation'],
                    ['naturalness_score', 'Naturalness'],
                    ['emotion_score', 'Emotion'],
                    ['brand_score', 'Brand Name'],
                    ['overall_score', 'Overall'],
                  ].map(([field, label]) => (
                    <label key={field} className="flex items-center justify-between bg-white rounded border border-slate-200 px-2 py-1">
                      <span className="text-slate-600">{label}</span>
                      <select
                        value={t[field] || ''}
                        onChange={(e) => handleRateTake(t.take_number, field, e.target.value)}
                        className="font-semibold text-slate-900 bg-transparent"
                      >
                        <option value="">-</option>
                        {[1, 2, 3, 4, 5].map((n) => (
                          <option key={n} value={n}>{n}/5</option>
                        ))}
                      </select>
                    </label>
                  ))}
                </div>

                <div className="flex gap-1.5">
                  <input
                    type="text"
                    placeholder="Tester note on this take..."
                    value={takeComments[t.take_number] ?? t.comment ?? ''}
                    onChange={(e) => setTakeComments((prev) => ({ ...prev, [t.take_number]: e.target.value }))}
                    className="flex-1 rounded border border-slate-300 px-2 py-1 text-xs bg-white"
                  />
                  <button
                    type="button"
                    onClick={() => handleSaveTakeComment(t.take_number)}
                    className="rounded bg-indigo-600 px-2.5 py-1 text-xs font-semibold text-white"
                  >
                    Save
                  </button>
                </div>
              </div>
            ))}
          </div>

          {/* Structured Beta Feedback Form */}
          <div className="border-t border-slate-200 pt-4 space-y-3">
            <div className="text-xs font-semibold text-slate-800">Add Structured Beta Feedback for Report</div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
              <input
                type="text"
                placeholder="Expected behavior..."
                value={feedbackExpected}
                onChange={(e) => setFeedbackExpected(e.target.value)}
                className="rounded border border-slate-300 px-3 py-2"
              />
              <input
                type="text"
                placeholder="Observed behavior..."
                value={feedbackObserved}
                onChange={(e) => setFeedbackObserved(e.target.value)}
                className="rounded border border-slate-300 px-3 py-2"
              />
              <input
                type="text"
                placeholder="Reproducible steps..."
                value={feedbackSteps}
                onChange={(e) => setFeedbackSteps(e.target.value)}
                className="rounded border border-slate-300 px-3 py-2"
              />
              <div className="flex gap-2">
                <input
                  type="text"
                  placeholder="Suggested improvement..."
                  value={feedbackSuggestion}
                  onChange={(e) => setFeedbackSuggestion(e.target.value)}
                  className="flex-1 rounded border border-slate-300 px-3 py-2"
                />
                <select
                  value={feedbackSeverity}
                  onChange={(e) => setFeedbackSeverity(e.target.value)}
                  className="rounded border border-slate-300 px-2 py-2"
                >
                  <option value="low">low</option>
                  <option value="medium">medium</option>
                  <option value="high">high</option>
                  <option value="critical">critical</option>
                </select>
                <button
                  type="button"
                  onClick={handleSaveFeedback}
                  className="rounded bg-slate-900 px-3 py-2 font-semibold text-white"
                >
                  Add
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Lab History */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center gap-2 mb-3">
          <History className="h-4 w-4 text-indigo-600" />
          <h3 className="text-sm font-semibold text-slate-900">Saved Lab Sessions ({sessions.length})</h3>
        </div>
        {sessions.length === 0 ? (
          <div className="text-xs text-slate-500">No saved lab sessions yet.</div>
        ) : (
          <div className="divide-y divide-slate-100 text-xs">
            {sessions.map((s) => (
              <div key={s.id} className="py-2.5 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="font-semibold text-slate-900">
                    {s.session_code} — {s.test_name}
                  </div>
                  <div className="text-slate-500">
                    {s.language_code} · {s.speaker} · {s.takes_count} take(s) · Status: {s.status}
                    {s.preferred_take ? ` · Preferred: Take #${s.preferred_take}` : ''}
                  </div>
                </div>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => handleOpenSession(s.id)}
                    className="rounded border border-indigo-200 bg-indigo-50 px-3 py-1 font-semibold text-indigo-700 hover:bg-indigo-100"
                  >
                    Reopen
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDeleteSession(s.id)}
                    className="rounded border border-rose-200 bg-rose-50 px-2.5 py-1 text-rose-700 hover:bg-rose-100"
                    aria-label="Delete session"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
