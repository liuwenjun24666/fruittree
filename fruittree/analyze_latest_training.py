import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple


ROOT = Path(r"C:\Users\24366\Desktop\randlanet\fruittree")


@dataclass
class EpochMetrics:
    epoch: int
    eval_acc: Optional[float] = None
    mean_iou_pct: Optional[float] = None
    class_ious_pct: Optional[List[float]] = None  # len = num_classes
    best_m_iou_so_far_pct: Optional[float] = None


@dataclass
class RunSummary:
    log_file: Path
    run_start_line: int
    run_epochs: List[EpochMetrics]
    best_epoch: Optional[int]
    best_m_iou_pct: Optional[float]
    last_epoch: Optional[int]


EPOCH_RE = re.compile(r"^\*{4}EPOCH\s+(\d+)\*{4}\s*$")
EVAL_ACC_RE = re.compile(r"^eval accuracy:\s+([0-9.]+)\s*$")
MEAN_IOU_RE = re.compile(r"^Mean IoU\s*=\s*([0-9.]+)%\s*$")
# Example: "78.87 | 62.67 78.58 95.35"
CLASS_IOU_LINE_RE = re.compile(r"^\s*([0-9.]+)\s*\|\s*(.*)\s*$")
BEST_RE = re.compile(r"^Best m_IoU is:\s+([0-9.]+)\s*$")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def find_last_run_start(lines: List[str]) -> int:
    """
    Heuristic: treat each '****EPOCH 0****' as a run start, pick the last one that is followed
    by at least one eval block (eval accuracy / Mean IoU) within next ~2000 lines.
    """
    idxs = [i for i, ln in enumerate(lines) if ln.strip() == "****EPOCH 0****"]
    if not idxs:
        return 0
    for i in reversed(idxs):
        window = lines[i : min(len(lines), i + 2000)]
        if any(ln.startswith("eval accuracy:") for ln in window) and any("Mean IoU" in ln for ln in window):
            return i
    return idxs[-1]


def parse_run(lines: List[str], start_line_idx: int) -> List[EpochMetrics]:
    epochs: List[EpochMetrics] = []
    current: Optional[EpochMetrics] = None

    i = start_line_idx
    while i < len(lines):
        ln = lines[i].rstrip("\n")

        m_epoch = EPOCH_RE.match(ln.strip())
        if m_epoch:
            # Stop condition: if we hit a new run start (epoch 0) after already having epochs parsed
            epoch_num = int(m_epoch.group(1))
            if epoch_num == 0 and epochs and (current is None or current.epoch != 0):
                break
            current = EpochMetrics(epoch=epoch_num)
            epochs.append(current)
            i += 1
            continue

        if current is not None:
            m_acc = EVAL_ACC_RE.match(ln.strip())
            if m_acc:
                current.eval_acc = float(m_acc.group(1))
                i += 1
                continue

            m_mean = MEAN_IOU_RE.match(ln.strip())
            if m_mean:
                current.mean_iou_pct = float(m_mean.group(1))
                i += 1
                continue

            m_best = BEST_RE.match(ln.strip())
            if m_best:
                current.best_m_iou_so_far_pct = float(m_best.group(1))
                i += 1
                continue

            # Class IoUs line comes right after separator; we accept any line with "X | a b c"
            m_cls = CLASS_IOU_LINE_RE.match(ln.strip())
            if m_cls:
                # ignore the first number (mean iou printed again)
                tail = m_cls.group(2).strip()
                parts = [p for p in re.split(r"\s+", tail) if p]
                nums: List[float] = []
                ok = True
                for p in parts:
                    try:
                        nums.append(float(p))
                    except ValueError:
                        ok = False
                        break
                if ok and len(nums) >= 3:
                    current.class_ious_pct = nums[:3]
                i += 1
                continue

        i += 1

    return epochs


