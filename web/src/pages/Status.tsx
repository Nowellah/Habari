import { FormEvent, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import Page from "../components/Page";
import { type CaseTrack, type TrackStep, getCaseAudio, getCaseStatus, replyToCase, sendCaseVoice } from "../lib/api";
import { type SpokenLanguage, spokenLanguageFor } from "../lib/choices";
import { type Listening, canRecord, listen } from "../lib/voice";
import { useSession } from "../state/session";

const STATE_WORD: Record<TrackStep["state"], string> = { done: "Done", current: "Happening now", todo: "Next", skipped: "Not needed" };

function when(iso: string): string {
  return new Date(iso).toLocaleString([], { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

export default function Status() {
  const s = useSession();
  const navigate = useNavigate();
  const [code, setCode] = useState(s.caseCode ?? "");
  const [word, setWord] = useState("");
  const [needsWord, setNeedsWord] = useState(false);
  const [track, setTrack] = useState<CaseTrack | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const autoLooked = useRef(false);
  const [replying, setReplying] = useState(false);
  const [reply, setReply] = useState("");
  const [sent, setSent] = useState(false);
  const [spoken, setSpoken] = useState<SpokenLanguage>(spokenLanguageFor(s.language));
  const [listening, setListening] = useState(false);
  const [voiceHint, setVoiceHint] = useState<string | null>(null);
  const recording = useRef<Listening | null>(null);
  const recordable = useMemo(canRecord, []) && s.voiceReady;
  const [clips, setClips] = useState<Record<string, string | null>>({});

  async function loadClip(file: string) {
    if (!track) return;
    try {
      const url = await getCaseAudio(track.code, word.trim(), file);
      setClips((c) => ({ ...c, [file]: url }));
    } catch {
      setClips((c) => ({ ...c, [file]: null }));
    }
  }


  const lookUp = useCallback(async (rawCode: string, rawWord: string) => {
    const clean = rawCode.trim().toUpperCase();
    if (!clean) { setError("Please enter your case code."); return; }
    setError(null);
    setBusy(true);
    try {
      const result = await getCaseStatus(clean, rawWord.trim());
      if (result.ok) { setTrack(result.data); setNeedsWord(false); }
      else { setTrack(null); setNeedsWord(result.needsWord); setError(result.message); }
    } catch {
      setError("We could not connect. Please try again.");
    } finally {
      setBusy(false);
    }
  }, []);

  // A child who has just reported sees their case straight away.
  useEffect(() => {
    if (s.caseCode && !autoLooked.current) { autoLooked.current = true; void lookUp(s.caseCode, ""); }
  }, [s.caseCode, lookUp]);

  useEffect(() => () => { recording.current?.abort(); }, []);

  async function onRecord() {
    if (!track) return;
    if (recording.current) { recording.current.finish(); return; }
    try {
      recording.current = await listen({
        onEnd: () => { recording.current = null; setListening(false); },
        onSilence: () => setVoiceHint("We did not hear anything. Press the button to try again."),
        onAudio: (wav, cues) => {
          setVoiceHint("Sending your voice note...");
          setBusy(true);
          sendCaseVoice(track.code, word.trim(), wav, spoken, cues)
            .then((result) => {
              if (result.ok) { setTrack(result.data); setSent(true); setVoiceHint(null); }
              else setVoiceHint(result.message);
            })
            .catch(() => setVoiceHint("We could not connect. Please try again."))
            .finally(() => setBusy(false));
        },
      });
      setListening(true);
      setVoiceHint("Recording. Press Stop to send it.");
    } catch {
      setVoiceHint("The microphone is off. You can type your message instead.");
    }
  }

  async function onReply(e: FormEvent) {
    e.preventDefault();
    if (!track || !reply.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const result = await replyToCase(track.code, word.trim(), reply);
      if (result.ok) { setTrack(result.data); setReply(""); setReplying(false); setSent(true); }
      else setError(result.message);
    } catch {
      setError("We could not connect. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  function onSubmit(e: FormEvent) { e.preventDefault(); void lookUp(code, word); }

  return (
    <Page>
      <h2 className="title">Track your report</h2>
      <p className="lead">See where your report is and how long it has taken. Use the case code you were given.</p>
      <form onSubmit={onSubmit}>
        <label className="label" htmlFor="code">Case code</label>
        <input id="code" className="input" value={code} placeholder="e.g. HB-ABC234" autoComplete="off" onChange={(e) => setCode(e.target.value)} />
        {(needsWord || word) && (
          <>
            <label className="label" htmlFor="word">Your secret word</label>
            <input id="word" className="input" value={word} autoComplete="off" onChange={(e) => setWord(e.target.value)} />
          </>
        )}
        {error && <p className="hint error" role="alert">{error}</p>}
        <button type="submit" className="btn-primary" disabled={busy}>{busy ? "Looking up..." : track ? "Check again" : "Look up"}</button>
      </form>

      {track && (
        <section id="status-result" aria-live="polite">
          <div className={`track-summary${track.closed ? " closed" : ""}`}>
            <p className="small muted">Case <strong className="code small-code">{track.code}</strong></p>
            <p className="track-headline">{track.headline}</p>
            <p className="track-time">{track.closed ? `Closed after ${track.took}` : `Open for ${track.took}`}</p>
            {track.goal && <p className="small muted">{track.goal}</p>}
          </div>

          <ol className="timeline">
            {track.steps.map((st) => (
              <li key={st.key} className={`tl-step ${st.state}`}>
                <span className="tl-dot" aria-hidden="true">{st.state === "done" ? "\u2713" : ""}</span>
                <div>
                  <p className="tl-title">{st.title} <span className="sr">({STATE_WORD[st.state]})</span></p>
                  <p className="tl-detail">{st.state === "skipped" ? "Not needed for your report." : st.detail}</p>
                  {st.at && <p className="tl-time">{when(st.at)}</p>}
                </div>
              </li>
            ))}
          </ol>

          {track.messages.length > 0 && (
            <div className="info-card">
              <p className="small muted">Messages for you</p>
              {track.messages.map((m) => (
                m.audio ? (
                  <div key={m.at + m.text}>
                    <p>{"\u{1F399}"} {m.text} <span className="tl-time">{when(m.at)}</span></p>
                    {clips[m.audio] ? <audio controls autoPlay src={clips[m.audio] as string} style={{ width: "100%" }} />
                      : <button type="button" className="btn-secondary" onClick={() => void loadClip(m.audio as string)}>Play voice message</button>}
                  </div>
                ) : (
                  <p key={m.at + m.text}>{m.text} <span className="tl-time">{when(m.at)}</span></p>
                )
              ))}
            </div>
          )}
          {sent && <p className="hint" role="status">Your message was sent. A helper will read it.</p>}
          {!replying ? (
            <button type="button" className="btn-primary" onClick={() => { setReplying(true); setSent(false); }}>Continue chat</button>
          ) : (
            <form onSubmit={onReply}>
              <label className="label" htmlFor="reply">Your message to the helper</label>
              <textarea id="reply" className="input" rows={4} maxLength={1000} value={reply} autoFocus
                placeholder="Write here. You do not need to give your name." onChange={(e) => setReply(e.target.value)} />
              <button type="submit" className="btn-primary" disabled={busy || !reply.trim()}>{busy ? "Sending..." : "Send"}</button>
              <button type="button" className="btn-secondary" onClick={() => setReplying(false)}>Cancel</button>
            </form>
          )}
          {recordable && (
            <div className="voicebar">
              <label>Voice note language{" "}
                <select aria-label="Language you will speak" value={spoken} onChange={(e) => setSpoken(e.target.value as SpokenLanguage)}>
                  <option value="en">English</option>
                  <option value="lg">Luganda</option>
                  <option value="rn">Runyankore</option>
                  <option value="sw">Swahili</option>
                </select>
              </label>
              <button type="button" className="btn-primary" onClick={() => void onRecord()} disabled={busy && !listening}>
                {listening ? "Stop and send" : "\u{1F399} Send a voice note"}
              </button>
              {voiceHint && <p className="hint" role="status">{voiceHint}</p>}
            </div>
          )}
          <p className="small muted">In danger now? <a href={`tel:${s.helpline}`}>Call {s.helpline}</a>, it is free.</p>
        </section>
      )}
      <hr className="section-divider" />
      <button type="button" className="btn-secondary" onClick={() => { s.markEntered(); navigate("/chat"); }}>Back to chat</button>
    </Page>
  );
}
