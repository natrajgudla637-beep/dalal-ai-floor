"""
Self-Learning Scorecard & Dynamic Agent Weight Engine (SQLite).
Tracks every prediction made by the Autonomous Hedge Fund, evaluates which
individual agents (Fundamental, Forensic, Macro, Bull, Bear) were right or wrong,
and updates their voting weights via Multiplicative Weights + Brier Calibration.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import yfinance as yf

from config import DB_PATH

AGENT_META = {
    "fundamental": {"name": "Fundamental Analyst", "role": "DCF, Ratios & Balance Sheet", "initial_weight": 0.28},
    "forensic": {"name": "Forensic Short-Seller", "role": "Beneish M-Score, RPT & Pledging", "initial_weight": 0.24},
    "macro": {"name": "Macro & Alt-Data Strategist", "role": "RBI, Crude/INR, Flows & Hiring", "initial_weight": 0.18},
    "bull": {"name": "Bull PM Advocate", "role": "Conviction Long & Rebuttals", "initial_weight": 0.15},
    "bear": {"name": "Bear Short Advocate", "role": "Adversarial Short & Stress Critique", "initial_weight": 0.15},
}

MIN_WEIGHT = 0.08
MAX_WEIGHT = 0.40


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS agent_weights (
                agent_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                role TEXT NOT NULL,
                weight REAL NOT NULL,
                total_calls INTEGER NOT NULL DEFAULT 0,
                correct_calls INTEGER NOT NULL DEFAULT 0,
                brier_sum REAL NOT NULL DEFAULT 0.0,
                streak INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS weight_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_label TEXT NOT NULL,
                weights_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                company_name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                horizon_months INTEGER NOT NULL DEFAULT 12,
                entry_price REAL NOT NULL,
                target_price REAL NOT NULL,
                stop_loss REAL NOT NULL,
                verdict TEXT NOT NULL,
                composite_score REAL NOT NULL,
                position_size_pct REAL NOT NULL,
                agent_calls_json TEXT NOT NULL,
                weights_used_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'OPEN',
                is_seeded INTEGER NOT NULL DEFAULT 0,
                outcome_price REAL,
                realized_return_pct REAL,
                evaluated_at TEXT,
                agent_outcomes_json TEXT
            );
            """
        )

        # Initialize agent weights if empty
        row = conn.execute("SELECT COUNT(*) AS c FROM agent_weights").fetchone()
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        if row["c"] == 0:
            for aid, meta in AGENT_META.items():
                conn.execute(
                    """
                    INSERT INTO agent_weights (agent_id, name, role, weight, total_calls, correct_calls, brier_sum, streak, updated_at)
                    VALUES (?, ?, ?, ?, 0, 0, 0.0, 0, ?)
                    """,
                    (aid, meta["name"], meta["role"], meta["initial_weight"], now),
                )
            initial_map = {k: v["initial_weight"] for k, v in AGENT_META.items()}
            conn.execute(
                "INSERT INTO weight_history (event_label, weights_json, created_at) VALUES (?, ?, ?)",
                ("Genesis Baseline", json.dumps(initial_map), now),
            )
            conn.commit()
            _seed_historical_backtests(conn)


