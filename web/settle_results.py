#!/usr/bin/env python3
"""Settle yesterday's frozen board into results.json. Sport-agnostic on the outside;
the finals come from ESPN's public scoreboard for the sport named in site.json.

    python web/settle_results.py --data dist/data --sport epl|cbb [--date YYYY-MM-DD]

Reads history/<date>.json (the board as published), fetches finals, grades each
game's projection and pick, writes results.json. The frozen board is never edited.
The NHL lab settles inside build_site_json.py and does not use this file.

It also sums the season (`season_record`), in the NHL lab's shape: every day a
board was frozen for, each settled once and kept under history/settled/<date>.json,
which rides in the same board-history artifact as the frozen boards. The season
is written into results.json as `seasonRecord` and onto the live board.json's
`record` (picks, straightUp, totals, leans, season) only once a day has settled:
a tally nobody has made is absent, never 0-0. Best bets are `picks`; leans are
graded the same way and kept in `leans`. A day that could not be settled is in
`season.missingNights`.
"""

from __future__ import annotations

import argparse
import json
import re
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

#: NO custom User-Agent, deliberately, and this is the opposite of the rule the
#: NHL lab pins for api-web.nhle.com. That host refuses urllib's default and
#: accepts any string; site.api.espn.com is in front of a WAF that does the
#: reverse -- it answers `Python-urllib/3.x` with 200 and returns 403 Access
#: Denied for a descriptive agent AND for a Chrome string alike. Measured
#: 2026-09-23, three trials, both sports, stable.
#:
#: So a polite, identifying agent is exactly what breaks this, which is the
#: wrong way round from every other fetch in these repositories and is why it
#: is written down rather than left to whoever reads the next 403.
#: `test_the_settlement_fetch_sends_no_custom_user_agent` holds it.
ESPN = {
    "epl": "https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard?dates={d}&limit=100",
    "cbb": "https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard?dates={d}&groups=50&limit=400",
}


def fetch(url):
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=30) as r:  # noqa: S310
        return json.load(r)


def finals(sport: str, day: date) -> dict:
    out = {}
    for ev in fetch_retrying(ESPN[sport].format(d=f"{day:%Y%m%d}")).get("events", []):
        comp = (ev.get("competitions") or [{}])[0]
        st = ((ev.get("status") or {}).get("type") or {})
        if not st.get("completed"):
            continue
        sides = {c.get("homeAway"): c for c in comp.get("competitors", [])}
        try:
            out[str(ev["id"])] = {"home": int(sides["home"]["score"]), "away": int(sides["away"]["score"]),
                                  "finish": "OT" if (st.get("detail") or "").upper().find("OT") >= 0 else "REG"}
        except (KeyError, ValueError, TypeError):
            continue
    return out


# ---------- fallbacks: every game settled, whatever one source does ----------
#
# Cooper, 2026-11-27: "We need to find a way for every game to be settled from
# the night before no matter what in the results page, have many fallbacks
# options to get that data." `finals` above is the first source and stays the
# one every test stubs. `all_finals` asks it (retried), then, for each board
# game it did not settle, asks in turn:
#
#   1. ESPN's game summary for that one event (retried), which answers for a
#      game the day's scoreboard dropped or filed under another date;
#   2. the lab's own processed table `cbb_team_games.csv`, restored from the
#      last Gameday Refresh, keyed by the same ESPN event id;
#   3. hoopR's cached schedule for the season, also keyed by ESPN event id;
#   4. The Odds API's scores endpoint (2 credits, only when a game is still
#      missing and `CBB_ODDS_API_KEY` is set), joined by the lab's own team
#      name resolver on both names, never on one.
#
# A final is taken only when a source says the game is COMPLETED and gives both
# scores. Nothing is ever inferred: a game no source has a final for stays
# unsettled, is named in the log and in results.json's `unsettled`, and the
# season re-settles its day on every run for PATIENCE_DAYS.

import os
import time

#: Off unless `--fallbacks` is passed (the publish passes it), so a test that
#: stubs `finals` never reaches the network through a fallback.
FALLBACKS_ON = False

#: Seconds before the second and third attempt at any one URL.
RETRY_DELAYS = (2.0, 5.0)
SLEEP = time.sleep

ESPN_SUMMARY = {
    "cbb": "https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/summary?event={id}",
}

#: The lab checkout `--lab` names, for the offline sources.
LAB: Path | None = None


def fetch_retrying(url):
    """`fetch`, tried up to three times. The last error is raised."""
    last = None
    for attempt in range(len(RETRY_DELAYS) + 1):
        if attempt:
            SLEEP(RETRY_DELAYS[attempt - 1])
        try:
            return fetch(url)
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code not in (403, 408, 429) and exc.code < 500:
                break  # an answer, not an outage
        except FETCH_ERRORS as exc:
            last = exc
    raise last  # type: ignore[misc]


def _final_of(competition: dict, status: dict) -> dict | None:
    """A completed competition's final, in `finals`' shape, or None."""
    if not (status or {}).get("completed"):
        return None
    sides = {c.get("homeAway"): c for c in competition.get("competitors", []) if isinstance(c, dict)}
    try:
        return {"home": int(sides["home"]["score"]), "away": int(sides["away"]["score"]),
                "finish": "OT" if (status.get("detail") or "").upper().find("OT") >= 0 else "REG"}
    except (KeyError, ValueError, TypeError):
        return None


