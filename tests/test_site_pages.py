"""The site pages beside the board: Game, Season, Record (which holds All results), Methods.

What this file holds:

* The board carries, per priced game, the card's steps (`factors`) ending at
  the published win chance, both teams' ratings, tiers and home court; a game
  the model refused carries none of them and never a pass.
* The card's recorded selections publish as `bet`; a frozen opinion the card
  did not select publishes as `pass` with no units.
* `season.json` and `ratings.json` are built from the fit the board priced on,
  and project the games still to play.
* `record.json` and `tracker.json` are built from frozen boards and their
  finals, with the shapes the pages read, and the JSON refuses NaN.
* Every new page loads the shared runtime and libraries, is a CBB page, and
  names no reference site; nor does any feed, builder or sample.
* Publish Board builds the feeds and lists the pages in `site.json`, which is
  how the shared tab strip learns they exist.

Everything runs on the fixture lab with the connectivity refusal lifted,
because 800 team-game rows cannot connect the games graph; nothing asks the
network or a credential.
"""

from __future__ import annotations

import importlib.util
import json
import math
import re
import shutil
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import pytest

from cbb_betting_lab.models import card_factors as CF
import yaml

from cbb_betting_lab.models import ratings as R

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WEB = PROJECT_ROOT / "web"
REAL_DATA = PROJECT_ROOT / "tests" / "fixtures" / "real_data"
PAGES = ("Game.dc.html", "Season.dc.html", "Record.dc.html", "Methods.dc.html")
#: Since 2026-11-03 Tracker.dc.html only forwards to Record.dc.html, which
#: holds every graded pick (tests/test_one_record_page_and_smooth_tabs.py).
FEEDS = ("record.json", "tracker.json", "tracker_empty.json", "season.json", "ratings.json")
#: Reference sites the pages must never name; the lab's docs name the source.
REFERENCE_SITES = ("kenpom", "barttorvik", "torvik", "haslametrics", "evanmiya", "sagarin", "teamrankings")
DAY = date(2026, 2, 21)


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def lab(tmp_path_factory):
    root = tmp_path_factory.mktemp("lab")
    (root / "data" / "raw" / "cbb" / "schedules").mkdir(parents=True)
    (root / "data" / "processed").mkdir(parents=True)
    for p in REAL_DATA.glob("mbb_schedule_*.parquet"):
        shutil.copy(p, root / "data" / "raw" / "cbb" / "schedules" / p.name)
    for name in ("cbb_team_games.csv", "cbb_player_games.csv", "cbb_game_segments.csv"):
        shutil.copy(REAL_DATA / name, root / "data" / "processed" / name)
    return root


def _slate() -> list[dict]:
    """Games on DAY whose two teams the 800-row fixture knows best."""
    schedule = pd.read_parquet(REAL_DATA / "mbb_schedule_2026.parquet")
    schedule["d"] = pd.to_datetime(schedule["game_date"], errors="coerce", utc=True).dt.date
    logs = pd.read_csv(REAL_DATA / "cbb_team_games.csv")
    counts = logs[logs["slate_date"] < DAY.isoformat()].groupby("team_id").size()
    day = schedule[schedule["d"] == DAY].copy()
    day["hn"] = day["home_id"].astype(int).map(counts).fillna(0)
    day["an"] = day["away_id"].astype(int).map(counts).fillna(0)
    day = day[(day["hn"] >= 3) & (day["an"] >= 2)].head(5)
    assert len(day) >= 3, "the fixture lost the games this test prices"
    out = []
    for r in day.to_dict("records"):
        out.append({
            "id": str(r["id"]), "tip": str(r.get("date") or ""), "venue": "", "city": "", "tv": "",
            "neutral": bool(r["neutral_site"]), "state": "pre",
            "home": {"name": r["home_display_name"], "abbr": r["home_abbreviation"], "record": "0–0", "color": ""},
            "away": {"name": r["away_display_name"], "abbr": r["away_abbreviation"], "record": "0–0", "color": ""},
        })
    return out


@pytest.fixture(scope="module")
def built(lab):
    """The board, the builder module and the fit, priced once for the module."""
    before = R.MAX_EFFECTIVE_RESISTANCE
    prior_before = R.PRICE_UNIDENTIFIED_ON_PRIOR
    R.MAX_EFFECTIVE_RESISTANCE = 1e9  # the fixture cannot connect the graph; the refusal is tested elsewhere
    # Keep a team with no game refused, so the page's refused-game path is
    # still exercised; pricing such a pair on the prior (decision 70) is
    # tested in `tests/test_fit_ratings.py`.
    R.PRICE_UNIDENTIFIED_ON_PRIOR = False
    try:
        builder = _load(WEB / "build_board_json.py", "test_site_pages_builder")
        slate = _slate()
        builder.slate_for = lambda d: slate
        board = builder.build(lab, DAY)
    finally:
        R.MAX_EFFECTIVE_RESISTANCE = before
        R.PRICE_UNIDENTIFIED_ON_PRIOR = prior_before
    return builder, board, dict(builder._SIDE)


