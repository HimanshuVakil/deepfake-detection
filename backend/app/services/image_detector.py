import cv2
import numpy as np
import torch
import timm
from PIL import Image
import os
import io

from app.config import settings


def _risk_level(score: float) -> str:
    if score >= 0.70:
        return "critical"
    elif score >= 0.50:
        return "high"
    elif score >= 0.28:
        return "medium"
    else:
        return "low"


class ImageDetector:
    """
    Multi-signal deepfake detector:
      1. ELA   – multi-quality Error Level Analysis (spatial variance focus)
      2. Noise – noise-residual inconsistency across image regions (PRNU-inspired)
      3. Color – hue/saturation mismatch between face region and border
      4. Model – EfficientNet-B4 (weight kept minimal: randomly initialised head)
    """

    ELA_QUALITIES = (92, 75)   # two JPEG qualities for multi-round ELA

    def __init__(self):
        self.device = torch.device(
            "cuda" if torch.cuda.is_available() and settings.USE_GPU else "cpu"
        )
        self.model = None
        self._load_model()

    def _load_model(self):
        try:
            print("Loading image detection model: efficientnet_b4")
            self.model = timm.create_model(
                "efficientnet_b4", pretrained=True, num_classes=2
            )
            self.model.to(self.device)
            self.model.eval()
            print(f"Model loaded on {self.device}")
        except Exception as e:
            print(f"Error loading efficientnet_b4: {e}. Falling back to resnet50.")
            self.model = timm.create_model("resnet50", pretrained=True, num_classes=2)
            self.model.to(self.device)
            self.model.eval()

    # ── Signal 1: Multi-quality ELA ──────────────────────────────────────────

    def _ela_score(self, image_path: str) -> float:
        """
        Re-compress at two JPEG qualities and measure the spatial VARIANCE
        of per-patch error values.  Manipulated regions compress differently
        from untouched regions, producing non-uniform ELA error → high CV.
        """
        try:
            original = Image.open(image_path).convert("RGB")
            arr_orig = np.array(original).astype(np.float32)
            round_scores = []

            for quality in self.ELA_QUALITIES:
                buf = io.BytesIO()
                original.save(buf, format="JPEG", quality=quality)
                buf.seek(0)
                recomp = np.array(Image.open(buf).convert("RGB")).astype(np.float32)
                diff = np.abs(arr_orig - recomp)

                patch = 32
                h, w = diff.shape[:2]
                pm = np.array([
                    diff[y:y + patch, x:x + patch].mean()
                    for y in range(0, h - patch, patch)
                    for x in range(0, w - patch, patch)
                ])
                if pm.size == 0:
                    continue

                mean_val = pm.mean() + 1e-8
                cv     = float(np.std(pm) / mean_val)
                spread = float(
                    (np.percentile(pm, 90) - np.percentile(pm, 10)) / mean_val
                )
                round_scores.append(
                    float(np.clip((cv * 0.55 + spread * 0.45) / 3.5, 0.0, 1.0))
                )

            return float(np.mean(round_scores)) if round_scores else 0.5
        except Exception as e:
            print(f"ELA error: {e}")
            return 0.5

    # ── Signal 2: Noise-residual inconsistency (PRNU-inspired) ───────────────

    def _noise_score(self, image_path: str) -> float:
        """
        Remove structural content with a Gaussian blur and analyse the
        remaining noise residual.  Authentic photos have consistent sensor
        noise everywhere; face-swap deepfakes have different noise fingerprints
        in the swapped face region vs the unchanged background.

        Two sub-scores combined:
          a) CV of per-patch noise std across the whole image
          b) Ratio of face-region noise to overall noise (deviation from 1 = suspicious)
        """
        try:
            img = cv2.imread(image_path)
            if img is None:
                return 0.5
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)

            # Pure noise residual (remove smooth/structural content)
            smooth = cv2.GaussianBlur(gray, (3, 3), 0)
            residual = gray - smooth

            h, w = residual.shape
            patch = 32
            patch_stds = [
                float(np.std(residual[y:y + patch, x:x + patch]))
                for y in range(0, h - patch, patch)
                for x in range(0, w - patch, patch)
            ]
            if not patch_stds:
                return 0.5

            arr = np.array(patch_stds)
            global_std = float(np.std(residual)) + 1e-8

            # a) How uneven is noise across patches?
            cv_score = float(np.std(arr) / (np.mean(arr) + 1e-8))

            # b) Is the face/center region noisier or quieter than the rest?
            cy1, cy2 = h // 4, 3 * h // 4
            cx1, cx2 = w // 4, 3 * w // 4
            face_std = float(np.std(residual[cy1:cy2, cx1:cx2]))
            face_ratio = face_std / global_std
            face_inconsistency = float(abs(np.log(face_ratio + 1e-8)))

            combined = cv_score * 0.5 + face_inconsistency * 0.5
            return float(np.clip(combined / 2.0, 0.0, 1.0))
        except Exception as e:
            print(f"Noise error: {e}")
            return 0.5

    # ── Signal 3: Color inconsistency (face vs border) ───────────────────────

    def _color_score(self, image_path: str) -> float:
        """
        Face-swap deepfakes often have a slight hue/saturation mismatch
        between the swapped face region and the surrounding background
        because the transplanted face came from a different source image
        with different lighting / colour profile.
        """
        try:
            img = cv2.imread(image_path)
            if img is None:
                return 0.5
            h, w = img.shape[:2]
            if h < 32 or w < 32:
                return 0.5

            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
            cy1, cy2 = h // 4, 3 * h // 4
            cx1, cx2 = w // 4, 3 * w // 4

            face = hsv[cy1:cy2, cx1:cx2]

            # Border mask (everything outside the central region)
            border_mask = np.ones((h, w), dtype=bool)
            border_mask[cy1:cy2, cx1:cx2] = False

            face_h = float(np.mean(face[:, :, 0]))
            face_s = float(np.mean(face[:, :, 1]))

            border_h = float(np.mean(hsv[:, :, 0][border_mask]))
            border_s = float(np.mean(hsv[:, :, 1][border_mask]))

            # Normalised differences
            h_diff = min(abs(face_h - border_h), 180 - abs(face_h - border_h)) / 90.0
            s_diff = abs(face_s - border_s) / 255.0

            score = h_diff * 0.55 + s_diff * 0.45
            return float(np.clip(score * 2.0, 0.0, 1.0))
        except Exception as e:
            print(f"Color error: {e}")
            return 0.5

    # ── Signal 4: EfficientNet model (minimal weight — untrained head) ────────

    def _model_score(self, image_path: str) -> float:
        try:
            img = Image.open(image_path).convert("RGB").resize(
                (224, 224), Image.Resampling.LANCZOS
            )
            arr = np.array(img).astype(np.float32) / 255.0
            mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
            std  = np.array([0.229, 0.224, 0.225], dtype=np.float32)
            arr  = (arr - mean) / std
            tensor = torch.from_numpy(arr.transpose(2, 0, 1)).unsqueeze(0).to(self.device)
            with torch.no_grad():
                probs = torch.softmax(self.model(tensor) / 2.0, dim=1)
            return float(probs[0, 1].item())
        except Exception as e:
            print(f"Model score error: {e}")
            return 0.5

    # ── Ensemble ──────────────────────────────────────────────────────────────

    def detect(self, image_path: str) -> dict:
        try:
            ela_s   = self._ela_score(image_path)
            noise_s = self._noise_score(image_path)
            color_s = self._color_score(image_path)
            model_s = self._model_score(image_path)

            # Noise-residual and ELA lead; color adds face-swap specificity;
            # model kept at 0.05 to add minor signal without dominating
            ensemble = float(np.clip(
                noise_s * 0.38 +
                ela_s   * 0.30 +
                color_s * 0.27 +
                model_s * 0.05,
                0.0, 1.0
            ))

            confidence = round(0.5 + abs(ensemble - 0.5), 4)

            return {
                "is_deepfake": ensemble > 0.35,
                "confidence":  confidence,
                "risk_level":  _risk_level(ensemble),
                "raw_scores": {
                    "ensemble_score":       round(ensemble,  4),
                    "model_score":          round(model_s,   4),
                    "ela_score":            round(ela_s,     4),
                    "noise_score":          round(noise_s,   4),
                    "color_score":          round(color_s,   4),
                    "deepfake_probability": round(ensemble,  4),
                    "real_probability":     round(1 - ensemble, 4),
                },
            }
        except Exception as e:
            print(f"ImageDetector.detect error: {e}")
            return {
                "is_deepfake": False,
                "confidence":  0.5,
                "risk_level":  "unknown",
                "error":       str(e),
            }