def summary_final(sport: str, event_id: str) -> dict | None:
    """One game's final from ESPN's game summary, or None."""
    url = ESPN_SUMMARY.get(sport)
    if not url:
        return None
    try:
        payload = fetch_retrying(url.format(id=event_id))
    except FETCH_ERRORS:
        return None
    competition = (((payload or {}).get("header") or {}).get("competitions") or [{}])[0]
    status = (competition.get("status") or {}).get("type") or {}
    return _final_of(competition, status)


def lab_table_finals(ids: set[str]) -> dict:
    """Finals for `ids` from the lab's processed team-games table."""
    import csv

    if LAB is None:
        return {}
    path = LAB / "data" / "processed" / "cbb_team_games.csv"
    if not path.is_file():
        return {}
    out: dict = {}
    try:
        with path.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                gid = str(row.get("game_id") or "").strip()
                if gid not in ids or gid in out or row.get("home_away") not in ("home", "away"):
                    continue
                try:
                    team, opp = int(float(row["team_score"])), int(float(row["opponent_score"]))
                except (KeyError, TypeError, ValueError):
                    continue
                home, away = (team, opp) if row["home_away"] == "home" else (opp, team)
                overtime = str(row.get("overtime") or "").strip().lower() == "true"
                out[gid] = {"home": home, "away": away, "finish": "OT" if overtime else "REG"}
    except (OSError, UnicodeError, csv.Error):
        return {}
    return out


def schedule_finals(ids: set[str], day: date) -> dict:
    """Finals for `ids` from hoopR's cached schedule for the day's season."""
    if LAB is None:
        return {}
    season = day.year + 1 if day.month >= 7 else day.year
    path = LAB / "data" / "raw" / "cbb" / "schedules" / f"mbb_schedule_{season}.parquet"
    if not path.is_file():
        return {}
    try:
        import pandas as pd  # noqa: PLC0415

        frame = pd.read_parquet(path, columns=["game_id", "home_score", "away_score", "status_type_completed"])
    except Exception:  # noqa: BLE001 - a fallback, never the settlement
        return {}
    out: dict = {}
    for row in frame.itertuples(index=False):
        gid = str(row.game_id)
        if gid in ids and bool(row.status_type_completed):
            try:
                out[gid] = {"home": int(row.home_score), "away": int(row.away_score), "finish": "REG"}
            except (TypeError, ValueError):
                continue
    return out


def odds_api_finals(board: dict, games: list[dict], day: date) -> dict:
    """Finals for `games` from The Odds API's scores, joined on both names.

    2 credits a call, and only called when a game is still missing after every
    free source. A name the lab's resolver cannot place joins nothing.
    """
    if not os.environ.get("CBB_ODDS_API_KEY") or LAB is None or not games:
        return {}
    try:
        import importlib.util

        from cbb_betting_lab.competitions import CBB  # type: ignore  # noqa: PLC0415
        from cbb_betting_lab.providers.odds_api import OddsApiProvider, Spend  # type: ignore  # noqa: PLC0415

        spec = importlib.util.spec_from_file_location("board_names_for_settle", Path(__file__).resolve().parent / "build_board_json.py")
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        resolve = builder.load_names(LAB, day)
        days_from = max(1, min(3, (datetime.now(SLATE_TZ).date() - day).days + 1))
        scores = OddsApiProvider(CBB).fetch_scores(days_from=days_from, spend=Spend(), credit_cap=2)
    except Exception as exc:  # noqa: BLE001 - a fallback, never the settlement
        print(f"Odds API scores not read ({type(exc).__name__}).")
        return {}
    by_pair: dict = {}
    for item in scores:
        if not item.get("completed"):
            continue
        try:
            when = datetime.fromisoformat(str(item["commence_time"]).replace("Z", "+00:00")).astimezone(SLATE_TZ).date()
            points = {str(s["name"]): int(float(s["score"])) for s in item.get("scores") or []}
        except (KeyError, TypeError, ValueError):
            continue
        if when != day or len(points) != 2:
            continue
        keyed = {resolve(name): value for name, value in points.items()}
        if len(keyed) == 2:
            by_pair[frozenset(keyed)] = keyed
    names = board.get("teams") or {}
    out: dict = {}
    for g in games:
        home = resolve((names.get(g["home"]["abbr"]) or {}).get("name") or g["home"]["abbr"])
        away = resolve((names.get(g["away"]["abbr"]) or {}).get("name") or g["away"]["abbr"])
        found = by_pair.get(frozenset((home, away)))
        if home != away and found:
            out[str(g["id"])] = {"home": found[home], "away": found[away], "finish": "REG"}
    return out


