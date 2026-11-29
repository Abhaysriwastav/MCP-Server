"""OpenCV face + full-body subject tracker for smart 9:16 vertical framing."""

from __future__ import annotations

import asyncio
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class SubjectFocus:
    """Normalized subject framing target `[0.0, 1.0]` for vertical 9:16 exports."""

    focus_x: float = 0.5
    focus_y: float = 0.45
    span_x: float = 0.0
    span_y: float = 0.0
    far_or_wide: bool = False
    detected_kind: str = "none"


def _load_cascade(cv2: Any, filename: str) -> Any | None:
    path = Path(cv2.data.haarcascades) / filename
    if not path.is_file():
        return None
    det = cv2.CascadeClassifier(str(path))
    return None if det.empty() else det


def _union_box(boxes: list[tuple[int, int, int, int]]) -> tuple[int, int, int, int]:
    x1 = min(b[0] for b in boxes)
    y1 = min(b[1] for b in boxes)
    x2 = max(b[0] + b[2] for b in boxes)
    y2 = max(b[1] + b[3] for b in boxes)
    return x1, y1, max(1, x2 - x1), max(1, y2 - y1)


def estimate_subject_focus_sync(video_path: Path, max_samples: int = 18) -> SubjectFocus:
    """Detect faces (frontal/profile) and person bodies (HOG + full/upper body) for smart framing.

    When a person is far away or spans wider than a tight 9:16 slice, `far_or_wide=True`
    signals the pipeline to keep the full body in frame instead of over-zooming.
    """
    if not video_path.is_file():
        return SubjectFocus()
    try:
        import cv2  # type: ignore[import-not-found]
    except ImportError:
        return SubjectFocus()

    if not hasattr(cv2, "CascadeClassifier") or not hasattr(cv2, "data"):
        return SubjectFocus()

    frontal = _load_cascade(cv2, "haarcascade_frontalface_default.xml")
    profile = _load_cascade(cv2, "haarcascade_profileface.xml")
    upper_body = _load_cascade(cv2, "haarcascade_upperbody.xml")
    full_body = _load_cascade(cv2, "haarcascade_fullbody.xml")

    hog: Any | None = None
    if hasattr(cv2, "HOGDescriptor") and hasattr(cv2, "HOGDescriptor_getDefaultPeopleDetector"):
        try:
            hog = cv2.HOGDescriptor()
            hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
        except Exception:
            hog = None

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return SubjectFocus()

    try:
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        if frame_count <= 0 or width <= 0 or height <= 0:
            return SubjectFocus()

        step = max(1, frame_count // max(1, max_samples))
        xs: list[float] = []
        ys: list[float] = []
        span_xs: list[float] = []
        span_ys: list[float] = []
        kinds: list[str] = []

        for idx in range(0, frame_count, step):
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, frame = cap.read()
            if not ok or frame is None:
                continue

            # Downscale large frames for fast, consistent detection
            scale = min(1.0, 640.0 / float(width))
            work = (
                cv2.resize(frame, (int(width * scale), int(height * scale)))
                if scale < 1.0
                else frame
            )
            wh, ww = work.shape[:2]
            gray = cv2.cvtColor(work, cv2.COLOR_BGR2GRAY)

            face_boxes: list[tuple[int, int, int, int]] = []
            body_boxes: list[tuple[int, int, int, int]] = []

            if frontal is not None:
                for x, y, w, h in frontal.detectMultiScale(
                    gray, scaleFactor=1.12, minNeighbors=4, minSize=(22, 22)
                ):
                    face_boxes.append((int(x), int(y), int(w), int(h)))
            if not face_boxes and profile is not None:
                for x, y, w, h in profile.detectMultiScale(
                    gray, scaleFactor=1.12, minNeighbors=4, minSize=(22, 22)
                ):
                    face_boxes.append((int(x), int(y), int(w), int(h)))

            if hog is not None and ww >= 128 and wh >= 128:
                try:
                    rects, weights = hog.detectMultiScale(
                        work, winStride=(8, 8), padding=(4, 4), scale=1.06
                    )
                    for r_idx, (x, y, w, h) in enumerate(rects):
                        conf = float(weights[r_idx]) if len(weights) > r_idx else 1.0
                        if conf >= 0.45:
                            body_boxes.append((int(x), int(y), int(w), int(h)))
                except Exception:
                    pass

            if not body_boxes and full_body is not None:
                for x, y, w, h in full_body.detectMultiScale(
                    gray, scaleFactor=1.1, minNeighbors=3, minSize=(32, 64)
                ):
                    body_boxes.append((int(x), int(y), int(w), int(h)))
            if not body_boxes and upper_body is not None:
                for x, y, w, h in upper_body.detectMultiScale(
                    gray, scaleFactor=1.1, minNeighbors=3, minSize=(36, 36)
                ):
                    body_boxes.append((int(x), int(y), int(w), int(h)))

            all_boxes = face_boxes + body_boxes
            if not all_boxes:
                continue

            bx, by, bw, bh = _union_box(all_boxes)
            cx = min(1.0, max(0.0, (bx + bw / 2.0) / ww))
            # Bias slightly upward when face is present so headroom is preserved
            cy_raw = (by + bh * (0.42 if face_boxes else 0.50)) / wh
            cy = min(1.0, max(0.0, cy_raw))
            xs.append(cx)
            ys.append(cy)
            span_xs.append(min(1.0, bw / ww))
            span_ys.append(min(1.0, bh / wh))
            kinds.append("face+body" if (face_boxes and body_boxes) else ("face" if face_boxes else "body"))

        if not xs:
            return SubjectFocus()

        med_x = round(float(statistics.median(xs)), 4)
        med_y = round(float(statistics.median(ys)), 4)
        med_sx = round(float(statistics.median(span_xs)), 4)
        med_sy = round(float(statistics.median(span_ys)), 4)

        # Far person (small subject < 32% of frame height) OR wide body/multi-person (> 34% of frame width)
        # exceeds a tight 9:16 slice of 16:9 (~31.6% width), so preserve full body in frame.
        is_far_or_wide = (med_sx > 0.34) or (med_sy < 0.32 and "body" in kinds)
        dominant_kind = max(set(kinds), key=kinds.count)
        return SubjectFocus(
            focus_x=med_x,
            focus_y=med_y,
            span_x=med_sx,
            span_y=med_sy,
            far_or_wide=is_far_or_wide,
            detected_kind=dominant_kind,
        )
    finally:
        cap.release()


async def estimate_subject_focus(video_path: Path, max_samples: int = 18) -> SubjectFocus:
    """Async wrapper for `estimate_subject_focus_sync`."""
    return await asyncio.to_thread(estimate_subject_focus_sync, video_path, max_samples)


def estimate_face_center_x_sync(video_path: Path, max_samples: int = 12) -> float:
    """Return normalized horizontal center [0.0, 1.0] of detected face/body, or 0.5 fallback."""
    return estimate_subject_focus_sync(video_path, max_samples=max_samples).focus_x


async def estimate_face_center_x(video_path: Path, max_samples: int = 12) -> float:
    """Async wrapper for `estimate_face_center_x_sync`."""
    return await asyncio.to_thread(estimate_face_center_x_sync, video_path, max_samples)