def test_a_priced_game_carries_its_steps_ending_at_the_published_chance(built):
    _, board, _ = built
    priced = [g for g in board["games"] if g.get("factors")]
    assert priced, "the fixture priced nothing, so there is nothing to show"
    for g in priced:
        keys = [f["key"] for f in g["factors"]]
        # Decision 130: the declared-on candidates follow the six, in order.
        assert keys == ["strength", "home_court", "form", "rest", "lineup", "second_opinion"] + [
            # Decision 132: a paid layer's move is folded into the step before
            # it and is never a step of its own on the public board.
            k for k, _ in CF.CANDIDATE_LAYERS if k in CF.DECLARED_ON and k not in CF.PAID_LAYERS
        ]
        assert g["factors"][-1]["homeWin"] == pytest.approx(g["home"]["winProb"], abs=5e-4)
        assert g["factors"][0]["delta"] == pytest.approx(g["factors"][0]["homeWin"] - 0.5, abs=1e-6)
        for f in g["factors"]:
            assert all(math.isfinite(f[k]) for k in ("homeWin", "delta", "homePts", "awayPts", "possessions"))
        for side in ("home", "away"):
            s = g["ratings"][side]
            assert set(s) >= {"offence", "defence", "net", "tempo", "tier", "form", "restDays", "restBucket", "missing", "lineupFactor", "secondOpinion"}
            assert s["net"] == pytest.approx(s["offence"] - s["defence"], abs=0.02)
        assert set(g["tiers"]) == {"home", "away"}
        assert set(g["homeCourt"]) == {"tierMargin", "departure", "appliedBy"}


def test_a_refused_game_carries_no_steps_and_is_not_a_pass(built):
    _, board, _ = built
    refused = [g for g in board["games"] if g["home"].get("winProb") is None]
    assert refused, "the fixture refused nothing; pick a thinner slate"
    for g in refused:
        assert g.get("factors") is None and g.get("ratings") is None
        assert g.get("pick") is None, "a game with no opinion is never a pass"


def test_the_cards_selection_is_a_bet_and_a_frozen_opinion_is_a_pass(built):
    builder, _, _ = built
    frozen = [
        {"market": "spread", "selection": "home", "line": -3.5, "american_odds": -110, "book": "b", "model_probability": 0.55, "edge": 0.02, "home_team": "ND", "away_team": "NOVA"},
        {"market": "total_points", "selection": "over", "line": 140.5, "american_odds": -105, "book": "b", "model_probability": 0.56, "edge": 0.04, "home_team": "ND", "away_team": "NOVA"},
    ]
    chosen = [{**frozen[0], "tier": "high_major"}]
    bet = builder.pick_from_frozen(frozen, "ND", "NOVA", chosen)
    assert bet["kind"] == "bet" and bet["units"] == 1.0 and bet["market"].lower() == "spread"
    opinion = builder.pick_from_frozen(frozen, "ND", "NOVA", [])
    assert opinion["kind"] == "pass" and opinion["units"] is None
    assert opinion["market"].lower().startswith("total"), "the pass is the frozen opinion with the most edge"


def test_the_card_state_records_its_selections():
    source = (PROJECT_ROOT / "scripts" / "run_gameday_card.py").read_text(encoding="utf-8")
    assert '"selections": [dict(row) for row in run.selections]' in source


def test_season_and_ratings_pages_are_built_from_the_fit(built, lab, tmp_path):
    _, board, fit = built
    assert fit, "the builder kept no fit for the pages"
    site_pages = _load(WEB / "site_pages.py", "test_site_pages_feeds")
    before = R.MAX_EFFECTIVE_RESISTANCE
    R.MAX_EFFECTIVE_RESISTANCE = 1e9
    try:
        written = site_pages.write_model_pages(lab, tmp_path, DAY, fit, board)
    finally:
        R.MAX_EFFECTIVE_RESISTANCE = before
    assert written == ["ratings.json", "season.json"]
    ratings = json.loads((tmp_path / "ratings.json").read_text(encoding="utf-8"))
    assert ratings["rated"] == len(ratings["teams"]) > 100
    assert [t["rank"] for t in ratings["teams"]] == list(range(1, len(ratings["teams"]) + 1))
    assert ratings["teams"][0]["net"] >= ratings["teams"][-1]["net"]
    assert any(t.get("tonight") for t in ratings["teams"]), "tonight's teams are flagged"
    assert set(ratings["league"]) == {"efficiency", "tempo", "marginSd"} and ratings["league"]["marginSd"] > 0
    season = json.loads((tmp_path / "season.json").read_text(encoding="utf-8"))
    assert season["phase"] == "regular" and season["played"] > 0
    assert season["remaining"] > 0 and 0 < season["projected"] <= season["remaining"]
    assert season["conferences"], "conferences are grouped"
    team = season["conferences"][0]["teams"][0]
    assert set(team) >= {"abbr", "name", "tier", "net", "record", "confRecord", "projConf", "projOverall", "remaining", "confRemaining", "projRank"}
    assert team["projRank"] == 1
    for c in season["conferences"]:
        for t in c["teams"]:
            assert t["projOverall"]["w"] + 1e-6 >= t["record"]["w"], "projected wins include the wins already banked"
            assert t["projOverall"]["w"] + t["projOverall"]["l"] <= t["record"]["w"] + t["record"]["l"] + t["remaining"] + 1e-6, "a game the model could not price adds nothing"