def all_finals(sport: str, day: date, board: dict) -> tuple[dict, dict]:
    """Every final the sources can give for the board's games, and which
    source gave each. Raises the scoreboard's error only when the scoreboard
    failed and no fallback settled anything."""
    sources: dict = {}
    error = None
    try:
        fin = dict(finals(sport, day))
    except FETCH_ERRORS as exc:
        fin, error = {}, exc
    for gid in fin:
        sources[gid] = "espn scoreboard"
    games = [g for g in board.get("games", []) if isinstance(g, dict) and g.get("id") is not None]
    missing = lambda: {str(g["id"]) for g in games} - set(fin)
    if FALLBACKS_ON and missing():
        for gid in sorted(missing()):
            found = summary_final(sport, gid)
            if found:
                fin[gid], sources[gid] = found, "espn game summary"
        for name, read in (("lab team games", lambda ids: lab_table_finals(ids)),
                           ("hoopR schedule", lambda ids: schedule_finals(ids, day))):
            if not missing():
                break
            for gid, found in read(missing()).items():
                fin[gid], sources[gid] = found, name
        if missing() and sport == "cbb":
            still = [g for g in games if str(g["id"]) in missing()]
            for gid, found in odds_api_finals(board, still, day).items():
                fin[gid], sources[gid] = found, "odds api scores"
    if error is not None and not fin:
        raise error
    return fin, sources


def side_named(label: str, g: dict, teams: dict) -> str | None:
    """Which side a selection label names, or None if it cannot be told.

    The two halves speak different vocabularies. `selection_label` writes the
    team NAME it was handed -- "Newcastle draw no bet", "Notre Dame -4",
    "Kansas ML" -- while the board carries abbreviations: BRE, ND, KU. As
    shipped this compared the one to the other, `label.startswith(abbr)`,
    which is False for every real label, so CBB graded every side pick as the
    away side and EPL leaned on a second arm, `g.get("_homeName", "") in
    label`. Nothing anywhere writes `_homeName`, so that arm read
    `"" in label` -- true of every string -- and every EPL draw-no-bet graded
    as a home pick whichever side was taken. Both failures are silent and land
    in the published record.

    Longest match wins, so a name that is a prefix of the other side's cannot
    claim it. Returning None leaves the pick ungraded: a settled record with a
    hole in it can be repaired, and one confidently settled for the opponent
    cannot.
    """
    best, found = 0, None
    for role in ("home", "away"):
        abbr = ((g.get(role) or {}).get("abbr") or "")
        entry = teams.get(abbr) or {}
        for cand in (entry.get("name"), entry.get("short"), abbr):
            if not cand:
                continue
            c = str(cand).lower()
            if label.startswith(c) and len(c) > best:
                best, found = len(c), role
    return found


def grade_pick(sport, pick, g, hf, af, teams=None):
    if not pick or pick.get("kind", "bet") not in ("bet", "lean"):
        return None
    m, label = (pick.get("market") or "").lower(), (pick.get("label") or "").lower()
    tot = hf + af
    teams = teams or {}
    if sport == "epl":
        if m.startswith("total"):
            return "win" if ("over" in label) == (tot > 2.5) else "loss"
        if m == "btts":
            yes = hf > 0 and af > 0
            return "win" if ("both teams score" in label) == yes else "loss"
        if m == "draw_no_bet":
            if hf == af:
                return "void"
            side = side_named(label, g, teams)
            if side is None:
                return None
            return "win" if (side == "home") == (hf > af) else "loss"
        return None  # corners / double chance need feeds the site does not have; left ungraded
    if sport == "cbb":
        margin = hf - af
        if m == "moneyline":
            side = side_named(label, g, teams)
            if side is None:
                return None
            return "win" if (side == "home") == (margin > 0) else "loss"
        if m == "spread":
            side = side_named(label, g, teams)
            if side is None:
                return None
            # A pick's `line` is the PICKED side's handicap, as its label
            # prints it ("NAU +27.5" carries 27.5 on the away side), the same
            # convention `lib/live.js` and `site_pages.closing_value` read.
            # Until 2026-11-12 an away pick was scored `-margin - line`, which
            # turned every away +27.5 into "win by 27.5": the site's spread
            # leans read 8-127. The board's own `spread.current` is the HOME
            # line, so it is turned to the picked side before it is used.
            home = side == "home"
            line = pick.get("line")
            if line in (None, ""):
                current = (g.get("spread") or {}).get("current")
                if current in (None, ""):
                    return None
                line = float(current) if home else -float(current)
            mine = margin if home else -margin
            adj = mine + float(line)
            return "win" if adj > 0 else "loss" if adj < 0 else "push"
        if m == "total":
            line = float(pick.get("line") or (g.get("total") or {}).get("current") or 0)
            return "push" if tot == line else "win" if ("over" in label) == (tot > line) else "loss"
    return None


#: What a scoreboard that could not be read raises. Yesterday's settlement is
#: not today's board, so none of these may take the publish down.
FETCH_ERRORS = (urllib.error.URLError, json.JSONDecodeError, TimeoutError)

#: A frozen board's name: `<date>.json` or `<date>_<slot>.json`, as
#: build_board_json.py and site_history.py freeze them.
FROZEN_BOARD = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:_(\w+))?\.json$")


def frozen_board(hist: Path, day: date) -> Path | None:
    """The board settled for `day`: the first frozen file for that date, as ever."""
    frozen = sorted(p for p in hist.glob(f"{day.isoformat()}*.json") if FROZEN_BOARD.match(p.name))
    return frozen[0] if frozen else None


