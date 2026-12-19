"""LUNA Component 4: Mastery Tracker (Bayesian Knowledge Tracing baseline).

Implements per-skill BKT with parameter estimation and real-time posterior
mastery updates on EdNet-KT1 / ASSISTments-compatible interaction logs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple
import numpy as np


@dataclass
class BKTParams:
    p_init: float = 0.25   # P(L_0)
    p_learn: float = 0.25  # P(T)
    p_slip: float = 0.12   # P(S)
    p_guess: float = 0.20  # P(G)


def predict_correct(p_mastery: float, params: BKTParams) -> float:
    return p_mastery * (1.0 - params.p_slip) + (1.0 - p_mastery) * params.p_guess


def update_mastery(p_mastery: float, correct: int, params: BKTParams) -> float:
    if correct:
        num = p_mastery * (1.0 - params.p_slip)
        den = num + (1.0 - p_mastery) * params.p_guess
    else:
        num = p_mastery * params.p_slip
        den = num + (1.0 - p_mastery) * (1.0 - params.p_guess)
    p_given_obs = num / max(den, 1e-12)
    return p_given_obs + (1.0 - p_given_obs) * params.p_learn


def _sequence_log_likelihood(sequences: List[List[int]], params: BKTParams) -> float:
    ll = 0.0
    for seq in sequences:
        p = params.p_init
        for y in seq:
            pc = float(np.clip(predict_correct(p, params), 1e-6, 1.0 - 1e-6))
            ll += np.log(pc) if y == 1 else np.log(1.0 - pc)
            p = update_mastery(p, y, params)
    return float(ll)


def compute_roc_auc(y_true: np.ndarray, y_score: np.ndarray) -> float:
    """Rank-based ROC-AUC without external sklearn dependency."""
    pos = y_true == 1
    neg = y_true == 0
    n_pos = int(np.sum(pos))
    n_neg = int(np.sum(neg))
    if n_pos == 0 or n_neg == 0:
        return 0.5
    order = np.argsort(y_score)
    ranks = np.empty_like(order, dtype=float)
    sorted_scores = y_score[order]

    i = 0
    while i < len(order):
        j = i + 1

        while j < len(order) and sorted_scores[j] == sorted_scores[i]:
            j += 1

        ranks[order[i:j]] = (i + 1 + j) / 2.0
        i = j
    sum_pos_ranks = float(np.sum(ranks[pos]))
    return (sum_pos_ranks - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)


class BKTMasteryTracker:
    """Fits per-skill BKT parameters and tracks student mastery trajectories."""

    def __init__(self) -> None:
        self.skill_params: Dict[str, BKTParams] = {}

    def fit(self, interactions: Iterable[dict]) -> "BKTMasteryTracker":
        grouped: Dict[str, Dict[str, List[int]]] = {}
        for row in interactions:
            skill = row["skill_id"]
            user = row["user_id"]
            grouped.setdefault(skill, {}).setdefault(user, []).append(int(row["correct"]))

        grid_init = (0.15, 0.30, 0.50, 0.65)
        grid_learn = (0.10, 0.25, 0.35, 0.45)
        grid_slip = (0.08, 0.14, 0.20)
        grid_guess = (0.15, 0.22, 0.25)

        for skill, user_seqs in grouped.items():
            seqs = list(user_seqs.values())
            best_ll = -float("inf")
            best_params = BKTParams()
            for pi in grid_init:
                for pl in grid_learn:
                    for ps in grid_slip:
                        for pg in grid_guess:
                            cand = BKTParams(pi, pl, ps, pg)
                            ll = _sequence_log_likelihood(seqs, cand)
                            if ll > best_ll:
                                best_ll = ll
                                best_params = cand
            self.skill_params[skill] = best_params
        return self

    def evaluate(self, interactions: Iterable[dict]) -> Tuple[dict, Dict[str, float]]:
        user_skill_state: Dict[Tuple[str, str], float] = {}
        y_true: List[int] = []
        y_pred: List[float] = []

        for row in interactions:
            key = (row["user_id"], row["skill_id"])
            params = self.skill_params.get(row["skill_id"], BKTParams())
            p_m = user_skill_state.get(key, params.p_init)
            p_c = predict_correct(p_m, params)
            y = int(row["correct"])
            y_true.append(y)
            y_pred.append(p_c)
            user_skill_state[key] = update_mastery(p_m, y, params)

        yt = np.asarray(y_true, dtype=int)
        yp = np.asarray(y_pred, dtype=float)
        metrics = {
            "num_interactions": int(len(yt)),
            "roc_auc": round(compute_roc_auc(yt, yp), 4),
            "accuracy": round(float(np.mean((yp >= 0.5) == yt)), 4),
            "brier_score": round(float(np.mean((yp - yt) ** 2)), 4),
            "rmse": round(float(np.sqrt(np.mean((yp - yt) ** 2))), 4),
        }

        skill_final_mastery: Dict[str, List[float]] = {}
        for (_, skill), val in user_skill_state.items():
            skill_final_mastery.setdefault(skill, []).append(val)
        avg_mastery = {
            skill: round(float(np.mean(vals)), 4)
            for skill, vals in sorted(skill_final_mastery.items())
        }
        return metrics, avg_mastery
