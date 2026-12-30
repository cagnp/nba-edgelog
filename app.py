import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

# -----------------------------------------------------------------------------
# Page Config & Dark Theme Styling
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="EdgeLog NBA v3 | Live Props & xStat Tracker",
    page_icon="🏀",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp {
        background-color: #090d14;
        color: #f0f4f8;
    }
    .team-card {
        background: linear-gradient(145deg, #121826, #0d121c);
        border: 1px solid #223047;
        border-radius: 14px;
        padding: 16px 12px;
        text-align: center;
        margin-bottom: 6px;
    }
    .team-logo {
        width: 56px;
        height: 56px;
        object-fit: contain;
        margin-bottom: 8px;
    }
    .team-name {
        font-size: 0.92rem;
        font-weight: 700;
        color: #f8fafc;
        margin: 0;
        line-height: 1.2;
    }
    .team-meta {
        font-size: 0.76rem;
        color: #94a3b8;
        margin-top: 4px;
    }
    .player-card {
        background: #121826;
        border: 1px solid #223047;
        border-radius: 12px;
        padding: 12px;
        margin-bottom: 6px;
    }
    .game-card {
        background: linear-gradient(145deg, #121826, #0d121c);
        border: 1px solid #223047;
        border-radius: 14px;
        padding: 14px 18px;
        margin-bottom: 10px;
    }
    .pill-healthy {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 999px;
        background: rgba(34, 197, 94, 0.15);
        color: #22c55e;
        font-size: 0.72rem;
        font-weight: 700;
    }
    .pill-warn {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 999px;
        background: rgba(245, 158, 11, 0.15);
        color: #f59e0b;
        font-size: 0.72rem;
        font-weight: 700;
    }
    .pill-out {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 999px;
        background: rgba(239, 68, 68, 0.15);
        color: #ef4444;
        font-size: 0.72rem;
        font-weight: 700;
    }
    .edge-banner {
        border-radius: 12px;
        padding: 12px 16px;
        margin: 8px 0 14px 0;
        font-weight: 700;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .edge-over-strong {
        background: rgba(34, 197, 94, 0.18);
        border: 1px solid #22c55e;
        color: #4ade80;
    }
    .edge-over-lean {
        background: rgba(56, 189, 248, 0.14);
        border: 1px solid #38bdf8;
        color: #7dd3fc;
    }
    .edge-neutral {
        background: rgba(148, 163, 184, 0.12);
        border: 1px solid #475569;
        color: #cbd5e1;
    }
    .edge-under-lean {
        background: rgba(245, 158, 11, 0.15);
        border: 1px solid #f59e0b;
        color: #fcd34d;
    }
    .edge-under-strong {
        background: rgba(239, 68, 68, 0.18);
        border: 1px solid #ef4444;
        color: #f87171;
    }
    div.stButton > button {
        border-radius: 10px;
        border: 1px solid #283852;
        background-color: #151f30;
        color: #f8fafc;
        font-weight: 600;
    }
    div.stButton > button:hover {
        border-color: #38bdf8;
        background-color: #1e2d45;
        color: #ffffff;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# -----------------------------------------------------------------------------
# Endpoints & Constants
# -----------------------------------------------------------------------------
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

LOCAL_TZ = ZoneInfo("Europe/Istanbul")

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
# Session State
# -----------------------------------------------------------------------------
if "view" not in st.session_state:
    st.session_state.view = "home"
if "selected_team" not in st.session_state:
    st.session_state.selected_team = None
if "selected_player" not in st.session_state:
    st.session_state.selected_player = None
if "watchlist" not in st.session_state:
    st.session_state.watchlist = []
if "odds_remaining" not in st.session_state:
    st.session_state.odds_remaining = None
if "game_props_cache" not in st.session_state:
    st.session_state.game_props_cache = {}  # {event_id: {player_lower: {stat: {line, over_odds, under_odds, book}}}}


def go_home():
    st.session_state.view = "home"
    st.session_state.selected_team = None
    st.session_state.selected_player = None


def go_roster(team_dict):
    st.session_state.view = "roster"
    st.session_state.selected_team = team_dict
    st.session_state.selected_player = None


def go_player(player_dict, team_dict=None):
    st.session_state.view = "player"
    if team_dict is not None:
        st.session_state.selected_team = team_dict
    st.session_state.selected_player = player_dict


def get_default_odds_key() -> str:
    try:
        if "ODDS_API_KEY" in st.secrets:
            return str(st.secrets["ODDS_API_KEY"]).strip()
    except Exception:
        pass
    return os.getenv("ODDS_API_KEY", "").strip()


# -----------------------------------------------------------------------------
# Live Data Fetchers — ESPN (Free, No Key, Cloud-Friendly)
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
def fetch_espn_scoreboard() -> list[dict]:
    try:
        r = requests.get(ESPN_SCOREBOARD_URL, timeout=12)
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

        status = event.get("status", {}).get("type", {}).get("shortDetail", "Scheduled")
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
                "time_trt": tip_str,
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
            dt = pd.to_datetime(raw_date)
            date_str = dt.strftime("%b %d")
        except Exception:
            dt = pd.NaT
            date_str = raw_date[:10]

        row["GAME_DATE_DT"] = dt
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


# -----------------------------------------------------------------------------
# Live Data Fetchers — The Odds API v4 (Batch by Event, Cached)
# -----------------------------------------------------------------------------
@st.cache_data(ttl=1800, show_spinner=False)
def fetch_odds_events(api_key: str) -> list[dict]:
    """Fetches upcoming NBA event IDs from The Odds API (free endpoint)."""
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
def fetch_event_props_batch(api_key: str, event_id: str, markets_tuple: tuple[str, ...], region: str = "us") -> tuple[dict, str | None]:
    """Batch-fetches ALL players' prop lines for one NBA game in a single API call."""
    if not api_key or not event_id or not markets_tuple:
        return {}, None

    params = {
        "apiKey": api_key,
        "regions": region,
        "markets": ",".join(markets_tuple),
        "oddsFormat": "decimal",
    }
    try:
        r = requests.get(ODDS_EVENT_PROPS_URL.format(event_id=event_id), params=params, timeout=15)
        remaining = r.headers.get("x-requests-remaining")
        if r.status_code != 200:
            return {}, remaining
        data = r.json()
    except Exception:
        return {}, None

    market_to_stat = {v: k for k, v in STAT_TO_ODDS_MARKET.items()}
    parsed: dict[str, dict] = {}

    for book in data.get("bookmakers", []):
        book_title = book.get("title", "Book")
        for mkt in book.get("markets", []):
            stat_key = market_to_stat.get(mkt.get("key", ""))
            if not stat_key:
                continue
            for out in mkt.get("outcomes", []):
                player_name = (out.get("description") or "").strip().lower()
                if not player_name:
                    continue
                side = (out.get("name") or "").lower()
                point = out.get("point")
                price = out.get("price")
                if point is None or price is None:
                    continue

                p_entry = parsed.setdefault(player_name, {})
                s_entry = p_entry.setdefault(
                    stat_key,
                    {"line": float(point), "over_odds": None, "under_odds": None, "book": book_title},
                )
                # Keep the first bookmaker returned for consistency
                if s_entry["book"] == book_title:
                    if side == "over":
                        s_entry["over_odds"] = float(price)
                    elif side == "under":
                        s_entry["under_odds"] = float(price)

    return parsed, remaining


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


def compute_xstat(raw_df: pd.DataFrame, stat_col: str, exp_min: float) -> tuple[float, float]:
    """
    Weighted PPM model:
      45% L5 per-minute rate + 35% L10 per-minute rate + 20% Season per-minute rate.
    """
    def safe_ppm(sub_df: pd.DataFrame) -> float:
        mins = float(sub_df["MIN"].sum())
        if mins <= 0:
            return 0.0
        return float(sub_df[stat_col].sum()) / mins

    ppm_season = safe_ppm(raw_df)
    ppm_l10 = safe_ppm(raw_df.head(10)) if len(raw_df) >= 3 else ppm_season
    ppm_l5 = safe_ppm(raw_df.head(5)) if len(raw_df) >= 2 else ppm_l10

    weighted_ppm = (0.45 * ppm_l5) + (0.35 * ppm_l10) + (0.20 * ppm_season)
    return weighted_ppm * exp_min, weighted_ppm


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


# -----------------------------------------------------------------------------
# Load Shared ESPN Data
# -----------------------------------------------------------------------------
teams = fetch_espn_teams()
team_by_abbr = {t["abbr"]: t for t in teams}
injuries_map = fetch_espn_injuries()
scoreboard = fetch_espn_scoreboard()
news_feed = fetch_espn_news()

playing_today = {}
for g in scoreboard:
    playing_today[g["away_abbr"]] = f"@ {g['home_abbr']} • {g['time_trt']}"
    playing_today[g["home_abbr"]] = f"vs {g['away_abbr']} • {g['time_trt']}"

# -----------------------------------------------------------------------------
# Sidebar: API Key + Batch Odds Controls + Watchlist
# -----------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🏀 EdgeLog NBA v3")
    st.caption("ESPN live stats + optional Odds API batch props")

    if st.button("🔄 Refresh Live Data", use_container_width=True):
        st.cache_data.clear()
        st.session_state.game_props_cache = {}
        st.rerun()

    with st.expander("🔑 Live Sportsbook Props (The Odds API)", expanded=False):
        odds_key = st.text_input(
            "API Key",
            value=get_default_odds_key(),
            type="password",
            help="Free starter plan: 500 credits/month at the-odds-api.com. Can also be saved as ODDS_API_KEY in Streamlit Secrets.",
        )
        odds_region = st.selectbox("Region", ["us", "eu", "uk", "au"], index=0)
        selected_markets = st.multiselect(
            "Markets to batch-fetch",
            options=["PTS", "REB", "AST", "3PM", "PRA"],
            default=["PTS", "REB", "AST", "PRA"],
            help="1 credit per market per region per game fetched.",
        )
        if st.session_state.odds_remaining is not None:
            st.caption(f"Credits remaining: **{st.session_state.odds_remaining}**")

    odds_events = fetch_odds_events(odds_key) if odds_key else []

    st.divider()
    st.markdown(f"### 📋 Watchlist / Slip ({len(st.session_state.watchlist)})")

    if not st.session_state.watchlist:
        st.caption("Add picks from any player page to track +EV and copy a summary.")
    else:
        lines_out = []
        for idx, item in enumerate(st.session_state.watchlist):
            imp_prob = (1.0 / item["odds"]) * 100 if item["odds"] > 0 else 0.0
            ev_pct = ((item["hit_rate"] / 100.0) * item["odds"] - 1.0) * 100
            ev_tag = f"{ev_pct:+.1f}% EV"
            st.markdown(
                f"**{item['player']}** — {item['side']} {item['line']} {item['stat']} @ **{item['odds']:.2f}**  \n"
                f"<span style='font-size:0.8rem;color:#94a3b8;'>xStat: {item['xstat']:.1f} | L{item['window']}: {item['hit_rate']:.0f}% | Imp: {imp_prob:.1f}% | <b>{ev_tag}</b></span>",
                unsafe_allow_html=True,
            )
            lines_out.append(
                f"{item['player']} | {item['side']} {item['line']} {item['stat']} @ {item['odds']:.2f} | xStat: {item['xstat']:.1f} | L{item['window']}: {item['hit_rate']:.0f}% | {ev_tag}"
            )
            if st.button("Remove", key=f"rm_{idx}"):
                st.session_state.watchlist.pop(idx)
                st.rerun()
            st.markdown("---")

        st.text_area("Copy-paste slip summary", value="\n".join(lines_out), height=110)
        if st.button("Clear Watchlist", use_container_width=True):
            st.session_state.watchlist = []
            st.rerun()

# =============================================================================
# VIEW 1: HOME
# =============================================================================
if st.session_state.view == "home":
    st.markdown("# 🏀 EdgeLog NBA")
    st.caption("Click any team for full roster, live injury/minutes-restriction flags, sportsbook lines, and Expected Stat (xStat) edges")

    tab_teams, tab_slate, tab_inj = st.tabs(
        ["🏆 All 30 Teams", f"📅 Today's Slate ({len(scoreboard)})", f"🏥 Injury & Min Limit Watch ({len(injuries_map)})"]
    )

    with tab_teams:
        c_search, c_toggle = st.columns([3, 1])
        with c_search:
            team_query = st.text_input(
                "Search team",
                placeholder="Search team (e.g., Miami Heat, Celtics, Thunder)...",
                label_visibility="collapsed",
            )
        with c_toggle:
            only_today = st.checkbox("Playing today only", value=False)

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
                        today_tag = playing_today.get(team["abbr"], "Off today")
                        st.markdown(
                            f"""
                            <div class="team-card">
                                <img src="{team['logo']}" class="team-logo" />
                                <p class="team-name">{team['name']}</p>
                                <p class="team-meta">{today_tag}</p>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                        if st.button(f"Open {team['abbr']}", key=f"team_{team['id']}", use_container_width=True):
                            go_roster(team)
                            st.rerun()

    with tab_slate:
        if not scoreboard:
            st.info("No games listed on today's ESPN scoreboard.")
        else:
            for idx, g in enumerate(scoreboard):
                st.markdown(
                    f"""
                    <div class="game-card">
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <div style="font-size:1.05rem;font-weight:700;">
                                {g['away_short']} ({g['away_score']}) &nbsp;@&nbsp; {g['home_short']} ({g['home_score']})
                            </div>
                            <div style="font-size:0.85rem;color:#38bdf8;font-weight:600;">
                                {g['status']} • {g['time_trt']}
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                b1, b2, b3, _ = st.columns([1.3, 1.3, 1.8, 3.6])
                away_t = team_by_abbr.get(g["away_abbr"])
                home_t = team_by_abbr.get(g["home_abbr"])
                with b1:
                    if away_t and st.button(f"{g['away_abbr']} Roster", key=f"sl_a_{idx}", use_container_width=True):
                        go_roster(away_t)
                        st.rerun()
                with b2:
                    if home_t and st.button(f"{g['home_abbr']} Roster", key=f"sl_h_{idx}", use_container_width=True):
                        go_roster(home_t)
                        st.rerun()
                with b3:
                    ev_id = find_event_id_for_team(g["home_name"], odds_events)
                    if odds_key and ev_id:
                        cached_label = "✓ Props Loaded" if ev_id in st.session_state.game_props_cache else "Fetch Game Props"
                        if st.button(cached_label, key=f"fp_{idx}", use_container_width=True):
                            mkts = tuple(STAT_TO_ODDS_MARKET[m] for m in selected_markets if m in STAT_TO_ODDS_MARKET)
                            with st.spinner("Batch-fetching all players' lines for this game..."):
                                props_data, rem = fetch_event_props_batch(odds_key, ev_id, mkts, odds_region)
                            st.session_state.game_props_cache[ev_id] = props_data
                            if rem is not None:
                                st.session_state.odds_remaining = rem
                            st.rerun()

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
# VIEW 2: TEAM ROSTER (Shows live sportsbook PTS line badge if loaded)
# =============================================================================
elif st.session_state.view == "roster" and st.session_state.selected_team:
    team = st.session_state.selected_team
    ev_id = find_event_id_for_team(team["name"], odds_events)

    top_l, top_r = st.columns([1.6, 5])
    with top_l:
        if st.button("← Back to All Teams"):
            go_home()
            st.rerun()
    with top_r:
        if odds_key and ev_id:
            if ev_id not in st.session_state.game_props_cache:
                if st.button(f"⚡ Batch-Load Live Prop Lines for {team['abbr']}'s Game"):
                    mkts = tuple(STAT_TO_ODDS_MARKET[m] for m in selected_markets if m in STAT_TO_ODDS_MARKET)
                    with st.spinner("Fetching all player props for this game in one call..."):
                        props_data, rem = fetch_event_props_batch(odds_key, ev_id, mkts, odds_region)
                    st.session_state.game_props_cache[ev_id] = props_data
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
        st.caption(playing_today.get(team["abbr"], "Off today") + " • Click any player to open their L10 chart & xStat edge")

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
                        pts_tag = f"<div style='font-size:0.74rem;color:#38bdf8;margin-top:4px;font-weight:600;'>PTS Line: {p_props['PTS']['line']} ({p_props['PTS']['book']})</div>"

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
                        f'<div style="font-weight:700;font-size:0.93rem;color:#f8fafc;">{p["name"]}</div>'
                        f'<div style="font-size:0.78rem;color:#94a3b8;margin-bottom:4px;">{jersey_txt}{p["pos"]}</div>'
                        f'{pill}{pts_tag}'
                        f'</div></div></div>',
                        unsafe_allow_html=True,
                    )

                    if st.button("View L10 + xStat", key=f"pl_{team['id']}_{p['id']}", use_container_width=True):
                        go_player(p, team)
                        st.rerun()

# =============================================================================
# VIEW 3: PLAYER L10 ANALYZER + xStat MODEL + LIVE ODDS
# =============================================================================
elif st.session_state.view == "player" and st.session_state.selected_player:
    team = st.session_state.selected_team
    player = st.session_state.selected_player

    b1, b2, _ = st.columns([1.4, 1.4, 5])
    with b1:
        if team and st.button(f"← Back to {team['abbr']}"):
            go_roster(team)
            st.rerun()
    with b2:
        if st.button("🏠 All Teams"):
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

        df = raw_df.copy()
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
            st.warning("No games match the current split/minute filters.")
        else:
            # Look up auto-fetched sportsbook line for this player/stat
            ev_id = find_event_id_for_team(team["name"], odds_events) if team else None
            live_prop = None
            if ev_id and ev_id in st.session_state.game_props_cache:
                live_prop = st.session_state.game_props_cache[ev_id].get(player["name"].lower(), {}).get(stat_label)

            # Auto-fallback to L10/window average if no live sportsbook line found
            if live_prop:
                default_line = float(live_prop["line"])
                default_over_odds = float(live_prop["over_odds"]) if live_prop.get("over_odds") else 1.85
                line_source_label = f"Live ({live_prop['book']})"
            else:
                default_line = round(float(df_w[stat_label].mean()) * 2) / 2
                default_over_odds = 1.85
                line_source_label = "L10/Avg Fallback"

            # Expected Minutes override slider (auto-starts from filtered window avg)
            default_exp_min = float(min(48.0, max(10.0, round(df_w["MIN"].mean() * 2) / 2)))
            exp_min = st.slider(
                "Expected Minutes (drag down if player is on a minutes restriction)",
                min_value=8.0,
                max_value=44.0,
                value=default_exp_min,
                step=0.5,
            )

            xstat_val, weighted_ppm = compute_xstat(raw_df[raw_df["MIN"] >= 20] if skip_low_min and len(raw_df[raw_df["MIN"] >= 20]) >= 3 else raw_df, stat_label, exp_min)

            lc1, lc2, lc3, lc4 = st.columns([1.4, 1.1, 1.2, 1.4])
            with lc1:
                line_val = st.number_input(
                    f"Prop Line — {line_source_label}",
                    min_value=0.0,
                    max_value=100.0,
                    value=float(default_line),
                    step=0.5,
                )
            with lc2:
                pick_side = st.selectbox("Side", ["Over", "Under"], index=0)
            with lc3:
                default_odds = (
                    float(live_prop["under_odds"])
                    if (live_prop and pick_side == "Under" and live_prop.get("under_odds"))
                    else default_over_odds
                )
                pick_odds = st.number_input("Decimal Odds", min_value=1.01, max_value=20.0, value=default_odds, step=0.01)
            with lc4:
                st.write("")
                st.write("")
                add_clicked = st.button("+ Add to Watchlist", use_container_width=True)

            # Visual Edge Banner
            edge_val = xstat_val - line_val
            edge_label, edge_css = grade_edge(edge_val, stat_label)
            st.markdown(
                f"""
                <div class="edge-banner {edge_css}">
                    <span>⚡ {edge_label} &nbsp;|&nbsp; xStat: {xstat_val:.1f} vs Line: {line_val:.1f} ({edge_val:+.1f})</span>
                    <span style="font-size:0.85rem;font-weight:600;">Weighted PPM: {weighted_ppm:.2f} × {exp_min:.1f} min</span>
                </div>
                """,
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
            hit_rate = (active_hits / total) * 100
            ev_pct = ((hit_rate / 100.0) * pick_odds - 1.0) * 100

            if add_clicked:
                st.session_state.watchlist.append(
                    {
                        "player": player["name"],
                        "stat": stat_label,
                        "side": pick_side,
                        "line": line_val,
                        "xstat": xstat_val,
                        "odds": pick_odds,
                        "window": total,
                        "hit_rate": hit_rate,
                    }
                )
                st.success(f"Added **{player['name']} {pick_side} {line_val} {stat_label}** to Watchlist!")

            k1, k2, k3, k4, k5 = st.columns(5)
            k1.metric(f"L{total} {pick_side} Hit %", f"{hit_rate:.0f}%", f"{overs}O / {unders}U / {pushes}P")
            k2.metric(f"Expected {stat_label} (xStat)", f"{xstat_val:.1f}", f"{edge_val:+.1f} vs line")
            k3.metric(f"L{total} Avg ({stat_label})", f"{df_w[stat_label].mean():.1f}", f"Szn: {raw_df[stat_label].mean():.1f}")
            k4.metric(f"L{total} Avg MIN", f"{df_w['MIN'].mean():.1f}", f"Set: {exp_min:.1f}")
            k5.metric("Hist. EV @ Odds", f"{ev_pct:+.1f}%", f"Imp: {(1/pick_odds)*100:.1f}%")

            # Chart with BOTH Sportsbook Line (Amber) & Expected Stat (Sky Blue)
            chart_df = df_w.iloc[::-1].copy()
            chart_df["Label"] = chart_df["Date"] + "<br>" + chart_df["Matchup"]
            bar_colors = [
                "#22c55e" if (r == "OVER" and pick_side == "Over") or (r == "UNDER" and pick_side == "Under")
                else ("#64748b" if r == "PUSH" else "#ef4444")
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
            fig.add_hline(
                y=line_val,
                line_dash="dash",
                line_color="#f59e0b",
                line_width=2,
                annotation_text=f"Line: {line_val}",
                annotation_position="top right",
            )
            fig.add_hline(
                y=xstat_val,
                line_dash="dot",
                line_color="#38bdf8",
                line_width=2.5,
                annotation_text=f"xStat: {xstat_val:.1f}",
                annotation_position="top left",
            )
            fig.update_layout(
                paper_bgcolor="#090d14",
                plot_bgcolor="#111827",
                font=dict(color="#e2e8f0"),
                height=390,
                margin=dict(l=20, r=20, t=40, b=40),
                yaxis_title=stat_label,
            )
            st.plotly_chart(fig, use_container_width=True)

            # Live Minutes & Remaining-Line Calculator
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
                live_ppm = live_stat / live_min if live_min > 0 else weighted_ppm
                blended_ppm = (0.60 * weighted_ppm) + (0.40 * live_ppm)
                proj_final = live_stat + (rem_min * blended_ppm)
                needed = max(0.0, live_line - live_stat)

                o1, o2, o3, o4 = st.columns(4)
                o1.metric("Remaining Min", f"{rem_min:.1f}")
                o2.metric("Need for Over", f"{needed:.1f}")
                o3.metric("Weighted / Live PPM", f"{weighted_ppm:.2f} / {live_ppm:.2f}")
                o4.metric("Blended Proj Final", f"{proj_final:.1f}", f"{proj_final - live_line:+.1f} vs live line")

            # Game Log Table
            st.markdown(f"#### Last {total} Games Log")
            show_cols = ["Date", "Matchup", "WL", "Score", "MIN", stat_label, "Line", "Diff", "Result", "FGA", "3PA", "FTA", "TO"]
            avail = [c for c in show_cols if c in df_w.columns]
            st.dataframe(df_w[avail], use_container_width=True, hide_index=True)