def _stake_rule(name: str = "quarter"):
    """`site_pages.quarter` (or another rule there, such as `flat_risk`), the
    one place the tracked stake ladder lives."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("site_pages_for_units", Path(__file__).resolve().parent / "site_pages.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, name)


def fmt_units(value: float) -> str:
    """+0.25u / −0.28u, the Record page's spelling."""
    sign = "+" if value > 0 else "\u2212" if value < 0 else ""
    return f"{sign}{abs(value):.2f}u"


def with_units(pick: dict, tally: dict) -> dict:
    """A graded bet or lean with its units at the tracked stake (Cooper,
    2026-11-12: unit profit under every record). The shared Results page
    prints a pick's `label` and no units field, so the units ride on the
    label too; `units`, `staked` and `baseLabel` carry them as data. A pick
    with no usable price is left as it was, and so is the tally."""
    got = _stake_rule()(pick.get("price"), pick.get("result"))
    if got is None:
        return pick
    units, staked = got
    tally["units"] = tally.get("units", 0.0) + units
    tally["staked"] = tally.get("staked", 0.0) + staked
    base = pick.get("label") or ""
    return {**pick, "units": units, "staked": staked, "baseLabel": base, "label": f"{base} \u00b7 {fmt_units(units)}"}


def _call_units(price, result, tally: dict, rule: str = "quarter") -> None:
    """Units for a straight-up or totals call at the tracked stake, added to
    its tally (Cooper, 2026-11-13: profit under straight up and totals, at
    the NHL sizing). The price is the one the frozen board showed for the
    called side; a call the board showed no price for is counted in
    `unpriced` and stakes nothing, never a price made up for it."""
    got = _stake_rule(rule)(price, result)
    if got is None:
        tally["unpriced"] = tally.get("unpriced", 0) + 1
        return
    tally["units"] = tally.get("units", 0.0) + got[0]
    tally["staked"] = tally.get("staked", 0.0) + got[1]


#: The hourly line captures (`capture_prices.CapturePrices`), set by `main`
#: when the store is on disk: a call whose side the frozen board carried no
#: price for is priced from it (decision 102). None prices from the board only.
CAPTURES = None


def _board_or_captured(board: dict, day, price, market: str, team: str, opponent: str,
                       selection: str, line) -> float | None:
    """The board's own price when it carried one, else the captured best
    price for that side at that line before the board froze, else None."""
    if isinstance(price, (int, float)) and not isinstance(price, bool):
        return price
    if CAPTURES is None or day is None:
        return None
    names = board.get("teams") or {}
    name = lambda abbr: (names.get(abbr) or {}).get("name") or abbr
    return CAPTURES.price(day.isoformat(), market, name(team), name(opponent), selection, line, board.get("generatedAt"))


#: The site's every-game spread call (decision 119): the side the projection
#: is on, except that a projection within `DOG_TIEBREAK` points of the line --
#: no real opinion -- takes the underdog, the side getting points. Mirrored in
#: `build_board_json.ats_call_home`; `test_the_ats_call_is_one_rule` holds the
#: two together.
DOG_TIEBREAK = 1.0


def ats_call_home(proj: float, current: float) -> bool:
    if abs(float(proj) - float(current)) < DOG_TIEBREAK:
        return float(current) > 0
    return float(proj) < float(current)


def _cover(mine: float, line: float) -> str:
    adj = mine + float(line)
    return "push" if adj == 0 else "win" if adj > 0 else "loss"


def _best_number(board: dict, day: date, sp: dict, home: bool, team: str, other: str):
    """(line, price) at the best number for the call's side, or None."""
    shop = (sp.get("best") or {}).get("home" if home else "away")
    if isinstance(shop, dict) and isinstance(shop.get("line"), (int, float)):
        price = shop.get("price")
        return float(shop["line"]), (int(price) if isinstance(price, (int, float)) else None)
    if CAPTURES is None:
        return None
    try:
        names = board.get("teams") or {}
        name = lambda abbr: (names.get(abbr) or {}).get("name") or abbr
        found = CAPTURES.best_line(day.isoformat(), name(team), name(other), board.get("generatedAt"))
    except Exception:
        return None
    return found


#: Spread plays (decision 133, Cooper 2026-12-15: "how can we get to 52.4%").
#: The model's spread call graded at the best number, counted only on games
#: whose higher tier is mid-major or low-major. Over 2026-11-02..12-14 the
#: card's spread side at the best number at card time covered 49.9% of 671
#: high-major games, 53.2% of 787 mid-major and 58.7% of 368 low-major. The
#: tiers were chosen on those games, so the tally counts only boards from
#: PLAYS_FROM on: the season before it is the evidence, not the record.
SPREAD_PLAY_TIERS = ("mid_major", "low_major")
PLAYS_FROM = date(2026, 12, 16)
_TIER_ORDER = ("high_major", "mid_major", "low_major", "unplaced")


