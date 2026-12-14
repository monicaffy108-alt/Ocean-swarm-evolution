"""SORT (Simple Online and Realtime Tracking) algorithm implementation.

Provides multi-object tracking using Kalman filter state estimation and
Hungarian algorithm (greedy fallback) for data association via IoU.

This is a lightweight, pure-Python implementation suitable for the
Ocean Swarm Evolution vision pipeline. If scipy is available, the
Hungarian algorithm from scipy.optimize.linear_sum_assignment is used;
otherwise a greedy nearest-neighbour matcher is used as a fallback.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Any

import numpy as np


# ---------------------------------------------------------------------------
# IoU utility
# ---------------------------------------------------------------------------

def bbox_iou(box_a: tuple[float, float, float, float],
             box_b: tuple[float, float, float, float]) -> float:
    """Compute IoU of two axis-aligned bounding boxes (x, y, w, h).

    x, y is the center of the box.
    """
    ax, ay, aw, ah = box_a
    bx, by, bw, bh = box_b

    ax0, ax1 = ax - aw / 2, ax + aw / 2
    ay0, ay1 = ay - ah / 2, ay + ah / 2
    bx0, bx1 = bx - bw / 2, bx + bw / 2
    by0, by1 = by - bh / 2, by + bh / 2

    ix0 = max(ax0, bx0)
    iy0 = max(ay0, by0)
    ix1 = min(ax1, bx1)
    iy1 = min(ay1, by1)

    iw = max(0.0, ix1 - ix0)
    ih = max(0.0, iy1 - iy0)
    inter = iw * ih
    if inter <= 0:
        return 0.0

    area_a = aw * ah
    area_b = bw * bh
    union = area_a + area_b - inter
    if union <= 0:
        return 0.0
    return inter / union


# ---------------------------------------------------------------------------
# Greedy Hungarian fallback (no scipy needed)
# ---------------------------------------------------------------------------

def greedy_match(cost_matrix: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Greedy nearest-neighbour matching as a Hungarian algorithm fallback.

    Returns (row_indices, col_indices) of matched pairs.
    Unmatched rows/cols are not returned.
    """
    if cost_matrix.size == 0:
        return np.array([], dtype=int), np.array([], dtype=int)

    n_rows, n_cols = cost_matrix.shape
    used_rows = set()
    used_cols = set()
    row_inds: list[int] = []
    col_inds: list[int] = []

    # Build list of all (cost, r, c) tuples and sort ascending
    entries: list[tuple[float, int, int]] = []
    for r in range(n_rows):
        for c in range(n_cols):
            entries.append((float(cost_matrix[r, c]), r, c))
    entries.sort()

    for cost, r, c in entries:
        if r in used_rows or c in used_cols:
            continue
        if not math.isfinite(cost):
            continue
        used_rows.add(r)
        used_cols.add(c)
        row_inds.append(r)
        col_inds.append(c)

    return np.array(row_inds, dtype=int), np.array(col_inds, dtype=int)


