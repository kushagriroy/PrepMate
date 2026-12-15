import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowRight, Check, Send, Sparkles, UploadCloud } from 'lucide-react';
import { AudioRecorder } from '../components/AudioRecorder';
import { Layout } from '../components/Layout';
import { interviewService } from '../services/api';
import type { Interview, Question } from '../types';

export const LiveInterviewPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [interview, setInterview] = useState<Interview | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [textAnswers, setTextAnswers] = useState<Record<string, string>>({});
  const [savedMap, setSavedMap] = useState<Record<string, string>>({});
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [busy, setBusy] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    Promise.all([interviewService.get(id), interviewService.getAnswers(id)])
      .then(([iv, answers]) => {
        setInterview(iv);
        setQuestions(iv.questions || []);
        const restoredText: Record<string, string> = {};
        const restoredSaved: Record<string, string> = {};
        for (const ans of answers) {
          if (ans.answer_text) restoredText[ans.question_id] = ans.answer_text;
          restoredSaved[ans.question_id] = ans.audio_url ? 'audio' : 'text';
        }
        setTextAnswers(restoredText);
        setSavedMap(restoredSaved);
      })
      .catch(() => setError('Failed to load interview session.'));
  }, [id]);

  const handleAudioReady = useCallback((blob: Blob | null) => {
    setAudioBlob(blob);
  }, []);

  const currentQuestion = questions[currentIndex];
  const answeredCount = Object.keys(savedMap).length;
  const progressPct = questions.length > 0 ? Math.round((answeredCount / questions.length) * 100) : 0;
  const currentText = currentQuestion ? textAnswers[currentQuestion.id] || '' : '';
  const wordCount = currentText.trim() ? currentText.trim().split(/\s+/).length : 0;

  const handleSaveTextAnswer = async () => {
    if (!id || !currentQuestion) return;
    const text = currentText.trim();
    if (!text) {
      setError('Please enter a text answer or record an audio answer.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await interviewService.submitTextAnswer(id, currentQuestion.id, text);
      setSavedMap((prev) => ({ ...prev, [currentQuestion.id]: 'text' }));
      setStatusMessage(`Saved written response for Q${currentQuestion.sequence_number}.`);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to save answer.');
    } finally {
      setBusy(false);
    }
  };

  const handleUploadAudio = async () => {
    if (!id || !currentQuestion || !audioBlob) return;
    setBusy(true);
    setError(null);
    setStatusMessage('Uploading audio...');
    try {
      await interviewService.uploadAudioAnswer(id, currentQuestion.id, audioBlob, `q-${currentQuestion.sequence_number}.webm`);
      setSavedMap((prev) => ({ ...prev, [currentQuestion.id]: 'audio' }));
      setAudioBlob(null);
      setStatusMessage(`Uploaded audio for Q${currentQuestion.sequence_number} — queued for transcription.`);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Audio upload failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleGenerateFollowup = async () => {
    if (!id) return;
    setBusy(true);
    setError(null);
    try {
      const followup = await interviewService.nextAdaptiveQuestion(id);
      setQuestions((prev) => [...prev, followup]);
      setCurrentIndex(questions.length);
      setStatusMessage('Generated adaptive follow-up targeting weak areas.');
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Could not generate adaptive follow-up.');
    } finally {
      setBusy(false);
    }
  };

  const handleFinishInterview = async () => {
    if (!id) return;
    setBusy(true);
    setError(null);
    try {
      await interviewService.submit(id);
      navigate(`/interviews/${id}/status`);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Could not submit interview.');
      setBusy(false);
    }
  };

  if (!interview || !currentQuestion) {
    return (
      <Layout>
        <div className="py-24 text-center text-xs font-mono text-zinc-500">
          {error || 'Initializing interview room...'}
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="max-w-4xl mx-auto space-y-5">
        {/* Top Session Header */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-3 border-b border-zinc-200 dark:border-zinc-900">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-wider text-zinc-500">
              {interview.domain} · {interview.interview_type} · {interview.difficulty}
            </p>
            <h1 className="text-xl font-semibold tracking-tight mt-0.5 flex items-center gap-2">
              Question {currentIndex + 1} of {questions.length}
              {currentQuestion.is_followup && (
                <span className="text-[11px] font-mono px-2 py-0.5 rounded border border-purple-500/30 bg-purple-500/10 text-purple-600 dark:text-purple-400">
                  Adaptive
                </span>
              )}
            </h1>
          </div>
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-1">
              {questions.map((q, idx) => {
                const isCurrent = idx === currentIndex;
                const isAnswered = Boolean(savedMap[q.id]);
                return (
                  <button
                    key={q.id}
                    type="button"
                    onClick={() => setCurrentIndex(idx)}
                    className={`w-7 h-7 rounded-md text-xs font-mono font-medium transition-colors ${
                      isCurrent
                        ? 'bg-zinc-950 text-white dark:bg-white dark:text-black'
                        : isAnswered
                        ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30'
                        : 'bg-zinc-100 dark:bg-zinc-900 text-zinc-500 border border-zinc-200 dark:border-zinc-800'
                    }`}
                  >
                    {idx + 1}
                  </button>
                );
              })}
            </div>
            <span className="font-mono text-xs tabular-nums text-zinc-500">{progressPct}%</span>
          </div>
        </div>

        {/* Prompt Card */}
        <div className="p-6 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900 space-y-3">
          <div className="flex items-center gap-2 font-mono text-[11px] text-zinc-500">
            <span className="px-2 py-0.5 rounded bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800">
              {currentQuestion.topic}
            </span>
            <span className="px-2 py-0.5 rounded bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 capitalize">
              {currentQuestion.difficulty}
            </span>
            {savedMap[currentQuestion.id] && (
              <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                Answered ({savedMap[currentQuestion.id]})
              </span>
            )}
          </div>
          <p className="text-base md:text-lg font-medium leading-relaxed">{currentQuestion.question_text}</p>
        </div>

        {statusMessage && (
          <div className="p-3 rounded-lg border border-emerald-500/25 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 text-xs flex items-center gap-2">
            <Check className="w-3.5 h-3.5" />
            {statusMessage}
          </div>
        )}
        {error && (
          <div className="p-3 rounded-lg border border-red-500/25 bg-red-500/10 text-red-500 text-xs">
            {error}
          </div>
        )}

        {/* Answer Input Card */}
        <div className="p-6 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900 space-y-4">
          <div className="flex items-center justify-between">
            <label className="text-xs font-mono uppercase tracking-wider text-zinc-500">
              Written Answer
            </label>
            <span className="font-mono text-[11px] text-zinc-500 tabular-nums">{wordCount} words</span>
          </div>
          <textarea
            rows={5}
            value={currentText}
            onChange={(e) =>
              setTextAnswers((prev) => ({ ...prev, [currentQuestion.id]: e.target.value }))
            }
            placeholder="Structure your explanation clearly with key concepts, trade-offs, and examples..."
            className="w-full p-3.5 rounded-lg border border-zinc-300 dark:border-zinc-800 bg-zinc-50 dark:bg-[#0c0c0f] text-sm focus:border-zinc-900 dark:focus:border-zinc-500 outline-none"
          />
          <button
            type="button"
            disabled={busy}
            onClick={handleSaveTextAnswer}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-zinc-950 text-white dark:bg-white dark:text-black text-xs font-medium hover:opacity-90 disabled:opacity-50"
          >
            <Send className="w-3.5 h-3.5" />
            Submit Text Answer
          </button>

          <div className="pt-4 border-t border-zinc-200 dark:border-zinc-900 space-y-3">
            <AudioRecorder onAudioReady={handleAudioReady} disabled={busy} />
            {audioBlob && (
              <button
                type="button"
                disabled={busy}
                onClick={handleUploadAudio}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium disabled:opacity-50"
              >
                <UploadCloud className="w-3.5 h-3.5" />
                Upload Audio Answer
              </button>
            )}
          </div>
        </div>

        {/* Footer Controls */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={currentIndex === 0}
              onClick={() => setCurrentIndex((i) => Math.max(0, i - 1))}
              className="px-3.5 py-2 rounded-lg border border-zinc-300 dark:border-zinc-800 text-xs font-medium disabled:opacity-40 hover:bg-zinc-100 dark:hover:bg-zinc-900"
            >
              Previous
            </button>
            {currentIndex < questions.length - 1 && (
              <button
                type="button"
                onClick={() => setCurrentIndex((i) => i + 1)}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-zinc-300 dark:border-zinc-800 text-xs font-medium hover:bg-zinc-100 dark:hover:bg-zinc-900"
              >
                Next Question
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={busy}
              onClick={handleGenerateFollowup}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-zinc-300 dark:border-zinc-800 text-xs font-medium hover:bg-zinc-100 dark:hover:bg-zinc-900 disabled:opacity-50"
            >
              <Sparkles className="w-3.5 h-3.5 text-purple-500" />
              Adaptive Follow-Up
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={handleFinishInterview}
              className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium disabled:opacity-50"
            >
              Finish & Generate Report
            </button>
          </div>
        </div>
      </div>
    </Layout>
  );
};