def spread_play(game: dict, day: date | None) -> bool:
    """Whether a game's spread call counts as a spread play on `day`."""
    if not isinstance(day, date) or day < PLAYS_FROM:
        return False
    tiers = game.get("tiers") if isinstance(game.get("tiers"), dict) else {}
    found = [str(t) for t in (tiers.get("home"), tiers.get("away")) if t]
    tier = next((t for t in _TIER_ORDER if t in found), None)
    return tier in SPREAD_PLAY_TIERS


def settle_day(sport: str, day: date, board: dict) -> tuple[dict, bool]:
    """One day's results.json body, and whether a game on it still has no final.

    Raises one of FETCH_ERRORS when the day's scoreboard cannot be fetched;
    the caller decides what that means for the page and for the season.

    The pick tallies are the board's: `picks` counts best bets (a pick with no
    `kind` reads as one, as the page reads it) and `leans` counts leans,
    graded the same way and never added to `picks`. A frozen opinion (`kind`
    "pass") is graded into neither.
    """
    fin, sources = all_finals(sport, day, board)
    games = []
    picks, leans = {"w": 0, "l": 0, "p": 0}, {"w": 0, "l": 0, "p": 0}
    su, ats, tots = {"w": 0, "l": 0}, {"w": 0, "l": 0, "p": 0}, {"w": 0, "l": 0, "p": 0}
    ats_market, ats_strong = {"w": 0, "l": 0, "p": 0}, {"w": 0, "l": 0, "p": 0}
    ats_plays = {"w": 0, "l": 0, "p": 0}
    shown = [g for g in board.get("games", []) if isinstance(g, dict)]
    for g in shown:
        f = fin.get(str(g.get("id")))
        if not f:
            continue
        hf, af = f["home"], f["away"]
        pick = g.get("pick")
        res = grade_pick(sport, pick, g, hf, af, board.get("teams") or {})
        shown_pick = {**pick, "result": res} if pick and res else None
        if res in ("win", "loss", "push"):
            tally = leans if pick.get("kind", "bet") == "lean" else picks
            tally[{"win": "w", "loss": "l", "push": "p"}[res]] += 1
            if sport == "cbb":
                shown_pick = with_units(shown_pick, tally)
        row = {"id": g["id"], "home": {"abbr": g["home"]["abbr"], "final": hf}, "away": {"abbr": g["away"]["abbr"], "final": af}, "finish": f["finish"],
               "pick": shown_pick}
        if sources.get(str(g.get("id"))) not in (None, "espn scoreboard"):
            row["finalSource"] = sources[str(g["id"])]
        if sport == "epl":
            row["home"]["projGoals"], row["away"]["projGoals"] = g["home"].get("projGoals"), g["away"].get("projGoals")
            hp, dp, ap_ = g["home"].get("winProb"), g.get("drawProb"), g["away"].get("winProb")
            row["projResult"] = max((("home", hp or 0), ("draw", dp or 0), ("away", ap_ or 0)), key=lambda x: x[1])[0]
            out = "home" if hf > af else "away" if hf < af else "draw"
            su["w" if out == row["projResult"] else "l"] += 1
            over_p = (g.get("total") or {}).get("overProb")
            if isinstance(over_p, (int, float)):
                tots["w" if (over_p > 0.5) == (hf + af > 2.5) else "l"] += 1
            row["markets"] = {"total": {"line": 2.5, "overProb": over_p}, "btts": {"yesProb": (g.get("btts") or {}).get("yesProb")}}
        else:
            row["home"]["projPts"], row["away"]["projPts"] = g["home"].get("projPts"), g["away"].get("projPts")
            hp = g["home"].get("winProb")
            row["projWinner"] = g["home"]["abbr"] if (hp or 0.5) >= 0.5 else g["away"]["abbr"]
            winner = g["home"]["abbr"] if hf > af else g["away"]["abbr"]
            if isinstance(hp, (int, float)):
                hit = winner == row["projWinner"]
                su["w" if hit else "l"] += 1
                side = "home" if row["projWinner"] == g["home"]["abbr"] else "away"
                other = g["away"]["abbr"] if side == "home" else g["home"]["abbr"]
                price = _board_or_captured(board, day, ((g.get("moneyline") or {}).get("current") or {}).get(side),
                                           "moneyline", row["projWinner"], other, side, None)
                _call_units(price, "win" if hit else "loss", su, "flat_risk")
            sp, tt = g.get("spread") or {}, g.get("total") or {}
            # A market goes in only when the board carried its line: the shared
            # Results page formats `markets.spread.line` whenever `spread` is
            # present, and a null line threw there, which stopped the page before
            # it had read site.json -- so on 2026-11-03 it drew three tabs and
            # no games. A game with no posted line now shows a dash.
            num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
            row["markets"] = {}
            if num(sp.get("current")):
                row["markets"]["spread"] = {"line": sp["current"], "proj": sp.get("proj")}
            if num(tt.get("current")):
                row["markets"]["total"] = {"line": tt["current"], "proj": tt.get("proj")}
            if isinstance(sp.get("proj"), (int, float)) and isinstance(sp.get("current"), (int, float)):
                model_home = ats_call_home(sp["proj"], sp["current"])
                margin = hf - af
                mine = margin if model_home else -margin
                team, other = (g["home"]["abbr"], g["away"]["abbr"]) if model_home else (g["away"]["abbr"], g["home"]["abbr"])
                handicap = float(sp["current"]) if model_home else -float(sp["current"])
                # At the market's consensus number, as this tally read until
                # decision 119: kept beside the best number so the gain from
                # shopping is on the page rather than asserted.
                res = _cover(mine, handicap)
                ats_market[{"win": "w", "loss": "l", "push": "p"}[res]] += 1
                price = _board_or_captured(board, day, sp.get("homePrice" if model_home else "awayPrice"),
                                           "spread", team, other, "home" if model_home else "away", handicap)
                _call_units(price, res, ats_market)
                # At the best number any book offered the call's side
                # (decision 119): the board's own `best` when it carried one,
                # else the last hourly capture before the board froze, else
                # the consensus number above.
                shop = _best_number(board, day, sp, model_home, team, other)
                line, price = (shop if shop else (handicap, price))
                res = _cover(mine, line)
                ats[{"win": "w", "loss": "l", "push": "p"}[res]] += 1
                _call_units(price, res, ats)
                if sp.get("strong") is True:
                    ats_strong[{"win": "w", "loss": "l", "push": "p"}[res]] += 1
                    _call_units(price, res, ats_strong)
                play = spread_play(g, day)
                if play:
                    ats_plays[{"win": "w", "loss": "l", "push": "p"}[res]] += 1
                    _call_units(price, res, ats_plays)
                row["markets"].setdefault("spread", {})["call"] = {"side": "home" if model_home else "away", "line": line,
                                                                   "price": price, "strong": sp.get("strong") is True, "play": play,
                                                                   "result": res}
            if isinstance(tt.get("proj"), (int, float)) and isinstance(tt.get("current"), (int, float)):
                t = hf + af
                res = "push" if t == tt["current"] else "win" if (tt["proj"] > tt["current"]) == (t > tt["current"]) else "loss"
                tots[{"win": "w", "loss": "l", "push": "p"}[res]] += 1
                over = tt["proj"] > tt["current"]
                price = _board_or_captured(board, day, tt.get("overPrice" if over else "underPrice"), "total",
                                           g["home"]["abbr"], g["away"]["abbr"], "over" if over else "under", float(tt["current"]))
                _call_units(price, res, tots)
        games.append(row)
    for tally in (picks, leans, su, ats, tots, ats_market, ats_strong, ats_plays):
        if "units" in tally:
            tally["units"], tally["staked"] = round(tally["units"], 2), round(tally["staked"], 2)
    summary = {"picks": picks, "leans": leans}
    if sport == "epl":
        summary.update(result=su, totals={"w": tots["w"], "l": tots["l"]})
    else:
        summary.update(straightUp=su, ats=ats, totals=tots, atsMarket=ats_market, atsStrong=ats_strong,
                       atsPlays=ats_plays)
    settled_ids = {str(r["id"]) for r in games}
    unsettled = [{"id": g.get("id"), "home": (g.get("home") or {}).get("abbr"), "away": (g.get("away") or {}).get("abbr")}
                 for g in shown if str(g.get("id")) not in settled_ids]
    body = {"season": board.get("season", ""), "windowLabel": board.get("windowLabel"),
            "notice": None if games else "The games were played but no final was available when this ran; the next build settles them.",
            "summary": summary, "teams": board.get("teams", {}), "games": games}
    if unsettled:
        body["unsettled"] = unsettled
    return body, len(games) < len(shown)