def _frozen_board(day: date, teams: dict) -> dict:
    games = [
        {"id": "9001", "tip": f"{day.isoformat()}T23:00:00Z", "neutral": False, "home": {"abbr": "ND", "winProb": 0.64, "projPts": 74.8}, "away": {"abbr": "NOVA", "winProb": 0.36, "projPts": 70.4},
         "moneyline": {"open": {"home": -150, "away": 130}, "current": {"home": -160, "away": 140}, "fair": {"home": -178, "away": 142}},
         "spread": {"open": -3.5, "current": -4.0, "proj": -4.4, "homePrice": -110, "coverProb": 0.53}, "total": {"open": 144.5, "current": 145.0, "proj": 145.2, "overPrice": -110, "overProb": 0.51},
         "tiers": {"home": "high_major", "away": "high_major"},
         "pick": {"kind": "bet", "market": "Moneyline", "label": "Notre Dame ML", "price": -160, "book": "DraftKings", "tier": "high_major", "units": 1.0, "edgePct": 4.1, "side": "home", "line": None}},
        {"id": "9002", "tip": f"{day.isoformat()}T23:30:00Z", "neutral": True, "home": {"abbr": "KU", "winProb": 0.41, "projPts": 70.0}, "away": {"abbr": "DUKE", "winProb": 0.59, "projPts": 73.0},
         "moneyline": {"open": {"home": 120, "away": -140}, "current": {"home": 125, "away": -145}, "fair": {"home": 144, "away": -144}},
         "spread": {"open": 3.0, "current": 3.5, "proj": 3.0, "homePrice": -110, "coverProb": 0.52}, "total": {"open": 142.5, "current": 143.0, "proj": 143.0, "overPrice": -110, "overProb": 0.5},
         "tiers": {"home": "high_major", "away": "mid_major"},
         "pick": {"kind": "pass", "market": "Spread", "label": "Kansas +3.5", "price": -110, "book": "FanDuel", "tier": "high_major", "units": None, "edgePct": 0.4, "side": "home", "line": 3.5}},
    ]
    return {"generatedAt": f"{day.isoformat()}T14:05:00Z", "slateDate": day.isoformat(), "cardSlot": "morning", "teams": teams, "games": games, "lineHistory": {}}


def test_record_and_tracker_pages_are_built_from_frozen_boards_and_finals(tmp_path):
    site_pages = _load(WEB / "site_pages.py", "test_site_pages_record")
    teams = {"ND": {"name": "Notre Dame", "short": "Notre Dame"}, "NOVA": {"name": "Villanova", "short": "Villanova"}, "KU": {"name": "Kansas", "short": "Kansas"}, "DUKE": {"name": "Duke", "short": "Duke"}}
    day = date(2026, 11, 14)
    hist = tmp_path / "history"
    (hist / "finals").mkdir(parents=True)
    (hist / f"{day.isoformat()}_morning.json").write_text(json.dumps(_frozen_board(day, teams)), encoding="utf-8")
    (hist / "finals" / f"{day.isoformat()}.json").write_text(json.dumps({"9001": {"home": 78, "away": 70, "finish": "REG"}, "9002": {"home": 66, "away": 71, "finish": "OT"}}), encoding="utf-8")
    summary = site_pages.write_record_pages(tmp_path, day + timedelta(days=1), fetch=False)
    assert summary == {"games": 2, "nights": 1, "bets": 1, "opinions": 1}
    record = json.loads((tmp_path / "record.json").read_text(encoding="utf-8"))
    assert record["games"] == 2 and record["through"] == day.isoformat()
    assert sum(b["games"] for b in record["buckets"]) == 2
    assert set(record["byTier"]) == {"High major"}, "a game is filed under the higher tier, by its label"
    assert record["brier"]["games"] == 2 and 0 < record["brier"]["model"] < 0.25
    assert record["markets"]["spread"]["games"] == 2 and record["markets"]["total"]["games"] == 2
    assert record["movement"] == {"toward": 1, "against": 0, "flat": 0, "picks": 1}, "ND shortened from -150 to -160: toward the pick"
    tracker = json.loads((tmp_path / "tracker.json").read_text(encoding="utf-8"))
    # 1u, or to win 1u on a minus price (2026-11-21): -160 risks 1.6u to win 1u,
    # whatever the frozen board recorded.
    assert tracker["overall"] == {"w": 1, "l": 0, "p": 0, "bets": 1, "staked": 1.6, "units": 1.0, "returnPct": 62.5}
    assert tracker["stake"] == 1.0 and tracker["teamPickDefaultUnits"] == 1.0
    assert tracker["opinions"]["overall"]["bets"] == 1 and tracker["opinions"]["overall"]["staked"] == 0.0
    kinds = {r["kind"]: r for r in tracker["rows"]}
    assert kinds["bet"]["result"] == "win" and kinds["bet"]["units"] == 1.0 and kinds["bet"]["staked"] == 1.6 and kinds["bet"]["team"] == "ND"
    assert kinds["pass"]["result"] == "loss" and kinds["pass"]["units"] is None and kinds["pass"]["staked"] == 0.0, "Kansas +3.5 lost by 5"
    assert kinds["bet"]["final"] == "NOVA 70, ND 78"
    assert [m["key"] for m in tracker["byMarket"]] == ["Moneyline"]
    assert tracker["byTier"][0]["key"] == "high_major", "the card's own tier spelling"
    for name in ("record.json", "tracker.json"):
        assert "NaN" not in (tmp_path / name).read_text(encoding="utf-8")