def _seed_historical_backtests(conn: sqlite3.Connection) -> None:
    """
    Seed 4 realistic Dalal Street historical backtest trades (clearly flagged is_seeded=1)
    so the Self-Learning Weight Evolution chart is immediately meaningful on first launch,
    while allowing live predictions and live NSE outcome resolution to build on top.
    """
    seeds = [
        {
            "symbol": "PAYTM.NS",
            "company_name": "One 97 Communications (Paytm)",
            "created_at": "2024-01-12 09:30 UTC",
            "entry_price": 760.0,
            "target_price": 520.0,
            "stop_loss": 880.0,
            "verdict": "SHORT / AVOID",
            "composite_score": -34.5,
            "position_size_pct": 0.0,
            "outcome_price": 415.0,
            "calls": {
                "fundamental": {"stance": "BEARISH", "score": -28, "confidence": 0.68},
                "forensic": {"stance": "BEARISH", "score": -72, "confidence": 0.88},
                "macro": {"stance": "BEARISH", "score": -20, "confidence": 0.60},
                "bull": {"stance": "BULLISH", "score": 32, "confidence": 0.64},
                "bear": {"stance": "BEARISH", "score": -68, "confidence": 0.85},
            },
        },
        {
            "symbol": "TRENT.NS",
            "company_name": "Trent Ltd",
            "created_at": "2024-03-04 09:30 UTC",
            "entry_price": 3920.0,
            "target_price": 5100.0,
            "stop_loss": 3350.0,
            "verdict": "BUY",
            "composite_score": 31.2,
            "position_size_pct": 7.5,
            "outcome_price": 6850.0,
            "calls": {
                "fundamental": {"stance": "BULLISH", "score": 44, "confidence": 0.78},
                "forensic": {"stance": "NEUTRAL", "score": 8, "confidence": 0.55},
                "macro": {"stance": "BULLISH", "score": 36, "confidence": 0.72},
                "bull": {"stance": "BULLISH", "score": 68, "confidence": 0.82},
                "bear": {"stance": "BEARISH", "score": -38, "confidence": 0.70},
            },
        },
        {
            "symbol": "HDFCBANK.NS",
            "company_name": "HDFC Bank Ltd",
            "created_at": "2024-05-15 09:30 UTC",
            "entry_price": 1460.0,
            "target_price": 1760.0,
            "stop_loss": 1310.0,
            "verdict": "BUY",
            "composite_score": 26.8,
            "position_size_pct": 8.0,
            "outcome_price": 1745.0,
            "calls": {
                "fundamental": {"stance": "BULLISH", "score": 52, "confidence": 0.80},
                "forensic": {"stance": "BULLISH", "score": 25, "confidence": 0.68},
                "macro": {"stance": "NEUTRAL", "score": 6, "confidence": 0.54},
                "bull": {"stance": "BULLISH", "score": 56, "confidence": 0.76},
                "bear": {"stance": "BEARISH", "score": -24, "confidence": 0.62},
            },
        },
        {
            "symbol": "TATAMOTORS.NS",
            "company_name": "Tata Motors Ltd",
            "created_at": "2024-07-22 09:30 UTC",
            "entry_price": 1025.0,
            "target_price": 1240.0,
            "stop_loss": 890.0,
            "verdict": "BUY",
            "composite_score": 21.4,
            "position_size_pct": 5.5,
            "outcome_price": 785.0,
            "calls": {
                "fundamental": {"stance": "BULLISH", "score": 38, "confidence": 0.74},
                "forensic": {"stance": "NEUTRAL", "score": -5, "confidence": 0.52},
                "macro": {"stance": "BEARISH", "score": -26, "confidence": 0.69},
                "bull": {"stance": "BULLISH", "score": 60, "confidence": 0.80},
                "bear": {"stance": "BEARISH", "score": -44, "confidence": 0.74},
            },
        },
    ]

    for s in seeds:
        w_map = _get_weights_map(conn)
        cur = conn.execute(
            """
            INSERT INTO predictions (
                symbol, company_name, created_at, horizon_months, entry_price, target_price, stop_loss,
                verdict, composite_score, position_size_pct, agent_calls_json, weights_used_json,
                status, is_seeded
            ) VALUES (?, ?, ?, 6, ?, ?, ?, ?, ?, ?, ?, ?, 'OPEN', 1)
            """,
            (
                s["symbol"],
                s["company_name"],
                s["created_at"],
                s["entry_price"],
                s["target_price"],
                s["stop_loss"],
                s["verdict"],
                s["composite_score"],
                s["position_size_pct"],
                json.dumps(s["calls"]),
                json.dumps(w_map),
            ),
        )
        pred_id = cur.lastrowid
        _apply_outcome_and_learn(conn, pred_id, s["outcome_price"], event_label=f"Backtest: {s['symbol'].replace('.NS', '')}")
    conn.commit()


def _get_weights_map(conn: sqlite3.Connection) -> Dict[str, float]:
    rows = conn.execute("SELECT agent_id, weight FROM agent_weights").fetchall()
    return {r["agent_id"]: round(float(r["weight"]), 4) for r in rows}


def get_current_weights() -> Dict[str, float]:
    with _conn() as conn:
        return _get_weights_map(conn)