# ---------- the season ----------

#: Where each settled day is kept, inside the history the publish workflow
#: restores and uploads (dist/data/history, the `board-history` artifact), so
#: the season reads an old day once instead of re-fetching its finals daily.
SETTLED_DIR = "settled"

#: The season tallies: the NHL lab's four (web/SCHEMA.md there), and the
#: model's side against the spread (Cooper, 2026-11-13).
SEASON_KEYS = ("straightUp", "picks", "leans", "totals", "ats", "atsMarket", "atsStrong", "atsPlays")

#: How long a day with a game still lacking a final is settled again each run
#: rather than kept: the NHL lab's patience, so a postponed game cannot hold a
#: day out of the cache forever.
PATIENCE_DAYS = 14


def night_record(results: dict) -> dict:
    """What the season keeps of one settled day: its settled games and summary.

    `graded` keeps the games themselves, finals included, so the Record and
    All results pages (`site_pages.py`) read a settled day off disk rather
    than asking the scoreboard for it again.
    """
    games = results.get("games") or []
    return {"games": len(games), "summary": results.get("summary") or {}, "graded": list(games)}


#: The grading rule a kept day was settled under. A kept day carrying an
#: older number (or none) is settled again from its frozen board, so a fix to
#: `grade_pick` restates every night already kept rather than only the nights
#: after it. 2 (2026-11-12): an away spread is scored on its own handicap.
#: 3 (2026-11-12): each graded bet and lean carries its units.
#: 4 (2026-11-13): straight up and totals carry their units.
#: 5 (2026-11-13): against the spread carries its units and a season tally;
#: straight up risks the tracked stake flat (`site_pages.flat_risk`).
#: 6 (2026-11-13): a side the board carried no price for is priced from the
#: hourly line captures (decision 102).
#: 7 (2026-11-21): the tracked stake is 1u (to win 1u on a minus price), the
#: ladder from +200 0.6u / 0.4u / 0.2u (decision 115).
#: 8 (2026-11-21): the spread call is graded at the best number any book
#: offered its side, a call within a point of the line takes the underdog,
#: and the consensus-number and strong-spread tallies sit beside it
#: (decision 119).
#: `atsPlays` (decision 133) did not move this: it counts boards from
#: PLAYS_FROM only, so every night already kept reads it as empty.
GRADING = 8