def summarize_run(log_file: Path) -> Optional[RunSummary]:
    text = read_text(log_file)
    lines = text.splitlines()
    if not lines:
        return None
    start = find_last_run_start(lines)
    epochs = parse_run(lines, start)
    if not epochs:
        return None

    best_epoch = None
    best_iou = None
    for e in epochs:
        if e.mean_iou_pct is None:
            continue
        if best_iou is None or e.mean_iou_pct > best_iou:
            best_iou = e.mean_iou_pct
            best_epoch = e.epoch

    last_epoch = max(e.epoch for e in epochs) if epochs else None
    return RunSummary(
        log_file=log_file,
        run_start_line=start + 1,  # 1-based for humans
        run_epochs=epochs,
        best_epoch=best_epoch,
        best_m_iou_pct=best_iou,
        last_epoch=last_epoch,
    )


def latest_results_dir() -> Optional[Path]:
    results = ROOT / "results"
    if not results.exists():
        return None
    dirs = [p for p in results.iterdir() if p.is_dir() and p.name.startswith("Log_")]
    if not dirs:
        return None
    dirs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return dirs[0]


def format_summary_md(run: RunSummary) -> str:
    lines: List[str] = []
    lines.append(f"# 训练日志分析报告（自动生成）\n")
    lines.append(f"- 日志文件: `{run.log_file}`")
    lines.append(f"- 本次run起始行: {run.run_start_line}")
    lines.append(f"- Epoch范围: 0 ~ {run.last_epoch}")
    if run.best_epoch is not None:
        lines.append(f"- 最佳mIoU: **{run.best_m_iou_pct:.2f}%**（Epoch {run.best_epoch}）")
    lines.append("")

    # Table of last few epochs
    lines.append("## 关键epoch指标（末尾10个epoch）\n")
    lines.append("| epoch | eval_acc | mIoU(%) | fruit IoU | tree IoU | bg IoU | best_so_far(%) |")
    lines.append("|---:|---:|---:|---:|---:|---:|---:|")
    tail = run.run_epochs[-10:] if len(run.run_epochs) > 10 else run.run_epochs
    for e in tail:
        fruit = tree = bg = ""
        if e.class_ious_pct and len(e.class_ious_pct) >= 3:
            fruit, tree, bg = (f"{e.class_ious_pct[0]:.2f}", f"{e.class_ious_pct[1]:.2f}", f"{e.class_ious_pct[2]:.2f}")
        lines.append(
            f"| {e.epoch} | {'' if e.eval_acc is None else f'{e.eval_acc:.4f}'} | {'' if e.mean_iou_pct is None else f'{e.mean_iou_pct:.2f}'} | {fruit} | {tree} | {bg} | {'' if e.best_m_iou_so_far_pct is None else f'{e.best_m_iou_so_far_pct:.3f}'} |"
        )
    lines.append("")

    # Simple diagnostics
    lines.append("## 自动诊断\n")
    if run.best_epoch is not None and run.last_epoch is not None:
        if run.last_epoch - run.best_epoch >= 5:
            lines.append(f"- 训练继续到 Epoch {run.last_epoch}，但最佳出现在 Epoch {run.best_epoch}，**存在过拟合/波动风险**。")
        else:
            lines.append(f"- 最佳epoch接近训练末尾（Epoch {run.best_epoch}），整体较稳定。")
    # fruit weakness
    best_e = next((e for e in run.run_epochs if e.epoch == run.best_epoch), None) if run.best_epoch is not None else None
    if best_e and best_e.class_ious_pct:
        fruit_iou = best_e.class_ious_pct[0]
        if fruit_iou < 40:
            lines.append(f"- 最佳epoch下果实IoU={fruit_iou:.2f}%，**小目标/类不平衡仍是主要瓶颈**。")
        else:
            lines.append(f"- 最佳epoch下果实IoU={fruit_iou:.2f}%，表现尚可。")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    logs = sorted(ROOT.glob("log_train_*.txt"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not logs:
        print("No log_train_*.txt found")
        return 1

    summaries: List[RunSummary] = []
    for lf in logs:
        s = summarize_run(lf)
        if s:
            summaries.append(s)

    if not summaries:
        print("No parsable runs found")
        return 1

    # Prefer non-empty, most recent
    best = summaries[0]

    out_md = ROOT / "训练日志分析报告_最新.md"
    out_md.write_text(format_summary_md(best), encoding="utf-8")
    print(f"Wrote: {out_md}")

    # Also print quick summary
    print("Latest log:", best.log_file.name)
    print("Best mIoU:", best.best_m_iou_pct, "epoch", best.best_epoch)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


