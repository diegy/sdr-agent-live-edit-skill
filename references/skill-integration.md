# Skill Integration

This file defines how the three SDR skills work together.

## Recommended Order

1. `sdr-agent-diagnosis-skill`
2. `sdr-agent-live-edit-skill`
3. `sdr-agent-local-skill`

## Role Split

### `sdr-agent-diagnosis-skill`

Responsible for:

- locking one bad case
- proving the likely root cause
- identifying the right target node or object
- writing the first patch spec
- proving whether a repeated answer is actually a higher-priority grounding violation

### `sdr-agent-live-edit-skill`

Responsible for:

- opening the live platform with the specified browser/login state
- confirming the target object
- previewing the live patch
- applying the bounded change
- capturing save evidence
- distinguishing `saved new version` from `enabled live version`

### `sdr-agent-local-skill`

Responsible for:

- running multi-turn regression after the live change
- reporting whether the target symptom improved
- surfacing regressions or new failure patterns

## Fast Decision Rules

Use `sdr-agent-diagnosis-skill` first when:

- the root cause is not yet proved
- live object identity is unclear
- prompt version mismatch is still suspected

Use `sdr-agent-live-edit-skill` when:

- the target object is clear
- the user wants a real platform change
- a browser/login state is available

Before the first live prompt edit, prefer this decision rule:

- if `用户问题识别` is already correct and `实时话术生成V2` invents unsupported facts, edit generation prompt first
- if intent itself is wrong or still drives the wrong branch, edit diagnosis target first and postpone generation edits

Use `sdr-agent-local-skill` after save when:

- the change needs before/after validation
- the user wants to know whether the edit actually helped
- the platform showed `保存成功` but it is still unclear whether the active runtime version changed