def _kept_night(path: Path) -> dict | None:
    """A day read from history/settled, or None when none is kept, it cannot
    be read, or it was graded under an older rule than GRADING."""
    if not path.is_file():
        return None
    try:
        night = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    if not isinstance(night, dict) or not isinstance(night.get("summary"), dict):
        return None
    if night.get("grading") != GRADING:
        return None
    return night


def board_days(hist: Path, through: date) -> list[date]:
    """Every date a board was frozen for, up to and including `through`."""
    days: set[date] = set()
    for path in hist.glob("*.json"):
        m = FROZEN_BOARD.match(path.name)
        if not m:
            continue
        try:
            d = date.fromisoformat(m[1])
        except ValueError:
            continue
        if d <= through:
            days.add(d)
    return sorted(days)


def season_record(sport: str, day: date, hist: Path, latest: dict | None, latest_waiting: bool) -> dict:
    """The season so far: every frozen board up to `day`, settled and summed.

    `day` is the day this run settled and `latest` its results (None when its
    scoreboard could not be read). Every earlier day is read from
    `history/settled/<day>.json` when one is kept, and otherwise settled now
    and kept once no game on it still waits for a final (or once it is
    PATIENCE_DAYS old). A day that cannot be settled -- its scoreboard did not
    answer, or none of its games has a final yet -- is left out and counted in
    `missingNights`, never as 0-0, and the next run tries it again.

    Before any day has settled the four tallies are left out altogether and
    only the span `{nights: 0, firstDate: None, lastDate: None,
    missingNights}` is returned: a tally nobody has made is absent, never 0-0.
    """
    tally = {key: {"w": 0, "l": 0} if key == "straightUp" else {"w": 0, "l": 0, "p": 0} for key in SEASON_KEYS}
    kept = hist / SETTLED_DIR
    nights, missing, first, last = 0, 0, None, None
    for d in board_days(hist, day):
        waiting = False
        if d == day:
            if latest is None:
                missing += 1
                continue
            night, waiting = night_record(latest), latest_waiting
        else:
            cached = kept / f"{d.isoformat()}.json"
            night = _kept_night(cached)
            if night is None:
                path = frozen_board(hist, d)
                try:
                    board = json.loads(path.read_text(encoding="utf-8")) if path else {}
                    settled, waiting = settle_day(sport, d, board if isinstance(board, dict) else {})
                except (*FETCH_ERRORS, OSError, UnicodeError, ValueError, KeyError, TypeError, AttributeError):
                    missing += 1
                    continue
                night = night_record(settled)
                patient = d > day - timedelta(days=PATIENCE_DAYS)
                if not (waiting and patient):
                    kept.mkdir(parents=True, exist_ok=True)
                    cached.write_text(json.dumps({"resultsDate": d.isoformat(), "grading": GRADING, **night}, indent=1), encoding="utf-8")
                waiting = waiting and patient
        if not night["games"]:
            # Games were on the board and none has a final yet: not settled,
            # and said so, rather than a day that happened to go 0-0. A board
            # with no games on it is no night at all.
            if waiting:
                missing += 1
            continue
        nights += 1
        first = first or d.isoformat()
        last = d.isoformat()
        for key in SEASON_KEYS:
            for k, v in (night["summary"].get(key) or {}).items():
                if k in ("units", "staked"):
                    if isinstance(v, (int, float)) and not isinstance(v, bool):
                        tally[key][k] = round(tally[key].get(k, 0.0) + float(v), 2)
                elif k in tally[key] or k == "unpriced":
                    tally[key][k] = tally[key].get(k, 0) + int(v)
    span = {"nights": nights, "firstDate": first, "lastDate": last, "missingNights": missing}
    return {**tally, **span} if nights else span


