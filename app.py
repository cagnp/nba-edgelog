import base64
import io
import math
import os
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
from scipy.stats import nbinom, norm, poisson

try:
    from PIL import Image, ImageDraw, ImageFont

    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# -----------------------------------------------------------------------------
# Page Config & Dopamine Neon Dark Theme
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="EdgeLog NBA v0.8 | Personal Prop, Track Record & Slip Terminal",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp {
        background: radial-gradient(circle at top right, #160d2e 0%, #07090e 45%, #05070a 100%);
        color: #f8fafc;
    }
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d0f1a 0%, #07080f 100%);
        border-right: 1px solid rgba(139, 92, 246, 0.35);
    }
    .team-card {
        background: linear-gradient(145deg, #13162a, #0a0c16);
        border: 1px solid rgba(139, 92, 246, 0.3);
        border-radius: 14px;
        padding: 16px 12px;
        text-align: center;
        margin-bottom: 6px;
        box-shadow: 0 4px 18px rgba(0, 0, 0, 0.45);
    }
    .team-logo {
        width: 56px;
        height: 56px;
        object-fit: contain;
        margin-bottom: 8px;
        filter: drop-shadow(0 0 8px rgba(56, 189, 248, 0.25));
    }
    .team-name {
        font-size: 0.92rem;
        font-weight: 800;
        color: #ffffff;
        margin: 0;
        line-height: 1.2;
    }
    .team-meta {
        font-size: 0.76rem;
        color: #38bdf8;
        font-weight: 600;
        margin-top: 4px;
    }
    .player-card {
        background: linear-gradient(145deg, #121526, #0a0c14);
        border: 1px solid rgba(56, 189, 248, 0.25);
        border-radius: 12px;
        padding: 12px;
        margin-bottom: 6px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.4);
    }
    .game-card {
        background: linear-gradient(135deg, #151229, #0b0e19);
        border: 1px solid rgba(139, 92, 246, 0.4);
        border-radius: 14px;
        padding: 14px 18px;
        margin-bottom: 10px;
        box-shadow: 0 0 18px rgba(139, 92, 246, 0.12);
    }
    .rec-card {
        background: linear-gradient(135deg, #111827, #0b0f1c);
        border: 1px solid rgba(0, 245, 155, 0.45);
        border-radius: 12px;
        padding: 12px 16px;
        margin-bottom: 8px;
        box-shadow: 0 0 16px rgba(0, 245, 155, 0.12);
    }
    .track-banner {
        background: linear-gradient(90deg, rgba(139, 92, 246, 0.18), rgba(15, 23, 42, 0.92), rgba(0, 245, 155, 0.14));
        border: 1px solid rgba(0, 245, 155, 0.42);
        border-radius: 12px;
        padding: 11px 16px;
        margin: 4px 0 14px 0;
        display: flex;
        flex-wrap: wrap;
        gap: 14px;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 0 18px rgba(139, 92, 246, 0.14);
    }
    .mate-box {
        background: linear-gradient(135deg, rgba(255, 46, 147, 0.12), rgba(15, 23, 42, 0.9));
        border: 1px solid rgba(251, 191, 36, 0.48);
        border-radius: 12px;
        padding: 12px 16px;
        margin: 8px 0 10px 0;
    }
    .pill-healthy {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 999px;
        background: rgba(0, 245, 155, 0.16);
        color: #00f59b;
        border: 1px solid rgba(0, 245, 155, 0.45);
        font-size: 0.72rem;
        font-weight: 800;
    }
    .pill-warn {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 999px;
        background: rgba(251, 191, 36, 0.16);
        color: #fbbf24;
        border: 1px solid rgba(251, 191, 36, 0.5);
        font-size: 0.72rem;
        font-weight: 800;
    }
    .pill-out {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 999px;
        background: rgba(255, 46, 147, 0.16);
        color: #ff2e93;
        border: 1px solid rgba(255, 46, 147, 0.5);
        font-size: 0.72rem;
        font-weight: 800;
    }
    .parlay-box {
        background: linear-gradient(135deg, rgba(139, 92, 246, 0.18), rgba(0, 245, 155, 0.1));
        border: 1px solid rgba(0, 245, 155, 0.55);
        border-radius: 12px;
        padding: 12px;
        margin: 8px 0;
        box-shadow: 0 0 18px rgba(0, 245, 155, 0.16);
    }
    .edge-banner {
        border-radius: 12px;
        padding: 13px 18px;
        margin: 8px 0 14px 0;
        font-weight: 800;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .edge-over-strong {
        background: linear-gradient(90deg, rgba(0, 245, 155, 0.22), rgba(16, 185, 129, 0.08));
        border: 1px solid #00f59b;
        color: #00f59b;
        box-shadow: 0 0 22px rgba(0, 245, 155, 0.22);
    }
    .edge-over-lean {
        background: rgba(56, 189, 248, 0.16);
        border: 1px solid #38bdf8;
        color: #7dd3fc;
    }
    .edge-neutral {
        background: rgba(148, 163, 184, 0.12);
        border: 1px solid #475569;
        color: #cbd5e1;
    }
    .edge-under-lean {
        background: rgba(251, 191, 36, 0.16);
        border: 1px solid #fbbf24;
        color: #fde68a;
    }
    .edge-under-strong {
        background: linear-gradient(90deg, rgba(255, 46, 147, 0.22), rgba(239, 68, 68, 0.08));
        border: 1px solid #ff2e93;
        color: #ff69b4;
        box-shadow: 0 0 22px rgba(255, 46, 147, 0.22);
    }
    div.stButton > button {
        border-radius: 10px;
        border: 1px solid rgba(139, 92, 246, 0.55);
        background: linear-gradient(135deg, #1b1738, #111827);
        color: #ffffff;
        font-weight: 700;
        transition: all 0.15s ease;
    }
    div.stButton > button:hover {
        border-color: #00f59b;
        background: linear-gradient(135deg, #00f59b, #06b6d4);
        color: #05070a;
        box-shadow: 0 0 14px rgba(0, 245, 155, 0.45);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# -----------------------------------------------------------------------------
# Endpoints & Constants
# -----------------------------------------------------------------------------
APP_VERSION = "v0.8"
DEFAULT_LEAGUE_PACE = 99.5
TRACK_LOG_FILE = "track_record.csv"

# v0.8 Calibration & Guard Defaults
DEFAULT_BLEND_ALPHA = 0.30       # Weight on raw model vs de-vigged market prob
DEFAULT_MAX_REL_GAP = 0.50       # Relaxed: flag |xStat - Line| / Line > 50%
DEFAULT_MAX_EV_PCT = 45.0        # Relaxed: flag EV > 45%
DEFAULT_MAX_MAIN_ODDS = 3.00     # Relaxed: allow up to 3.00 main odds
DEFAULT_MAX_PER_PLAYER = 1       # Keep 1 pick per player
DEFAULT_MAX_PER_TEAM = 99        # Dropped 2/team restriction

TRACK_COLUMNS = [
    "pick_id",
    "logged_at_trt",
    "slate_date",
    "player_id",
    "player",
    "team",
    "stat",
    "side",
    "line",
    "odds",
    "xstat",
    "model_prob_pct",
    "ev_pct",
    "source",
    "status",
    "actual",
    "units",
    "graded_at_trt",
    # v0.8 Audit & Calibration Columns
    "book",
    "opp_odds",
    "market_devig_prob_pct",
    "raw_model_prob_pct",
    "alpha_used",
    "exp_min",
    "sigma_used",
    "closing_line",
    "closing_odds",
    "team_out_count",
]

ESPN_TEAMS_URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/teams"
ESPN_ROSTER_URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/teams/{team_id}/roster"
ESPN_SCOREBOARD_URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
ESPN_INJURIES_URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/injuries"
ESPN_NEWS_URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/news?limit=50"
ESPN_GAMELOG_URL = "https://site.web.api.espn.com/apis/common/v3/sports/basketball/nba/athletes/{athlete_id}/gamelog"

ODDS_EVENTS_URL = "https://api.the-odds-api.com/v4/sports/basketball_nba/events"
ODDS_EVENT_PROPS_URL = "https://api.the-odds-api.com/v4/sports/basketball_nba/events/{event_id}/odds"

STAT_TO_ODDS_MARKET = {
    "PTS": "player_points",
    "REB": "player_rebounds",
    "AST": "player_assists",
    "3PM": "player_threes",
    "PRA": "player_points_rebounds_assists",
}

ALT_STAT_TO_ODDS_MARKET = {
    "PTS": "player_points_alternate",
    "REB": "player_rebounds_alternate",
    "AST": "player_assists_alternate",
    "3PM": "player_threes_alternate",
    "PRA": "player_points_rebounds_assists_alternate",
}

STAT_DEFAULT_DIST = {
    "PTS": "normal",
    "PRA": "normal",
    "PR": "normal",
    "PA": "normal",
    "RA": "normal",
    "REB": "nbinom",
    "AST": "nbinom",
    "3PM": "poisson",
    "STL": "poisson",
    "BLK": "poisson",
    "TO": "poisson",
}

CURRENCIES = {
    "USD ($)": "$",
    "EUR (€)": "€",
    "GBP (£)": "£",
    "CAD (C$)": "C$",
    "AUD (A$)": "A$",
    "TRY (₺)": "₺",
}

LOCAL_TZ = ZoneInfo("Europe/Istanbul")
ET_TZ = ZoneInfo("America/New_York")

RESTRICTION_KEYWORDS = [
    r"minute[s]?\s+restriction",
    r"minute[s]?\s+limit",
    r"pitch\s+count",
    r"limited\s+to\s+\d+\s+min",
    r"around\s+\d+\s+minutes",
    r"load\s+management",
    r"return(?:ing)?\s+from\s+injury",
    r"capped\s+at",
]

# -----------------------------------------------------------------------------
# Secrets Helpers
# -----------------------------------------------------------------------------
def get_secret_str(key: str, default: str = "") -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return os.getenv(key, default).strip()


def get_default_odds_key() -> str:
    return get_secret_str("ODDS_API_KEY")


def get_github_log_config() -> tuple[str, str, str]:
    return (
        get_secret_str("GITHUB_TOKEN"),
        get_secret_str("GITHUB_LOG_REPO"),
        get_secret_str("GITHUB_LOG_BRANCH", "main") or "main",
    )


# -----------------------------------------------------------------------------
# Track Record Storage (Local CSV + Optional Private GitHub Repo Sync)
# -----------------------------------------------------------------------------
def _empty_track_df() -> pd.DataFrame:
    return pd.DataFrame(columns=TRACK_COLUMNS)


def _normalize_player_slug(player_name: str) -> str:
    return re.sub(r"\W+", "_", str(player_name or "").strip().lower()).strip("_")


def _clean_player_id(player_id) -> str:
    s = str(player_id or "").strip()
    if s.lower() == "nan":
        return ""
    if re.fullmatch(r"\d+\.0+", s):
        return s.split(".")[0]
    return s


def _make_name_dedup_key(slate_date: str, player_name: str, stat: str, side: str, line) -> tuple | None:
    s_date = str(slate_date or "").strip()
    p_slug = _normalize_player_slug(player_name)
    stat_k = str(stat or "").strip().upper()
    side_k = str(side or "Over").strip().capitalize()
    try:
        line_f = float(line)
    except Exception:
        return None
    if pd.isna(line_f) or not s_date or not p_slug or not stat_k:
        return None
    return (s_date, p_slug, stat_k, side_k, round(line_f, 2))


def make_pick_id(
    slate_date: str,
    player_id: str,
    player_name: str,
    stat: str,
    side: str,
    line: float,
    source: str = "",
) -> str:
    """Canonical pick ID independent of source so Bot/Slip/Manual cannot duplicate the same pick."""
    s_date = str(slate_date or "").strip()
    pid_part = _clean_player_id(player_id) or _normalize_player_slug(player_name)
    stat_k = str(stat or "").strip().upper()
    side_k = str(side or "Over").strip().capitalize()
    line_f = float(line)
    return f"{s_date}|{pid_part}|{stat_k}|{side_k}|{line_f:g}"


def _canonicalize_row_pick_id(row) -> str:
    s_date = str(row.get("slate_date", "") or "").strip()
    p_id = _clean_player_id(row.get("player_id", ""))
    p_name = str(row.get("player", "") or "").strip()
    stat_k = str(row.get("stat", "") or "").strip().upper()
    side_k = str(row.get("side", "") or "").strip().capitalize()
    line_v = row.get("line")
    if s_date and (p_id or p_name) and stat_k and side_k and pd.notna(line_v):
        try:
            return make_pick_id(s_date, p_id, p_name, stat_k, side_k, float(line_v))
        except Exception:
            pass
    raw_id = str(row.get("pick_id", "") or "").strip()
    return re.sub(r"\|(Bot|Slip|Manual)$", "", raw_id, flags=re.IGNORECASE)


def _normalize_track_df(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return _empty_track_df()
    out = df.copy()
    for col in TRACK_COLUMNS:
        if col not in out.columns:
            out[col] = ""
    out = out[TRACK_COLUMNS]
    for str_col in ["pick_id", "logged_at_trt", "slate_date", "player_id", "player", "team", "stat", "side", "source", "status", "graded_at_trt", "book"]:
        out[str_col] = out[str_col].fillna("").astype(str).str.strip()
    out["player_id"] = out["player_id"].apply(_clean_player_id)
    out["stat"] = out["stat"].str.upper()
    out["side"] = out["side"].str.capitalize()
    for num_col in [
        "line", "odds", "xstat", "model_prob_pct", "ev_pct", "actual", "units",
        "opp_odds", "market_devig_prob_pct", "raw_model_prob_pct", "alpha_used",
        "exp_min", "sigma_used", "closing_line", "closing_odds", "team_out_count",
    ]:
        out[num_col] = pd.to_numeric(out[num_col], errors="coerce")
    out["status"] = out["status"].str.upper().replace("", "PENDING")
    out["pick_id"] = out.apply(_canonicalize_row_pick_id, axis=1)
    # Keep finalized/graded rows over PENDING when legacy cross-source rows collapse
    out["_dup_prio"] = out["status"].isin(["WIN", "LOSS", "PUSH", "DNP", "VOID"]).map({True: 0, False: 1})
    out["_has_pid"] = (out["player_id"] != "").map({True: 0, False: 1})
    out["_orig_idx"] = range(len(out))
    out = out.sort_values(["_dup_prio", "_has_pid", "_orig_idx"], kind="stable")
    out = out.drop_duplicates(subset=["pick_id"], keep="first")
    # Secondary dedup: collapse name-matched rows where one lacked player_id (e.g., Manual vs Bot)
    out["_name_key"] = out.apply(
        lambda r: _make_name_dedup_key(r["slate_date"], r["player"], r["stat"], r["side"], r["line"]),
        axis=1,
    )
    has_nk = out["_name_key"].notna()
    kept_indices = []
    seen_nk = set()
    for idx, row in out.iterrows():
        nk = row["_name_key"]
        if nk is not None and nk in seen_nk:
            continue
        if nk is not None:
            seen_nk.add(nk)
        kept_indices.append(idx)
    out = out.loc[kept_indices].sort_values("_orig_idx", kind="stable")
    out = out.drop(columns=["_dup_prio", "_has_pid", "_orig_idx", "_name_key"]).reset_index(drop=True)
    return out


def _read_track_csv_text(csv_text: str) -> pd.DataFrame:
    try:
        df = pd.read_csv(
            io.StringIO(csv_text),
            dtype={"pick_id": str, "player_id": str, "slate_date": str, "status": str, "source": str},
        )
        return _normalize_track_df(df)
    except Exception:
        return _empty_track_df()


def load_track_record() -> tuple[pd.DataFrame, str]:
    gh_token, gh_repo, gh_branch = get_github_log_config()
    if gh_token and gh_repo:
        url = f"https://api.github.com/repos/{gh_repo}/contents/{TRACK_LOG_FILE}"
        headers = {
            "Authorization": f"Bearer {gh_token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        try:
            r = requests.get(url, headers=headers, params={"ref": gh_branch}, timeout=12)
            if r.status_code == 200:
                b64_data = r.json().get("content", "")
                csv_text = base64.b64decode(b64_data).decode("utf-8")
                return _read_track_csv_text(csv_text), f"GitHub Sync ({gh_repo} • {gh_branch})"
            if r.status_code == 404:
                return _empty_track_df(), f"GitHub Sync ({gh_repo} • {gh_branch}, new file)"
        except Exception:
            pass
    if os.path.exists(TRACK_LOG_FILE):
        try:
            with open(TRACK_LOG_FILE, "r", encoding="utf-8") as f:
                return _read_track_csv_text(f.read()), "Local CSV (resets on cloud reboot)"
        except Exception:
            pass
    return _empty_track_df(), "Local CSV (resets on cloud reboot)"


def save_track_record(df: pd.DataFrame) -> tuple[bool, str]:
    norm_df = _normalize_track_df(df)
    csv_text = norm_df.to_csv(index=False)
    try:
        with open(TRACK_LOG_FILE, "w", encoding="utf-8") as f:
            f.write(csv_text)
    except Exception:
        pass

    gh_token, gh_repo, gh_branch = get_github_log_config()
    if gh_token and gh_repo:
        url = f"https://api.github.com/repos/{gh_repo}/contents/{TRACK_LOG_FILE}"
        headers = {
            "Authorization": f"Bearer {gh_token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        sha = None
        try:
            rg = requests.get(url, headers=headers, params={"ref": gh_branch}, timeout=12)
            if rg.status_code == 200:
                sha = rg.json().get("sha")
            elif rg.status_code not in (404,):
                return False, f"GitHub read failed (HTTP {rg.status_code}); saved locally."
            payload = {
                "message": f"EdgeLog update {datetime.now(LOCAL_TZ).strftime('%Y-%m-%d %H:%M TRT')}",
                "content": base64.b64encode(csv_text.encode("utf-8")).decode("ascii"),
                "branch": gh_branch,
            }
            if sha:
                payload["sha"] = sha
            rp = requests.put(url, headers=headers, json=payload, timeout=15)
            if rp.status_code in (200, 201):
                return True, f"Synced to {gh_repo} ({gh_branch})."
            return False, f"GitHub write failed (HTTP {rp.status_code}); saved locally."
        except Exception as exc:
            return False, f"GitHub sync error ({exc}); saved locally."
    return True, "Saved to local CSV."


def log_picks_to_track_record(items: list[dict]) -> tuple[int, str]:
    df = _normalize_track_df(st.session_state.track_record_df)
    existing_ids = set(df["pick_id"].tolist())
    existing_name_keys = {
        nk
        for nk in (
            _make_name_dedup_key(r["slate_date"], r["player"], r["stat"], r["side"], r["line"])
            for _, r in df.iterrows()
        )
        if nk is not None
    }
    now_trt = datetime.now(LOCAL_TZ).strftime("%Y-%m-%d %H:%M")
    new_rows = []
    skipped_dups = 0
    for it in items:
        s_date = str(it.get("slate_date") or st.session_state.slate_date.strftime("%Y-%m-%d")).strip()
        p_id = _clean_player_id(it.get("player_id") or "")
        p_name = str(it.get("player") or "").strip()
        stat_k = str(it.get("stat") or "").strip().upper()
        side_k = str(it.get("side") or "Over").strip().capitalize()
        line_v = float(it.get("line", 0.0))
        raw_odds = it.get("odds")
        if raw_odds is None or pd.isna(raw_odds) or float(raw_odds) <= 1.01:
            continue
        odds_v = float(raw_odds)
        xstat_v = float(it.get("xstat", line_v))
        prob_pct = float(it.get("model_prob_pct", it.get("hit_rate", 50.0)))
        ev_v = float(it.get("ev_pct", ((prob_pct / 100.0) * odds_v - 1.0) * 100))
        src = str(it.get("source") or "Bot").strip()
        pick_id = make_pick_id(s_date, p_id, p_name, stat_k, side_k, line_v)
        name_key = _make_name_dedup_key(s_date, p_name, stat_k, side_k, line_v)
        if pick_id in existing_ids or (name_key is not None and name_key in existing_name_keys):
            skipped_dups += 1
            continue
        existing_ids.add(pick_id)
        if name_key is not None:
            existing_name_keys.add(name_key)

        def _opt_round(val, ndigits=2):
            try:
                if val is None or pd.isna(val):
                    return float("nan")
                return round(float(val), ndigits)
            except Exception:
                return float("nan")

        new_rows.append(
            {
                "pick_id": pick_id,
                "logged_at_trt": now_trt,
                "slate_date": s_date,
                "player_id": p_id,
                "player": p_name,
                "team": str(it.get("team") or ""),
                "stat": stat_k,
                "side": side_k,
                "line": line_v,
                "odds": round(odds_v, 3),
                "xstat": round(xstat_v, 2),
                "model_prob_pct": round(prob_pct, 1),
                "ev_pct": round(ev_v, 1),
                "source": src,
                "status": "PENDING",
                "actual": float("nan"),
                "units": 0.0,
                "graded_at_trt": "",
                "book": str(it.get("book") or ""),
                "opp_odds": _opt_round(it.get("opp_odds"), 3),
                "market_devig_prob_pct": _opt_round(it.get("market_devig_prob_pct"), 1),
                "raw_model_prob_pct": _opt_round(it.get("raw_model_prob_pct"), 1),
                "alpha_used": _opt_round(it.get("alpha_used"), 2),
                "exp_min": _opt_round(it.get("exp_min"), 1),
                "sigma_used": _opt_round(it.get("sigma_used"), 2),
                "closing_line": _opt_round(it.get("closing_line"), 2),
                "closing_odds": _opt_round(it.get("closing_odds"), 3),
                "team_out_count": _opt_round(it.get("team_out_count"), 0),
            }
        )
    if not new_rows:
        if skipped_dups:
            return 0, f"Already logged ({skipped_dups} duplicate(s) skipped)."
        return 0, "No valid picks to log."
    updated = _normalize_track_df(pd.concat([pd.DataFrame(new_rows), df], ignore_index=True))
    st.session_state.track_record_df = updated
    _, msg = save_track_record(updated)
    if skipped_dups:
        return len(new_rows), f"{skipped_dups} duplicate(s) skipped. {msg}"
    return len(new_rows), msg


def compute_record_stats(df: pd.DataFrame) -> dict:
    empty_res = {
        "w": 0, "l": 0, "p": 0, "pending": 0, "voids": 0,
        "hit_pct": 0.0, "units": 0.0, "roi_pct": 0.0, "avg_prob": 0.0,
        "brier_model": float("nan"), "brier_market": float("nan"),
        "logloss_model": float("nan"), "logloss_market": float("nan"),
        "avg_clv_pct": float("nan"), "clv_n": 0,
    }
    if df is None or df.empty:
        return empty_res
    graded = df[df["status"].isin(["WIN", "LOSS", "PUSH"])]
    decided_df = df[df["status"].isin(["WIN", "LOSS"])].copy()
    w = int((graded["status"] == "WIN").sum())
    l = int((graded["status"] == "LOSS").sum())
    p = int((graded["status"] == "PUSH").sum())
    pending = int((df["status"] == "PENDING").sum())
    voids = int((df["status"] == "VOID").sum())
    decided = w + l
    total_risked = w + l + p
    units = float(graded["units"].fillna(0.0).sum()) if not graded.empty else 0.0
    hit_pct = (w / decided * 100.0) if decided > 0 else 0.0
    roi_pct = (units / total_risked * 100.0) if total_risked > 0 else 0.0
    avg_prob = float(graded["model_prob_pct"].dropna().mean()) if (not graded.empty and graded["model_prob_pct"].notna().any()) else 0.0

    brier_m = brier_k = ll_m = ll_k = float("nan")
    if not decided_df.empty:
        y = (decided_df["status"] == "WIN").astype(float)
        pm = (pd.to_numeric(decided_df["model_prob_pct"], errors="coerce") / 100.0).clip(1e-6, 1.0 - 1e-6)
        valid_m = pm.notna()
        if valid_m.any():
            brier_m = float(((pm[valid_m] - y[valid_m]) ** 2).mean())
            ll_m = float((-(y[valid_m] * pm[valid_m].apply(math.log) + (1.0 - y[valid_m]) * (1.0 - pm[valid_m]).apply(math.log))).mean())
        mkt_col = pd.to_numeric(decided_df["market_devig_prob_pct"], errors="coerce") / 100.0 if "market_devig_prob_pct" in decided_df.columns else pd.Series(float("nan"), index=decided_df.index)
        odds_num = pd.to_numeric(decided_df["odds"], errors="coerce")
        imp_fb = 1.0 / odds_num.where(odds_num > 1.0)
        pk = mkt_col.fillna(imp_fb).clip(1e-6, 1.0 - 1e-6)
        valid_k = pk.notna()
        if valid_k.any():
            brier_k = float(((pk[valid_k] - y[valid_k]) ** 2).mean())
            ll_k = float((-(y[valid_k] * pk[valid_k].apply(math.log) + (1.0 - y[valid_k]) * (1.0 - pk[valid_k]).apply(math.log))).mean())

    avg_clv = float("nan")
    clv_n = 0
    if "closing_odds" in df.columns and "closing_line" in df.columns:
        non_void = df[df["status"] != "VOID"].copy()
        co = pd.to_numeric(non_void["closing_odds"], errors="coerce")
        cl = pd.to_numeric(non_void["closing_line"], errors="coerce")
        ln = pd.to_numeric(non_void["line"], errors="coerce")
        od = pd.to_numeric(non_void["odds"], errors="coerce")
        mask = co.notna() & (co > 1.0) & od.notna() & (od > 1.0) & (cl.isna() | ((cl - ln).abs() < 1e-6))
        if mask.any():
            clv_series = (od[mask] / co[mask] - 1.0) * 100.0
            avg_clv = float(clv_series.mean())
            clv_n = int(mask.sum())

    return {
        "w": w, "l": l, "p": p, "pending": pending, "voids": voids,
        "hit_pct": hit_pct, "units": units, "roi_pct": roi_pct, "avg_prob": avg_prob,
        "brier_model": brier_m, "brier_market": brier_k,
        "logloss_model": ll_m, "logloss_market": ll_k,
        "avg_clv_pct": avg_clv, "clv_n": clv_n,
    }


# -----------------------------------------------------------------------------
# Downloadable Dark Neon PNG Bet Slip Card (Pillow)
# -----------------------------------------------------------------------------
def _load_slip_font(size: int, bold: bool = False):
    paths = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]
    )
    for path in paths:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _text_width(draw, text: str, font) -> int:
    bbox = draw.textbbox((0, 0), text, font=font)
    return int(bbox[2] - bbox[0])


def _truncate_text(draw, text: str, font, max_w: int) -> str:
    if _text_width(draw, text, font) <= max_w:
        return text
    t = text
    while len(t) > 4 and _text_width(draw, t + "...", font) > max_w:
        t = t[:-1]
    return t + "..."


def _lerp_color(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def generate_slip_png(
    watchlist: list[dict],
    stake: float,
    curr_sym: str,
    show_stake: bool = True,
) -> bytes | None:
    if not HAS_PIL or not watchlist:
        return None

    W = 1000
    PAD = 42
    LEG_H = 114
    LEG_GAP = 14
    HEADER_H = 166
    SUM_H = 148
    FOOTER_H = 74
    H = HEADER_H + 22 + len(watchlist) * (LEG_H + LEG_GAP) + 12 + SUM_H + FOOTER_H

    img = Image.new("RGB", (W, H), (7, 9, 14))
    draw = ImageDraw.Draw(img)

    # Smooth obsidian-violet vertical backdrop
    for y in range(H):
        t = y / max(H - 1, 1)
        col = _lerp_color((16, 13, 38), (5, 7, 11), t)
        draw.line([(0, y), (W, y)], fill=col)

    # Top neon gradient bar
    for x in range(W):
        t = x / max(W - 1, 1)
        if t < 0.5:
            col = _lerp_color((139, 92, 246), (56, 189, 248), t * 2.0)
        else:
            col = _lerp_color((56, 189, 248), (0, 245, 155), (t - 0.5) * 2.0)
        draw.line([(x, 0), (x, 9)], fill=col)

    # Subtle outer frame
    draw.rounded_rectangle([14, 18, W - 14, H - 14], radius=24, outline=(52, 43, 98), width=2)

    f_brand = _load_slip_font(36, bold=True)
    f_ver = _load_slip_font(16, bold=True)
    f_sub = _load_slip_font(19, bold=True)
    f_meta = _load_slip_font(16, bold=False)
    f_player = _load_slip_font(25, bold=True)
    f_odds = _load_slip_font(22, bold=True)
    f_pick = _load_slip_font(20, bold=True)
    f_leg_meta = _load_slip_font(16, bold=False)
    f_kpi_lbl = _load_slip_font(14, bold=True)
    f_footer = _load_slip_font(15, bold=False)

    # Header
    draw.text((PAD, 42), "EDGELOG NBA", font=f_brand, fill=(255, 255, 255))
    brand_w = _text_width(draw, "EDGELOG NBA", f_brand)
    bx = PAD + brand_w + 14
    draw.rounded_rectangle([bx, 50, bx + 64, 78], radius=14, fill=(39, 27, 74), outline=(139, 92, 246), width=2)
    vw = _text_width(draw, APP_VERSION, f_ver)
    draw.text((bx + (64 - vw) // 2, 54), APP_VERSION, font=f_ver, fill=(196, 181, 253))

    slip_title = f"{len(watchlist)}-LEG PARLAY SLIP" if len(watchlist) > 1 else "SINGLE PROP PICK"
    draw.text((PAD, 98), slip_title, font=f_sub, fill=(0, 245, 155))

    date_txt = datetime.now(LOCAL_TZ).strftime("%b %d, %Y  •  %H:%M TRT")
    dw = _text_width(draw, date_txt, f_meta)
    draw.text((W - PAD - dw, 54), date_txt, font=f_meta, fill=(148, 163, 184))
    tag_txt = "MODEL-GRADED CARD"
    tw = _text_width(draw, tag_txt, f_ver)
    draw.text((W - PAD - tw, 100), tag_txt, font=f_ver, fill=(56, 189, 248))

    draw.line([(PAD, 146), (W - PAD, 146)], fill=(38, 44, 74), width=2)

    # Legs
    y = HEADER_H + 14
    for item in watchlist:
        side = str(item.get("side", "Over"))
        is_over = side.lower() == "over"
        accent = (0, 245, 155) if is_over else (255, 46, 147)
        draw.rounded_rectangle([PAD, y, W - PAD, y + LEG_H], radius=16, fill=(18, 22, 42), outline=(44, 51, 88), width=2)
        draw.rounded_rectangle([PAD + 2, y + 12, PAD + 9, y + LEG_H - 12], radius=4, fill=accent)

        # Odds pill (right)
        odds_v = float(item.get("odds", 1.85))
        odds_txt = f"{odds_v:.2f}x"
        pill_w = max(116, _text_width(draw, odds_txt, f_odds) + 34)
        px2 = W - PAD - 20
        px1 = px2 - pill_w
        draw.rounded_rectangle([px1, y + 16, px2, y + 58], radius=12, fill=(26, 33, 64), outline=(56, 189, 248), width=2)
        ow = _text_width(draw, odds_txt, f_odds)
        draw.text((px1 + (pill_w - ow) // 2, y + 23), odds_txt, font=f_odds, fill=(255, 255, 255))

        # Player Name + Team (left)
        tm = item.get("team", "")
        p_label = f"{item.get('player', '')} ({tm})" if tm else str(item.get("player", ""))
        p_label = _truncate_text(draw, p_label, f_player, px1 - (PAD + 44))
        draw.text((PAD + 26, y + 20), p_label, font=f_player, fill=(255, 255, 255))

        # Line & stat (bottom left)
        line_val = float(item.get("line", 0.0))
        stat_txt = f"{side.upper()} {line_val:g} {item.get('stat', '')}"
        draw.text((PAD + 26, y + 66), stat_txt, font=f_pick, fill=accent)

        # Model stats (bottom right)
        hit_r = float(item.get("hit_rate", 50.0))
        xstat_v = float(item.get("xstat", line_val))
        ev_v = ((hit_r / 100.0) * odds_v - 1.0) * 100.0
        leg_meta = f"xStat {xstat_v:.1f}   •   Model {hit_r:.1f}%   •   EV {ev_v:+.1f}%"
        mw = _text_width(draw, leg_meta, f_leg_meta)
        draw.text((W - PAD - 22 - mw, y + 70), leg_meta, font=f_leg_meta, fill=(148, 163, 184))

        y += LEG_H + LEG_GAP

    # Summary panel
    y += 10
    combined_odds = math.prod(float(it.get("odds", 1.85)) for it in watchlist)
    combined_prob = math.prod(float(it.get("hit_rate", 50.0)) / 100.0 for it in watchlist)
    implied_prob = (1.0 / combined_odds * 100.0) if combined_odds > 0 else 0.0
    parlay_ev = (combined_prob * combined_odds - 1.0) * 100.0
    payout = stake * combined_odds

    draw.rounded_rectangle([PAD, y, W - PAD, y + SUM_H], radius=18, fill=(12, 21, 39), outline=(0, 245, 155), width=2)
    inner_w = W - 2 * PAD
    col_w = inner_w / 4.0

    kpis = [
        ("COMBINED ODDS", f"{combined_odds:.2f}x", (255, 255, 255)),
        ("MODEL HIT %", f"{combined_prob * 100:.1f}%", (56, 189, 248)),
        ("MODEL EV", f"{parlay_ev:+.1f}%", (0, 245, 155) if parlay_ev >= 0 else (255, 46, 147)),
        (
            (f"PAYOUT ({curr_sym}{stake:,.0f})", f"{curr_sym}{payout:,.2f}", (251, 191, 36))
            if show_stake
            else ("IMPLIED %", f"{implied_prob:.1f}%", (203, 213, 225))
        ),
    ]

    for i, (lbl, val, color) in enumerate(kpis):
        cx1 = int(PAD + i * col_w)
        if i > 0:
            draw.line([(cx1, y + 26), (cx1, y + SUM_H - 26)], fill=(36, 52, 78), width=2)
        lw = _text_width(draw, lbl, f_kpi_lbl)
        draw.text((cx1 + int((col_w - lw) / 2), y + 32), lbl, font=f_kpi_lbl, fill=(148, 163, 184))

        val_size = 33
        f_val = _load_slip_font(val_size, bold=True)
        while val_size > 20 and _text_width(draw, val, f_val) > col_w - 24:
            val_size -= 2
            f_val = _load_slip_font(val_size, bold=True)
        vw = _text_width(draw, val, f_val)
        draw.text((cx1 + int((col_w - vw) / 2), y + 66), val, font=f_val, fill=color)

    # Footer watermark
    fy = y + SUM_H + 26
    draw.text((PAD, fy), "EdgeLog NBA  •  Personal xStat & EV Terminal", font=f_footer, fill=(100, 116, 139))
    wm = "edgelog • personal card"
    wmw = _text_width(draw, wm, f_footer)
    draw.text((W - PAD - wmw, fy), wm, font=f_footer, fill=(100, 116, 139))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# -----------------------------------------------------------------------------
# Empirical Bayes xStat & Distribution Probability Engine
# -----------------------------------------------------------------------------
def project_xstat(
    exp_min: float,
    team_pace: float,
    opp_pace: float,
    r_season_100: float,
    r_recent_100: float,
    n_recent: int,
    k_shrink: float = 10.0,
    opp_allowed_ratio: float = 1.0,
    alpha_opp: float = 0.55,
    role_mult: float = 1.0,
    is_home: bool = True,
    is_b2b: bool = False,
) -> float:
    exp_pace = (team_pace + opp_pace) / 2.0
    exp_poss = exp_min * (exp_pace / 48.0)
    w = n_recent / (n_recent + k_shrink)
    r_hat_100 = w * r_recent_100 + (1.0 - w) * r_season_100
    m_opp = 1.0 + alpha_opp * (opp_allowed_ratio - 1.0)
    m_ctx = (1.015 if is_home else 0.985) * (0.975 if is_b2b else 1.0)
    return exp_poss * (r_hat_100 / 100.0) * m_opp * role_mult * m_ctx


def devig_two_way(over_odds: float, under_odds: float) -> tuple[float, float]:
    """Proportional (multiplicative) de-vig for a 2-way Over/Under market."""
    if not over_odds or not under_odds or over_odds <= 1.0 or under_odds <= 1.0:
        return 0.5, 0.5
    imp_o = 1.0 / float(over_odds)
    imp_u = 1.0 / float(under_odds)
    total = imp_o + imp_u
    if total <= 0:
        return 0.5, 0.5
    return imp_o / total, imp_u / total


def blend_prob_with_market(raw_model_prob: float, market_devig_prob: float, alpha: float = DEFAULT_BLEND_ALPHA) -> float:
    """Shrink raw model probability toward de-vigged market probability."""
    a = min(max(float(alpha), 0.0), 1.0)
    p_m = min(max(float(raw_model_prob), 1e-4), 1.0 - 1e-4)
    p_k = min(max(float(market_devig_prob), 1e-4), 1.0 - 1e-4)
    return a * p_m + (1.0 - a) * p_k


def prob_over(mu: float, line: float, var: float, dist: str = "normal") -> float:
    mu = max(float(mu), 0.0)
    line = float(line)
    if line < 0:
        return 1.0
    if mu <= 1e-6:
        return 0.0
    if dist == "normal":
        sigma = math.sqrt(max(float(var), 1e-6))
        return float(1.0 - norm.cdf(line, loc=mu, scale=sigma))
    elif dist == "poisson":
        return float(1.0 - poisson.cdf(math.floor(line), mu))
    elif dist == "nbinom":
        if var <= mu:
            return float(1.0 - poisson.cdf(math.floor(line), mu))
        r = (mu ** 2) / (var - mu)
        p = r / (r + mu)
        return float(1.0 - nbinom.cdf(math.floor(line), r, p))
    raise ValueError(f"Unsupported distribution: {dist}")


def compute_projection_variance(
    raw_df: pd.DataFrame,
    stat_col: str,
    xstat: float,
    exp_min: float,
    n_recent: int = 10,
) -> tuple[float, float]:
    """
    Minutes-scaled predictive variance with minutes & small-sample rate uncertainty:
      Var_total = Var(Y | M_exp) + (r_hat_min * sigma_min)^2 + Var_param
    Returns (total_var, sigma_min_used).
    """
    pos_df = raw_df[raw_df["MIN"] > 0] if (raw_df is not None and not raw_df.empty) else pd.DataFrame()
    valid_df = pos_df[pos_df["MIN"] >= 5] if not pos_df.empty else pd.DataFrame()
    exp_m = max(float(exp_min), 1.0)
    mu_est = max(float(xstat), 0.25)

    rec_mins = pos_df.head(n_recent)["MIN"] if not pos_df.empty else pd.Series(dtype=float)
    if len(rec_mins) >= 3:
        raw_s_min = float(rec_mins.std(ddof=1))
        sigma_min = min(max(raw_s_min, 2.5), 8.0)
    else:
        sigma_min = 4.5

    if len(valid_df) >= 5 and float(valid_df["MIN"].sum()) > 0:
        r_min_emp = float(valid_df[stat_col].sum()) / float(valid_df["MIN"].sum())
        resids = valid_df[stat_col] - r_min_emp * valid_df["MIN"]
        avg_m = float(valid_df["MIN"].mean())
        resid_var = float(resids.var(ddof=1)) * (exp_m / max(avg_m, 1.0))
        n_eff = len(valid_df)
    elif len(pos_df) > 1 and float(pos_df["MIN"].mean()) > 0:
        raw_v = float(pos_df[stat_col].var(ddof=1))
        resid_var = raw_v * (exp_m / max(float(pos_df["MIN"].mean()), 1.0))
        n_eff = len(pos_df)
    else:
        resid_var = max(mu_est * 1.35, 1.0)
        n_eff = max(len(pos_df), 1)

    resid_var = max(resid_var, mu_est * 0.60, 0.35)
    r_hat_min = mu_est / exp_m
    var_min = (r_hat_min * sigma_min) ** 2
    var_param = resid_var / max(float(n_eff), 3.0)
    total_var = max(resid_var + var_min + var_param, 0.50)
    return float(total_var), float(sigma_min)


def estimate_rates_100(raw_df: pd.DataFrame, stat_col: str, pace: float = DEFAULT_LEAGUE_PACE, n_recent: int = 10) -> tuple[float, float, float, int]:
    def per_100(sub_df: pd.DataFrame) -> float:
        mins = float(sub_df["MIN"].sum())
        if mins <= 0:
            return 0.0
        poss = mins * (pace / 48.0)
        return (float(sub_df[stat_col].sum()) / max(poss, 1e-6)) * 100.0

    r_season = per_100(raw_df)
    rec_df = raw_df.head(n_recent)
    r_recent = per_100(rec_df) if not rec_df.empty else r_season
    var_val = float(raw_df[stat_col].var(ddof=1)) if len(raw_df) > 1 else max(float(raw_df[stat_col].mean()), 1.0)
    return r_season, r_recent, max(var_val, 0.25), len(rec_df)


def is_player_b2b(raw_df: pd.DataFrame, ref_date=None) -> bool:
    """Checks if the player played the calendar day immediately BEFORE ref_date (US ET)."""
    if raw_df.empty or "GAME_DATE_DT" not in raw_df.columns:
        return False
    try:
        if ref_date is None:
            target_ts = pd.Timestamp.now(tz=ET_TZ).normalize().tz_localize(None)
        else:
            ts_ref = pd.Timestamp(ref_date)
            target_ts = ts_ref.tz_convert(ET_TZ).normalize().tz_localize(None) if ts_ref.tzinfo else ts_ref.normalize()
        dates_ser = pd.to_datetime(raw_df["GAME_DATE_DT"], utc=True, errors="coerce").dropna()
        if dates_ser.empty:
            return False
        dates_norm = dates_ser.dt.tz_convert(ET_TZ).dt.normalize().dt.tz_localize(None)
        prior_dates = dates_norm[dates_norm < target_ts]
        if prior_dates.empty:
            return False
        return (target_ts - prior_dates.max()).days == 1
    except Exception:
        return False


def select_uncorrelated_top_n(
    edges: list[dict],
    n: int = 5,
    max_per_player: int = DEFAULT_MAX_PER_PLAYER,
    max_per_team: int = DEFAULT_MAX_PER_TEAM,
    existing_df: pd.DataFrame | None = None,
    slate_date: str | None = None,
) -> tuple[list[dict], int]:
    """Selects top N edges while enforcing per-player and per-team correlation caps."""
    player_counts: dict[str, int] = {}
    team_counts: dict[str, int] = {}
    if existing_df is not None and not existing_df.empty and slate_date:
        pend = existing_df[(existing_df["slate_date"] == slate_date) & (existing_df["status"] == "PENDING")]
        for _, r in pend.iterrows():
            pk = str(r.get("player_id") or r.get("player") or "").lower()
            tk = str(r.get("team") or "").upper()
            if pk:
                player_counts[pk] = player_counts.get(pk, 0) + 1
            if tk:
                team_counts[tk] = team_counts.get(tk, 0) + 1

    picked: list[dict] = []
    skipped = 0
    for e in edges:
        if len(picked) >= n:
            break
        pk = str(e.get("player_id") or e.get("player") or "").lower()
        tk = str(e.get("team") or "").upper()
        if pk and player_counts.get(pk, 0) >= max_per_player:
            skipped += 1
            continue
        if tk and team_counts.get(tk, 0) >= max_per_team:
            skipped += 1
            continue
        picked.append(e)
        if pk:
            player_counts[pk] = player_counts.get(pk, 0) + 1
        if tk:
            team_counts[tk] = team_counts.get(tk, 0) + 1
    return picked, skipped


# -----------------------------------------------------------------------------
# Session State & Navigation
# -----------------------------------------------------------------------------
if "view" not in st.session_state:
    st.session_state.view = "home"  # home | game | roster | player
if "slate_date" not in st.session_state:
    st.session_state.slate_date = datetime.now(ET_TZ).date()
if "selected_game" not in st.session_state:
    st.session_state.selected_game = None
if "selected_team" not in st.session_state:
    st.session_state.selected_team = None
if "selected_player" not in st.session_state:
    st.session_state.selected_player = None
if "watchlist" not in st.session_state:
    st.session_state.watchlist = []
if "odds_remaining" not in st.session_state:
    st.session_state.odds_remaining = None
if "game_props_cache" not in st.session_state:
    st.session_state.game_props_cache = {}
if "game_alt_props_cache" not in st.session_state:
    st.session_state.game_alt_props_cache = {}
if "recommended_edges" not in st.session_state:
    st.session_state.recommended_edges = []
if "flagged_edges" not in st.session_state:
    st.session_state.flagged_edges = []
if "scan_summary" not in st.session_state:
    st.session_state.scan_summary = {}
if "track_record_df" not in st.session_state:
    df_init, src_label = load_track_record()
    st.session_state.track_record_df = df_init
    st.session_state.track_storage_label = src_label


def shift_slate_date(days: int):
    st.session_state.slate_date = st.session_state.slate_date + timedelta(days=days)


def reset_slate_today():
    st.session_state.slate_date = datetime.now(ET_TZ).date()


def go_home():
    st.session_state.view = "home"
    st.session_state.selected_game = None
    st.session_state.selected_team = None
    st.session_state.selected_player = None


def go_game(game_dict):
    st.session_state.view = "game"
    st.session_state.selected_game = game_dict
    st.session_state.selected_team = None
    st.session_state.selected_player = None


def go_roster(team_dict):
    st.session_state.view = "roster"
    st.session_state.selected_game = None
    st.session_state.selected_team = team_dict
    st.session_state.selected_player = None


def go_player(player_dict, team_dict=None, game_dict=None):
    st.session_state.view = "player"
    if team_dict is not None:
        st.session_state.selected_team = team_dict
    if game_dict is not None:
        st.session_state.selected_game = game_dict
    st.session_state.selected_player = player_dict


def apply_wo_adjustments(min_key: str, role_key: str, new_min: float | None, new_role: float | None):
    if new_min is not None:
        st.session_state[min_key] = float(min(44.0, max(8.0, round(new_min * 2) / 2)))
    if new_role is not None:
        st.session_state[role_key] = float(min(1.50, max(0.50, round(new_role, 2))))


# -----------------------------------------------------------------------------
# Live Data Fetchers — ESPN
# -----------------------------------------------------------------------------
@st.cache_data(ttl=1800, show_spinner=False)
def fetch_espn_teams() -> list[dict]:
    try:
        r = requests.get(ESPN_TEAMS_URL, timeout=12)
        r.raise_for_status()
        data = r.json()
    except Exception:
        return []
    teams = []
    for t_wrap in data.get("sports", [{}])[0].get("leagues", [{}])[0].get("teams", []):
        t = t_wrap.get("team", {})
        logos = t.get("logos", [])
        logo_url = logos[0]["href"] if logos else ""
        teams.append(
            {
                "id": str(t.get("id", "")),
                "name": t.get("displayName", ""),
                "short": t.get("shortDisplayName", ""),
                "abbr": t.get("abbreviation", ""),
                "logo": logo_url,
            }
        )
    return sorted(teams, key=lambda x: x["name"])


@st.cache_data(ttl=600, show_spinner=False)
def fetch_espn_scoreboard(date_str: str) -> list[dict]:
    try:
        r = requests.get(ESPN_SCOREBOARD_URL, params={"dates": date_str}, timeout=12)
        r.raise_for_status()
        data = r.json()
    except Exception:
        return []
    games = []
    for event in data.get("events", []):
        comp = event.get("competitions", [{}])[0]
        competitors = comp.get("competitors", [])
        if len(competitors) < 2:
            continue
        home = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0])
        away = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1])
        raw_date = event.get("date", "")
        try:
            dt_utc = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
            tip_str = dt_utc.astimezone(LOCAL_TZ).strftime("%b %d, %H:%M TRT")
        except Exception:
            tip_str = raw_date
        status_type = event.get("status", {}).get("type", {}) or {}
        state = (status_type.get("state") or "").lower()
        short_detail = status_type.get("shortDetail", "Scheduled")
        if state == "pre" and re.search(r"\b(?:am|pm|est|edt)\b", short_detail, re.IGNORECASE):
            status = "Scheduled"
        else:
            status = short_detail or "Scheduled"
        games.append(
            {
                "away_abbr": away["team"].get("abbreviation", ""),
                "away_name": away["team"].get("displayName", ""),
                "away_short": away["team"].get("shortDisplayName", ""),
                "away_score": away.get("score", "0"),
                "home_abbr": home["team"].get("abbreviation", ""),
                "home_name": home["team"].get("displayName", ""),
                "home_short": home["team"].get("shortDisplayName", ""),
                "home_score": home.get("score", "0"),
                "time_str": tip_str,
                "status": status,
            }
        )
    return games


@st.cache_data(ttl=600, show_spinner=False)
def fetch_espn_injuries() -> dict[str, dict]:
    try:
        r = requests.get(ESPN_INJURIES_URL, timeout=12)
        r.raise_for_status()
        data = r.json()
    except Exception:
        return {}
    inj_map = {}
    for team_entry in data.get("injuries", []):
        team_name = team_entry.get("displayName", "Unknown")
        for item in team_entry.get("injuries", []):
            name = item.get("athlete", {}).get("displayName", "")
            if not name:
                continue
            status = item.get("status", "Unknown")
            short_c = item.get("shortComment", "") or ""
            long_c = item.get("longComment", "") or ""
            combined = f"{short_c} {long_c}".lower()
            has_restriction = any(re.search(p, combined) for p in RESTRICTION_KEYWORDS)
            inj_map[name.lower()] = {
                "player": name,
                "team": team_name,
                "status": status,
                "comment": short_c or long_c or "No additional note.",
                "minutes_restriction": has_restriction,
                "type": (item.get("details") or {}).get("type", "—"),
                "return_date": (item.get("details") or {}).get("returnDate", "—"),
            }
    return inj_map


@st.cache_data(ttl=600, show_spinner=False)
def fetch_espn_news() -> list[dict]:
    try:
        r = requests.get(ESPN_NEWS_URL, timeout=12)
        r.raise_for_status()
        articles = r.json().get("articles", [])
    except Exception:
        return []
    parsed = []
    for art in articles:
        headline = art.get("headline", "")
        desc = art.get("description", "")
        combined = f"{headline} {desc}".lower()
        parsed.append(
            {
                "headline": headline,
                "description": desc,
                "restriction_flag": any(re.search(p, combined) for p in RESTRICTION_KEYWORDS),
                "link": art.get("links", {}).get("web", {}).get("href", ""),
            }
        )
    return parsed


@st.cache_data(ttl=1200, show_spinner=False)
def fetch_team_roster(team_id: str) -> list[dict]:
    try:
        r = requests.get(ESPN_ROSTER_URL.format(team_id=team_id), timeout=12)
        r.raise_for_status()
        data = r.json()
    except Exception:
        return []
    roster = []
    for ath in data.get("athletes", []):
        roster.append(
            {
                "id": str(ath.get("id", "")),
                "name": ath.get("displayName", ""),
                "pos": (ath.get("position") or {}).get("abbreviation", "—"),
                "jersey": ath.get("jersey", ""),
                "headshot": (ath.get("headshot") or {}).get("href", ""),
            }
        )
    return sorted(roster, key=lambda x: (x["pos"], x["name"]))


@st.cache_data(ttl=900, show_spinner=False)
def fetch_player_gamelog_espn(athlete_id: str) -> pd.DataFrame:
    try:
        r = requests.get(ESPN_GAMELOG_URL.format(athlete_id=athlete_id), timeout=15)
        r.raise_for_status()
        data = r.json()
    except Exception:
        return pd.DataFrame()
    labels = data.get("labels", [])
    events_meta = data.get("events", {}) or {}
    season_types = data.get("seasonTypes", [])
    if not labels or not season_types:
        return pd.DataFrame()
    reg_events = []
    for stype in season_types:
        st_name = (stype.get("displayName") or "").lower()
        for cat in stype.get("categories", []):
            for ev in cat.get("events", []):
                if "regular" in st_name or not reg_events:
                    reg_events.append(ev)
        if "regular" in st_name and reg_events:
            break
    rows = []
    for ev in reg_events:
        eid = str(ev.get("eventId", ""))
        stats = ev.get("stats", [])
        if len(stats) != len(labels):
            continue
        row = dict(zip(labels, stats))
        meta = events_meta.get(eid, {})
        raw_date = meta.get("gameDate", "")
        opp_abbr = (meta.get("opponent") or {}).get("abbreviation", "OPP")
        at_vs = meta.get("atVs", "vs")
        game_res = meta.get("gameResult", "")
        score = meta.get("score", "")
        try:
            dt = pd.to_datetime(raw_date, utc=True)
            dt_et = dt.tz_convert(ET_TZ)
            date_str = dt_et.strftime("%b %d")
            date_et_str = dt_et.strftime("%Y-%m-%d")
        except Exception:
            dt = pd.NaT
            date_str = raw_date[:10]
            date_et_str = raw_date[:10]
        row["EVENT_ID"] = eid
        row["GAME_DATE_DT"] = dt
        row["GAME_DATE_ET"] = date_et_str
        row["Date"] = date_str
        row["Matchup"] = f"{at_vs} {opp_abbr}"
        row["HomeAway"] = "Away" if at_vs == "@" else "Home"
        row["WL"] = game_res
        row["Score"] = score
        rows.append(row)
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)

    def parse_made_att(series, idx=0):
        return pd.to_numeric(series.astype(str).str.split("-").str[idx], errors="coerce").fillna(0)

    for col in ["MIN", "PTS", "REB", "AST", "BLK", "STL", "TO", "PF"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
        else:
            df[col] = 0
    df["FGA"] = parse_made_att(df["FG"], 1) if "FG" in df.columns else 0
    df["3PM"] = parse_made_att(df["3PT"], 0) if "3PT" in df.columns else 0
    df["3PA"] = parse_made_att(df["3PT"], 1) if "3PT" in df.columns else 0
    df["FTA"] = parse_made_att(df["FT"], 1) if "FT" in df.columns else 0
    df["PRA"] = df["PTS"] + df["REB"] + df["AST"]
    df["PR"] = df["PTS"] + df["REB"]
    df["PA"] = df["PTS"] + df["AST"]
    df["RA"] = df["REB"] + df["AST"]
    return df.sort_values("GAME_DATE_DT", ascending=False).reset_index(drop=True)


def auto_grade_pending_picks() -> tuple[int, str]:
    df = _normalize_track_df(st.session_state.track_record_df)
    pending_idx = df.index[df["status"] == "PENDING"].tolist()
    if not pending_idx:
        return 0, "No pending picks to grade."
    graded_now = 0
    now_trt = datetime.now(LOCAL_TZ).strftime("%Y-%m-%d %H:%M")
    for idx in pending_idx:
        pid = str(df.at[idx, "player_id"])
        s_date = str(df.at[idx, "slate_date"])
        stat_k = str(df.at[idx, "stat"])
        side_k = str(df.at[idx, "side"])
        line_v = float(df.at[idx, "line"]) if pd.notna(df.at[idx, "line"]) else 0.0
        odds_v = float(df.at[idx, "odds"]) if pd.notna(df.at[idx, "odds"]) else 1.85
        if not pid:
            continue
        df_g = fetch_player_gamelog_espn(pid)
        if df_g.empty or stat_k not in df_g.columns or "GAME_DATE_ET" not in df_g.columns:
            continue
        match = df_g[df_g["GAME_DATE_ET"] == s_date]
        if match.empty:
            continue
        g_row = match.iloc[0]
        if float(g_row["MIN"]) <= 0:
            df.at[idx, "status"] = "DNP"
            df.at[idx, "actual"] = 0.0
            df.at[idx, "units"] = 0.0
            df.at[idx, "graded_at_trt"] = now_trt
            graded_now += 1
            continue
        actual_v = float(g_row[stat_k])
        if actual_v == line_v:
            res, u = "PUSH", 0.0
        elif (side_k == "Over" and actual_v > line_v) or (side_k == "Under" and actual_v < line_v):
            res, u = "WIN", round(odds_v - 1.0, 3)
        else:
            res, u = "LOSS", -1.0
        df.at[idx, "status"] = res
        df.at[idx, "actual"] = actual_v
        df.at[idx, "units"] = u
        df.at[idx, "graded_at_trt"] = now_trt
        graded_now += 1

    if graded_now > 0:
        st.session_state.track_record_df = df
        _, msg = save_track_record(df)
        return graded_now, f"Graded {graded_now} pick(s). {msg}"
    return 0, "No newly finished box scores matched pending picks yet."


# -----------------------------------------------------------------------------
# Live Data Fetchers — The Odds API v4
# -----------------------------------------------------------------------------
@st.cache_data(ttl=1800, show_spinner=False)
def fetch_odds_events(api_key: str) -> list[dict]:
    if not api_key:
        return []
    try:
        r = requests.get(ODDS_EVENTS_URL, params={"apiKey": api_key}, timeout=12)
        if r.status_code != 200:
            return []
        return r.json()
    except Exception:
        return []


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_event_props_batch(
    api_key: str,
    event_id: str,
    markets_tuple: tuple[str, ...],
    region: str = "us",
    bookmakers: str = "",
) -> tuple[dict, dict, str | None]:
    """
    Fetches event player props from The Odds API v4.
    v0.8 fix: strictly keys standard Over/Under pairs by (book_title, float(point))
    so alternate/milestone lines never cross-overwrite another line's odds.
    Computes consensus line, two-way de-vigged probabilities, and sanity flags.
    """
    if not api_key or not event_id or not markets_tuple:
        return {}, {}, None
    params = {
        "apiKey": api_key,
        "markets": ",".join(markets_tuple),
        "oddsFormat": "decimal",
    }
    bm_clean = ",".join([b.strip() for b in (bookmakers or "").split(",") if b.strip()])
    if bm_clean:
        params["bookmakers"] = bm_clean
    else:
        params["regions"] = region
    try:
        r = requests.get(ODDS_EVENT_PROPS_URL.format(event_id=event_id), params=params, timeout=15)
        remaining = r.headers.get("x-requests-remaining")
        if r.status_code != 200:
            return {}, {}, remaining
        data = r.json()
    except Exception:
        return {}, {}, None

    std_map = {v: k for k, v in STAT_TO_ODDS_MARKET.items()}
    alt_map = {v: k for k, v in ALT_STAT_TO_ODDS_MARKET.items()}
    raw_std: dict[str, dict[str, dict[tuple[str, float], dict]]] = {}
    parsed_alt: dict[str, dict] = {}

    for book in data.get("bookmakers", []):
        book_title = book.get("title", "Book")
        for mkt in book.get("markets", []):
            mkey = mkt.get("key", "")
            is_alt = mkey in alt_map
            stat_key = alt_map.get(mkey) if is_alt else std_map.get(mkey)
            if not stat_key:
                continue
            for out in mkt.get("outcomes", []):
                player_name = (out.get("description") or "").strip().lower()
                if not player_name:
                    continue
                side = (out.get("name") or "").strip().lower()
                point = out.get("point")
                price = out.get("price")
                if point is None or price is None or side not in ("over", "under"):
                    continue
                try:
                    pt_f = float(point)
                    pr_f = float(price)
                except Exception:
                    continue
                if pr_f <= 1.01:
                    continue
                if not is_alt:
                    by_line = raw_std.setdefault(player_name, {}).setdefault(stat_key, {})
                    l_key = (book_title, round(pt_f, 2))
                    slot = by_line.setdefault(
                        l_key,
                        {"line": pt_f, "over_odds": None, "under_odds": None, "book": book_title},
                    )
                    if side == "over":
                        slot["over_odds"] = pr_f
                    elif side == "under":
                        slot["under_odds"] = pr_f
                else:
                    p_entry = parsed_alt.setdefault(player_name, {})
                    alt_list = p_entry.setdefault(stat_key, [])
                    alt_list.append(
                        {"side": side.capitalize(), "line": pt_f, "odds": pr_f, "book": book_title}
                    )

    parsed_std: dict[str, dict] = {}
    for p_name, stat_buckets in raw_std.items():
        for stat_key, line_slots in stat_buckets.items():
            all_slots = list(line_slots.values())
            complete = [
                s for s in all_slots
                if s["over_odds"] is not None and s["under_odds"] is not None
            ]
            if not complete:
                fb = all_slots[0]
                parsed_std.setdefault(p_name, {})[stat_key] = {
                    "line": fb["line"],
                    "over_odds": fb["over_odds"],
                    "under_odds": fb["under_odds"],
                    "book": fb["book"],
                    "devig_over": None,
                    "devig_under": None,
                    "overround": None,
                    "consensus_line": fb["line"],
                    "n_books": 0,
                    "sanity_ok": False,
                    "sanity_reason": "Missing one side",
                }
                continue

            lines_sorted = sorted(s["line"] for s in complete)
            mid_i = len(lines_sorted) // 2
            consensus_line = (
                lines_sorted[mid_i]
                if len(lines_sorted) % 2 == 1
                else (lines_sorted[mid_i - 1] + lines_sorted[mid_i]) / 2.0
            )

            def _slot_rank(s: dict) -> tuple:
                ov = s["over_odds"]
                un = s["under_odds"]
                ovr = (1.0 / ov) + (1.0 / un)
                in_band = (0.96 <= ovr <= 1.20) and (max(ov, un) <= DEFAULT_MAX_MAIN_ODDS) and (min(ov, un) >= 1.20)
                return (0 if in_band else 1, abs(s["line"] - consensus_line), abs(ov - un), ovr)

            complete.sort(key=_slot_rank)
            best = complete[0]
            ov_b, un_b = best["over_odds"], best["under_odds"]
            ovr_b = (1.0 / ov_b) + (1.0 / un_b)
            dv_o, dv_u = devig_two_way(ov_b, un_b)

            same_line = [s for s in complete if abs(s["line"] - best["line"]) < 1e-6]
            if len(same_line) >= 3:
                ov_s = sorted(s["over_odds"] for s in same_line)
                un_s = sorted(s["under_odds"] for s in same_line)
                m_i = len(same_line) // 2
                med_ov = ov_s[m_i] if len(same_line) % 2 == 1 else (ov_s[m_i - 1] + ov_s[m_i]) / 2.0
                med_un = un_s[m_i] if len(same_line) % 2 == 1 else (un_s[m_i - 1] + un_s[m_i]) / 2.0
            else:
                med_ov, med_un = ov_b, un_b

            reasons = []
            if ovr_b < 0.96 or ovr_b > 1.20:
                reasons.append(f"Overround {ovr_b:.2f}")
            if max(ov_b, un_b) > DEFAULT_MAX_MAIN_ODDS:
                reasons.append(f"Main odds > {DEFAULT_MAX_MAIN_ODDS:.2f}")
            if len(same_line) >= 3 and (abs(ov_b - med_ov) > 0.35 or abs(un_b - med_un) > 0.35):
                reasons.append("Book price outlier vs peers")

            parsed_std.setdefault(p_name, {})[stat_key] = {
                "line": best["line"],
                "over_odds": ov_b,
                "under_odds": un_b,
                "book": best["book"],
                "devig_over": dv_o,
                "devig_under": dv_u,
                "overround": ovr_b,
                "consensus_line": consensus_line,
                "n_books": len({s["book"] for s in complete}),
                "sanity_ok": len(reasons) == 0,
                "sanity_reason": "; ".join(reasons),
            }

    for p_name, stat_dict in parsed_alt.items():
        for s_key, items in stat_dict.items():
            seen = set()
            deduped = []
            for it in sorted(items, key=lambda x: (x["side"], x["line"])):
                k = (it["side"], it["line"])
                if k not in seen:
                    seen.add(k)
                    deduped.append(it)
            stat_dict[s_key] = deduped

    return parsed_std, parsed_alt, remaining


def find_event_id_for_team(team_name: str, odds_events: list[dict]) -> str | None:
    if not team_name or not odds_events:
        return None
    t_low = team_name.lower()
    for ev in odds_events:
        home = (ev.get("home_team") or "").lower()
        away = (ev.get("away_team") or "").lower()
        if t_low == home or t_low == away or t_low in home or t_low in away:
            return ev.get("id")
    return None


def status_pill_html(player_name: str, inj_map: dict) -> str:
    info = inj_map.get(player_name.lower())
    if not info:
        return '<span class="pill-healthy">● Healthy</span>'
    st_low = info["status"].lower()
    if "out" in st_low:
        return '<span class="pill-out">● Out</span>'
    if info["minutes_restriction"]:
        return f'<span class="pill-warn">⚠ {info["status"]} • Min Limit</span>'
    return f'<span class="pill-warn">● {info["status"]}</span>'


def grade_edge(edge_val: float, stat_label: str) -> tuple[str, str]:
    strong_thresh = 1.5 if stat_label in ("PTS", "PRA", "PR", "PA", "RA") else 0.75
    lean_thresh = 0.5 if stat_label in ("PTS", "PRA", "PR", "PA", "RA") else 0.3
    if edge_val >= strong_thresh:
        return "STRONG OVER EDGE", "edge-over-strong"
    if edge_val >= lean_thresh:
        return "LEAN OVER", "edge-over-lean"
    if edge_val <= -strong_thresh:
        return "STRONG UNDER EDGE", "edge-under-strong"
    if edge_val <= -lean_thresh:
        return "LEAN UNDER", "edge-under-lean"
    return "FAIR / NO EDGE", "edge-neutral"


def kelly_fraction(win_prob: float, dec_odds: float, fraction: float = 0.25) -> float:
    b = dec_odds - 1.0
    if b <= 0:
        return 0.0
    q = 1.0 - win_prob
    f = (b * win_prob - q) / b
    return max(0.0, f * fraction)


# -----------------------------------------------------------------------------
# Load Shared ESPN Data
# -----------------------------------------------------------------------------
teams = fetch_espn_teams()
team_by_abbr = {t["abbr"]: t for t in teams}
injuries_map = fetch_espn_injuries()
today_et_date = datetime.now(ET_TZ).date()
slate_date_str = st.session_state.slate_date.strftime("%Y%m%d")
slate_date_iso = st.session_state.slate_date.strftime("%Y-%m-%d")
scoreboard = fetch_espn_scoreboard(slate_date_str)
news_feed = fetch_espn_news()

playing_today = {}
home_status_today = {}
for g in scoreboard:
    playing_today[g["away_abbr"]] = f"@ {g['home_abbr']} • {g['time_str']}"
    playing_today[g["home_abbr"]] = f"vs {g['away_abbr']} • {g['time_str']}"
    home_status_today[g["away_abbr"]] = False
    home_status_today[g["home_abbr"]] = True

# -----------------------------------------------------------------------------
# Sidebar: Currency + Bankroll + Parlay Builder + PNG Slip Card
# -----------------------------------------------------------------------------
with st.sidebar:
    st.markdown(f"## 🔥 EdgeLog NBA `{APP_VERSION}`")
    st.caption("Personal xStat, Track Record & Slip Terminal")

    currency_label = st.selectbox("Currency", list(CURRENCIES.keys()), index=0)
    curr_sym = CURRENCIES[currency_label]
    curr_code = currency_label.split()[0]

    if st.button("🔄 Refresh ESPN Only (Saves Credits)", use_container_width=True):
        fetch_espn_teams.clear()
        fetch_espn_scoreboard.clear()
        fetch_espn_injuries.clear()
        fetch_espn_news.clear()
        fetch_team_roster.clear()
        fetch_player_gamelog_espn.clear()
        st.rerun()

    with st.expander("🔑 Live Sportsbook Props (Odds API)", expanded=False):
        odds_key = st.text_input(
            "API Key",
            value=get_default_odds_key(),
            type="password",
            help="Free starter plan: 500 credits/month at the-odds-api.com.",
        )
        odds_region = st.selectbox("Region", ["us", "eu", "uk", "au"], index=0)
        odds_bookmakers = st.text_input(
            "Bookmakers Override (optional, ≤10 = 1 region)",
            value="",
            placeholder="e.g. draftkings,fanduel,betmgm,pinnacle",
            help="Comma-separated Odds API bookmaker keys. Overrides Region and saves credits across multiple regions.",
        )
        selected_markets = st.multiselect(
            "Markets to batch-fetch",
            options=["PTS", "REB", "AST", "3PM", "PRA"],
            default=["PTS", "REB", "AST", "PRA"],
        )
        include_alt = st.checkbox(
            "Include Alt Lines (2x credits)",
            value=False,
            help="Adds _alternate markets so you can pick alt lines & odds from a dropdown on each player page.",
        )
        if st.session_state.odds_remaining is not None:
            st.caption(f"Credits remaining: **{st.session_state.odds_remaining}**")

    odds_events = fetch_odds_events(odds_key) if odds_key else []

    st.divider()
    st.markdown(f"### 🎰 Parlay / Slip Builder ({len(st.session_state.watchlist)})")

    if not st.session_state.watchlist:
        st.caption("Add picks from any player page or **🔥 Recommended Bets** to generate a neon PNG slip card, check EV, and log legs.")
    else:
        c_st, c_bk = st.columns(2)
        with c_st:
            stake = st.number_input(f"Stake ({curr_sym})", min_value=1.0, value=25.0, step=5.0)
        with c_bk:
            bankroll = st.number_input(f"Bankroll ({curr_sym})", min_value=1.0, value=500.0, step=50.0)

        combined_odds = math.prod(item["odds"] for item in st.session_state.watchlist)
        combined_hit_prob = math.prod((item["hit_rate"] / 100.0) for item in st.session_state.watchlist)
        implied_prob = (1.0 / combined_odds) * 100 if combined_odds > 0 else 0.0
        parlay_ev = (combined_hit_prob * combined_odds - 1.0) * 100
        payout = stake * combined_odds
        profit = payout - stake
        q_kelly_amt = bankroll * kelly_fraction(combined_hit_prob, combined_odds, fraction=0.25)

        team_counts = {}
        for it in st.session_state.watchlist:
            tm = it.get("team", "")
            if tm:
                team_counts[tm] = team_counts.get(tm, 0) + 1
        sgp_teams = [k for k, v in team_counts.items() if v > 1]

        ev_color = "#00f59b" if parlay_ev >= 0 else "#ff2e93"
        st.markdown(
            f'<div class="parlay-box">'
            f'<div style="font-size:0.76rem;color:#94a3b8;font-weight:700;">{len(st.session_state.watchlist)}-LEG PARLAY</div>'
            f'<div style="font-size:1.55rem;font-weight:900;color:#ffffff;">{combined_odds:.2f}x</div>'
            f'<div style="font-size:0.83rem;color:#e2e8f0;margin-top:4px;">Model Hit: <b>{combined_hit_prob*100:.1f}%</b> &nbsp;|&nbsp; Imp: <b>{implied_prob:.1f}%</b></div>'
            f'<div style="font-size:0.88rem;font-weight:800;color:{ev_color};margin-top:2px;">EV: {parlay_ev:+.1f}%</div>'
            f'<div style="font-size:0.84rem;color:#fbbf24;margin-top:4px;font-weight:700;">Payout: {curr_sym}{payout:,.2f} (+{curr_sym}{profit:,.2f})</div>'
            f'<div style="font-size:0.78rem;color:#38bdf8;margin-top:3px;">¼-Kelly Stake: <b>{curr_sym}{q_kelly_amt:,.2f}</b></div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        if sgp_teams:
            st.warning(f"⚠️ Same-team legs detected ({', '.join(sgp_teams)}) — check your book's SGP/multi rules.")

        # Neon PNG Slip Card Generator
        if HAS_PIL:
            hide_stake_png = st.checkbox("Hide stake & payout on PNG card", value=False)
            png_bytes = generate_slip_png(
                st.session_state.watchlist,
                stake=stake,
                curr_sym=curr_sym,
                show_stake=not hide_stake_png,
            )
            if png_bytes:
                st.image(png_bytes, use_container_width=True)
                st.download_button(
                    "⬇️ Download Slip PNG Card",
                    data=png_bytes,
                    file_name=f"edgelog_slip_{datetime.now(LOCAL_TZ).strftime('%Y%m%d_%H%M')}.png",
                    mime="image/png",
                    use_container_width=True,
                )
        else:
            st.caption("Install `pillow` in `requirements.txt` to enable PNG slip cards.")

        if st.button("📌 Log Slip Legs to Track Record", use_container_width=True):
            slip_items = [{**it, "source": "Slip", "model_prob_pct": it.get("hit_rate", 50.0)} for it in st.session_state.watchlist]
            n_added, msg = log_picks_to_track_record(slip_items)
            if n_added > 0:
                st.success(f"Logged {n_added} leg(s). {msg}")
            else:
                st.info(msg)

        lines_out = []
        for idx, item in enumerate(st.session_state.watchlist):
            ev_pct = ((item["hit_rate"] / 100.0) * item["odds"] - 1.0) * 100
            st.markdown(
                f"**{item['player']}** — {item['side']} {item['line']} {item['stat']} @ **{item['odds']:.2f}**  \n"
                f"<span style='font-size:0.78rem;color:#94a3b8;'>xStat: {item['xstat']:.1f} | Model: {item['hit_rate']:.1f}% | {ev_pct:+.1f}% EV</span>",
                unsafe_allow_html=True,
            )
            lines_out.append(
                f"{item['player']} | {item['side']} {item['line']} {item['stat']} @ {item['odds']:.2f} (Model: {item['hit_rate']:.1f}%)"
            )
            if st.button("Remove", key=f"rm_{idx}"):
                st.session_state.watchlist.pop(idx)
                st.rerun()
            st.markdown("---")

        slip_text = (
            "\n".join(lines_out)
            + f"\n---\nCombined: {combined_odds:.2f}x | Model Hit: {combined_hit_prob*100:.1f}% | EV: {parlay_ev:+.1f}% | Stake: {curr_sym}{stake:.2f} {curr_code} -> {curr_sym}{payout:,.2f}"
        )
        st.text_area("Copy-paste slip (WhatsApp / Telegram)", value=slip_text, height=120)
        if st.button("Clear Slip", use_container_width=True):
            st.session_state.watchlist = []
            st.rerun()

# =============================================================================
# VIEW 1: HOME (TRACK RECORD BANNER + TODAY'S GAMES FIRST)
# =============================================================================
if st.session_state.view == "home":
    st.markdown(f"# 🔥 EdgeLog NBA `{APP_VERSION}`")
    st.caption("Personal prop & EV terminal • Teammate-Out splits, Track Record auto-grader & neon PNG slips")

    # Live Track Record Banner (real logged results only)
    tr_df = _normalize_track_df(st.session_state.track_record_df)
    graded_all = tr_df[tr_df["status"].isin(["WIN", "LOSS", "PUSH"])]
    all_stats = compute_record_stats(tr_df)

    if graded_all.empty:
        pend_txt = f" • {all_stats['pending']} Pending" if all_stats["pending"] > 0 else ""
        st.markdown(
            f'<div class="track-banner">'
            f'<div><b style="color:#00f59b;">📊 TRACK RECORD</b> &nbsp;<span style="color:#cbd5e1;">No graded picks yet{pend_txt} — log edges from <b>Recommended Bets</b> or your <b>Slip</b> to track real W-L-P & ROI.</span></div>'
            f'<div style="font-size:0.78rem;color:#94a3b8;">{st.session_state.track_storage_label}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    else:
        latest_date = graded_all["slate_date"].max()
        last_stats = compute_record_stats(graded_all[graded_all["slate_date"] == latest_date])
        l7_cutoff = (today_et_date - timedelta(days=7)).strftime("%Y-%m-%d")
        l7_stats = compute_record_stats(graded_all[graded_all["slate_date"] >= l7_cutoff])
        last_col = "#00f59b" if last_stats["units"] >= 0 else "#ff2e93"
        l7_col = "#00f59b" if l7_stats["units"] >= 0 else "#ff2e93"
        all_col = "#00f59b" if all_stats["units"] >= 0 else "#ff2e93"
        last_rec = (
            f'{last_stats["w"]}-{last_stats["l"]}-{last_stats["p"]}'
            if last_stats["p"]
            else f'{last_stats["w"]}-{last_stats["l"]}'
        )
        all_rec = (
            f'{all_stats["w"]}-{all_stats["l"]}-{all_stats["p"]}'
            if all_stats["p"]
            else f'{all_stats["w"]}-{all_stats["l"]}'
        )
        st.markdown(
            f'<div class="track-banner">'
            f'<div><span style="color:#94a3b8;font-size:0.76rem;font-weight:700;">LAST SLATE ({latest_date})</span><br>'
            f'<b style="color:#fff;font-size:1.0rem;">{last_rec}</b> '
            f'<span style="color:{last_col};font-weight:800;">({last_stats["units"]:+.2f}u)</span></div>'
            f'<div><span style="color:#94a3b8;font-size:0.76rem;font-weight:700;">L7 DAYS</span><br>'
            f'<b style="color:#fff;font-size:1.0rem;">{l7_stats["hit_pct"]:.0f}%</b> '
            f'<span style="color:{l7_col};font-weight:800;">({l7_stats["units"]:+.2f}u)</span></div>'
            f'<div><span style="color:#94a3b8;font-size:0.76rem;font-weight:700;">ALL-TIME (1u flat)</span><br>'
            f'<b style="color:#fff;font-size:1.0rem;">{all_rec}</b> '
            f'<span style="color:{all_col};font-weight:800;">({all_stats["units"]:+.2f}u • {all_stats["roi_pct"]:+.1f}% ROI)</span></div>'
            f'<div><span style="color:#94a3b8;font-size:0.76rem;font-weight:700;">PENDING</span><br>'
            f'<b style="color:#fbbf24;font-size:1.0rem;">{all_stats["pending"]}</b></div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    slate_tab_title = (
        f"📅 Today's Games ({len(scoreboard)})"
        if st.session_state.slate_date == today_et_date
        else f"📅 {st.session_state.slate_date.strftime('%b %d')} Games ({len(scoreboard)})"
    )

    tab_slate, tab_rec, tab_track, tab_teams, tab_inj = st.tabs(
        [
            slate_tab_title,
            "🔥 Recommended Bets",
            "📈 Track Record",
            "🏆 All 30 Teams",
            f"🏥 Injury & Min Limit ({len(injuries_map)})",
        ]
    )

    # ---------- TAB 1: GAMES ----------
    with tab_slate:
        c_dt, c_prev, c_now, c_next, _ = st.columns([2.0, 1.0, 1.0, 1.0, 3.0])
        with c_dt:
            st.date_input("NBA Slate Date (US ET)", key="slate_date", label_visibility="collapsed")
        with c_prev:
            st.button("← Prev", on_click=shift_slate_date, args=(-1,), use_container_width=True)
        with c_now:
            st.button("Today", on_click=reset_slate_today, use_container_width=True)
        with c_next:
            st.button("Next →", on_click=shift_slate_date, args=(1,), use_container_width=True)
        st.caption("Tip-off times shown in **Türkiye time (`TRT`, UTC+3)**. Slates follow the NBA US Eastern game day.")

        if not scoreboard:
            st.info(f"No games listed on ESPN for {st.session_state.slate_date.strftime('%b %d, %Y')} (NBA schedule date).")
        else:
            for idx, g in enumerate(scoreboard):
                ev_id = find_event_id_for_team(g["home_name"], odds_events)
                loaded_badge = " • ✅ Props Loaded" if (ev_id and ev_id in st.session_state.game_props_cache) else ""
                st.markdown(
                    f'<div class="game-card">'
                    f'<div style="display:flex;justify-content:space-between;align-items:center;">'
                    f'<div style="font-size:1.08rem;font-weight:800;">{g["away_short"]} ({g["away_score"]}) &nbsp;@&nbsp; {g["home_short"]} ({g["home_score"]})</div>'
                    f'<div style="font-size:0.85rem;color:#00f59b;font-weight:700;">{g["status"]} • {g["time_str"]}{loaded_badge}</div>'
                    f'</div></div>',
                    unsafe_allow_html=True,
                )
                b1, b2, _ = st.columns([1.8, 1.8, 4.4])
                with b1:
                    if st.button("🏀 Open Matchup", key=f"gm_open_{idx}", use_container_width=True):
                        go_game(g)
                        st.rerun()
                with b2:
                    if odds_key and ev_id:
                        cached_label = "✓ Props Loaded" if ev_id in st.session_state.game_props_cache else "⚡ Fetch Game Props"
                        if st.button(cached_label, key=f"fp_{idx}", use_container_width=True):
                            mkts = [STAT_TO_ODDS_MARKET[m] for m in selected_markets if m in STAT_TO_ODDS_MARKET]
                            if include_alt:
                                mkts += [ALT_STAT_TO_ODDS_MARKET[m] for m in selected_markets if m in ALT_STAT_TO_ODDS_MARKET]
                            with st.spinner("Batch-fetching all players' lines for this game..."):
                                std_p, alt_p, rem = fetch_event_props_batch(odds_key, ev_id, tuple(mkts), odds_region, odds_bookmakers)
                            st.session_state.game_props_cache[ev_id] = std_p
                            st.session_state.game_alt_props_cache[ev_id] = alt_p
                            if rem is not None:
                                st.session_state.odds_remaining = rem
                            st.rerun()

    # ---------- TAB 2: RECOMMENDED BETS ----------
    with tab_rec:
        st.markdown("### ⚡ Calibrated Edges (v0.8 Guards + De-Vigged Shrinkage)")
        st.caption("Uses **minutes-scaled variance + minutes uncertainty**, shrinks raw model probability toward the **de-vigged market**, pauses **Unders** when rotation teammates are Out/Doubtful, and enforces **correlation caps** on Top 5 / Top 10.")

        with st.expander("🛡️ Calibration & Guard Controls", expanded=False):
            gc1, gc2, gc3, gc4 = st.columns(4)
            with gc1:
                blend_alpha = st.slider(
                    "Model Weight (α)",
                    min_value=0.10, max_value=1.00, value=DEFAULT_BLEND_ALPHA, step=0.05,
                    help="p_adj = α · p_model + (1 - α) · p_market_devig. Start at 0.25–0.40.",
                )
            with gc2:
                max_rel_gap = st.slider(
                    "Max |xStat-Line| / Line",
                    min_value=0.10, max_value=0.80, value=DEFAULT_MAX_REL_GAP, step=0.05,
                    help="Gaps wider than this are flagged as missing-info alerts instead of ranked.",
                )
            with gc3:
                max_ev_cap = st.slider(
                    "Max EV% Cap",
                    min_value=5.0, max_value=80.0, value=DEFAULT_MAX_EV_PCT, step=5.0,
                    help="On liquid NBA props, >25% EV usually signals stale lines or injury shifts.",
                )
            with gc4:
                max_main_odds = st.number_input(
                    "Max Main Odds", min_value=1.90, max_value=4.00, value=DEFAULT_MAX_MAIN_ODDS, step=0.05,
                )
            gg1, gg2, gg3 = st.columns(3)
            with gg1:
                pause_inj_unders = st.checkbox("Pause Unders w/ Out/Doubtful rotation mate", value=True)
            with gg2:
                max_per_player = st.number_input("Max / Player (Top N)", min_value=1, max_value=4, value=DEFAULT_MAX_PER_PLAYER, step=1)
            with gg3:
                max_per_team = st.number_input("Max / Team (Top N)", min_value=1, max_value=99, value=DEFAULT_MAX_PER_TEAM, step=1)

        if not st.session_state.game_props_cache:
            st.info("No game props loaded yet. Open **Today's Games** and click **Fetch Game Props** for any matchup, then come back here.")
        else:
            if st.button("🚀 Scan ALL Loaded Games (v0.8 Calibrated)", use_container_width=True):
                qualified = []
                flagged = []
                skip_missing_side = 0
                skip_neg_ev = 0
                team_inj_cache: dict[str, dict] = {}

                with st.spinner("Checking team injuries, minutes-scaled variance, de-vigged odds & guard rules..."):
                    roster_lookup = {}
                    for t in teams:
                        ev_id = find_event_id_for_team(t["name"], odds_events)
                        if ev_id and ev_id in st.session_state.game_props_cache:
                            r_list = fetch_team_roster(t["id"])
                            for p in r_list:
                                roster_lookup[p["name"].lower()] = (p, t, ev_id)

                            out_d_players = []
                            t_name_low = t["name"].lower()
                            seen_names = set()
                            for p_k, inf in injuries_map.items():
                                st_low = inf["status"].lower()
                                if "out" not in st_low and "doubtful" not in st_low:
                                    continue
                                if inf.get("team", "").lower() == t_name_low or any(rp["name"].lower() == p_k for rp in r_list):
                                    if p_k not in seen_names:
                                        seen_names.add(p_k)
                                        out_d_players.append((p_k, inf["player"]))
                            rot_out = []
                            recent_out_d = []
                            r_id_map = {rp["name"].lower(): rp["id"] for rp in r_list}
                            slate_ts = pd.Timestamp(st.session_state.slate_date).normalize()
                            for pk, pdisp in out_d_players[:8]:
                                pid_m = r_id_map.get(pk)
                                if not pid_m:
                                    continue
                                tm_df = fetch_player_gamelog_espn(pid_m)
                                if tm_df.empty:
                                    continue
                                pos_tm = tm_df[tm_df["MIN"] > 0]
                                if pos_tm.empty:
                                    continue
                                last_dt = pd.to_datetime(pos_tm["GAME_DATE_ET"].iloc[0], errors="coerce")
                                if pd.isna(last_dt):
                                    continue
                                days_since = (slate_ts - last_dt.normalize()).days
                                # Ignore long-term absences (14+ days out) already baked into L10 logs
                                if days_since <= 14:
                                    recent_out_d.append(pdisp)
                                    if float(pos_tm.head(15)["MIN"].mean()) >= 22.0:
                                        rot_out.append(pdisp)
                            team_inj_cache[t["abbr"]] = {
                                "all_out_d": [x[1] for x in out_d_players],
                                "out_d_keys": {x[0] for x in out_d_players},
                                "recent_out_d": recent_out_d,
                                "rot_out_d": rot_out,
                            }

                    for ev_id, players_dict in st.session_state.game_props_cache.items():
                        for p_low, stat_map in players_dict.items():
                            if p_low not in roster_lookup:
                                continue
                            p_obj, t_obj, _ = roster_lookup[p_low]
                            inj_entry = injuries_map.get(p_low)
                            inj_status_low = inj_entry["status"].lower() if inj_entry else ""
                            if "out" in inj_status_low or "doubtful" in inj_status_low:
                                continue
                            is_questionable = "questionable" in inj_status_low or "day-to-day" in inj_status_low
                            df_g = fetch_player_gamelog_espn(p_obj["id"])
                            if df_g.empty or len(df_g) < 3:
                                continue
                            exp_m = float(df_g.head(10)["MIN"].mean())
                            is_home_flag = home_status_today.get(t_obj["abbr"], True)
                            b2b_flag = is_player_b2b(df_g, ref_date=st.session_state.slate_date)

                            t_inj = team_inj_cache.get(
                                t_obj["abbr"],
                                {"all_out_d": [], "out_d_keys": set(), "recent_out_d": [], "rot_out_d": []},
                            )
                            mate_out_cnt = len(t_inj["out_d_keys"] - {p_low})
                            fresh_mate_out = [nm for nm in t_inj["recent_out_d"] if nm.lower() != p_low]
                            rot_mate_out = [nm for nm in t_inj["rot_out_d"] if nm.lower() != p_low]

                            for stat_k, prop_info in stat_map.items():
                                if stat_k not in df_g.columns:
                                    continue
                                ov_odds = prop_info.get("over_odds")
                                un_odds = prop_info.get("under_odds")
                                if not ov_odds or not un_odds or float(ov_odds) <= 1.01 or float(un_odds) <= 1.01:
                                    skip_missing_side += 1
                                    continue
                                ov_odds = float(ov_odds)
                                un_odds = float(un_odds)
                                dv_over, dv_under = devig_two_way(ov_odds, un_odds)

                                r_szn, r_rec, _, n_rec = estimate_rates_100(df_g, stat_k, DEFAULT_LEAGUE_PACE, 10)
                                xval = project_xstat(
                                    exp_min=exp_m,
                                    team_pace=DEFAULT_LEAGUE_PACE,
                                    opp_pace=DEFAULT_LEAGUE_PACE,
                                    r_season_100=r_szn,
                                    r_recent_100=r_rec,
                                    n_recent=n_rec,
                                    is_home=is_home_flag,
                                    is_b2b=b2b_flag,
                                )
                                line_v = float(prop_info["line"])
                                total_var, sigma_min_u = compute_projection_variance(df_g, stat_k, xval, exp_m, n_recent=10)
                                dist_name = STAT_DEFAULT_DIST.get(stat_k, "normal")
                                raw_p_over = prob_over(xval, line_v, total_var, dist=dist_name)
                                raw_p_under = 1.0 - raw_p_over

                                adj_p_over = blend_prob_with_market(raw_p_over, dv_over, alpha=blend_alpha)
                                adj_p_under = 1.0 - adj_p_over
                                ev_over = (adj_p_over * ov_odds - 1.0) * 100.0
                                ev_under = (adj_p_under * un_odds - 1.0) * 100.0

                                if ev_over >= ev_under:
                                    side = "Over"
                                    odds_v, opp_odds_v = ov_odds, un_odds
                                    raw_p, mkt_p, adj_p, ev_pct = raw_p_over, dv_over, adj_p_over, ev_over
                                else:
                                    side = "Under"
                                    odds_v, opp_odds_v = un_odds, ov_odds
                                    raw_p, mkt_p, adj_p, ev_pct = raw_p_under, dv_under, adj_p_under, ev_under

                                diff = xval - line_v
                                rel_gap = abs(diff) / max(line_v, 0.5)
                                l10_sub = df_g.head(10)
                                hits = int((l10_sub[stat_k] > line_v).sum()) if side == "Over" else int((l10_sub[stat_k] < line_v).sum())
                                l10_pct = (hits / len(l10_sub)) * 100.0

                                reasons = []
                                if not prop_info.get("sanity_ok", True):
                                    reasons.append(prop_info.get("sanity_reason") or "Odds sanity fail")
                                if max(ov_odds, un_odds) > max_main_odds:
                                    reasons.append(f"Odds {max(ov_odds, un_odds):.2f} > {max_main_odds:.2f}")
                                if rel_gap > max_rel_gap:
                                    reasons.append(f"Gap {rel_gap*100:.0f}% > {max_rel_gap*100:.0f}%")
                                if ev_pct > max_ev_cap:
                                    reasons.append(f"EV {ev_pct:.1f}% > {max_ev_cap:.0f}%")
                                if is_questionable:
                                    reasons.append(f"Injury tag: {inj_entry['status']} (check min limit)")
                                if pause_inj_unders and side == "Under" and (len(rot_mate_out) >= 2 or len(fresh_mate_out) >= 3):
                                    lbl = f"{len(rot_mate_out)} fresh rot / {len(fresh_mate_out)} fresh Out/D"
                                    reasons.append(f"Heavy fresh team inj ({lbl}) — Under paused")

                                rec_obj = {
                                    "slate_date": slate_date_iso,
                                    "player_id": p_obj["id"],
                                    "player": p_obj["name"],
                                    "team": t_obj["abbr"],
                                    "stat": stat_k,
                                    "dist": dist_name,
                                    "side": side,
                                    "line": line_v,
                                    "odds": odds_v,
                                    "opp_odds": opp_odds_v,
                                    "xstat": xval,
                                    "signed_edge": diff,
                                    "rel_gap_pct": rel_gap * 100.0,
                                    "model_prob_pct": adj_p * 100.0,
                                    "raw_model_prob_pct": raw_p * 100.0,
                                    "market_devig_prob_pct": mkt_p * 100.0,
                                    "alpha_used": blend_alpha,
                                    "exp_min": exp_m,
                                    "sigma_used": math.sqrt(total_var),
                                    "sigma_min": sigma_min_u,
                                    "team_out_count": mate_out_cnt,
                                    "l10_pct": l10_pct,
                                    "window": len(l10_sub),
                                    "ev_pct": ev_pct,
                                    "book": prop_info["book"],
                                    "flag_reasons": " • ".join(reasons),
                                }

                                if reasons:
                                    flagged.append(rec_obj)
                                elif ev_pct > 0:
                                    qualified.append(rec_obj)
                                else:
                                    skip_neg_ev += 1

                qualified.sort(key=lambda x: x["ev_pct"], reverse=True)
                flagged.sort(key=lambda x: x["ev_pct"], reverse=True)
                st.session_state.recommended_edges = qualified[:50]
                st.session_state.flagged_edges = flagged[:50]
                st.session_state.scan_summary = {
                    "qualified": len(qualified),
                    "flagged": len(flagged),
                    "skip_missing_side": skip_missing_side,
                    "skip_neg_ev": skip_neg_ev,
                    "alpha": blend_alpha,
                }

            sm = st.session_state.scan_summary
            if sm:
                st.info(
                    f"Scan complete (α={sm.get('alpha', DEFAULT_BLEND_ALPHA):.2f}): "
                    f"**{sm.get('qualified', 0)} qualified +EV** • "
                    f"**{sm.get('flagged', 0)} guard-flagged** • "
                    f"{sm.get('skip_missing_side', 0)} skipped (one-sided) • "
                    f"{sm.get('skip_neg_ev', 0)} ≤0% EV after shrinkage."
                )

            if st.session_state.recommended_edges:
                tr_cur = _normalize_track_df(st.session_state.track_record_df)
                top5_pick, top5_skip = select_uncorrelated_top_n(
                    st.session_state.recommended_edges, 5, max_per_player, max_per_team, tr_cur, slate_date_iso
                )
                top10_pick, top10_skip = select_uncorrelated_top_n(
                    st.session_state.recommended_edges, 10, max_per_player, max_per_team, tr_cur, slate_date_iso
                )

                lc1, lc2, lc3 = st.columns([2.0, 2.0, 3.0])
                with lc1:
                    if st.button(
                        f"📌 Log Top {len(top5_pick)} Uncorrelated",
                        key="log_top5_uncorr",
                        disabled=(len(top5_pick) == 0),
                        use_container_width=True,
                    ):
                        n_add, msg = log_picks_to_track_record([{**e, "source": "Bot"} for e in top5_pick])
                        st.success(f"Logged {n_add} uncorrelated pick(s) ({top5_skip} capped). {msg}") if n_add else st.info(msg)
                with lc2:
                    if st.button(
                        f"📌 Log Top {len(top10_pick)} Uncorrelated",
                        key="log_top10_uncorr",
                        disabled=(len(top10_pick) <= len(top5_pick)),
                        use_container_width=True,
                    ):
                        n_add, msg = log_picks_to_track_record([{**e, "source": "Bot"} for e in top10_pick])
                        st.success(f"Logged {n_add} uncorrelated pick(s) ({top10_skip} capped). {msg}") if n_add else st.info(msg)
                with lc3:
                    uncorr_only = st.checkbox(f"View uncorrelated only ({max_per_player}/player, {max_per_team}/team)", value=True)

                disp_edges = (
                    select_uncorrelated_top_n(
                        st.session_state.recommended_edges, 50, max_per_player, max_per_team
                    )[0]
                    if uncorr_only
                    else st.session_state.recommended_edges
                )

                for idx, e in enumerate(disp_edges):
                    badge_col = "#00f59b" if e["side"] == "Over" else "#ff2e93"
                    c_info, c_add, c_log = st.columns([4.4, 1.15, 0.95])
                    with c_info:
                        st.markdown(
                            f'<div class="rec-card">'
                            f'<div style="display:flex;justify-content:space-between;align-items:center;">'
                            f'<div><b style="font-size:1.0rem;color:#fff;">{e["player"]}</b> <span style="color:#94a3b8;font-size:0.82rem;">({e["team"]})</span>'
                            f' &nbsp; <b style="color:{badge_col};">{e["side"].upper()} {e["line"]} {e["stat"]}</b> @ <b>{e["odds"]:.2f}</b> <span style="color:#64748b;font-size:0.75rem;">(opp {e["opp_odds"]:.2f})</span></div>'
                            f'<div style="font-size:0.85rem;font-weight:800;color:#fbbf24;">Cal EV: {e["ev_pct"]:+.1f}%</div>'
                            f'</div>'
                            f'<div style="font-size:0.79rem;color:#94a3b8;margin-top:4px;">'
                            f'xStat: <b style="color:#38bdf8;">{e["xstat"]:.1f}</b> ({e["signed_edge"]:+.1f} / {e["rel_gap_pct"]:.0f}%) &nbsp;|&nbsp; '
                            f'Cal: <b style="color:#fff;">{e["model_prob_pct"]:.1f}%</b> '
                            f'<span style="color:#64748b;">(Raw {e["raw_model_prob_pct"]:.1f}% / Mkt {e["market_devig_prob_pct"]:.1f}%)</span> &nbsp;|&nbsp; '
                            f'σ: {e["sigma_used"]:.1f} &nbsp;|&nbsp; L{e["window"]}: {e["l10_pct"]:.0f}% &nbsp;|&nbsp; {e["book"]}'
                            f'</div></div>',
                            unsafe_allow_html=True,
                        )
                    with c_add:
                        st.write("")
                        if st.button("+ Slip", key=f"rec_add_{idx}", use_container_width=True):
                            st.session_state.watchlist.append(
                                {
                                    "slate_date": e["slate_date"],
                                    "player_id": e["player_id"],
                                    "player": e["player"],
                                    "team": e["team"],
                                    "stat": e["stat"],
                                    "side": e["side"],
                                    "line": e["line"],
                                    "xstat": e["xstat"],
                                    "odds": e["odds"],
                                    "opp_odds": e["opp_odds"],
                                    "market_devig_prob_pct": e["market_devig_prob_pct"],
                                    "raw_model_prob_pct": e["raw_model_prob_pct"],
                                    "alpha_used": e["alpha_used"],
                                    "exp_min": e["exp_min"],
                                    "sigma_used": e["sigma_used"],
                                    "book": e["book"],
                                    "team_out_count": e["team_out_count"],
                                    "window": e["window"],
                                    "hit_rate": e["model_prob_pct"],
                                }
                            )
                            st.rerun()
                    with c_log:
                        st.write("")
                        if st.button("📌 Log", key=f"rec_log_{idx}", use_container_width=True):
                            n_add, msg = log_picks_to_track_record([{**e, "source": "Bot"}])
                            st.toast(f"Logged {e['player']}!" if n_add else msg)
            elif sm:
                st.warning("No props cleared all v0.8 calibration & guard checks on this scan. Check the flagged expander below to inspect why.")

            if st.session_state.flagged_edges:
                with st.expander(f"⚠️ Suppressed / Guard-Flagged Props ({len(st.session_state.flagged_edges)}) — Manual Review Only", expanded=False):
                    st.caption("Do **not** auto-log these. Usually indicates an injury rotation shift, huge projection gap, or suspicious book price.")
                    flag_rows = [
                        {
                            "Player": f["player"],
                            "Tm": f["team"],
                            "Pick": f"{f['side']} {f['line']} {f['stat']}",
                            "Odds": f["odds"],
                            "xStat": round(f["xstat"], 2),
                            "Gap%": f"{f['rel_gap_pct']:.0f}%",
                            "Cal%": f"{f['model_prob_pct']:.1f}%",
                            "Raw%": f"{f['raw_model_prob_pct']:.1f}%",
                            "Mkt%": f"{f['market_devig_prob_pct']:.1f}%",
                            "EV%": f"{f['ev_pct']:+.1f}%",
                            "Flag Reason": f["flag_reasons"],
                        }
                        for f in st.session_state.flagged_edges
                    ]
                    st.dataframe(pd.DataFrame(flag_rows), use_container_width=True, hide_index=True)

    # ---------- TAB 3: TRACK RECORD & AUTO-GRADER ----------
    with tab_track:
        st.markdown(f"### 📈 Personal Track Record & Auto-Grader ({len(tr_df)} logged)")
        st.caption(f"Storage: **{st.session_state.track_storage_label}** • Flat `1u` sizing used for ROI & net units.")

        tb1, tb2, tb3 = st.columns([2.2, 1.6, 1.6])
        with tb1:
            if st.button("🔄 Refresh ESPN Logs & Auto-Grade Pending", use_container_width=True):
                fetch_player_gamelog_espn.clear()
                with st.spinner("Checking finished ESPN box scores..."):
                    n_g, msg = auto_grade_pending_picks()
                st.success(msg) if n_g > 0 else st.info(msg)
                st.rerun()
        with tb2:
            csv_bytes = _normalize_track_df(st.session_state.track_record_df).to_csv(index=False).encode("utf-8")
            st.download_button(
                "⬇️ Download CSV Backup",
                data=csv_bytes,
                file_name=f"edgelog_track_record_{datetime.now(LOCAL_TZ).strftime('%Y%m%d')}.csv",
                mime="text/csv",
                use_container_width=True,
            )
        with tb3:
            src_filter = st.selectbox("Source Filter", ["All", "Bot", "Slip", "Manual"], label_visibility="collapsed")

        with st.expander("📤 Restore CSV Backup / ➕ Log Manual Pick", expanded=False):
            up_file = st.file_uploader("Upload backup CSV (merges without duplicates)", type=["csv"])
            if up_file is not None:
                if st.button("Merge Uploaded CSV"):
                    up_df = _read_track_csv_text(up_file.getvalue().decode("utf-8"))
                    merged = _normalize_track_df(pd.concat([up_df, st.session_state.track_record_df], ignore_index=True))
                    st.session_state.track_record_df = merged
                    _, msg = save_track_record(merged)
                    st.success(f"Merged backup ({len(merged)} total rows). {msg}")
                    st.rerun()

            st.markdown("---")
            mm1, mm2, mm3, mm4, mm5 = st.columns([1.8, 1.0, 1.0, 1.0, 1.0])
            with mm1:
                m_player = st.text_input("Player Name", placeholder="e.g. Bam Adebayo")
            with mm2:
                m_stat = st.selectbox("Stat", ["PTS", "REB", "AST", "3PM", "PRA", "PR", "PA", "RA"], key="man_stat")
            with mm3:
                m_side = st.selectbox("Side", ["Over", "Under"], key="man_side")
            with mm4:
                m_line = st.number_input("Line", min_value=0.0, value=20.5, step=0.5, key="man_line")
            with mm5:
                m_odds = st.number_input("Odds", min_value=1.01, value=1.85, step=0.01, key="man_odds")
            if st.button("Add Manual Pick (Current Slate Date)"):
                if m_player.strip():
                    found_id, found_tm = "", ""
                    for t in teams:
                        for p in fetch_team_roster(t["id"]):
                            if p["name"].lower() == m_player.strip().lower():
                                found_id, found_tm = p["id"], t["abbr"]
                                break
                        if found_id:
                            break
                    n_add, msg = log_picks_to_track_record(
                        [
                            {
                                "slate_date": slate_date_iso,
                                "player_id": found_id,
                                "player": m_player.strip(),
                                "team": found_tm,
                                "stat": m_stat,
                                "side": m_side,
                                "line": m_line,
                                "odds": m_odds,
                                "xstat": m_line,
                                "model_prob_pct": (1.0 / m_odds) * 100.0,
                                "ev_pct": 0.0,
                                "source": "Manual",
                            }
                        ]
                    )
                    st.success(f"Logged manual pick. {msg}") if n_add else st.info(msg)
                    st.rerun()

        view_df = _normalize_track_df(st.session_state.track_record_df)
        if src_filter != "All":
            view_df = view_df[view_df["source"] == src_filter]

        if view_df.empty:
            st.info("No picks logged under this filter yet.")
        else:
            st_m = compute_record_stats(view_df)
            k1, k2, k3, k4, k5 = st.columns(5)
            pend_lbl = f"{st_m['pending']} pending • {st_m['voids']} void" if st_m["voids"] else f"{st_m['pending']} pending"
            k1.metric("Record (W-L-P)", f"{st_m['w']}-{st_m['l']}-{st_m['p']}", pend_lbl)
            k2.metric("Actual Hit Rate", f"{st_m['hit_pct']:.1f}%")
            k3.metric("Avg Model Prob", f"{st_m['avg_prob']:.1f}%", f"{st_m['hit_pct'] - st_m['avg_prob']:+.1f}% cal" if (st_m["w"] + st_m["l"]) else None)
            k4.metric("Net Units (1u)", f"{st_m['units']:+.2f}u")
            k5.metric("ROI", f"{st_m['roi_pct']:+.1f}%")

            c1b, c2b, c3b = st.columns(3)
            bm_txt = f"{st_m['brier_model']:.4f}" if not math.isnan(st_m["brier_model"]) else "—"
            bk_txt = f"Mkt: {st_m['brier_market']:.4f}" if not math.isnan(st_m["brier_market"]) else None
            lm_txt = f"{st_m['logloss_model']:.4f}" if not math.isnan(st_m["logloss_model"]) else "—"
            lk_txt = f"Mkt: {st_m['logloss_market']:.4f}" if not math.isnan(st_m["logloss_market"]) else None
            clv_txt = f"{st_m['avg_clv_pct']:+.2f}%" if not math.isnan(st_m["avg_clv_pct"]) else "—"
            c1b.metric("Brier Score (lower=better)", bm_txt, bk_txt)
            c2b.metric("Log Loss (lower=better)", lm_txt, lk_txt)
            c3b.metric("Avg Price CLV% (same line)", clv_txt, f"n={st_m['clv_n']} logged" if st_m["clv_n"] else "No closing odds yet")

            graded_v = view_df[view_df["status"].isin(["WIN", "LOSS", "PUSH"])]
            if not graded_v.empty:
                b_l, b_r = st.columns(2)
                with b_l:
                    st.markdown("#### Breakdown by Stat")
                    stat_rows = []
                    for sk, grp in graded_v.groupby("stat"):
                        cs = compute_record_stats(grp)
                        stat_rows.append(
                            {"Stat": sk, "W-L-P": f"{cs['w']}-{cs['l']}-{cs['p']}", "Hit %": f"{cs['hit_pct']:.1f}%", "Units": round(cs["units"], 2), "ROI %": f"{cs['roi_pct']:+.1f}%"}
                        )
                    st.dataframe(pd.DataFrame(stat_rows), use_container_width=True, hide_index=True)
                with b_r:
                    st.markdown("#### Breakdown by Slate Date")
                    dt_rows = []
                    for dk, grp in graded_v.groupby("slate_date"):
                        cs = compute_record_stats(grp)
                        dt_rows.append(
                            {"Date": dk, "W-L-P": f"{cs['w']}-{cs['l']}-{cs['p']}", "Hit %": f"{cs['hit_pct']:.1f}%", "Units": round(cs["units"], 2)}
                        )
                    dt_df = pd.DataFrame(dt_rows).sort_values("Date", ascending=False)
                    st.dataframe(dt_df, use_container_width=True, hide_index=True)

            st.markdown("#### Logged Picks")
            disp_cols = [
                "slate_date", "source", "player", "team", "side", "line", "stat",
                "odds", "opp_odds", "xstat", "model_prob_pct", "raw_model_prob_pct",
                "market_devig_prob_pct", "closing_line", "closing_odds", "actual", "status", "units",
            ]
            st.dataframe(
                view_df.sort_values(["slate_date", "logged_at_trt"], ascending=False)[disp_cols].rename(
                    columns={
                        "slate_date": "Date",
                        "source": "Src",
                        "player": "Player",
                        "team": "Tm",
                        "side": "Side",
                        "line": "Line",
                        "stat": "Stat",
                        "odds": "Odds",
                        "opp_odds": "OppOdds",
                        "xstat": "xStat",
                        "model_prob_pct": "Cal%",
                        "raw_model_prob_pct": "Raw%",
                        "market_devig_prob_pct": "Mkt%",
                        "closing_line": "CLine",
                        "closing_odds": "COdds",
                        "actual": "Actual",
                        "status": "Status",
                        "units": "Units",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

            with st.expander("📍 Log Closing Line / Odds (for CLV%)", expanded=False):
                clv_choices = {
                    f"{r['slate_date']} | {r['player']} {r['side']} {r['line']} {r['stat']} ({r['status']})": r["pick_id"]
                    for _, r in view_df[view_df["status"] != "VOID"].iterrows()
                }
                if clv_choices:
                    sel_clv_lbl = st.selectbox("Select pick", list(clv_choices.keys()), key="clv_sel")
                    cc1, cc2 = st.columns(2)
                    with cc1:
                        c_line_in = st.number_input("Closing Line", min_value=0.0, max_value=100.0, value=0.0, step=0.5, key="clv_line")
                    with cc2:
                        c_odds_in = st.number_input("Closing Decimal Odds", min_value=1.01, max_value=20.0, value=1.90, step=0.01, key="clv_odds")
                    if st.button("Save Closing Quote"):
                        pid_c = clv_choices[sel_clv_lbl]
                        full_df = _normalize_track_df(st.session_state.track_record_df)
                        mask_c = full_df["pick_id"] == pid_c
                        if c_line_in > 0:
                            full_df.loc[mask_c, "closing_line"] = c_line_in
                        full_df.loc[mask_c, "closing_odds"] = c_odds_in
                        st.session_state.track_record_df = full_df
                        save_track_record(full_df)
                        st.success("Closing quote saved.")
                        st.rerun()

            with st.expander("🚫 Void / 🧹 Delete Logged Picks", expanded=False):
                pend_dates = sorted(view_df.loc[view_df["status"] == "PENDING", "slate_date"].unique().tolist(), reverse=True)
                if pend_dates:
                    vd1, vd2 = st.columns([2.2, 1.4])
                    with vd1:
                        v_date = st.selectbox("Bulk-void all PENDING picks for date", pend_dates, key="void_date_sel")
                    with vd2:
                        st.write("")
                        if st.button("🚫 Void Pending Slate", use_container_width=True):
                            full_df = _normalize_track_df(st.session_state.track_record_df)
                            m_v = (full_df["slate_date"] == v_date) & (full_df["status"] == "PENDING")
                            full_df.loc[m_v, "status"] = "VOID"
                            full_df.loc[m_v, "units"] = 0.0
                            full_df.loc[m_v, "graded_at_trt"] = datetime.now(LOCAL_TZ).strftime("%Y-%m-%d %H:%M")
                            st.session_state.track_record_df = full_df
                            save_track_record(full_df)
                            st.rerun()

                pick_choices = {
                    f"{r['slate_date']} | {r['player']} {r['side']} {r['line']} {r['stat']} ({r['source']} • {r['status']})": r["pick_id"]
                    for _, r in view_df.iterrows()
                }
                del_label = st.selectbox("Select single pick", list(pick_choices.keys()), key="del_pick_sel")
                b_v1, b_v2 = st.columns(2)
                with b_v1:
                    if st.button("🚫 Mark VOID (Keep Audit Trail)", use_container_width=True):
                        pid_v = pick_choices[del_label]
                        full_df = _normalize_track_df(st.session_state.track_record_df)
                        m_s = full_df["pick_id"] == pid_v
                        full_df.loc[m_s, "status"] = "VOID"
                        full_df.loc[m_s, "units"] = 0.0
                        full_df.loc[m_s, "graded_at_trt"] = datetime.now(LOCAL_TZ).strftime("%Y-%m-%d %H:%M")
                        st.session_state.track_record_df = full_df
                        save_track_record(full_df)
                        st.rerun()
                with b_v2:
                    if st.button("Delete Selected Pick", use_container_width=True):
                        pid_del = pick_choices[del_label]
                        full_df = _normalize_track_df(st.session_state.track_record_df)
                        full_df = full_df[full_df["pick_id"] != pid_del].reset_index(drop=True)
                        st.session_state.track_record_df = full_df
                        save_track_record(full_df)
                        st.rerun()

    # ---------- TAB 4: ALL 30 TEAMS ----------
    with tab_teams:
        c_search, c_toggle = st.columns([3, 1])
        with c_search:
            team_query = st.text_input(
                "Search team",
                placeholder="Search team (e.g., Miami Heat, Celtics, Thunder)...",
                label_visibility="collapsed",
            )
        with c_toggle:
            only_today = st.checkbox("Playing on selected date", value=False)

        filtered_teams = teams
        if team_query:
            filtered_teams = [
                t for t in filtered_teams
                if team_query.lower() in t["name"].lower() or team_query.lower() in t["abbr"].lower()
            ]
        if only_today:
            filtered_teams = [t for t in filtered_teams if t["abbr"] in playing_today]

        if not filtered_teams:
            st.info("No teams match that filter.")
        else:
            cols_per_row = 5
            for i in range(0, len(filtered_teams), cols_per_row):
                row_teams = filtered_teams[i : i + cols_per_row]
                cols = st.columns(cols_per_row)
                for col, team in zip(cols, row_teams):
                    with col:
                        today_tag = playing_today.get(team["abbr"], "Off date")
                        st.markdown(
                            f'<div class="team-card">'
                            f'<img src="{team["logo"]}" class="team-logo" />'
                            f'<p class="team-name">{team["name"]}</p>'
                            f'<p class="team-meta">{today_tag}</p>'
                            f'</div>',
                            unsafe_allow_html=True,
                        )
                        if st.button(f"Open {team['abbr']}", key=f"team_{team['id']}", use_container_width=True):
                            go_roster(team)
                            st.rerun()

    # ---------- TAB 5: INJURIES ----------
    with tab_inj:
        if not injuries_map:
            st.info("Could not load ESPN injury report right now.")
        else:
            f1, f2, f3 = st.columns([2, 1.5, 1.5])
            with f1:
                inj_search = st.text_input("Filter player or team", placeholder="Search name or team...")
            with f2:
                status_filter = st.selectbox("Status", ["All", "Out", "Questionable", "Day-To-Day", "Doubtful"])
            with f3:
                only_min_res = st.checkbox("Minutes restrictions only", value=False)
            inj_df = pd.DataFrame(injuries_map.values())
            if inj_search:
                m = (
                    inj_df["player"].str.contains(inj_search, case=False, na=False)
                    | inj_df["team"].str.contains(inj_search, case=False, na=False)
                )
                inj_df = inj_df[m]
            if status_filter != "All":
                inj_df = inj_df[inj_df["status"].str.contains(status_filter, case=False, na=False)]
            if only_min_res:
                inj_df = inj_df[inj_df["minutes_restriction"]]
            inj_df["Min Limit?"] = inj_df["minutes_restriction"].apply(lambda x: "⚠️ YES" if x else "")
            st.dataframe(
                inj_df[["player", "team", "status", "type", "Min Limit?", "return_date", "comment"]].rename(
                    columns={
                        "player": "Player",
                        "team": "Team",
                        "status": "Status",
                        "type": "Injury",
                        "return_date": "Est. Return",
                        "comment": "Latest Beat Note",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

# =============================================================================
# VIEW 2: GAME MATCHUP (AWAY & HOME SIDE BY SIDE)
# =============================================================================
elif st.session_state.view == "game" and st.session_state.selected_game:
    g = st.session_state.selected_game
    away_t = team_by_abbr.get(g["away_abbr"])
    home_t = team_by_abbr.get(g["home_abbr"])
    ev_id = find_event_id_for_team(g["home_name"], odds_events)

    top_l, top_r = st.columns([1.6, 5])
    with top_l:
        if st.button("← Back to Games"):
            go_home()
            st.rerun()
    with top_r:
        if odds_key and ev_id:
            if ev_id not in st.session_state.game_props_cache:
                if st.button(f"⚡ Batch-Load Props for {g['away_abbr']} @ {g['home_abbr']}"):
                    mkts = [STAT_TO_ODDS_MARKET[m] for m in selected_markets if m in STAT_TO_ODDS_MARKET]
                    if include_alt:
                        mkts += [ALT_STAT_TO_ODDS_MARKET[m] for m in selected_markets if m in ALT_STAT_TO_ODDS_MARKET]
                    with st.spinner("Fetching both teams' prop lines in one call..."):
                        std_p, alt_p, rem = fetch_event_props_batch(odds_key, ev_id, tuple(mkts), odds_region, odds_bookmakers)
                    st.session_state.game_props_cache[ev_id] = std_p
                    st.session_state.game_alt_props_cache[ev_id] = alt_p
                    if rem is not None:
                        st.session_state.odds_remaining = rem
                    st.rerun()
            else:
                st.caption("✓ Live sportsbook lines loaded for this matchup")

    st.markdown(
        f'<div class="game-card">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;">'
        f'<div style="font-size:1.25rem;font-weight:900;">{g["away_name"]} ({g["away_score"]}) &nbsp;@&nbsp; {g["home_name"]} ({g["home_score"]})</div>'
        f'<div style="font-size:0.9rem;color:#00f59b;font-weight:700;">{g["status"]} • {g["time_str"]}</div>'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    game_props = st.session_state.game_props_cache.get(ev_id, {}) if ev_id else {}
    col_away, col_home = st.columns(2)

    for col_side, t_obj, side_label in [(col_away, away_t, "AWAY"), (col_home, home_t, "HOME")]:
        with col_side:
            if not t_obj:
                st.warning("Team not found.")
                continue
            st.markdown(f"### {side_label}: {t_obj['name']}")
            roster = fetch_team_roster(t_obj["id"])
            for p in roster:
                pill = status_pill_html(p["name"], injuries_map)
                p_props = game_props.get(p["name"].lower(), {})
                pts_tag = (
                    f" <span style='font-size:0.74rem;color:#00f59b;font-weight:700;'>| PTS: {p_props['PTS']['line']}</span>"
                    if "PTS" in p_props
                    else ""
                )
                c_p, c_b = st.columns([3.5, 1.3])
                with c_p:
                    st.markdown(
                        f'<div class="player-card" style="padding:8px 10px;">'
                        f'<b style="color:#fff;">{p["name"]}</b> <span style="color:#94a3b8;font-size:0.78rem;">#{p["jersey"]} {p["pos"]}</span><br>'
                        f'{pill}{pts_tag}</div>',
                        unsafe_allow_html=True,
                    )
                with c_b:
                    st.write("")
                    if st.button("Stats", key=f"gm_{t_obj['id']}_{p['id']}", use_container_width=True):
                        go_player(p, t_obj, g)
                        st.rerun()

# =============================================================================
# VIEW 3: TEAM ROSTER
# =============================================================================
elif st.session_state.view == "roster" and st.session_state.selected_team:
    team = st.session_state.selected_team
    ev_id = find_event_id_for_team(team["name"], odds_events)

    top_l, top_r = st.columns([1.6, 5])
    with top_l:
        if st.button("← Back to Home"):
            go_home()
            st.rerun()
    with top_r:
        if odds_key and ev_id:
            if ev_id not in st.session_state.game_props_cache:
                if st.button(f"⚡ Batch-Load Live Prop Lines for {team['abbr']}'s Game"):
                    mkts = [STAT_TO_ODDS_MARKET[m] for m in selected_markets if m in STAT_TO_ODDS_MARKET]
                    if include_alt:
                        mkts += [ALT_STAT_TO_ODDS_MARKET[m] for m in selected_markets if m in ALT_STAT_TO_ODDS_MARKET]
                    with st.spinner("Fetching all player props for this game in one call..."):
                        std_p, alt_p, rem = fetch_event_props_batch(odds_key, ev_id, tuple(mkts), odds_region, odds_bookmakers)
                    st.session_state.game_props_cache[ev_id] = std_p
                    st.session_state.game_alt_props_cache[ev_id] = alt_p
                    if rem is not None:
                        st.session_state.odds_remaining = rem
                    st.rerun()
            else:
                st.caption("✓ Live sportsbook lines loaded for this game")

    t_logo, t_title = st.columns([1, 8])
    with t_logo:
        st.image(team["logo"], width=78)
    with t_title:
        st.markdown(f"## {team['name']} Roster")
        st.caption(playing_today.get(team["abbr"], "Off date") + " • Click any player to open their L10 chart & Bayesian xStat model")

    with st.spinner(f"Loading {team['name']} roster..."):
        roster = fetch_team_roster(team["id"])

    game_props = st.session_state.game_props_cache.get(ev_id, {}) if ev_id else {}

    if not roster:
        st.warning("Could not load roster from ESPN right now.")
    else:
        pos_filter = st.radio("Filter Position", ["All", "PG", "SG", "SF", "PF", "C", "G", "F"], horizontal=True)
        show_roster = roster if pos_filter == "All" else [p for p in roster if pos_filter in p["pos"]]

        cols_per_row = 4
        for i in range(0, len(show_roster), cols_per_row):
            row_players = show_roster[i : i + cols_per_row]
            cols = st.columns(cols_per_row)
            for col, p in zip(cols, row_players):
                with col:
                    pill = status_pill_html(p["name"], injuries_map)
                    p_props = game_props.get(p["name"].lower(), {})
                    pts_tag = ""
                    if "PTS" in p_props:
                        pts_tag = f"<div style='font-size:0.74rem;color:#00f59b;margin-top:4px;font-weight:700;'>PTS Line: {p_props['PTS']['line']} ({p_props['PTS']['book']})</div>"

                    img_html = (
                        f'<img src="{p["headshot"]}" style="width:62px;height:46px;object-fit:cover;border-radius:8px;" />'
                        if p["headshot"]
                        else ""
                    )
                    jersey_txt = f"#{p['jersey']} • " if p["jersey"] else ""
                    st.markdown(
                        f'<div class="player-card">'
                        f'<div style="display:flex;align-items:center;gap:10px;">'
                        f'{img_html}'
                        f'<div>'
                        f'<div style="font-weight:800;font-size:0.93rem;color:#ffffff;">{p["name"]}</div>'
                        f'<div style="font-size:0.78rem;color:#94a3b8;margin-bottom:4px;">{jersey_txt}{p["pos"]}</div>'
                        f'{pill}{pts_tag}'
                        f'</div></div></div>',
                        unsafe_allow_html=True,
                    )
                    if st.button("View L10 + xStat", key=f"pl_{team['id']}_{p['id']}", use_container_width=True):
                        go_player(p, team)
                        st.rerun()

# =============================================================================
# VIEW 4: PLAYER ANALYZER (+ TEAMMATE-OUT USAGE CALLOUT & W/O SPLIT FILTER)
# =============================================================================
elif st.session_state.view == "player" and st.session_state.selected_player:
    team = st.session_state.selected_team
    game = st.session_state.selected_game
    player = st.session_state.selected_player

    b1, b2, _ = st.columns([1.8, 1.4, 4.8])
    with b1:
        if game and st.button(f"← Back to {game['away_abbr']} @ {game['home_abbr']}"):
            go_game(game)
            st.rerun()
        elif team and st.button(f"← Back to {team['abbr']}"):
            go_roster(team)
            st.rerun()
    with b2:
        if st.button("🏠 Games"):
            go_home()
            st.rerun()

    p_img, p_info = st.columns([1, 7])
    with p_img:
        if player["headshot"]:
            st.image(player["headshot"], width=95)
    with p_info:
        jersey_txt = f"#{player['jersey']} • " if player["jersey"] else ""
        team_label = f" • {team['name']}" if team else ""
        st.markdown(f"## {player['name']} ({jersey_txt}{player['pos']}{team_label})")

        inj = injuries_map.get(player["name"].lower())
        if inj:
            res_txt = " • ⚠️ MINUTES RESTRICTION MENTIONED" if inj["minutes_restriction"] else ""
            if "out" in inj["status"].lower():
                st.error(f"**{inj['status']}{res_txt}** — {inj['comment']}")
            else:
                st.warning(f"**{inj['status']}{res_txt}** — {inj['comment']}")
        else:
            p_news = [n for n in news_feed if player["name"].lower() in f"{n['headline']} {n['description']}".lower()]
            if p_news and any(n["restriction_flag"] for n in p_news):
                hit = next(n for n in p_news if n["restriction_flag"])
                st.warning(f"**Healthy — ⚠️ News Flag:** {hit['headline']}")
            else:
                st.success("**Healthy** — Not on ESPN injury report")

    with st.spinner(f"Fetching {player['name']}'s live game logs from ESPN..."):
        raw_df = fetch_player_gamelog_espn(player["id"])

    if raw_df.empty:
        st.warning(f"No regular-season game logs found on ESPN for **{player['name']}** yet.")
    else:
        c1, c2, c3, c4 = st.columns([1.4, 1.4, 1.4, 1.4])
        stat_options = ["PTS", "REB", "AST", "3PM", "PRA", "PR", "PA", "RA", "STL", "BLK", "TO"]
        with c1:
            stat_label = st.selectbox("Stat Category", stat_options, index=0)
        with c2:
            window_label = st.selectbox("Window", ["L5", "L10", "L20", "Season"], index=1)
        with c3:
            split_filter = st.selectbox("Split", ["All", "Home", "Away", "Wins", "Losses"], index=0)
        with c4:
            skip_low_min = st.checkbox("Hide MIN < 20", value=False)

        # ---- Automatic "Teammate Out" Usage Callout ----
        out_mates_data = []
        if team:
            t_roster = fetch_team_roster(team["id"])
            out_candidates = [
                tm for tm in t_roster
                if tm["id"] != player["id"]
                and tm["name"].lower() in injuries_map
                and "out" in injuries_map[tm["name"].lower()]["status"].lower()
            ]
            for tm in out_candidates[:6]:
                tm_df = fetch_player_gamelog_espn(tm["id"])
                if tm_df.empty:
                    continue
                tm_mpg = float(tm_df["MIN"].mean())
                tm_ppg = float(tm_df["PTS"].mean())
                tm_apg = float(tm_df["AST"].mean())
                tm_rpg = float(tm_df["REB"].mean())
                played_eids = set(tm_df.loc[tm_df["MIN"] > 0, "EVENT_ID"].astype(str))
                out_mates_data.append(
                    {
                        "id": tm["id"],
                        "name": tm["name"],
                        "pos": tm["pos"],
                        "injury_type": injuries_map[tm["name"].lower()]["type"],
                        "mpg": tm_mpg,
                        "ppg": tm_ppg,
                        "apg": tm_apg,
                        "rpg": tm_rpg,
                        "played_eids": played_eids,
                    }
                )
            out_mates_data.sort(key=lambda x: x["mpg"], reverse=True)

        selected_wo_names = []
        exp_min_key = f"exp_min_{player['id']}"
        role_key = f"role_mult_{player['id']}_{stat_label}"

        if out_mates_data:
            mate_map = {m["name"]: m for m in out_mates_data}
            key_mates = [m for m in out_mates_data if m["mpg"] >= 18.0]
            show_mates = key_mates if key_mates else out_mates_data[:3]
            lines_html = []
            for m in show_mates[:4]:
                wo_mask = ~raw_df["EVENT_ID"].astype(str).isin(m["played_eids"])
                df_wo = raw_df[wo_mask]
                df_wi = raw_df[~wo_mask]
                badge = "🔥 KEY OUT" if m["mpg"] >= 18.0 else "OUT"
                if len(df_wo) >= 1 and len(df_wi) >= 1:
                    wo_avg = float(df_wo[stat_label].mean())
                    wi_avg = float(df_wi[stat_label].mean())
                    diff_a = wo_avg - wi_avg
                    col_d = "#00f59b" if diff_a > 0 else ("#ff2e93" if diff_a < 0 else "#cbd5e1")
                    split_txt = (
                        f"<b>{stat_label} w/o:</b> {wo_avg:.1f} (n={len(df_wo)}) vs w/: {wi_avg:.1f} (n={len(df_wi)}) "
                        f"<b style='color:{col_d};'>({diff_a:+.1f})</b> | "
                        f"MIN: {df_wo['MIN'].mean():.1f} vs {df_wi['MIN'].mean():.1f}"
                    )
                elif len(df_wo) >= 1:
                    split_txt = f"<b>{stat_label} w/o:</b> {df_wo[stat_label].mean():.1f} (n={len(df_wo)}) • no games played together yet"
                else:
                    split_txt = f"0 games played without {m['name']} so far this season"
                lines_html.append(
                    f"<div style='margin-top:6px;font-size:0.84rem;color:#e2e8f0;'>"
                    f"<span class='pill-out'>{badge}</span> &nbsp;<b>{m['name']}</b> ({m['pos']} • {m['injury_type']} • {m['mpg']:.1f} MPG, {m['ppg']:.1f}/{m['rpg']:.1f}/{m['apg']:.1f})<br>"
                    f"<span style='color:#94a3b8;margin-left:6px;'>{split_txt}</span></div>"
                )
            st.markdown(
                f'<div class="mate-box">'
                f'<div style="font-size:0.82rem;font-weight:800;color:#fbbf24;">⚠️ TEAMMATE-OUT USAGE CALLOUT ({team["abbr"]})</div>'
                + "".join(lines_html)
                + '</div>',
                unsafe_allow_html=True,
            )

            wc1, wc2 = st.columns([3.2, 1.8])
            with wc1:
                selected_wo_names = st.multiselect(
                    "Filter split: Games w/o selected OUT teammate(s)",
                    options=[m["name"] for m in out_mates_data],
                    key=f"wo_sel_{player['id']}",
                    placeholder="Pick teammate(s) to view Games w/o split...",
                )
            # Compute empirical rate multiplier for the active w/o selection (or top key OUT teammate)
            target_names = selected_wo_names if selected_wo_names else ([show_mates[0]["name"]] if show_mates else [])
            if target_names:
                union_played = set()
                for nm in target_names:
                    union_played |= mate_map[nm]["played_eids"]
                comp_base = raw_df[raw_df["MIN"] >= 20] if (skip_low_min and len(raw_df[raw_df["MIN"] >= 20]) >= 4) else raw_df
                c_wo = comp_base[~comp_base["EVENT_ID"].astype(str).isin(union_played)]
                c_wi = comp_base[comp_base["EVENT_ID"].astype(str).isin(union_played)]
                can_apply = (
                    len(c_wo) >= 2
                    and len(c_wi) >= 2
                    and float(c_wo["MIN"].sum()) >= 30.0
                    and float(c_wi["MIN"].sum()) >= 30.0
                    and float(c_wi[stat_label].sum()) > 0
                )
                with wc2:
                    st.write("")
                    if can_apply:
                        rate_wo = float(c_wo[stat_label].sum()) / float(c_wo["MIN"].sum())
                        rate_wi = float(c_wi[stat_label].sum()) / float(c_wi["MIN"].sum())
                        sugg_mult = min(1.35, max(0.80, rate_wo / rate_wi))
                        sugg_min = float(c_wo["MIN"].mean())
                        lbl_short = " & ".join(n.split()[-1] for n in target_names[:2])
                        st.button(
                            f"⚡ Apply w/o {lbl_short} ({sugg_min:.1f}m • {sugg_mult:.2f}x)",
                            key=f"apply_wo_{player['id']}_{stat_label}",
                            on_click=apply_wo_adjustments,
                            args=(exp_min_key, role_key, sugg_min, sugg_mult),
                            use_container_width=True,
                        )
                    else:
                        st.caption("Need ≥2 games w/ & w/o (30+ min) for auto rate mult.")

        # Apply filters
        df = raw_df.copy()
        if selected_wo_names and out_mates_data:
            mate_map = {m["name"]: m for m in out_mates_data}
            excl_ids = set()
            for nm in selected_wo_names:
                excl_ids |= mate_map[nm]["played_eids"]
            df = df[~df["EVENT_ID"].astype(str).isin(excl_ids)]
        if split_filter in ("Home", "Away"):
            df = df[df["HomeAway"] == split_filter]
        elif split_filter == "Wins":
            df = df[df["WL"] == "W"]
        elif split_filter == "Losses":
            df = df[df["WL"] == "L"]
        if skip_low_min:
            df = df[df["MIN"] >= 20]

        n_games = len(df) if window_label == "Season" else int(window_label.replace("L", ""))
        df_w = df.head(n_games).copy()

        if df_w.empty:
            st.warning("No games match the current split/minute/teammate filters.")
        else:
            ev_id = find_event_id_for_team(team["name"], odds_events) if team else None
            live_prop = None
            alt_lines = []
            if ev_id:
                live_prop = st.session_state.game_props_cache.get(ev_id, {}).get(player["name"].lower(), {}).get(stat_label)
                alt_lines = st.session_state.game_alt_props_cache.get(ev_id, {}).get(player["name"].lower(), {}).get(stat_label, [])

            if live_prop:
                default_line = float(live_prop["line"])
                default_over_odds = float(live_prop["over_odds"]) if live_prop.get("over_odds") else 1.90
                line_source_label = f"Live ({live_prop['book']})"
                if not live_prop.get("sanity_ok", True):
                    st.warning(f"⚠️ Live quote sanity flag: **{live_prop.get('sanity_reason', 'Check book line')}** — verify odds manually before betting.")
            else:
                default_line = round(float(df_w[stat_label].mean()) * 2) / 2
                default_over_odds = 1.90
                line_source_label = "Avg Fallback (enter real book odds)"

            selected_alt = None
            if alt_lines:
                alt_labels = ["Standard / Manual"] + [
                    f"{a['side']} {a['line']} @ {a['odds']:.2f} ({a['book']})" for a in alt_lines
                ]
                pick_alt_txt = st.selectbox("🎯 Quick-Pick Alt Line", alt_labels, index=0)
                if pick_alt_txt != "Standard / Manual":
                    selected_alt = alt_lines[alt_labels.index(pick_alt_txt) - 1]
                    default_line = selected_alt["line"]
                    default_over_odds = selected_alt["odds"]
                    line_source_label = f"Alt ({selected_alt['book']})"

            # Sync default exp_min when filter context changes while letting callbacks override freely
            filter_sig = (player["id"], window_label, split_filter, skip_low_min, tuple(sorted(selected_wo_names)))
            default_exp_min = float(min(44.0, max(8.0, round(df_w["MIN"].mean() * 2) / 2)))
            if st.session_state.get(f"min_sig_{player['id']}") != filter_sig:
                st.session_state[exp_min_key] = default_exp_min
                st.session_state[f"min_sig_{player['id']}"] = filter_sig
            if role_key not in st.session_state:
                st.session_state[role_key] = 1.00

            exp_min = st.slider(
                "Expected Minutes (drag down if on a minutes restriction)",
                min_value=8.0,
                max_value=44.0,
                step=0.5,
                key=exp_min_key,
            )

            default_is_home = home_status_today.get(team["abbr"], True) if team else True
            default_is_b2b = is_player_b2b(raw_df, ref_date=st.session_state.slate_date)
            default_dist = STAT_DEFAULT_DIST.get(stat_label, "normal")

            with st.expander("⚙️ Advanced xStat Model Controls (Pace, Matchup, Calibration & Distribution)", expanded=False):
                mc1, mc2, mc3, mc4 = st.columns(4)
                with mc1:
                    team_pace = st.number_input("Team Pace", min_value=85.0, max_value=115.0, value=DEFAULT_LEAGUE_PACE, step=0.5)
                    opp_pace = st.number_input("Opp Pace", min_value=85.0, max_value=115.0, value=DEFAULT_LEAGUE_PACE, step=0.5)
                with mc2:
                    opp_allowed_ratio = st.number_input("Opp Allowed Ratio", min_value=0.70, max_value=1.35, value=1.00, step=0.01)
                    alpha_opp = st.number_input("Matchup Dampening (α)", min_value=0.0, max_value=1.0, value=0.55, step=0.05)
                with mc3:
                    role_mult = st.number_input("Role Multiplier", min_value=0.50, max_value=1.50, step=0.02, key=role_key)
                    k_shrink = st.number_input("Bayes Shrinkage (k)", min_value=1.0, max_value=40.0, value=10.0, step=1.0)
                with mc4:
                    dist_choice = st.selectbox("Distribution", ["normal", "nbinom", "poisson"], index=["normal", "nbinom", "poisson"].index(default_dist))
                    is_home = st.checkbox("Home Game (+1.5%)", value=default_is_home)
                    is_b2b = st.checkbox("Back-to-Back (-2.5%)", value=default_is_b2b)
                p_blend_alpha = st.slider("Probability Weight vs Market (α)", min_value=0.10, max_value=1.00, value=DEFAULT_BLEND_ALPHA, step=0.05, key=f"alpha_{player['id']}")

            base_df = raw_df[raw_df["MIN"] >= 20] if skip_low_min and len(raw_df[raw_df["MIN"] >= 20]) >= 3 else raw_df
            r_season_100, r_recent_100, _, n_recent_cnt = estimate_rates_100(base_df, stat_label, team_pace, n_recent=10)
            xstat_val = project_xstat(
                exp_min=exp_min,
                team_pace=team_pace,
                opp_pace=opp_pace,
                r_season_100=r_season_100,
                r_recent_100=r_recent_100,
                n_recent=n_recent_cnt,
                k_shrink=k_shrink,
                opp_allowed_ratio=opp_allowed_ratio,
                alpha_opp=alpha_opp,
                role_mult=role_mult,
                is_home=is_home,
                is_b2b=is_b2b,
            )
            stat_var, sigma_min_used = compute_projection_variance(base_df, stat_label, xstat_val, exp_min, n_recent=10)

            lc1, lc2, lc3, lc4 = st.columns([1.4, 1.1, 1.2, 1.4])
            with lc1:
                line_val = st.number_input(f"Prop Line — {line_source_label}", min_value=0.0, max_value=100.0, value=float(default_line), step=0.5, key=f"line_{player['id']}_{stat_label}")
            with lc2:
                side_idx = 1 if (selected_alt and selected_alt["side"].lower() == "under") else 0
                pick_side = st.selectbox("Side", ["Over", "Under"], index=side_idx)
            with lc3:
                if selected_alt:
                    default_odds = float(selected_alt["odds"])
                elif live_prop and pick_side == "Under" and live_prop.get("under_odds"):
                    default_odds = float(live_prop["under_odds"])
                else:
                    default_odds = default_over_odds
                pick_odds = st.number_input("Decimal Odds", min_value=1.01, max_value=20.0, value=default_odds, step=0.01, key=f"odds_{player['id']}_{stat_label}_{pick_side}")
            with lc4:
                st.write("")
                st.write("")
                add_clicked = st.button("+ Add to Parlay Slip", use_container_width=True)

            opp_odds_val = None
            if not selected_alt and live_prop and abs(line_val - float(live_prop["line"])) < 1e-6:
                opp_odds_val = live_prop.get("under_odds") if pick_side == "Over" else live_prop.get("over_odds")
            if opp_odds_val and float(opp_odds_val) > 1.01:
                mkt_prob, _ = devig_two_way(pick_odds, float(opp_odds_val))
            else:
                mkt_prob = (1.0 / pick_odds) / 1.045

            p_over_raw = prob_over(xstat_val, line_val, stat_var, dist=dist_choice)
            raw_model_prob = p_over_raw if pick_side == "Over" else (1.0 - p_over_raw)
            model_prob = blend_prob_with_market(raw_model_prob, mkt_prob, alpha=p_blend_alpha)
            ev_pct = (model_prob * pick_odds - 1.0) * 100.0
            edge_val = xstat_val - line_val
            rel_gap_p = abs(edge_val) / max(line_val, 0.5)
            edge_label, edge_css = grade_edge(edge_val, stat_label)

            if rel_gap_p > DEFAULT_MAX_REL_GAP or ev_pct > DEFAULT_MAX_EV_PCT:
                st.warning(f"⚠️ **Guard Alert:** Gap `{rel_gap_p*100:.0f}%` / EV `{ev_pct:+.1f}%` exceeds v0.8 thresholds — double-check minutes, injury news & book line.")

            st.markdown(
                f'<div class="edge-banner {edge_css}">'
                f'<span>⚡ {edge_label} &nbsp;|&nbsp; xStat: {xstat_val:.1f} vs Line: {line_val:.1f} ({edge_val:+.1f})</span>'
                f'<span style="font-size:0.85rem;font-weight:700;">Cal ({dist_choice}): {model_prob*100:.1f}% (Raw {raw_model_prob*100:.1f}%) | EV: {ev_pct:+.1f}%</span>'
                f'</div>',
                unsafe_allow_html=True,
            )

            df_w["Line"] = line_val
            df_w["Diff"] = df_w[stat_label] - line_val
            df_w["Result"] = df_w["Diff"].apply(lambda x: "OVER" if x > 0 else ("UNDER" if x < 0 else "PUSH"))

            overs = int((df_w["Result"] == "OVER").sum())
            unders = int((df_w["Result"] == "UNDER").sum())
            pushes = int((df_w["Result"] == "PUSH").sum())
            total = len(df_w)
            active_hits = overs if pick_side == "Over" else unders
            l_hit_rate = (active_hits / total) * 100

            if add_clicked:
                st.session_state.watchlist.append(
                    {
                        "slate_date": slate_date_iso,
                        "player_id": player["id"],
                        "player": player["name"],
                        "team": team["abbr"] if team else "",
                        "stat": stat_label,
                        "side": pick_side,
                        "line": line_val,
                        "xstat": xstat_val,
                        "odds": pick_odds,
                        "opp_odds": opp_odds_val,
                        "market_devig_prob_pct": mkt_prob * 100.0,
                        "raw_model_prob_pct": raw_model_prob * 100.0,
                        "alpha_used": p_blend_alpha,
                        "exp_min": exp_min,
                        "sigma_used": math.sqrt(stat_var),
                        "book": (selected_alt["book"] if selected_alt else (live_prop["book"] if live_prop else "Manual")),
                        "team_out_count": len(out_mates_data),
                        "window": total,
                        "hit_rate": model_prob * 100.0,
                    }
                )
                st.success(f"Added **{player['name']} {pick_side} {line_val} {stat_label}** to Parlay Slip!")

            k1, k2, k3, k4, k5 = st.columns(5)
            k1.metric(f"Calibrated {pick_side} %", f"{model_prob*100:.1f}%", f"Raw: {raw_model_prob*100:.1f}% | Mkt: {mkt_prob*100:.1f}%")
            k2.metric(f"Expected {stat_label} (xStat)", f"{xstat_val:.1f}", f"{edge_val:+.1f} vs line")
            k3.metric(f"L{total} {pick_side} Hit %", f"{l_hit_rate:.0f}%", f"{overs}O / {unders}U / {pushes}P")
            k4.metric(f"L{total} Avg MIN", f"{df_w['MIN'].mean():.1f}", f"Set: {exp_min:.1f} (±{sigma_min_used:.1f})")
            k5.metric("Calibrated EV @ Odds", f"{ev_pct:+.1f}%", f"σ_tot: {math.sqrt(stat_var):.1f}")

            chart_df = df_w.iloc[::-1].copy()
            chart_df["Label"] = chart_df["Date"] + "<br>" + chart_df["Matchup"]
            bar_colors = [
                "#00f59b" if (r == "OVER" and pick_side == "Over") or (r == "UNDER" and pick_side == "Under")
                else ("#64748b" if r == "PUSH" else "#ff2e93")
                for r in chart_df["Result"]
            ]

            fig = go.Figure()
            fig.add_trace(
                go.Bar(
                    x=chart_df["Label"],
                    y=chart_df[stat_label],
                    marker_color=bar_colors,
                    text=chart_df[stat_label].astype(int),
                    textposition="outside",
                    customdata=chart_df[["MIN", "Diff", "Score"]].values,
                    hovertemplate=(
                        "<b>%{x}</b><br>"
                        f"{stat_label}: %{{y}}<br>"
                        "MIN: %{customdata[0]:.0f}<br>"
                        "Diff vs line: %{customdata[1]:+.1f}<br>"
                        "Score: %{customdata[2]}<extra></extra>"
                    ),
                )
            )
            fig.add_hline(y=line_val, line_dash="dash", line_color="#fbbf24", line_width=2.5, annotation_text=f"Line: {line_val}", annotation_position="top right")
            fig.add_hline(y=xstat_val, line_dash="dot", line_color="#38bdf8", line_width=2.5, annotation_text=f"xStat: {xstat_val:.1f}", annotation_position="top left")
            wo_title_tag = f" (w/o {', '.join(selected_wo_names)})" if selected_wo_names else ""
            fig.update_layout(
                title=f"{player['name']} — {stat_label}{wo_title_tag}",
                paper_bgcolor="#06070a",
                plot_bgcolor="#0d111d",
                font=dict(color="#f8fafc"),
                height=390,
                margin=dict(l=20, r=20, t=44, b=40),
                yaxis_title=stat_label,
            )
            st.plotly_chart(fig, use_container_width=True)

            with st.expander("⏱️ Live Minutes & Remaining-Line Calculator", expanded=False):
                m1, m2, m3, m4 = st.columns(4)
                with m1:
                    live_stat = st.number_input(f"Current Live {stat_label}", min_value=0.0, value=0.0, step=1.0)
                with m2:
                    live_min = st.number_input("Minutes Played So Far", min_value=0.0, max_value=60.0, value=12.0, step=0.5)
                with m3:
                    proj_min = st.number_input("Expected Total Minutes", min_value=1.0, max_value=48.0, value=float(exp_min), step=0.5)
                with m4:
                    live_line = st.number_input("Current Live Line", min_value=0.0, max_value=100.0, value=float(line_val), step=0.5)
                rem_min = max(0.0, proj_min - live_min)
                pregame_ppm = xstat_val / max(exp_min, 1.0)
                live_ppm = live_stat / live_min if live_min > 0 else pregame_ppm
                blended_ppm = (0.60 * pregame_ppm) + (0.40 * live_ppm)
                proj_final = live_stat + (rem_min * blended_ppm)
                needed = max(0.0, live_line - live_stat)
                o1, o2, o3, o4 = st.columns(4)
                o1.metric("Remaining Min", f"{rem_min:.1f}")
                o2.metric("Need for Over", f"{needed:.1f}")
                o3.metric("Model / Live PPM", f"{pregame_ppm:.2f} / {live_ppm:.2f}")
                o4.metric("Blended Proj Final", f"{proj_final:.1f}", f"{proj_final - live_line:+.1f} vs live line")

            st.markdown(f"#### Last {total} Games Log{wo_title_tag}")
            show_cols = ["Date", "Matchup", "WL", "Score", "MIN", stat_label, "Line", "Diff", "Result", "FGA", "3PA", "FTA", "TO"]
            avail = [c for c in show_cols if c in df_w.columns]
            st.dataframe(df_w[avail], use_container_width=True, hide_index=True)
