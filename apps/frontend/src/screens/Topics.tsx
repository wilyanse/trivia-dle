import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowUp } from "../components/icons";
import { LoadingState, ErrorState, EmptyState } from "../components/states";
import { useAuth } from "../auth";
import * as api from "../api/client";
import { ApiError } from "../api/client";
import type { TopicOptionView, TopicPollView, TopicStatus } from "../api/types";

const CHIP_CLASS: Record<TopicStatus, string> = {
  live: "chip chip-live",
  generating: "chip chip-generating",
  queued: "chip chip-queued",
};
const LABEL: Record<TopicStatus, string> = { live: "Live", generating: "Generating", queued: "Queued" };

export function Topics() {
  const { isAuthenticated } = useAuth();

  const [poll, setPoll] = useState<TopicPollView | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [request, setRequest] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [votingId, setVotingId] = useState<number | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      setPoll(await api.getTopics());
    } catch (e) {
      setLoadError(e instanceof Error ? e.message : "Couldn't load topics.");
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => {
    load();
  }, [load]);

  const submitRequest = async () => {
    const text = request.trim();
    if (!text || submitting) return;
    setSubmitting(true);
    setActionError(null);
    try {
      setPoll(await api.requestTopic(text));
      setRequest("");
    } catch (e) {
      setActionError(e instanceof ApiError ? e.message : "Couldn't submit your request.");
    } finally {
      setSubmitting(false);
    }
  };

  const toggleVote = async (opt: TopicOptionView) => {
    if (votingId !== null) return;
    setVotingId(opt.id);
    setActionError(null);
    try {
      setPoll(opt.voted ? await api.unvoteTopic(opt.id) : await api.voteTopic(opt.id));
    } catch (e) {
      setActionError(e instanceof ApiError ? e.message : "Couldn't record your vote.");
    } finally {
      setVotingId(null);
    }
  };

  const options = poll?.poll ?? [];
  const full = options.length >= 5;

  return (
    <div className="container" style={{ padding: "28px 20px 48px" }}>
      <div className="section-head">
        <span className="kicker">TOPIC REQUESTS + VOTING</span>
        <h1>Players steer what's next</h1>
        <p>Request a theme, then vote up your favorites. The poll holds up to five topics — the top one gets generated (with admin approval) and goes live.</p>
      </div>

      {!isAuthenticated && (
        <div className="card-2" style={{ padding: "12px 16px", marginBottom: 20, fontSize: 13, color: "var(--muted)" }}>
          <Link to="/login" style={{ fontWeight: 700 }}>Sign in</Link> to request a topic or vote.
        </div>
      )}

      <div style={{ display: "grid", gap: 24, gridTemplateColumns: "1fr", alignItems: "start" }}>
        <div className="card" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <span className="mono" style={{ fontSize: 11, letterSpacing: "0.12em", color: "var(--accent)" }}>REQUEST A TOPIC</span>
          <textarea
            className="input"
            placeholder="e.g. Formula 1 history"
            value={request}
            onChange={(e) => setRequest(e.target.value)}
            disabled={!isAuthenticated || submitting}
          />
          <button
            type="button"
            className="btn btn-primary"
            style={{ height: 48 }}
            disabled={!isAuthenticated || !request.trim() || submitting}
            onClick={submitRequest}
          >
            {submitting ? "Submitting…" : "Submit request"}
          </button>
          <span style={{ fontSize: 12, color: "var(--faint)", lineHeight: 1.5 }}>
            Your request is fuzzy-matched to the poll; unmatched ideas become a new choice{full ? " (the poll is full at 5 — matches still count as a vote)" : ""}. Popular ones are generated automatically.
          </span>
          {actionError && (
            <span role="alert" style={{ fontSize: 13, color: "var(--danger)" }}>{actionError}</span>
          )}
        </div>

        <div className="stack" style={{ gap: 12 }}>
          <div className="spread">
            <span className="eyebrow">Top requests · this week</span>
            {poll && <span style={{ fontSize: 13, color: "var(--muted-2)" }}>{poll.total_votes.toLocaleString()} votes cast</span>}
          </div>

          {loading ? (
            <LoadingState label="Loading the poll…" />
          ) : loadError ? (
            <ErrorState message={loadError} onRetry={load} />
          ) : options.length === 0 ? (
            <EmptyState>No topics in the poll yet — be the first to request one.</EmptyState>
          ) : (
            options.map((t, i) => (
              <div key={t.id} className="card" style={{ display: "flex", alignItems: "center", gap: 16, padding: "16px 18px" }}>
                <span className="mono" style={{ fontSize: 15, fontWeight: 700, color: "var(--faint)", width: 20 }}>{i + 1}</span>
                <div className="stack grow" style={{ gap: 6, minWidth: 0 }}>
                  <span style={{ fontSize: 17, fontWeight: 700 }}>{t.name}</span>
                  <span className={CHIP_CLASS[t.status]}><span className="dot" />{LABEL[t.status]}</span>
                </div>
                <button
                  type="button"
                  onClick={() => toggleVote(t)}
                  disabled={!isAuthenticated || votingId !== null}
                  aria-pressed={t.voted}
                  aria-label={`${t.voted ? "Remove vote for" : "Upvote"} ${t.name}`}
                  style={{
                    display: "flex", flexDirection: "column", alignItems: "center", gap: 1,
                    padding: "9px 13px", borderRadius: 12, cursor: isAuthenticated ? "pointer" : "not-allowed",
                    background: t.voted ? "var(--accent-soft)" : "var(--surface-2)",
                    border: `1.5px solid ${t.voted ? "var(--accent)" : "var(--border)"}`,
                    color: t.voted ? "var(--accent)" : "var(--muted)",
                    opacity: votingId === t.id ? 0.6 : 1,
                  }}
                >
                  <ArrowUp size={17} />
                  <span className="mono" style={{ fontSize: 16, fontWeight: 700 }}>{t.votes}</span>
                </button>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