def test_a_bet_kept_at_the_cards_stake_is_restated_at_a_quarter_unit():
    """A frozen board records the card's stake (1u, 2u); the tracker never reads it.
    Each bet is restated from its own price and result at 1u, or to win 1u."""
    site_pages = _load(WEB / "site_pages.py", "test_site_pages_restake")
    game = {"id": "7", "home": {"abbr": "KU"}, "away": {"abbr": "DUKE"},
            "pick": {"kind": "bet", "market": "Moneyline", "label": "Kansas ML", "price": -200, "units": 2.0, "side": "home"}}
    win = {"id": "8", "home": {"abbr": "ND"}, "away": {"abbr": "NOVA"},
           "pick": {"kind": "bet", "market": "Moneyline", "label": "Villanova ML", "price": 150, "units": 1.0, "side": "away"}}

    class Settle:
        @staticmethod
        def grade_pick(sport, pick, g, hf, af, teams=None):
            return "loss" if g["id"] == "7" else "win"

    graded = [{"date": "2026-11-14", "game": game, "home": 60, "away": 70, "teams": {}},
              {"date": "2026-11-14", "game": win, "home": 60, "away": 70, "teams": {}}]
    rows = {r["id"]: r for r in site_pages.tracker_rows(graded, Settle)}
    assert (rows["7"]["staked"], rows["7"]["units"]) == (2.0, -2.0), "to win 1u at -200"
    assert (rows["8"]["staked"], rows["8"]["units"]) == (1.0, 1.5)
    assert site_pages.quarter(-110, "push") == (0.0, 1.1)
    assert site_pages.quarter(None, "win") is None
    # The NHL Due List ladder from +200 on the 1u base (Cooper, 2026-11-20).
    assert site_pages.quarter(250, "win") == (1.5, 0.6)
    assert site_pages.quarter(599, "loss") == (-0.4, 0.4)
    assert site_pages.quarter(2000, "win") == (4.0, 0.2)


def test_the_settled_night_keeps_its_graded_games():
    settle = _load(WEB / "settle_results.py", "test_site_pages_settle")
    night = settle.night_record({"games": [{"id": "1", "home": {"final": 1}, "away": {"final": 0}}], "summary": {"w": 1}})
    assert night["graded"] == [{"id": "1", "home": {"final": 1}, "away": {"final": 0}}] and night["games"] == 1 and night["summary"] == {"w": 1}


@pytest.mark.parametrize("page", PAGES)
def test_each_page_loads_the_shared_runtime_and_is_a_cbb_page(page):
    text = (WEB / page).read_text(encoding="utf-8")
    assert '<script src="./support.js"></script>' in text
    assert 'import("./lib/sports.js")' in text or page == "Methods.dc.html"
    assert 'setAttribute("data-sport","cbb")' in text
    for tab in ("Board.dc.html", "Results.dc.html", "Season.dc.html", "Record.dc.html", "Methods.dc.html"):
        assert tab in text, f"{page} lost the {tab} tab"
    if page != "Game.dc.html":  # Cooper, 2026-11-02: the game page drops this line
        assert "never places bets" in text
    lowered = text.lower()
    assert "puck" not in lowered and "goalie" not in lowered, "hockey vocabulary on a basketball page"


@pytest.mark.parametrize("path", [WEB / p for p in PAGES] + [WEB / "site_pages.py", WEB / "build_site_pages.py", WEB / "build_board_json.py", WEB / "SCHEMA.md"] + [WEB / "data" / "sample" / f for f in FEEDS] + [WEB / "data" / "sample" / "board.json"])
def test_no_page_feed_builder_or_sample_names_a_reference_site(path):
    lowered = path.read_text(encoding="utf-8").lower()
    for site in REFERENCE_SITES:
        assert site not in lowered, f"{path.name} names {site}"


@pytest.mark.parametrize("feed", FEEDS)
def test_the_samples_parse_and_carry_no_nan(feed):
    text = (WEB / "data" / "sample" / feed).read_text(encoding="utf-8")
    assert "NaN" not in text and "Infinity" not in text
    json.loads(text)


def test_the_sample_board_carries_the_game_page_fields():
    board = json.loads((WEB / "data" / "sample" / "board.json").read_text(encoding="utf-8"))
    for g in board["games"]:
        assert g["factors"][-1]["homeWin"] == pytest.approx(g["home"]["winProb"], abs=1e-6)
        assert set(g["ratings"]) == {"home", "away"} and set(g["tiers"]) == {"home", "away"}
        assert "coverProb" in g["spread"] and "overProb" in g["total"]


def test_publish_board_builds_the_feeds_and_lists_the_pages():
    workflow = yaml.safe_load((PROJECT_ROOT / ".github" / "workflows" / "publish-board.yml").read_text(encoding="utf-8"))
    steps = workflow["jobs"]["build"]["steps"] if "build" in workflow["jobs"] else next(iter(workflow["jobs"].values()))["steps"]
    build = next(s for s in steps if s.get("name") == "Build the board")["run"]
    lines = [line.strip() for line in build.splitlines() if line.strip()]
    assert "python web/settle_results.py --data dist/data --sport cbb --lab . --fallbacks" in lines
    assert lines.index("python web/build_site_pages.py --data dist/data") > lines.index("python web/settle_results.py --data dist/data --sport cbb --lab . --fallbacks"), "the record pages read what the settle kept"
    site = next(line for line in lines if line.startswith("printf"))
    payload = json.loads(re.search(r"'(\{.*\})'", site).group(1))
    assert payload == {"sport": "cbb", "pages": ["season", "record", "tracker", "methods", "game"]}


