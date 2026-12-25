import React, { useRef, useState } from 'react';
import { Download, Pause, Play, Volume2, AlertTriangle, Clock, Hash } from 'lucide-react';
import { resolveApiUrl } from '../services/api';

export default function AudioPlayerCard({
  title = 'Bulbul v4 Pro Audio',
  audioUrl,
  speaker,
  requestId,
  warnings,
  latencyMs,
  chunkIndex,
  onFirstPlay,
}) {
  const audioRef = useRef(null);
  const [playing, setPlaying] = useState(false);
  const [hasPlayed, setHasPlayed] = useState(false);

  const togglePlay = () => {
    if (!audioRef.current) return;
    if (playing) {
      audioRef.current.pause();
      setPlaying(false);
    } else {
      audioRef.current.play();
      setPlaying(true);
    }
  };

  if (!audioUrl) return null;

  const resolvedUrl = resolveApiUrl(audioUrl);
  const warningList = Array.isArray(warnings) ? warnings : warnings ? [warnings] : [];

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={togglePlay}
            className="flex h-12 w-12 items-center justify-center rounded-full bg-teal-600 text-white shadow hover:bg-teal-700 transition"
            aria-label={playing ? 'Pause audio' : 'Play audio'}
          >
            {playing ? <Pause className="h-5 w-5" /> : <Play className="h-5 w-5 ml-0.5" />}
          </button>
          <div>
            <div className="flex items-center gap-2">
              <Volume2 className="h-4 w-4 text-teal-600" />
              <span className="font-semibold text-slate-900">{title}</span>
              {chunkIndex !== undefined && (
                <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600">
                  Chunk #{chunkIndex + 1}
                </span>
              )}
            </div>
            <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-slate-500">
              {speaker && <span>Speaker: <strong className="text-slate-700">{speaker}</strong></span>}
              {latencyMs !== undefined && (
                <span className="inline-flex items-center gap-1">
                  <Clock className="h-3 w-3" /> {latencyMs} ms
                </span>
              )}
              {requestId && (
                <span className="inline-flex items-center gap-1 font-mono text-[11px] text-indigo-700">
                  <Hash className="h-3 w-3" /> {requestId}
                </span>
              )}
            </div>
          </div>
        </div>

        <a
          href={resolvedUrl}
          download
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100 transition"
        >
          <Download className="h-3.5 w-3.5" />
          Download
        </a>
      </div>

      <audio
        ref={audioRef}
        src={resolvedUrl}
        onEnded={() => setPlaying(false)}
        onPause={() => setPlaying(false)}
        onPlay={() => {
          setPlaying(true);
          if (!hasPlayed) {
            setHasPlayed(true);
            onFirstPlay?.();
          }
        }}
        controls
        className="mt-3 w-full h-9"
      />

      {warningList.length > 0 && (
        <div className="mt-3 flex items-start gap-2 rounded-lg bg-amber-50 border border-amber-200 p-2.5 text-xs text-amber-800">
          <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600 mt-0.5" />
          <div>
            <span className="font-semibold">API Warnings:</span>{' '}
            {warningList.map((w, i) => (
              <span key={i}>{typeof w === 'string' ? w : JSON.stringify(w)}</span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
