import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../auth";
import * as api from "../api/client";
import { ApiError } from "../api/client";
import type { CategoryView, MeView } from "../api/types";
import { UserIcon } from "../components/icons";
import { LoadingState, ErrorState, EmptyState, Spinner } from "../components/states";
import { getHardMode, setHardMode } from "../game/hardMode";

function initialsFor(name: string | null, email: string | null): string {
  const n = name?.trim();
  if (n) return n.split(/\s+/).slice(0, 2).map((w) => w[0]).join("").toUpperCase();
  if (email) return email[0].toUpperCase();
  return "";
}

export function Settings() {
  const { isAuthenticated, logout } = useAuth();

  const [hardModeOn, setHardModeOn] = useState(getHardMode);
  const toggleHardMode = () => {
    const next = !hardModeOn;
    setHardModeOn(next);
    setHardMode(next);
  };

  const hardModeCard = (
    <div className="card" style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 16 }}>
      <div className="stack" style={{ gap: 2 }}>
        <span style={{ fontSize: 15, fontWeight: 700 }}>Hard mode</span>
        <span style={{ fontSize: 12, color: "var(--muted-2)" }}>Correct letters are locked in place. Present letters must be reused.</span>
      </div>
      <button className="switch" data-on={hardModeOn} onClick={toggleHardMode} aria-pressed={hardModeOn} aria-label="Hard mode">
        <span className="knob" />
      </button>
    </div>
  );

  const [me, setMe] = useState<MeView | null>(null);
  const [categories, setCategories] = useState<CategoryView[] | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  // Editable form state (seeded from /api/me).
  const [name, setName] = useState("");
  const [allowRepeats, setAllowRepeats] = useState(false);
  const [opted, setOpted] = useState<Set<string>>(new Set());

  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const [meRes, cats] = await Promise.all([api.getMe(), api.getCategories()]);
      setMe(meRes);
      setCategories(cats);
      setName(meRes.display_name ?? "");
      setAllowRepeats(meRes.allow_repeats);
      setOpted(new Set(meRes.categories));
    } catch (e) {
      setLoadError(e instanceof Error ? e.message : "Couldn't load your settings.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (isAuthenticated) load();
    else setLoading(false);
  }, [isAuthenticated, load]);

  const toggleCat = (nameKey: string) => {
    setSaved(false);
    setOpted((prev) => {
      const next = new Set(prev);
      if (next.has(nameKey)) next.delete(nameKey);
      else next.add(nameKey);
      return next;
    });
  };

  const save = async () => {
    if (saving) return;
    setSaving(true);
    setSaveError(null);
    setSaved(false);
    try {
      const updated = await api.updateMe({
        display_name: name.trim() ? name.trim() : null,
        allow_repeats: allowRepeats,
        categories: [...opted],
      });
      setMe(updated);
      setSaved(true);
    } catch (e) {
      setSaveError(e instanceof ApiError ? e.message : "Couldn't save your settings.");
    } finally {
      setSaving(false);
    }
  };

  // Guests / anonymous: profile settings need an account.
  if (!isAuthenticated) {
    return (
      <div className="container" style={{ padding: "28px 20px 48px", maxWidth: 520 }}>
        <div className="section-head">
          <span className="kicker">SETTINGS / PROFILE</span>
          <h1>Sign in to manage your profile</h1>
        </div>
        <div className="stack" style={{ gap: 16 }}>
          {hardModeCard}
          <div className="card" style={{ display: "flex", flexDirection: "column", gap: 14, alignItems: "flex-start" }}>
            <span style={{ fontSize: 14, color: "var(--muted)" }}>
              You're playing as a guest. Create an account to set a display name, choose categories, and keep your stats across devices.
            </span>
            <Link to="/login" className="btn btn-primary" style={{ padding: "0 22px", textDecoration: "none" }}>
              <UserIcon /> Sign up or log in
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="container" style={{ padding: "28px 20px 48px", maxWidth: 720 }}>
        <LoadingState label="Loading your settings…" />
      </div>
    );
  }
  if (loadError || !me) {
    return (
      <div className="container" style={{ padding: "28px 20px 48px", maxWidth: 720 }}>
        <ErrorState message={loadError ?? "Couldn't load your settings."} onRetry={load} />
      </div>
    );
  }

  const initials = initialsFor(name || me.display_name, me.email);
  const activeCount = opted.size;
  const allOn = categories != null && categories.length > 0 && activeCount === categories.length;

  const toggleAll = () => {
    setSaved(false);
    if (allOn) {
      setOpted(new Set());
    } else if (categories) {
      setOpted(new Set(categories.map((c) => c.name)));
    }
  };

  return (
    <div className="container" style={{ padding: "28px 20px 48px" }}>
      <div className="section-head">
        <span className="kicker">SETTINGS / PROFILE</span>
        <h1>Display name, categories, preferences</h1>
      </div>

      <div style={{ display: "grid", gap: 28, gridTemplateColumns: "1fr", alignItems: "start" }}>
        <div className="stack" style={{ gap: 16 }}>
          <div className="card" style={{ display: "flex", alignItems: "center", gap: 14 }}>
            <div
              style={{
                width: 56, height: 56, borderRadius: "50%", background: "var(--accent)", color: "#fff",
                display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 800, fontSize: 20, flex: "0 0 auto",
              }}
            >
              {initials || <UserIcon size={22} />}
            </div>
            <div className="stack" style={{ gap: 2 }}>
              <span style={{ fontSize: 17, fontWeight: 700 }}>{name || "Your name"}</span>
              <span style={{ fontSize: 13, color: "var(--muted-2)" }}>{me.email}</span>
            </div>
            <button type="button" className="btn btn-secondary" style={{ marginLeft: "auto", height: 40, padding: "0 16px" }} onClick={logout}>
              Log out
            </button>
          </div>

          <div className="field">
            <label htmlFor="display-name">Display name</label>
            <input id="display-name" className="input" value={name} onChange={(e) => { setName(e.target.value); setSaved(false); }} />
            <span style={{ fontSize: 12, color: "var(--faint)" }}>Shown on shared results and leaderboards.</span>
          </div>

          <div className="card" style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 16 }}>
            <div className="stack" style={{ gap: 2 }}>
              <span style={{ fontSize: 15, fontWeight: 700 }}>Allow repeats</span>
              <span style={{ fontSize: 12, color: "var(--muted-2)" }}>Replay seen questions in practice.</span>
            </div>
            <button className="switch" data-on={allowRepeats} onClick={() => { setAllowRepeats((r) => !r); setSaved(false); }} aria-pressed={allowRepeats} aria-label="Allow repeats">
              <span className="knob" />
            </button>
          </div>

          {hardModeCard}
        </div>

        <div className="stack" style={{ gap: 14 }}>
          <div className="spread">
            <span className="eyebrow">Category opt-in</span>
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <span style={{ fontSize: 13, color: "var(--muted-2)" }}>{activeCount} of {categories?.length ?? 0} active</span>
              {categories && categories.length > 0 && (
                <button type="button" className="btn btn-secondary" style={{ height: 30, padding: "0 12px", fontSize: 12 }} onClick={toggleAll}>
                  {allOn ? "Deselect all" : "Select all"}
                </button>
              )}
            </div>
          </div>
          {!categories || categories.length === 0 ? (
            <EmptyState>No categories available yet.</EmptyState>
          ) : (
            <div className="cat-grid" style={{ gridTemplateColumns: "1fr 1fr" }}>
              {categories.map((c) => {
                const on = opted.has(c.name);
                return (
                  <div
                    key={c.name}
                    className="card"
                    style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12, padding: "16px 18px" }}
                  >
                    <span style={{ fontSize: 15, fontWeight: 600 }}>{c.name}</span>
                    <button className="switch" data-on={on} onClick={() => toggleCat(c.name)} aria-pressed={on} aria-label={`Toggle ${c.name}`}>
                      <span className="knob" />
                    </button>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: 14, marginTop: 24, flexWrap: "wrap" }}>
        <button type="button" className="btn btn-primary" style={{ padding: "0 28px" }} onClick={save} disabled={saving}>
          {saving ? <Spinner size={18} /> : "Save changes"}
        </button>
        {saved && <span style={{ fontSize: 13, color: "var(--success)", fontWeight: 600 }}>Saved ✓</span>}
        {saveError && <span role="alert" style={{ fontSize: 13, color: "var(--danger)" }}>{saveError}</span>}
      </div>
    </div>
  );
}