def test_the_schema_names_every_feed():
    schema = (WEB / "SCHEMA.md").read_text(encoding="utf-8")
    for feed in ("record.json", "tracker.json", "season.json", "ratings.json", "board.json"):
        assert feed in schema


# --- The game page is for a reader, not an analyst (2026-10-26, evening) ---
#
# Cooper found the first NHL game pages "way too complicated". The CBB page
# follows the plain format they were redone in: our call in one sentence, the
# three biggest reasons, head to head as "+N% vs average", who is out, the
# odds and the result. No waterfall, no formulas, no uncertainty band.

_GAME_DRIVER = r"""
import { readFileSync } from "node:fs";
const [pagePath, boardPath] = process.argv.slice(2);
const page = readFileSync(pagePath, "utf8");
const board = JSON.parse(readFileSync(boardPath, "utf8"));
const m = /<script type="text\/x-dc"[^>]*>([\s\S]*?)<\/script>/.exec(page);
globalThis.location = { search: "", hostname: "localhost" };
class DCLogic { constructor(props) { this.props = props || {}; } setState(s) { Object.assign(this.state, s); } }
const Component = new Function("DCLogic", `${m[1]}; return Component;`)(DCLogic);
const F = { fmtOdds: (v) => (v > 0 ? `+${v}` : String(v)) };
const render = (game, props) => { const c = new Component(props); c.F = F; c.state.board = board; c.state.isSample = true; c.state.game = game; return c.renderVals(); };
const out = {};
for (const [name, id] of Object.entries(Component.PREVIEW)) out[name] = render(board.games.find((g) => String(g.id) === id), { scenario: "Sample game", game: name, afterGame: false });
out.after = render(board.games[0], { scenario: "Sample game", afterGame: true });
const refused = { ...board.games[0], id: "x", home: { abbr: "ND", record: "2–0" }, away: { abbr: "NOVA", record: "1–1" } };
for (const k of ["factors", "ratings", "pick", "moneyline", "spread", "total", "tiers", "homeCourt"]) delete refused[k];
out.refused = render(refused, { scenario: "Sample game" });
process.stdout.write(JSON.stringify(out));
"""


def _render_game_page(tmp_path: Path) -> dict:
    import subprocess

    node = shutil.which("node")
    assert node, "node is not on PATH; this test renders the game page's own component"
    site = tmp_path / "game-render"
    site.mkdir()
    (site / "package.json").write_text('{"type": "module"}\n', encoding="utf-8")
    (site / "render.mjs").write_text(_GAME_DRIVER, encoding="utf-8")
    result = subprocess.run(
        [node, str(site / "render.mjs"), str(WEB / "Game.dc.html"), str(WEB / "data" / "sample" / "board.json")],
        capture_output=True, text=True, timeout=60, check=False,
    )
    assert result.returncode == 0, f"the game page's component threw:\n{result.stderr}"
    text = result.stdout
    assert "NaN" not in text and "undefined" not in text and "Infinity" not in text
    return json.loads(text)


def test_the_game_page_carries_no_waterfall_and_reads_in_sentences():
    text = (WEB / "Game.dc.html").read_text(encoding="utf-8")
    for gone in ("How the number was built", "waterfall", "barWidth", "How to read this", "Fair price", ">Edge<"):
        assert gone not in text, f"the game page still carries {gone!r}"
    for kept in (">Our call<", ">Why<", ">Head to head<", ">Who is out<", ">The odds<", ">After the game<"):
        assert kept in text, f"the game page lost {kept!r}"


def test_the_game_page_renders_the_sample_games_in_plain_english(tmp_path):
    out = _render_game_page(tmp_path)
    for name, v in out.items():
        if name in ("after", "refused"):
            continue
        assert re.fullmatch(r"(We like .+ to win\. We give them a \d+% chance\.|Close to a coin flip\. We give .+ a slight edge, \d+%\.)", v["headline"]), (name, v["headline"])
        assert v["scoreLine"].startswith("Projected score: ")
        assert 1 <= len(v["why"]) <= 3 and all(w["text"].endswith(".") and w["label"] for w in v["why"]), (name, v["why"])
        assert [r["label"] for r in v["cmp"]] == ["Scoring", "Defence", "Last five games"]
        for r in v["cmp"]:
            for cell in (r["away"], r["home"]):
                assert re.fullmatch(r"Avg|[+−]\d+%", cell), (name, r)
        assert v["cmpNote"] == "Compared with an average Division I team. Plus is better."
        assert v["paceLine"].startswith("Pace: ") and "possessions" in v["paceLine"]
        assert len(v["lineups"]) == 2 and all(k["name"] and k["tag"] for k in v["lineups"])
        assert v["after"]["pending"] is True
        for row in v["markets"]:
            assert row["chance"] != "—" or row["tag"] == "", (name, row)  # a tagged pick always shows its chance
    best, lean, none = out["NOVA @ ND · best bet"], out["SDSU @ ARIZ · lean"], out["MICH @ DUKE · no pick"]
    assert best["pick"]["isBet"] and best["pick"]["sub"].endswith("1 unit")
    assert [r["tag"] for r in best["markets"] if r["tag"]] == ["Best bet"]
    assert lean["pick"]["isLean"] and [r["tag"] for r in lean["markets"] if r["tag"]] == ["Lean"]
    assert none["pick"]["isNone"] and not any(r["tag"] for r in none["markets"])
    after = out["after"]["after"]
    assert after["done"] is True and after["grade"] in ("Win", "Loss", "Push") and after["winnerProb"].endswith("%")
    refused = out["refused"]
    assert refused["unpriced"] and refused["hasWhy"] is False and refused["hasRatings"] is False and refused["priced"] is False
    assert refused["unpricedNote"].startswith("The model had no number")
    assert not refused["pick"]["isNone"], "a refused game is never a pass"


