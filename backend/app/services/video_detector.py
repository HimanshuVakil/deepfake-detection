import cv2
import numpy as np
import torch
import timm
from typing import List
import os

from app.config import settings
from app.services.image_detector import ImageDetector, _risk_level


class VideoDetector:
    """
    Frame-by-frame video deepfake detector with temporal consistency analysis.
    Improvements over naive per-frame averaging:
      - Temporal consistency score (frame-to-frame difference)
      - Weighted aggregation (outlier frames penalised)
      - Uses median + max blend instead of pure mean (more robust)
    """

    def __init__(self):
        self.device = torch.device(
            "cuda" if torch.cuda.is_available() and settings.USE_GPU else "cpu"
        )
        self.image_detector = ImageDetector()
        self.sampling_rate  = settings.VIDEO_SAMPLING_RATE

    # ── frame extraction ─────────────────────────────────────────

    def _extract_frames(self, video_path: str) -> List[np.ndarray]:
        frames = []
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS)
        interval = max(1, int(fps * self.sampling_rate))
        read_count = 0

        while True:
            ret, frame = cap.read()
            if not ret:
                break
            if read_count % interval == 0:
                frames.append(frame)
                if len(frames) >= 300:
                    break
            read_count += 1

        cap.release()
        if not frames:
            raise ValueError("No frames extracted from video")
        print(f"Extracted {len(frames)} frames from video")
        return frames

    def _save_temp_frame(self, frame: np.ndarray, idx: int) -> str:
        path = os.path.join(settings.UPLOAD_DIR, f"_tmp_frame_{idx}.jpg")
        cv2.imwrite(path, frame)
        return path

    # ── temporal consistency ─────────────────────────────────────

    def _temporal_consistency(self, frames: List[np.ndarray]) -> float:
        """
        Measure frame-to-frame pixel difference.  Deepfake videos often show
        unnatural discontinuities at face-swap boundaries.
        Returns score in [0, 1]: higher = more temporally inconsistent.
        """
        if len(frames) < 2:
            return 0.5
        diffs = []
        for a, b in zip(frames[:-1], frames[1:]):
            a_s = cv2.resize(a, (64, 64)).astype(np.float32) / 255.0
            b_s = cv2.resize(b, (64, 64)).astype(np.float32) / 255.0
            diffs.append(float(np.mean(np.abs(a_s - b_s))))

        diffs = np.array(diffs)
        mean_diff = diffs.mean()
        std_diff  = diffs.std()

        # High std relative to mean → abrupt jumps (splicing / swap boundary)
        spike_cv = float(std_diff / (mean_diff + 1e-8))
        return float(np.clip(spike_cv / 3.0, 0.0, 1.0))

    # ── detection ────────────────────────────────────────────────

    def detect(self, video_path: str) -> dict:
        try:
            frames = self._extract_frames(video_path)
        except Exception as e:
            return {"is_deepfake": False, "confidence": 0.5,
                    "risk_level": "unknown", "error": str(e)}

        # Per-frame scores
        deepfake_scores = []
        frame_results   = []

        for idx, frame in enumerate(frames):
            path = None
            try:
                path   = self._save_temp_frame(frame, idx)
                result = self.image_detector.detect(path)
                if "error" not in result:
                    score = result["raw_scores"]["ensemble_score"]
                    deepfake_scores.append(score)
                    frame_results.append({
                        "frame_index":  idx,
                        "score":        round(score, 4),
                        "is_deepfake":  result["is_deepfake"],
                    })
            except Exception as e:
                print(f"Frame {idx} error: {e}")
            finally:
                if path and os.path.exists(path):
                    os.remove(path)

        if not deepfake_scores:
            return {"is_deepfake": False, "confidence": 0.5,
                    "risk_level": "unknown", "error": "No frames analysed"}

        scores = np.array(deepfake_scores)

        # Robust aggregation: blend of median and 90th-percentile max
        median_score  = float(np.median(scores))
        p90_score     = float(np.percentile(scores, 90))
        robust_score  = median_score * 0.55 + p90_score * 0.45

        # Temporal consistency penalty
        tc_score = self._temporal_consistency(frames[:len(deepfake_scores)])

        # Final ensemble
        ensemble = float(np.clip(
            robust_score * 0.75 + tc_score * 0.25, 0.0, 1.0
        ))

        suspicious = sum(1 for s in deepfake_scores if s > 0.42)
        susp_pct   = (suspicious / len(deepfake_scores)) * 100.0

        # Deepfake if ensemble > 0.42 OR >25% of frames suspicious
        is_deepfake = ensemble > 0.42 or susp_pct > 25.0
        confidence  = round(0.5 + abs(ensemble - 0.5), 4)

        return {
            "is_deepfake": is_deepfake,
            "confidence":  confidence,
            "risk_level":  _risk_level(ensemble),
            "details": {
                "total_frames_analysed":    len(deepfake_scores),
                "suspicious_frames":        suspicious,
                "suspicious_percentage":    round(susp_pct, 2),
                "ensemble_score":           round(ensemble, 4),
                "median_frame_score":       round(median_score, 4),
                "p90_frame_score":          round(p90_score, 4),
                "temporal_inconsistency":   round(tc_score, 4),
                "min_frame_score":          round(float(scores.min()), 4),
                "max_frame_score":          round(float(scores.max()), 4),
                "std_frame_score":          round(float(scores.std()), 4),
                "suspicious_frame_indices": [
                    r["frame_index"] for r in frame_results if r["is_deepfake"]
                ][:20],
            },
        }
