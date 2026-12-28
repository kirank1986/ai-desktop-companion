# "Hey Chitti" wake-word model — microWakeWord

Date: 2026-12-28. This note records the model in `models/` and what it
is and is not. It does not claim the model works on the board — it has
not been tested there yet.

## Files

| File | Detail |
| --- | --- |
| `models/hey_chitti.tflite` | 63,008 bytes, 94 tensors, 55 ops. Streaming int8 TFLite binary classifier, ~26–30k params |
| `models/hey_chitti.json` | ESPHome micro_wake_word schema: probability_cutoff 0.85, sliding_window_size 5, feature_step_size 10, tensor_arena_size 18689, model_type "streaming", trained_languages ["en"], version 1 |

## How it was trained

- Tool: `pafernanr/custom-microwakeword-training-colab` on Google Colab,
  T4 GPU, 2026-12-28. 5,000 training steps, ~21 minutes.
- Wake word: `hey_chitti` (language `en`, 1800 ms clips, neg_weight 20).
  Variant 0 "hey chitti" was chosen on phonetic grounds (double-t gives
  the short /ɪ/ of "chitty"); the Piper preview could not be listened to
  in the browser, so listen to it and test the model before relying on it.
- Training data: 5,250 synthetic Piper samples (1 variant × 21 voices × 250).
  Real clips are the **test set** for v1, not training data.
- Real voice clips: 74 verified "Hey Chitti" clips recorded by Kiran on
  2026-12-28 (plus 2 "Hello Chitti" near-miss negatives). Target for v1:
  ≥95% detected on the real clips, 0 false wakes on confusables.
- **Hey-only rule:** positives must be "Hey Chitti" only. "Hello Chitti",
  "Hi Chitti" and similar are near-miss **negatives**, never positives —
  a model trained on both would false-wake on "hello" in normal conversation.

## Accuracy — what is actually known

The notebook prints no single accuracy percentage; its evaluation metric
is average_viable_recall. The final cutoff table showed frr = 0.0000 at
the listed cutoffs (0.0114 at cutoff 0.56). No accuracy percentage is claimed
here. Test the model against the 74 real clips on the board before trusting it.

## What is NOT done yet

- The model is **not integrated** into any firmware and has **not run on
  the ESP32-S3**. Integration means: add the microWakeWord component
  (`0xD34D/micro_wake_word_standalone` or a thin TFLM engine), embed
  `hey_chitti.tflite`, and wire it into the wake-word path — see
  `docs/esp32/CODE-PLAN.md`. microWakeWord **replaces** WakeNet; it does
  not plug into it.
- `tensor_arena_size` 18689 is the sum of activation tensors (a conservative
  upper bound, not the trainer's exact arena-planner peak) — validate it
  on the target device.
- Still missing for a fuller test set: 10 clips from Kiran's wife, 10 from
  his daughter, and more confusables (only 2 "Hello Chitti" negatives so far).

## If it does not work well

Expect v1 to be close but not perfect; v2 with more confusables is normal.
Retraining is the same Colab notebook with more/better clips — the hard
part is the dataset and the threshold, not the code.