def test_the_board_carries_the_league_averages_the_ratings_are_measured_against(built):
    _builder, board, _fit = built
    assert board["league"]["efficiency"] > 50 and board["league"]["tempo"] > 40


def test_the_sample_board_matches_the_builders_pick_shape():
    board = json.loads((WEB / "data" / "sample" / "board.json").read_text(encoding="utf-8"))
    assert board["league"]["efficiency"] > 50
    for g in board["games"]:
        pick = g.get("pick")
        if not pick:
            continue
        assert pick["units"] == (1.0 if pick["kind"] == "bet" else None), (g["home"]["abbr"], pick)
        assert pick["tier"] in ("high_major", "mid_major", "low_major") and 0 < pick["modelProb"] < 1


def test_closing_line_value_is_the_pick_against_the_last_line_before_tip(tmp_path):
    """A spread or total pick against the last line the board recorded before
    tip, from the bettor's side; a moneyline pick is left out, and a point
    after tip is not the close."""
    site_pages = _load(WEB / "site_pages.py", "test_site_pages_clv")
    teams = {"ND": {"name": "Notre Dame", "short": "Notre Dame"}, "NOVA": {"name": "Villanova", "short": "Villanova"}, "KU": {"name": "Kansas", "short": "Kansas"}, "DUKE": {"name": "Duke", "short": "Duke"}}
    day = date(2026, 11, 14)
    hist = tmp_path / "history"
    (hist / "finals").mkdir(parents=True)
    (hist / "lines").mkdir(parents=True)
    (hist / f"{day.isoformat()}_morning.json").write_text(json.dumps(_frozen_board(day, teams)), encoding="utf-8")
    (hist / "finals" / f"{day.isoformat()}.json").write_text(json.dumps({"9001": {"home": 78, "away": 70, "finish": "REG"}, "9002": {"home": 66, "away": 71, "finish": "OT"}}), encoding="utf-8")
    # Kansas +3.5 was taken; the home line closed at +2.0 before tip and
    # moved to +6.0 after it, which is not the close.
    (hist / "lines" / f"{day.isoformat()}.json").write_text(json.dumps({
        "9002": {"spread": [{"t": f"{day.isoformat()}T14:05:00Z", "v": 3.5}, {"t": f"{day.isoformat()}T22:00:00Z", "v": 2.0}, {"t": f"{day.isoformat()}T23:45:00Z", "v": 6.0}]},
        "9001": {"spread": [{"t": f"{day.isoformat()}T14:05:00Z", "v": -3.5}, {"t": f"{day.isoformat()}T22:00:00Z", "v": -5.0}]},
    }), encoding="utf-8")
    (tmp_path / "board.json").write_text(json.dumps({"record": {"clvPoints": None, "beatClosePct": None}}), encoding="utf-8")
    site_pages.write_record_pages(tmp_path, day + timedelta(days=1), fetch=False)

    record = json.loads((tmp_path / "record.json").read_text(encoding="utf-8"))
    assert record["clv"]["picks"] == 1, "the Notre Dame moneyline bet carries no closing line"
    assert record["clv"]["meanPoints"] == 1.5 and record["clv"]["beatClosePct"] == 100.0
    assert record["clv"]["bets"]["picks"] == 0
    rows = {r["kind"]: r for r in json.loads((tmp_path / "tracker.json").read_text(encoding="utf-8"))["rows"]}
    assert rows["pass"]["closeLine"] == 2.0 and rows["pass"]["clvPoints"] == 1.5
    assert rows["bet"]["clvPoints"] is None
    board = json.loads((tmp_path / "board.json").read_text(encoding="utf-8"))
    assert board["record"]["clvPoints"] == 1.5 and board["record"]["beatClosePct"] == 100.0


def test_closing_value_reads_totals_from_the_bettors_side():
    site_pages = _load(WEB / "site_pages.py", "test_site_pages_clv_total")
    lines = {"total": [{"t": "2026-11-14T20:00:00Z", "v": 146.0}]}
    game = {"tip": "2026-11-14T23:00:00Z"}
    assert site_pages.closing_value({"market": "Total", "side": "over", "line": 144.5}, game, lines)["points"] == 1.5
    assert site_pages.closing_value({"market": "Total", "side": "under", "line": 144.5}, game, lines)["points"] == -1.5
    assert site_pages.closing_value({"market": "Spread", "side": "away", "line": 3.0}, game, {"spread": [{"t": "2026-11-14T20:00:00Z", "v": -2.0}]})["points"] == 1.0
    assert site_pages.closing_value({"market": "Moneyline", "side": "home", "line": None}, game, lines) is None