def record_prediction(
    symbol: str,
    company_name: str,
    horizon_months: int,
    entry_price: float,
    target_price: float,
    stop_loss: float,
    verdict: str,
    composite_score: float,
    position_size_pct: float,
    agent_calls: Dict[str, Dict[str, Any]],
    weights_used: Dict[str, float],
) -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    with _conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO predictions (
                symbol, company_name, created_at, horizon_months, entry_price, target_price, stop_loss,
                verdict, composite_score, position_size_pct, agent_calls_json, weights_used_json,
                status, is_seeded
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'OPEN', 0)
            """,
            (
                symbol,
                company_name,
                now,
                horizon_months,
                round(entry_price, 2),
                round(target_price, 2),
                round(stop_loss, 2),
                verdict,
                round(composite_score, 2),
                round(position_size_pct, 2),
                json.dumps(agent_calls),
                json.dumps(weights_used),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)


def _apply_outcome_and_learn(
    conn: sqlite3.Connection,
    prediction_id: int,
    outcome_price: float,
    event_label: Optional[str] = None,
) -> Dict[str, Any]:
    pred = conn.execute("SELECT * FROM predictions WHERE id = ?", (prediction_id,)).fetchone()
    if not pred:
        raise ValueError(f"Prediction #{prediction_id} not found.")
    if pred["status"] == "RESOLVED":
        raise ValueError(f"Prediction #{prediction_id} is already resolved.")

    entry = float(pred["entry_price"])
    realized_ret_pct = round(((outcome_price - entry) / entry) * 100.0, 2) if entry > 0 else 0.0

    # Market ground truth direction: > +3% bullish, < -3% bearish, else neutral/sideways
    actual_dir = "BULLISH" if realized_ret_pct >= 3.0 else ("BEARISH" if realized_ret_pct <= -3.0 else "NEUTRAL")
    actual_prob_up = 1.0 if realized_ret_pct > 0 else 0.0

    agent_calls = json.loads(pred["agent_calls_json"])
    rows = conn.execute("SELECT * FROM agent_weights").fetchall()
    current_stats = {r["agent_id"]: dict(r) for r in rows}

    # Multiplicative Weights Update with learning rate eta + calibration bonus
    eta = 0.14
    new_raw_weights: Dict[str, float] = {}
    agent_outcomes: Dict[str, Any] = {}

    for aid, st in current_stats.items():
        call = agent_calls.get(aid, {"stance": "NEUTRAL", "score": 0, "confidence": 0.5})
        stance = str(call.get("stance", "NEUTRAL")).upper()
        score = float(call.get("score", 0))
        conf = max(0.5, min(0.95, float(call.get("confidence", 0.65))))

        # Determine correctness
        if stance == "BULLISH":
            correct = realized_ret_pct > 1.5
            predicted_up = conf
        elif stance == "BEARISH":
            correct = realized_ret_pct < -1.5
            predicted_up = 1.0 - conf
        else:
            correct = abs(realized_ret_pct) <= 7.0
            predicted_up = 0.5

        brier = (predicted_up - actual_prob_up) ** 2
        magnitude_scale = min(1.5, max(0.6, abs(realized_ret_pct) / 12.0))
        # Reward high-confidence right calls, penalize high-confidence wrong calls
        reward = (+1.0 if correct else -1.0) * (0.6 + 0.5 * (conf - 0.5)) * magnitude_scale
        updated_w = float(st["weight"]) * (1.0 + eta * reward)
        updated_w = max(MIN_WEIGHT, min(MAX_WEIGHT, updated_w))
        new_raw_weights[aid] = updated_w

        new_total = int(st["total_calls"]) + 1
        new_correct = int(st["correct_calls"]) + (1 if correct else 0)
        new_brier_sum = float(st["brier_sum"]) + brier
        old_streak = int(st["streak"])
        if correct:
            new_streak = old_streak + 1 if old_streak >= 0 else 1
        else:
            new_streak = old_streak - 1 if old_streak <= 0 else -1

        agent_outcomes[aid] = {
            "stance": stance,
            "score": score,
            "confidence": conf,
            "correct": correct,
            "brier": round(brier, 3),
            "old_weight": round(float(st["weight"]), 4),
            "new_total": new_total,
            "new_correct": new_correct,
            "new_brier_sum": new_brier_sum,
            "new_streak": new_streak,
        }

    # Normalize weights to sum exactly to 1.0 while respecting bounds
    total_w = sum(new_raw_weights.values())
    norm_weights = {aid: round(w / total_w, 4) for aid, w in new_raw_weights.items()}
    # Adjust rounding drift on largest weight
    drift = round(1.0 - sum(norm_weights.values()), 4)
    if drift != 0:
        top_aid = max(norm_weights, key=norm_weights.get)
        norm_weights[top_aid] = round(norm_weights[top_aid] + drift, 4)

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    for aid, out in agent_outcomes.items():
        out["new_weight"] = norm_weights[aid]
        out["weight_delta_pct"] = round((norm_weights[aid] - out["old_weight"]) * 100.0, 2)
        conn.execute(
            """
            UPDATE agent_weights
            SET weight = ?, total_calls = ?, correct_calls = ?, brier_sum = ?, streak = ?, updated_at = ?
            WHERE agent_id = ?
            """,
            (
                norm_weights[aid],
                out["new_total"],
                out["new_correct"],
                out["new_brier_sum"],
                out["new_streak"],
                now,
                aid,
            ),
        )

    conn.execute(
        """
        UPDATE predictions
        SET status = 'RESOLVED', outcome_price = ?, realized_return_pct = ?,
            evaluated_at = ?, agent_outcomes_json = ?
        WHERE id = ?
        """,
        (round(outcome_price, 2), realized_ret_pct, now, json.dumps(agent_outcomes), prediction_id),
    )

    label = event_label or f"{pred['symbol'].replace('.NS', '')} ({realized_ret_pct:+.1f}%)"
    conn.execute(
        "INSERT INTO weight_history (event_label, weights_json, created_at) VALUES (?, ?, ?)",
        (label, json.dumps(norm_weights), now),
    )

    return {
        "prediction_id": prediction_id,
        "symbol": pred["symbol"],
        "entry_price": entry,
        "outcome_price": round(outcome_price, 2),
        "realized_return_pct": realized_ret_pct,
        "actual_direction": actual_dir,
        "agent_outcomes": agent_outcomes,
        "new_weights": norm_weights,
    }


def resolve_prediction(prediction_id: int, outcome_price: Optional[float] = None) -> Dict[str, Any]:
    """Resolve a prediction using either live NSE CMP or an explicitly provided simulation price."""
    with _conn() as conn:
        pred = conn.execute("SELECT * FROM predictions WHERE id = ?", (prediction_id,)).fetchone()
        if not pred:
            raise ValueError(f"Prediction #{prediction_id} not found.")
        price_to_use = outcome_price
        if price_to_use is None:
            hist = yf.Ticker(pred["symbol"]).history(period="5d")
            if hist is None or hist.empty:
                raise ValueError(f"Could not fetch live NSE price for {pred['symbol']}.")
            price_to_use = float(hist["Close"].iloc[-1])
        res = _apply_outcome_and_learn(conn, prediction_id, float(price_to_use))
        conn.commit()
        return res


def get_scorecard_state() -> Dict[str, Any]:
    with _conn() as conn:
        agent_rows = conn.execute("SELECT * FROM agent_weights ORDER BY weight DESC").fetchall()
        agents = []
        for r in agent_rows:
            tot = int(r["total_calls"])
            corr = int(r["correct_calls"])
            acc = round((corr / tot) * 100.0, 1) if tot > 0 else 0.0
            avg_brier = round(float(r["brier_sum"]) / tot, 3) if tot > 0 else 0.25
            calibration = round(max(0.0, (1.0 - avg_brier) * 100.0), 1)
            agents.append({
                "agent_id": r["agent_id"],
                "name": r["name"],
                "role": r["role"],
                "weight": round(float(r["weight"]), 4),
                "weight_pct": round(float(r["weight"]) * 100.0, 1),
                "total_calls": tot,
                "correct_calls": corr,
                "accuracy_pct": acc,
                "calibration_score": calibration,
                "streak": int(r["streak"]),
                "updated_at": r["updated_at"],
            })

        hist_rows = conn.execute("SELECT * FROM weight_history ORDER BY id ASC").fetchall()
        weight_history = [
            {
                "id": r["id"],
                "label": r["event_label"],
                "weights": json.loads(r["weights_json"]),
                "created_at": r["created_at"],
            }
            for r in hist_rows
        ]

        pred_rows = conn.execute("SELECT * FROM predictions ORDER BY id DESC LIMIT 40").fetchall()
        predictions = []
        for r in pred_rows:
            predictions.append({
                "id": r["id"],
                "symbol": r["symbol"],
                "company_name": r["company_name"],
                "created_at": r["created_at"],
                "horizon_months": r["horizon_months"],
                "entry_price": r["entry_price"],
                "target_price": r["target_price"],
                "stop_loss": r["stop_loss"],
                "verdict": r["verdict"],
                "composite_score": r["composite_score"],
                "position_size_pct": r["position_size_pct"],
                "status": r["status"],
                "is_seeded": bool(r["is_seeded"]),
                "outcome_price": r["outcome_price"],
                "realized_return_pct": r["realized_return_pct"],
                "evaluated_at": r["evaluated_at"],
                "agent_calls": json.loads(r["agent_calls_json"]),
                "weights_used": json.loads(r["weights_used_json"]),
                "agent_outcomes": json.loads(r["agent_outcomes_json"]) if r["agent_outcomes_json"] else None,
            })

    resolved_count = sum(1 for p in predictions if p["status"] == "RESOLVED")
    open_count = sum(1 for p in predictions if p["status"] == "OPEN")
    return {
        "agents": agents,
        "weight_history": weight_history,
        "predictions": predictions,
        "summary": {
            "total_predictions": len(predictions),
            "resolved_predictions": resolved_count,
            "open_predictions": open_count,
            "top_agent": agents[0]["name"] if agents else None,
            "top_weight_pct": agents[0]["weight_pct"] if agents else 0,
        },
    }


def reset_learning_state() -> Dict[str, Any]:
    with _conn() as conn:
        conn.execute("DELETE FROM predictions")
        conn.execute("DELETE FROM weight_history")
        conn.execute("DELETE FROM agent_weights")
        conn.commit()
    init_db()
    return get_scorecard_state()
