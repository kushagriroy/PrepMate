import React from 'react';
import { Mic, RotateCcw, Square } from 'lucide-react';
import { useAudioRecorder } from '../hooks/useAudioRecorder';

interface AudioRecorderProps {
  onAudioReady: (blob: Blob | null) => void;
  disabled?: boolean;
}

export const AudioRecorder: React.FC<AudioRecorderProps> = ({ onAudioReady, disabled }) => {
  const {
    recording,
    elapsedSeconds,
    audioBlob,
    audioUrl,
    error,
    startRecording,
    stopRecording,
    resetRecording,
  } = useAudioRecorder();

  const formatTime = (secs: number) => {
    const mins = Math.floor(secs / 60);
    const rem = secs % 60;
    return `${String(mins).padStart(2, '0')}:${String(rem).padStart(2, '0')}`;
  };

  React.useEffect(() => {
    onAudioReady(audioBlob);
  }, [audioBlob, onAudioReady]);

  return (
    <div className="rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0c0c0e] p-4 space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <span
            className={`inline-block w-2 h-2 rounded-full ${
              recording ? 'bg-red-500 animate-ping' : audioBlob ? 'bg-emerald-500' : 'bg-zinc-400 dark:bg-zinc-600'
            }`}
          />
          <span className="text-xs font-medium text-zinc-700 dark:text-zinc-300">
            {recording ? 'Capturing Microphone Audio' : audioBlob ? 'Audio Clip Ready' : 'Voice Response Studio'}
          </span>
        </div>
        <span
          className="font-mono text-xs font-semibold tabular-nums px-2 py-0.5 rounded bg-zinc-200/70 dark:bg-zinc-900 text-zinc-800 dark:text-zinc-200"
          data-testid="audio-timer"
        >
          {formatTime(elapsedSeconds)}
        </span>
      </div>

      {recording && (
        <div className="flex items-center gap-1 h-5 px-1">
          {[40, 75, 55, 90, 65, 85, 50, 70, 95, 60, 80, 45].map((h, i) => (
            <span
              key={i}
              className="flex-1 rounded-full bg-red-500/80 animate-pulse"
              style={{ height: `${h}%`, animationDelay: `${i * 90}ms` }}
            />
          ))}
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2">
        {!recording ? (
          <button
            type="button"
            disabled={disabled}
            onClick={startRecording}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg bg-zinc-950 text-white dark:bg-white dark:text-black text-xs font-medium hover:opacity-90 disabled:opacity-40 transition-opacity"
          >
            <Mic className="w-3.5 h-3.5" />
            {audioBlob ? 'Re-record' : 'Start Recording'}
          </button>
        ) : (
          <button
            type="button"
            onClick={stopRecording}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg bg-red-600 text-white text-xs font-medium hover:bg-red-700"
          >
            <Square className="w-3.5 h-3.5" />
            Stop Recording
          </button>
        )}

        {audioBlob && !recording && (
          <button
            type="button"
            onClick={resetRecording}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-zinc-300 dark:border-zinc-800 text-xs text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-900"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            Discard
          </button>
        )}
      </div>

      {audioUrl && <audio controls src={audioUrl} className="w-full h-9 mt-1" />}
      {error && <p className="text-xs text-amber-600 dark:text-amber-400">{error}</p>}
    </div>
  );
};