def test_a_game_with_no_posted_line_carries_no_market_for_it(monkeypatch):
    """Cooper, 2026-11-03: the Results tab drew three tabs and no games. A game
    settled with no posted spread was written as `{"spread": {"line": null}}`,
    and the shared Results page formats that line whenever the key exists, so
    it threw before reading site.json. A market goes in only with its line."""
    settle = _load(WEB / "settle_results.py", "test_site_pages_settle_no_line")
    board = {"teams": {}, "games": [
        {"id": "1", "home": {"abbr": "A", "winProb": 0.6, "projPts": 70}, "away": {"abbr": "B", "projPts": 65},
         "spread": {"current": None, "proj": -5.0}, "total": {"current": None, "proj": 135.0}},
        {"id": "2", "home": {"abbr": "C"}, "away": {"abbr": "D"},
         "spread": {"current": -3.5, "proj": -4.0}, "total": {"current": 140.5, "proj": 138.0}},
    ]}
    monkeypatch.setattr(settle, "finals", lambda sport, day: {"1": {"home": 72, "away": 60, "finish": "REG"}, "2": {"home": 70, "away": 68, "finish": "REG"}})
    body, _ = settle.settle_day("cbb", None, board)
    first, second = body["games"]
    assert first["markets"] == {}
    # Decision 119: the graded call rides beside the line it was graded at.
    call = second["markets"]["spread"].pop("call")
    assert call["side"] == "away" and call["line"] == 3.5 and call["result"] == "win"
    assert second["markets"] == {"spread": {"line": -3.5, "proj": -4.0}, "total": {"line": 140.5, "proj": 138.0}}


def test_straight_up_and_totals_carry_their_units(monkeypatch):
    """Cooper, 2026-11-13: profit under straight up and totals, at the
    tracked stake ladder (1u, to win 1u on a minus price). Each call is
    priced at the frozen board's price for the called side; a call the board
    showed no price for is counted in `unpriced`, never given a price."""
    settle = _load(WEB / "settle_results.py", "test_site_pages_su_units")
    board = {"teams": {}, "games": [
        # Home projected to win at -200 and does; under projected at -105 and lands.
        {"id": "1", "home": {"abbr": "A", "winProb": 0.7}, "away": {"abbr": "B"},
         "moneyline": {"current": {"home": -200, "away": 170}},
         "total": {"current": 140.5, "proj": 135.0, "overPrice": -115, "underPrice": -105}},
        # Away projected (+120) and loses; over projected with no over price.
        {"id": "2", "home": {"abbr": "C", "winProb": 0.45}, "away": {"abbr": "D"},
         "moneyline": {"current": {"home": -140, "away": 120}},
         "total": {"current": 140.5, "proj": 150.0, "underPrice": -110}},
    ]}
    monkeypatch.setattr(settle, "finals", lambda sport, day: {"1": {"home": 70, "away": 60, "finish": "REG"}, "2": {"home": 75, "away": 70, "finish": "REG"}})
    body, _ = settle.settle_day("cbb", None, board)
    su, tots = body["summary"]["straightUp"], body["summary"]["totals"]
    assert (su["w"], su["l"]) == (1, 1)
    assert (su["units"], su["staked"]) == (-0.5, 2.0), "flat risk: +0.5u at -200 risking 1u, -1u at +120"
    assert (tots["w"], tots["l"], tots["units"], tots["staked"], tots["unpriced"]) == (2, 0, 1.0, 1.05, 1)


def test_straight_up_risks_the_stake_flat_and_follows_the_ladder_from_plus_200():
    """Cooper, 2026-11-13: "do a flat .25u", and "bring the .15u, .1u, and
    .05u sizing disciplines into play like the NHL"."""
    site_pages = _load(WEB / "site_pages.py", "test_site_pages_flat_risk")
    assert site_pages.flat_risk(-800, "loss") == (-1.0, 1.0)
    assert site_pages.flat_risk(-800, "win") == (0.125, 1.0)
    assert site_pages.flat_risk(150, "win") == (1.5, 1.0)
    assert site_pages.flat_risk(300, "loss") == (-0.6, 0.6)
    assert site_pages.flat_risk(1000, "win") == (4.0, 0.4)
    assert site_pages.flat_risk(2000, "loss") == (-0.2, 0.2)
    assert site_pages.flat_risk(None, "win") is None


