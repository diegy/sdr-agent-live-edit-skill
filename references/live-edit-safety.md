# Live Edit Safety

Use this file before any live save.

## Core Rule

A live edit must be easier to explain, verify, and rollback than the bug it tries to fix.

## Required Confirmation Before Save

Confirm all of these:

1. the target page is correct
2. the target object is correct
3. the target object is in the runtime path for the real bad case
4. the intended change is written down in a short patch spec
5. the first iteration is narrow enough to validate

If any one of these is missing, do not save.

## Allowed First-Round Changes

Prefer first-round changes such as:

- one prompt instruction added
- one answer-order rule tightened
- one anti-hallucination fallback added
- one routing condition adjusted
- one rule-object field corrected

Avoid first-round changes such as:

- rewriting the whole prompt
- changing multiple prompts plus flow branching together
- editing many similarly named objects in one pass
- changing live config without a regression plan

## Evidence To Capture

Before save:

- object name or api name
- page location
- current key text or current binding summary
- patch summary

After save:

- the page still points to the intended object
- the new value is visible
- save success or updated state is visible
- if the platform creates a new prompt version, explicitly confirm whether the page auto-switched to it; if not, switch to the new version manually and verify whether it is `已启用`

## Prompt-Specific Safety

For prompt edits:

- preserve the original answer policy in notes before replacing text
- prefer `另存新版本` / versioned save instead of overwriting the currently visible version
- if the prompt is long, patch the smallest relevant section
- avoid changing tone, structure, and stage logic all at once
- explicitly protect knowledge-boundary behavior when optimizing directness
- prefer editor-state APIs over raw DOM mutation when the page exposes a real editor instance

## Flow-Specific Safety

For flow edits:

- confirm the node is in the active runtime path
- check upstream / downstream impact before changing branch behavior
- prefer binding fixes before logic rewrites when the real issue is wrong prompt version usage

## Save Gate

Do not save when:

- another version mismatch is suspected
- the page data looks stale
- the user requested one object but the runtime points to another
- the change would affect more scenarios than the user has validated
