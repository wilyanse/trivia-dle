import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { GameBoard } from "../components/GameBoard";
import { GuessRow, type Cell } from "../components/GuessGrid";
import { ShareGrid } from "../components/ShareGrid";
import { LoadingState, ErrorState } from "../components/states";
import { CheckIcon, EyeIcon } from "../components/icons";
import { useAuth } from "../auth";
import * as api from "../api/client";
import { ApiError } from "../api/client";
import type { CategoryView, PracticeState } from "../api/types";
import { coreLetters } from "../game/logic";
import { shareRowsFor, scoreLabel } from "../game/daily";

export function Practice() {
  const navigate = useNavigate();
  const { ensureIdentity } = useAuth();

  const [categories, setCategories] = useState<CategoryView[] | null>(null);
  const [catsError, setCatsError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null); // category name, or null = any
  const [allowRepeats, setAllowRepeats] = useState(true);

  const [session, setSession] = useState<PracticeState | null>(null);
  const [starting, setStarting] = useState(false);
  const [startError, setStartError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [guessError, setGuessError] = useState<string | null>(null);

  const loadCategories = useCallback(async () => {
    setCatsError(null);
    try {
      setCategories(await api.getCategories());
    } catch (e) {
      setCatsError(e instanceof Error ? e.message : "Couldn't load categories.");
    }
  }, []);
  useEffect(() => {
    loadCategories();
  }, [loadCategories]);

  const start = async () => {
    if (starting) return;
    setStarting(true);
    setStartError(null);
    try {
      await ensureIdentity(); // guest is fine for practice
      const s = await api.startPractice({ category: selected, allow_repeats: allowRepeats });
      setGuessError(null);
      setSession(s);
    } catch (e) {
      setStartError(e instanceof ApiError ? e.message : "Couldn't start a practice round.");
    } finally {
      setStarting(false);
    }
  };

  const submit = useCallback(
    async (guess: string) => {
      if (!session) return;
      setSubmitting(true);
      setGuessError(null);
      try {
        setSession(await api.practiceGuess(session.session_id, guess));
      } catch (e) {
        setGuessError(e instanceof ApiError ? e.message : "Couldn't submit your guess. Try again.");
      } finally {
        setSubmitting(false);
      }
    },
    [session],
  );

  // ---------------------------------------------------------------- play phase
  if (session) {
    const terminal = session.status !== "in_progress";
    const win = session.status === "won";
    const answer = session.answer ?? "";
    const displayWords = answer.trim().split(/\s+/).filter(Boolean);
    if (session.article && displayWords.length) displayWords.shift();
    const revealCells: Cell[] = coreLetters(displayWords.join("")).split("").map((ch) => ({ char: ch, state: "reveal" }));

    return (
      <div className="container" style={{ padding: "28px 20px 48px", maxWidth: 620 }}>
        <div className="spread" style={{ marginBottom: 18 }}>
          <span className="kicker" style={{ fontFamily: "var(--mono)", fontSize: 12, color: "var(--accent)", letterSpacing: "0.14em" }}>
            PRACTICE MODE
          </span>
          <button type="button" className="btn btn-secondary" style={{ height: 40, padding: "0 16px" }} onClick={() => { setSession(null); setGuessError(null); }}>
            New round
          </button>
        </div>

        <GameBoard state={session} submitting={submitting} guessError={guessError} onSubmit={submit} questionLabel="PRACTICE QUESTION" />

        {terminal && (
          <div className="card" style={{ marginTop: 18, padding: 20, display: "flex", flexDirection: "column", gap: 14, alignItems: "center" }}>
            <div
              style={{
                width: 48, height: 48, borderRadius: "50%",
                background: win ? "var(--correct)" : "var(--accent-soft)", color: win ? "#fff" : "var(--accent)",
                display: "flex", alignItems: "center", justifyContent: "center",
              }}
            >
              {win ? <CheckIcon size={26} /> : <EyeIcon size={26} />}
            </div>
            <div style={{ fontSize: 20, fontWeight: 800 }}>{win ? "Nice — you got it!" : "Out of guesses"}</div>
            {win ? (
              <span
                style={{
                  display: "inline-flex", alignItems: "center", gap: 8, background: "var(--success-bg)", color: "var(--success)",
                  fontWeight: 700, fontSize: 15, padding: "8px 16px", borderRadius: 12,
                }}
              >
                <CheckIcon size={15} /> {answer}
              </span>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 10, alignItems: "center" }}>
                <GuessRow cells={revealCells} lens={session.lens ?? []} article={session.article} templates={session.word_templates} size={34} />
                <div style={{ fontSize: 17, fontWeight: 700, color: "var(--reveal-text)" }}>{answer}</div>
              </div>
            )}
            <div className="mono" style={{ fontSize: 12, color: "var(--muted-2)", letterSpacing: "0.08em" }}>PRACTICE · {scoreLabel(session)}</div>
            <ShareGrid rows={shareRowsFor(session)} size={30} />
            <div style={{ display: "flex", gap: 10, width: "100%", marginTop: 4 }}>
              <button type="button" className="btn btn-primary" style={{ flex: 1 }} onClick={() => { setSession(null); setGuessError(null); }}>
                Play again
              </button>
              <button type="button" className="btn btn-secondary" style={{ flex: 1 }} onClick={() => navigate("/")}>
                Back to daily
              </button>
            </div>
          </div>
        )}
      </div>
    );
  }

  // ---------------------------------------------------------------- setup phase
  return (
    <div className="container" style={{ padding: "28px 20px 48px" }}>
      <div className="section-head">
        <span className="kicker">PRACTICE MODE</span>
        <div className="spread" style={{ alignItems: "flex-start", flexWrap: "wrap", gap: 12 }}>
          <h1>Play as many rounds as you like</h1>
          <span className="chip chip-queued"><CheckIcon size={12} /> Unlocked</span>
        </div>
        <p>Pick a category (or leave it open), set “allow repeats”, then play the same game as the daily — endlessly. Practice never affects your daily streak.</p>
      </div>

      {startError && (
        <div role="alert" style={{ fontSize: 13, color: "var(--danger)", background: "var(--danger-bg)", padding: "10px 14px", borderRadius: 12, marginBottom: 16 }}>
          {startError}
        </div>
      )}

      <div className="stack" style={{ gap: 12, marginBottom: 24 }}>
        <span className="eyebrow">Choose a category</span>
        {catsError ? (
          <ErrorState message={catsError} onRetry={loadCategories} />
        ) : !categories ? (
          <LoadingState label="Loading categories…" />
        ) : (
          <div className="cat-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(160px, 1fr))" }}>
            <button className="cat-card" data-selected={selected === null} onClick={() => setSelected(null)} style={{ minHeight: 78 }}>
              <span style={{ fontWeight: 700, fontSize: 16 }}>Any category</span>
              <span style={{ fontSize: 12, color: selected === null ? "rgba(255,255,255,.85)" : "var(--muted-2)" }}>
                {selected === null ? "Selected" : "Mixed pool"}
              </span>
            </button>
            {categories.map((c) => {
              const on = selected === c.name;
              return (
                <button key={c.name} className="cat-card" data-selected={on} onClick={() => setSelected(c.name)} style={{ minHeight: 78 }}>
                  <span style={{ fontWeight: 700, fontSize: 16 }}>{c.name}</span>
                  <span style={{ fontSize: 12, color: on ? "rgba(255,255,255,.85)" : "var(--muted-2)" }}>
                    {on ? "Selected" : `${c.count.toLocaleString()} question${c.count === 1 ? "" : "s"}`}
                  </span>
                </button>
              );
            })}
          </div>
        )}
      </div>

      <div style={{ display: "flex", gap: 16, alignItems: "stretch", flexWrap: "wrap" }}>
        <div className="card" style={{ flex: 1, minWidth: 260, display: "flex", alignItems: "center", justifyContent: "space-between", gap: 16 }}>
          <div className="stack" style={{ gap: 2 }}>
            <span style={{ fontSize: 16, fontWeight: 700 }}>Allow repeats</span>
            <span style={{ fontSize: 13, color: "var(--muted-2)" }}>Let questions you've already seen come back around.</span>
          </div>
          <button className="switch" data-on={allowRepeats} onClick={() => setAllowRepeats((r) => !r)} aria-pressed={allowRepeats} aria-label="Allow repeats">
            <span className="knob" />
          </button>
        </div>
        <button type="button" className="btn btn-primary" style={{ padding: "0 34px", height: 56 }} onClick={start} disabled={starting || !categories}>
          {starting ? "Starting…" : "Start round"}
        </button>
      </div>
    </div>
  );
}