def test_against_the_spread_carries_its_units(monkeypatch):
    """Cooper, 2026-11-13: a record for the side of the spread the model
    picks in every game, with units at the tracked stake. The home line is
    `spread.current`; the model takes home when its projected line is below
    it. An away call on a board that carried no away price is unpriced."""
    settle = _load(WEB / "settle_results.py", "test_site_pages_ats_units")
    board = {"teams": {}, "games": [
        # Home -5.5 at -110; model says -9, so home. Home wins by 10: covers.
        {"id": "1", "home": {"abbr": "A"}, "away": {"abbr": "B"},
         "spread": {"current": -5.5, "proj": -9.0, "homePrice": -110, "awayPrice": -110}},
        # Home -5.5; model says -2, so away +5.5 at +100. Home wins by 8: away misses.
        {"id": "2", "home": {"abbr": "C"}, "away": {"abbr": "D"},
         "spread": {"current": -5.5, "proj": -2.0, "homePrice": -120, "awayPrice": 100}},
        # Away call on an older board with only the home price: graded, unpriced.
        {"id": "3", "home": {"abbr": "E"}, "away": {"abbr": "F"},
         "spread": {"current": -3.5, "proj": 1.0, "homePrice": -110}},
    ]}
    monkeypatch.setattr(settle, "finals", lambda sport, day: {
        "1": {"home": 80, "away": 70, "finish": "REG"}, "2": {"home": 78, "away": 70, "finish": "REG"},
        "3": {"home": 60, "away": 70, "finish": "REG"}})
    body, _ = settle.settle_day("cbb", None, board)
    ats = body["summary"]["ats"]
    assert (ats["w"], ats["l"], ats["p"]) == (2, 1, 0)
    assert (ats["units"], ats["staked"], ats["unpriced"]) == (0.0, 2.1, 1), "+1u risking 1.1u, -1u at +100"


def test_a_side_the_board_did_not_price_is_priced_from_the_line_captures(monkeypatch):
    """Cooper, 2026-11-13: "find a spread for both teams in every game".
    An away spread call on a board that carried only the home price takes
    the best captured price for THAT team at its own handicap, from the last
    capture before the board froze; a later capture is never read, and a
    game the provider files the other way round is matched by team."""
    settle = _load(WEB / "settle_results.py", "test_site_pages_captures")
    prices = _load(WEB / "capture_prices.py", "test_site_pages_capture_prices")
    head = ["captured_at", "slate_date", "home_team", "away_team", "market", "segment", "player", "selection", "line", "book", "american_odds"]
    rows = [dict(zip(head, r)) for r in [
        # Provider files E-F the other way round: F is its "home".
        ("2026-11-03T14:00:00+00:00", "2026-11-03", "Fteam", "Eteam", "spread", "game", "", "away", "-3.5", "dk", "-115"),
        ("2026-11-03T14:00:00+00:00", "2026-11-03", "Fteam", "Eteam", "spread", "game", "", "away", "-3.5", "fd", "-108"),
        ("2026-11-03T14:00:00+00:00", "2026-11-03", "Fteam", "Eteam", "spread", "game", "", "home", "3.5", "fd", "-112"),
        # After the board froze: never read.
        ("2026-11-03T20:00:00+00:00", "2026-11-03", "Fteam", "Eteam", "spread", "game", "", "home", "3.5", "fd", "150"),
    ]]
    monkeypatch.setattr(settle, "CAPTURES", prices.CapturePrices(rows))
    board = {"generatedAt": "2026-11-03T15:00:00Z", "teams": {"E": {"name": "Eteam"}, "F": {"name": "Fteam"}}, "games": [
        # Home E -3.5 at -110; model says +1, so F (away on the board) +3.5.
        {"id": "3", "home": {"abbr": "E"}, "away": {"abbr": "F"}, "spread": {"current": -3.5, "proj": 1.0, "homePrice": -110}}]}
    monkeypatch.setattr(settle, "finals", lambda sport, day: {"3": {"home": 60, "away": 70, "finish": "REG"}})
    from datetime import date as _date
    body, _ = settle.settle_day("cbb", _date(2026, 11, 3), board)
    ats = body["summary"]["ats"]
    assert (ats["w"], ats.get("unpriced", 0)) == (1, 0)
    assert (ats["units"], ats["staked"]) == (1.0, 1.12), "F +3.5 at -112 (the provider's home row), risking 1.12u to win 1u; E's -108 is the other side"


def test_a_lean_is_tracked_at_a_quarter_unit_apart_from_the_bets():
    """Leans are tracked at the same 1u as the bets (2026-11-21), tallied
    under `opinions` and never in the bets' `overall`; a pass stakes nothing."""
    site_pages = _load(WEB / "site_pages.py", "test_site_pages_lean_units")
    lean = {"id": "9", "home": {"abbr": "UNLV"}, "away": {"abbr": "NAU"},
            "pick": {"kind": "lean", "market": "Spread", "label": "NAU +20.5", "price": -105, "side": "away"}}
    pas = {"id": "10", "home": {"abbr": "CBU"}, "away": {"abbr": "UNF"},
           "pick": {"kind": "pass", "market": "Moneyline", "label": "UNF ML", "price": 500, "side": "away"}}

    class Settle:
        @staticmethod
        def grade_pick(sport, pick, g, hf, af, teams=None):
            return "loss"

    graded = [{"date": "2026-11-03", "game": g, "home": 89, "away": 77, "teams": {}} for g in (lean, pas)]
    rows = site_pages.tracker_rows(graded, Settle)
    by = {r["id"]: r for r in rows}
    assert (by["9"]["staked"], by["9"]["units"]) == (1.05, -1.05), "risk to win 1u at -105"
    assert (by["10"]["staked"], by["10"]["units"]) == (0.0, None)
    page = site_pages.tracker_page(rows, 1)
    assert page["overall"]["bets"] == 0, "a lean never reaches the best bets"
    kinds = {k["key"]: k for k in page["opinions"]["byKind"]}
    assert kinds["lean"]["units"] == -1.05 and kinds["lean"]["staked"] == 1.05