def write_season(data: Path, results: dict, season: dict) -> None:
    """The season into results.json (`seasonRecord`) and onto board.json's `record`.

    Nothing is written before a day has settled: no `seasonRecord`, and the
    board's record keeps only the keys it already carried (`markets`,
    `opinionsSoFar`, ...), so the page shows a dash and "Not tallied yet",
    never 0-0. Every key the board published before is kept.
    """
    if not season.get("nights"):
        return
    results["seasonRecord"] = dict(season)
    board_path = data / "board.json"
    try:
        board = json.loads(board_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return
    if not isinstance(board, dict):
        return
    record = board.get("record") if isinstance(board.get("record"), dict) else {}
    record.update({k: season[k] for k in SEASON_KEYS})
    record["season"] = dict(season)
    board["record"] = record
    board_path.write_text(json.dumps(board, indent=1, ensure_ascii=False, allow_nan=False), encoding="utf-8")


def load_captures(lab: Path) -> None:
    """Point CAPTURES at the lab's line-capture store, names resolved by the
    board builder's own resolver; a missing store or resolver leaves the
    board's prices as the only ones."""
    global CAPTURES
    import importlib.util

    here = Path(__file__).resolve().parent
    def module(name):
        spec = importlib.util.spec_from_file_location(f"{name}_for_settle", here / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    store = lab / "data" / "processed" / "cbb_line_movement.csv"
    if not store.is_file():
        print("no line-capture store: a side the board did not price stays unpriced")
        return
    try:
        resolve = module("build_board_json").load_names(lab, datetime.now(timezone.utc).date())
    except Exception as exc:
        print(f"team names unavailable ({type(exc).__name__}); captures matched by name as spelled")
        resolve = None
    CAPTURES = module("capture_prices").CapturePrices.load(store, resolve)
    print("line captures read" if CAPTURES is not None else "line-capture store unreadable")


#: The zone a slate day is named in: the plain Eastern calendar date
#: (CLAUDE.md, "The slate day is the plain Eastern calendar date"), the same
#: zone `build_site_pages.py` names the Record and Tracker pages' day in.
SLATE_TZ = ZoneInfo("America/New_York")


def slate_yesterday(now: datetime | None = None) -> date:
    """Yesterday's slate day, in the zone slate days are named in.

    Until 2026-11-16 this was the UTC date less one. From 00:00 to 05:00 UTC
    -- 7 PM to midnight Eastern, the middle of every evening slate -- that is
    TONIGHT's Eastern date, so each evening publish settled the slate still
    being played: the board's lean record counted tonight's early finals
    while the Tracker, which names its day in Eastern time, did not
    (132-156 against 132-154 on the night of 2026-11-15).
    """
    now = now or datetime.now(timezone.utc)
    return (now.astimezone(SLATE_TZ) - timedelta(days=1)).date()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", default="dist/data")
    ap.add_argument("--sport", required=True, choices=list(ESPN))
    ap.add_argument("--date", default="")
    ap.add_argument("--lab", default="", help="the lab checkout: its cbb_line_movement.csv prices a side the board did not")
    ap.add_argument("--fallbacks", action="store_true",
                    help="ask every fallback source for a game the scoreboard did not settle (the publish passes it)")
    args = ap.parse_args(argv)
    data = Path(args.data)
    global FALLBACKS_ON, LAB
    FALLBACKS_ON = bool(args.fallbacks)
    if args.lab:
        LAB = Path(args.lab)
        load_captures(Path(args.lab))
    day = date.fromisoformat(args.date) if args.date else slate_yesterday()
    hist = data / "history"
    frozen = frozen_board(hist, day)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    base = {"generatedAt": now, "resultsDate": day.isoformat(), "teams": {}, "games": []}
    latest: dict | None = None
    waiting = False
    if not frozen:
        base.update(season="", notice=f"No board was published for {day.isoformat()}, so there is nothing to settle.", summary={})
        results = base
        print("nothing to settle")
    else:
        board = json.loads(frozen.read_text(encoding="utf-8"))
        try:
            latest, waiting = settle_day(args.sport, day, board)
        except FETCH_ERRORS as exc:
            # Yesterday's settlement is not today's board. This step runs after the
            # board is built, and an unhandled raise here took the whole publish
            # down with it -- the 403 above did exactly that on 2026-09-23, so the
            # site served nothing rather than serving a board with one section
            # unavailable.
            #
            # The failure is written into results.json instead of swallowed,
            # because a settlement that quietly stops is indistinguishable from a
            # day with no games, and this page's whole claim is that the record is
            # settled from what was published. The season counts the day in
            # `missingNights` and the next build tries it again.
            base.update(
                season=board.get("season", ""),
                notice=f"Yesterday's results could not be settled: the scoreboard feed answered {type(exc).__name__} ({exc}). The board above is unaffected; settlement is retried on the next build.",
                summary={},
            )
            results = base
            print(f"settlement skipped: {type(exc).__name__}: {exc}")
        else:
            results = {**base, **latest}
            print(f"settled {len(results['games'])} of {len(board.get('games', []))} games for {day}. No bet was placed.")
            fallback = sorted({g["finalSource"] for g in results["games"] if g.get("finalSource")})
            if fallback:
                print("finals from fallback sources: " + ", ".join(
                    f"{name} {sum(1 for g in results['games'] if g.get('finalSource') == name)}" for name in fallback))
            for g in results.get("unsettled") or []:
                # A warning on the run, so a game no source could settle is
                # seen rather than silently absent; the next run retries it.
                print(f"::warning::{day}: {g['away']} at {g['home']} (event {g['id']}) has no final from any source yet.")
    try:
        season_so_far = season_record(args.sport, day, hist, latest, waiting)
    except Exception as exc:  # noqa: BLE001 - the season line must never take the day's results or the deploy down
        print(f"the season record could not be summed: {type(exc).__name__}: {exc}")
    else:
        write_season(data, results, season_so_far)
    (data / "results.json").write_text(json.dumps(results, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
