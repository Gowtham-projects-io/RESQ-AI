"""Real model evaluation metrics (detection, flood segmentation, building damage).

Metrics are computed strictly from actual predictions and ground-truth labels; never fabricated.
"""

from __future__ import annotations

from typing import Any

import numpy as np


def _box_iou(a: list[float], b: list[float]) -> float:
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[2], b[2])
    y2 = min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def evaluate_detection_predictions(
    predictions: list[dict[str, Any]],
    ground_truth: list[dict[str, Any]],
    iou_threshold: float = 0.5,
) -> dict[str, Any]:
    """Compute Precision, Recall, AP@0.50, and mAP@0.50:0.95 from matched detection boxes."""
    if not ground_truth:
        return {"evaluated": False, "message": "Ground-truth annotations are required for evaluation."}

    thresholds = [round(0.5 + 0.05 * i, 2) for i in range(10)]
    aps: list[float] = []
    precision_50 = 0.0
    recall_50 = 0.0

    sorted_preds = sorted(predictions, key=lambda x: float(x.get("confidence", 0.0)), reverse=True)

    for thr in thresholds:
        matched_gt: set[int] = set()
        tp = 0
        fp = 0
        precisions: list[float] = []
        recalls: list[float] = []

        for pred in sorted_preds:
            best_iou = 0.0
            best_idx = -1
            for idx, gt in enumerate(ground_truth):
                if idx in matched_gt:
                    continue
                if pred.get("class_name") != gt.get("class_name"):
                    continue
                iou = _box_iou(pred["bbox"], gt["bbox"])
                if iou >= thr and iou > best_iou:
                    best_iou = iou
                    best_idx = idx
            if best_idx >= 0:
                matched_gt.add(best_idx)
                tp += 1
            else:
                fp += 1
            precisions.append(tp / max(1, tp + fp))
            recalls.append(tp / len(ground_truth))

        ap = float(np.mean(precisions)) if precisions else 0.0
        aps.append(ap)
        if abs(thr - iou_threshold) < 1e-6:
            precision_50 = round(tp / max(1, tp + fp), 4) if sorted_preds else 0.0
            recall_50 = round(tp / len(ground_truth), 4)

    return {
        "evaluated": True,
        "precision": precision_50,
        "recall": recall_50,
        "mAP50": round(aps[0], 4),
        "mAP50_95": round(float(np.mean(aps)), 4),
        "predictions_count": len(predictions),
        "ground_truth_count": len(ground_truth),
    }


def evaluate_flood_mask(pred_mask: np.ndarray, gt_mask: np.ndarray) -> dict[str, Any]:
    """Compute IoU, Dice, Precision, and Recall for binary flood segmentation masks."""
    if pred_mask.shape != gt_mask.shape:
        raise ValueError("Predicted mask and ground-truth mask must have identical shapes.")
    p = pred_mask.astype(bool)
    g = gt_mask.astype(bool)
    tp = int(np.logical_and(p, g).sum())
    fp = int(np.logical_and(p, np.logical_not(g)).sum())
    fn = int(np.logical_and(np.logical_not(p), g).sum())

    iou = tp / max(1, tp + fp + fn)
    dice = (2 * tp) / max(1, 2 * tp + fp + fn)
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    return {
        "evaluated": True,
        "iou": round(iou, 4),
        "dice": round(dice, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
    }


def evaluate_damage_classification(y_true: list[str], y_pred: list[str]) -> dict[str, Any]:
    """Compute Accuracy, macro Precision/Recall/F1, and confusion matrix for xView2 classes."""
    if not y_true or len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must be non-empty lists of equal length.")
    labels = ["no-damage", "minor-damage", "major-damage", "destroyed"]
    idx_map = {lbl: i for i, lbl in enumerate(labels)}
    cm = np.zeros((len(labels), len(labels)), dtype=int)
    for t, p in zip(y_true, y_pred):
        if t in idx_map and p in idx_map:
            cm[idx_map[t], idx_map[p]] += 1

    total = int(cm.sum())
    acc = float(np.trace(cm) / max(1, total))
    prec_list, rec_list, f1_list = [], [], []
    for i in range(len(labels)):
        tp = int(cm[i, i])
        fp = int(cm[:, i].sum() - tp)
        fn = int(cm[i, :].sum() - tp)
        pr = tp / max(1, tp + fp)
        rc = tp / max(1, tp + fn)
        f1 = (2 * pr * rc) / max(1e-9, pr + rc) if (pr + rc) > 0 else 0.0
        prec_list.append(pr)
        rec_list.append(rc)
        f1_list.append(f1)

    return {
        "evaluated": True,
        "accuracy": round(acc, 4),
        "precision_macro": round(float(np.mean(prec_list)), 4),
        "recall_macro": round(float(np.mean(rec_list)), 4),
        "f1_macro": round(float(np.mean(f1_list)), 4),
        "labels": labels,
        "confusion_matrix": cm.tolist(),
    }
