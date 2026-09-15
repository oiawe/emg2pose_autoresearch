# Wuji Tracking Research Memory

Record only verified research findings; distinguish analysis from training results.
Model-performance comparisons use Validation. Do not use Test results to plan experiments.
Keep failed or noncompliant experiment records in their own directories; they are not valid
model-performance conclusions. The loop appends verified entries authored by the verifier.

## Initial Facts

- Server project: `/root/meta_ar/emg2pose`. The base code commit is recorded in `task.yaml`.
- Current data and normalization paths are configured in task.yaml. The historical baseline below uses the old Wuji data and labels; it is not a comparable Wuji2 baseline.
- The baseline was trained from random initialization without pretraining. New experiments start from the base code by default, not by fine-tuning baseline weights.
- Baseline: `logs/baseline_wuji_tracking_20260908_103143/`, completed 143 epochs.
- Best checkpoint: epoch 122 (zero-based), step 15129.
- Validation: `val_normalized_angle=0.09145355224609375`, `val_mae=0.15213890373706818`,
  `val_fk_mpjpe_mm=16.473669052124023`, `val_fingertip_mm=25.31318473815918`,
  `val_normalized_velocity=0.00016469074762426317`.
- Inputs are filtered/scaled 8-channel EMG. Outputs are canonical-right Wuji20; tracking permits the specified initial GT pose.
- Start with serial experiments driven by explicit hypotheses. Retain all fixed metrics and do not claim statistical significance from a small improvement in one run.

## Open Directions

No automated experiment findings are currently retained. The Main Agent selects new research
from the confirmed goal and valid evidence, following changelog.md section 10.