def linear_sum_assignment(cost_matrix: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Solve the assignment problem.

    Uses scipy.optimize.linear_sum_assignment if available, otherwise
    falls back to a greedy nearest-neighbour matcher.
    """
    try:
        from scipy.optimize import linear_sum_assignment as scipy_lsa  # type: ignore
        return scipy_lsa(cost_matrix)
    except ImportError:
        return greedy_match(cost_matrix)


# ---------------------------------------------------------------------------
# KalmanBoxTracker
# ---------------------------------------------------------------------------

@dataclass
class KalmanBoxTracker:
    """Kalman filter tracker for a single bounding-box target.

    State vector: [x, y, dx, dy, w, h]
      - x, y: center position
      - dx, dy: velocity
      - w, h: width and height (assumed constant, no velocity modelled)

    Measurement vector: [x, y, w, h]
    """

    track_id: int
    x: float
    y: float
    w: float
    h: float
    dx: float = 0.0
    dy: float = 0.0
    hits: int = 1
    age: int = 0
    time_since_update: int = 0
    label: str = ""
    confidence: float = 1.0
    created_at: float = field(default_factory=time.monotonic)

    # Process noise
    _std_process_pos: float = 0.01
    _std_process_vel: float = 0.05
    _std_process_size: float = 0.001

    # Measurement noise
    _std_meas_pos: float = 0.02
    _std_meas_size: float = 0.01

    def __post_init__(self) -> None:
        # State covariance matrix (6x6)
        self.P = np.eye(6, dtype=np.float64) * 0.1
        # Process noise covariance (6x6)
        self.Q = np.diag([
            self._std_process_pos ** 2,
            self._std_process_pos ** 2,
            self._std_process_vel ** 2,
            self._std_process_vel ** 2,
            self._std_process_size ** 2,
            self._std_process_size ** 2,
        ]).astype(np.float64)
        # Measurement noise covariance (4x4)
        self.R = np.diag([
            self._std_meas_pos ** 2,
            self._std_meas_pos ** 2,
            self._std_meas_size ** 2,
            self._std_meas_size ** 2,
        ]).astype(np.float64)
        # State transition matrix F (6x6): constant velocity model
        self.F = np.array([
            [1, 0, 1, 0, 0, 0],  # x
            [0, 1, 0, 1, 0, 0],  # y
            [0, 0, 1, 0, 0, 0],  # dx
            [0, 0, 0, 1, 0, 0],  # dy
            [0, 0, 0, 0, 1, 0],  # w
            [0, 0, 0, 0, 0, 1],  # h
        ], dtype=np.float64)
        # Measurement matrix H (4x6)
        self.H = np.array([
            [1, 0, 0, 0, 0, 0],  # measures x
            [0, 1, 0, 0, 0, 0],  # measures y
            [0, 0, 0, 0, 1, 0],  # measures w
            [0, 0, 0, 0, 0, 1],  # measures h
        ], dtype=np.float64)

    def predict(self) -> None:
        """Advance the state estimate by one time step."""
        state = np.array([self.x, self.y, self.dx, self.dy, self.w, self.h], dtype=np.float64)
        state = self.F @ state
        self.P = self.F @ self.P @ self.F.T + self.Q
        self.x = float(state[0])
        self.y = float(state[1])
        self.dx = float(state[2])
        self.dy = float(state[3])
        self.w = float(state[4])
        self.h = float(state[5])
        self.age += 1
        self.time_since_update += 1

    def update(self, detection: Detection) -> None:
        """Correct the state with a new detection."""
        z = np.array([detection.x, detection.y, detection.w, detection.h], dtype=np.float64)
        state = np.array([self.x, self.y, self.dx, self.dy, self.w, self.h], dtype=np.float64)

        y = z - self.H @ state  # innovation
        S = self.H @ self.P @ self.H.T + self.R  # innovation covariance
        K = self.P @ self.H.T @ np.linalg.inv(S)  # Kalman gain

        state = state + K @ y
        self.P = (np.eye(6) - K @ self.H) @ self.P

        self.x = float(state[0])
        self.y = float(state[1])
        self.dx = float(state[2])
        self.dy = float(state[3])
        self.w = float(state[4])
        self.h = float(state[5])

        self.hits += 1
        self.time_since_update = 0
        self.label = detection.label
        self.confidence = detection.confidence

    @property
    def bbox(self) -> tuple[float, float, float, float]:
        """Return (x, y, w, h) bounding box."""
        return (self.x, self.y, self.w, self.h)

    @property
    def velocity(self) -> tuple[float, float]:
        """Return (dx, dy) velocity."""
        return (self.dx, self.dy)


# ---------------------------------------------------------------------------
# Detection dataclass
# ---------------------------------------------------------------------------

@dataclass
class Detection:
    """A single detection from the vision pipeline."""
    x: float
    y: float
    w: float
    h: float
    label: str = ""
    confidence: float = 1.0
    extra: dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# SORTTracker
# ---------------------------------------------------------------------------

class SORTTracker:
    """SORT multi-object tracker.

    Maintains a set of KalmanBoxTrackers, associates new detections
    with existing tracks using IoU + Hungarian algorithm, and handles
    track creation/deletion.

    Parameters
    ----------
    max_age : int
        Maximum number of frames a track can go unmatched before deletion.
    min_hits : int
        Minimum number of consecutive hits before a track is considered
        "confirmed" and returned by get_tracks().
    iou_threshold : float
        Minimum IoU for associating a detection with a track.
    """

    def __init__(
        self,
        max_age: int = 5,
        min_hits: int = 3,
        iou_threshold: float = 0.3,
    ) -> None:
        self.max_age = max_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold
        self._trackers: list[KalmanBoxTracker] = []
        self._next_id = 1
        self._frame_count = 0

    @property
    def track_count(self) -> int:
        """Total number of active trackers (including tentative)."""
        return len(self._trackers)

    def get_tracks(self, confirmed_only: bool = True) -> list[KalmanBoxTracker]:
        """Return current tracks.

        Parameters
        ----------
        confirmed_only : bool
            If True, only return tracks with hits >= min_hits and
            time_since_update <= max_age.
        """
        if confirmed_only:
            return [
                t for t in self._trackers
                if t.hits >= self.min_hits and t.time_since_update <= self.max_age
            ]
        return list(self._trackers)

    def update(self, detections: list[Detection]) -> list[KalmanBoxTracker]:
        """Run one frame of tracking.

        1. Predict all existing tracks forward.
        2. Associate detections with tracks via IoU + Hungarian.
        3. Update matched tracks.
        4. Create new tracks for unmatched detections.
        5. Delete old tracks that have been unmatched too long.

        Returns the list of confirmed tracks after this update.
        """
        self._frame_count += 1

        # 1. Predict existing tracks
        for trk in self._trackers:
            trk.predict()

        if not detections:
            # No detections: just clean up old tracks
            self._trackers = [
                t for t in self._trackers
                if t.time_since_update <= self.max_age
            ]
            return self.get_tracks(confirmed_only=True)

        if not self._trackers:
            # No existing tracks: create new tracks for all detections
            for det in detections:
                self._create_track(det)
            return self.get_tracks(confirmed_only=True)

        # 2. Build IoU cost matrix (higher IoU = lower cost)
        n_trk = len(self._trackers)
        n_det = len(detections)
        cost = np.full((n_trk, n_det), 1e6, dtype=np.float64)

        for i, trk in enumerate(self._trackers):
            for j, det in enumerate(detections):
                iou = bbox_iou(trk.bbox, (det.x, det.y, det.w, det.h))
                if iou >= self.iou_threshold:
                    cost[i, j] = 1.0 - iou  # cost = 1 - IoU

        # 3. Solve assignment
        row_inds, col_inds = linear_sum_assignment(cost)

        matched_trks: set[int] = set()
        matched_dets: set[int] = set()

        for r, c in zip(row_inds, col_inds):
            if cost[r, c] >= 1e6:
                continue  # not actually matched
            # Update the matched tracker
            self._trackers[r].update(detections[c])
            matched_trks.add(r)
            matched_dets.add(c)

        # 4. Create new tracks for unmatched detections
        for j, det in enumerate(detections):
            if j not in matched_dets:
                self._create_track(det)

        # 5. Delete tracks that have been unmatched too long
        self._trackers = [
            t for t in self._trackers
            if t.time_since_update <= self.max_age
        ]

        return self.get_tracks(confirmed_only=True)

    def _create_track(self, detection: Detection) -> KalmanBoxTracker:
        """Create a new tracker from a detection."""
        trk = KalmanBoxTracker(
            track_id=self._next_id,
            x=detection.x,
            y=detection.y,
            w=detection.w,
            h=detection.h,
            label=detection.label,
            confidence=detection.confidence,
        )
        self._next_id += 1
        self._trackers.append(trk)
        return trk

    def reset(self) -> None:
        """Clear all tracks and reset counter."""
        self._trackers.clear()
        self._next_id = 1
        self._frame_count = 0
