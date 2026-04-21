---
name: sdr-agent-live-edit-skill
description: Use a specified local browser and existing logged-in session to inspect or modify live SDR platform configuration such as prompt templates, Flow nodes, routing logic, and rule objects. Use when the user wants Codex to open the real platform, confirm the active object, preview a patch, apply a controlled live change, and hand off regression to diagnosis/local test skills.
---

# SDR Agent Live Edit Skill

Use this skill when the user wants live platform changes, not just diagnosis.

This skill is for controlled online edits under an existing browser login session.

It is not the first tool to use when the problem is still vague. If the bad case is not yet localized, use `sdr-agent-diagnosis-skill` first.

## Executable Runner

This skill includes a runnable browser workflow script:

- `scripts/start_debug_browser.py`
- `scripts/live_edit_runner.py`

Use it when you need a repeatable online inspection or edit flow instead of purely manual browser operation.

Recommended runtime:

- Python environment: `/Users/diegyc/AI_work/skyvern-test/venv311`
- command:

```bash
/Users/diegyc/AI_work/skyvern-test/venv311/bin/python scripts/start_debug_browser.py \
  --browser chrome \
  --port 9222 \
  --user-data-dir /absolute/path/to/user-data-dir \
  --profile-dir Default
```

Then:

```bash
/Users/diegyc/AI_work/skyvern-test/venv311/bin/python scripts/live_edit_runner.py --config /absolute/path/to/config.json
```

The runner supports:

- connecting to an already opened browser through CDP
- launching Chrome or Edge with a specified user-data directory and profile
- opening a target page
- exporting page text / html / screenshots
- applying bounded text edits through selectors
- clicking save buttons and asserting post-save text

## What This Skill Does

- use a user-specified browser or local browser profile
- open the real SDR platform under the current login state
- locate the target live object
- confirm whether the object is the one actually in use
- preview the intended change before saving
- apply a controlled change only after the target is confirmed
- capture enough before/after evidence for rollback or follow-up diagnosis
- hand off regression work to `sdr-agent-local-skill`

## Inputs To Collect

Collect the smallest set that can safely localize the live edit:

- browser name and, if needed, which local profile/login state to use
- platform area to edit
  - prompt template
  - flow
  - rule object
  - case object
- target object identifier
  - prompt api name
  - flow api name
  - agent api name
  - object record name
- desired change
- whether this run is:
  - read-only verification
  - preview only
  - save allowed

If the user asks to "直接改", still treat the first pass as preview unless the target is already unambiguous.

## Default Operating Mode

Default to this sequence:

1. open the live page with the specified browser/login state
2. confirm the exact target object
3. capture the current value or current binding summary
4. show the intended patch in concise form
5. apply the edit only when the target is clearly confirmed
6. capture save success plus active-version evidence
7. if the platform is versioned, **switch to the new version and enable it** — saving does NOT automatically activate the new version
8. generate a regression handoff

Never jump straight from "I think this is the node" to save.

## Save-And-Switch (Versioned Prompt Templates)

This platform has versioned prompt templates. After saving a new version, the editor **stays on the old version**. You MUST explicitly switch.

The exact sequence:

1. **save**: call `studio.handleSave()` (updates current version) or `studio.saveTemplateAction(...)` (creates new version via `prompt/newVersion` API)
2. **refresh version list**: call `studio.getVersionListAction()` to update `studio.versionList`
3. **switch**: call `studio.handleChangeVersion(targetVersion)` — loads the new version into editor
4. **activate**: call `studio.handleUseVersion()` — marks it as `已启用` (current)
5. **verify**: confirm `studio.promptData.isCurrent === true` and `studio.promptData.version === targetVersion`

Do NOT create dozens of junk versions by repeatedly saving without switching.

## Variable Design Principle

When introducing or evaluating a Flow variable or prompt variable:

- keep `followupMode（追问模式）` content-agnostic
- use it only as a control gate for whether this turn can ask and what breadth of follow-up is allowed
- do not put business-specific subtypes into `followupMode` (for example `限定ERP追问` is a smell because it embeds domain content into a global control variable)
- if a follow-up is specific to a product line, industry, or scenario, prefer a separate prompt rule, topic-library filter, or downstream content selection, not a new enum value in the main control variable

Evaluation standard:

1. ask whether the variable is controlling behavior or carrying content
2. if it carries content, do not promote it into a global flow control
3. if a proposed solution depends on a special business subtype, verify that subtype is reusable across businesses before adding it to the live contract
4. never encode business content directly into control-layer rules; products, modules, industries, and scenario specifics must come from `知识库` / `话题库` / `案例库`, not from control variables or hard-coded prompt branches
5. when addressing repetition, do not fix it by blacklisting specific product phrases; instead prefer abstract structural constraints such as “answer the newest user delta first”, “do not reuse the previous turn's opening pattern”, and “do not expand scope after the user narrows scope”
6. before any live edit, classify the target issue as either:
   - control / structure problem
   - content / retrieval problem
   Then modify the matching layer only; do not use prompt control rules to patch over content-source problems

## Adding Scene Variables (基础信息配置)

When registering a new input variable for a prompt:

1. click `基础信息配置` tab → click `添加`
2. use Playwright `locator.fill()` for name/key fields (NOT `dispatchEvent` — Vue ignores it)
3. for the type cascader: `fill("字符串")` + click + `ArrowDown` + `Enter` to confirm
4. click `下一步` to switch to body page
5. verify `studio.promptData.sceneVariable` has the new key
6. **check tag label**: tag `attrs.label` must match `sceneVariable.name` exactly (NOT `key`), or the server silently drops the variable on save
7. save and switch (see above)

## Flow Variable Registration (资源管理 → 新建变量)

When flow publish fails with "所选变量: custom_variable##X 不存在", the variable is missing from the flow's variable registry. You must register it via the UI:

1. open the flow editor → click the `资源管理` icon in the left sidebar to expand the resource panel
2. click the `新建` button at the top of the `资源列表` section
3. in the `新建变量` dialog:
   - **变量名称**: human-readable name (e.g. `追问模式`)
   - **API Name**: the suffix after `custom_variable##` (e.g. `followupMode`)
   - **数据类型**: click the cascader trigger (`.custom-trigger`) → select `字符串` from the `.el-cascader-node` list
4. click `确定`
5. **if "Apiname不允许重复"**: the variable already exists — no need to create it again. Verify it appears in the resource list, then proceed to patching nodes.
6. after node patches: save (via `saveRequest`) then publish (via `FHHApi` with `/EM1HONE/Def/PublishAndActive`)

**Critical**: `getVariables4Saving()` derives variables from the UI registry, NOT from `outputList`. You cannot add flow variables programmatically — they must exist in the resource panel first.

## Runner Config Shape

Use a JSON config with these top-level fields:

- `browser`
- `page`
- `steps`
- `output_dir`

Typical browser fields:

- `name`: `chromium`, `chrome`, or `edge`
- `cdp_url`: reuse an existing logged-in browser, for example `http://localhost:9222`
- `user_data_dir`: when launching a persistent browser instead of attaching
- `profile_dir`: optional Chrome/Edge profile directory such as `Default`

Use `chromium` mainly for local smoke tests. Use `chrome` or `edge` when you need a real logged-in business browser.

Typical page fields:

- `url`
- `wait_selector`
- `wait_timeout_ms`

Supported step actions:

- `goto`
- `wait_for`
- `snapshot`
- `export_text`
- `fill`
- `replace_text`
- `click`
- `dblclick`
- `press`
- `assert_contains`

Prefer `replace_text` over full `fill` for long live prompts when only one rule needs to change.

## Safety Rules

- do not modify live config when the real in-use prompt / flow binding is not confirmed
- do not modify a prompt version only because it is visible on the page; confirm it is the live one first
- do not change multiple layers at once on the first round unless the user explicitly requests a bundled change
- do not save if the page target is ambiguous or another similarly named object may be the live one
- do not overwrite long prompt bodies blindly; preserve the current text and produce a clear delta
- for prompt-template edits, prefer saving as a new version instead of destructively overwriting the old one
- do not assume `保存为新版本` automatically changed the live runtime; manually verify the active version
- when editing Flow topology, do not patch definition only and leave the X6 graph unsynced
- after saving, capture enough evidence to identify what changed

## Recommended Workflow

### 1. Confirm The Change Surface

Classify the task as one of:

- prompt text edit
- flow routing / node binding edit
- rule object edit
- case object edit

Prefer this order of risk:

1. prompt text edit
2. rule object edit
3. case object edit
4. flow routing / node binding edit

### 2. Verify The Target Really Matters

Before editing, verify:

- this is the object the user intends
- this object is actually in the runtime path for the bad case
- there is not a prompt-version mismatch such as visible v3 vs live fetched v2

If not proved, stop and route back to `sdr-agent-diagnosis-skill`.

### 3. Prepare A Patch Spec

Before changing the page, summarize:

- target object
- current behavior problem
- exact lines or sections to tighten, add, or remove
- expected behavior change
- regression focus after save

For prompt edits, prefer surgical changes:

- add one constraint
- tighten one fallback rule
- reorder one answer policy
- save as a new version when the platform supports versioned prompt publishing

When the user complaint is about `追问` or `话术不自然`, write the patch spec in this split form before editing:

- `哪些场景应该自然追问`
- `哪些场景必须只答不问`
- `哪些场景只允许受限追问（例如只允许 ERP / 系统信息）`
- `哪些重复骨架必须压掉`
- `这个策略会如何影响整个 Flow，是否会与话题库职责冲突`

Do not treat all awkward cases as the same kind of prompt bug. In particular:

- `不该问` usually belongs to action/ending constraints
- `可以问但问得怪` usually belongs to wording and follow-up-shape constraints
- `营销通被说成 CRM 整体` often means the prompt is allowing scope drift, not just repetition

When the user explicitly rejects a blanket rule such as `首轮介绍默认只答不问`, do not sneak that rule back in under another wording:

- first convert it into a more precise control such as `什么时候自然追问` vs `什么时候只答不问`
- if the platform already has Flow-node contracts, prefer a lightweight Flow variable to carry that control instead of stacking more prompt-only no-ask clauses
- explain the variable with both api name and Chinese meaning when handing off, for example `followupMode（追问模式）`

When using a Flow variable such as `followupMode（追问模式）`, keep the contract narrow:

- `followupMode` should decide whether this turn can ask and what category is allowed
- `话题库` should still decide the concrete follow-up topic whenever a follow-up is allowed
- do not let prompt text create a parallel “natural follow-up” question source that bypasses `话题库`
- before saving, sanity-check that the patch will not make `追问模式` and `话题库` fight each other in runtime

Do not fix `营销通` / `CRM` scope problems by writing a narrow hard-coded product lock unless the user explicitly wants that:

- prefer generic rules such as `回答主体保持与当前问题对象和知识命中对象一致`
- if the user asked only about one module, the reply should stay on that module because of current-topic grounding, not because of a brittle one-off ban list

Avoid first-round full rewrites.

### 4. Apply The Edit

When editing live:

- preserve the original wording in notes or captured evidence
- apply the minimal patch
- verify the page shows the new content
- save once
- verify save success
- verify the intended new version exists and is the one actually active / published
- if a newly saved Flow version opens with a blank canvas, stop and diagnose `definition` vs `extension.diagram` mismatch before editing further

After a prompt save-and-switch, do not stop at version evidence. Run at least one real dialogue check and confirm:

- the new version is active
- the target scene no longer repeats the old opening skeleton
- the reply does not drift from `营销通` to `CRM` if the user asked about `营销通`
- `question_answer`-only scenes are not silently appending a soft follow-up

### 5. Handoff Regression

After a successful save, prepare a concise regression brief for `sdr-agent-local-skill`.

Focus first on:

- the exact symptom you intended to improve
- one positive case
- one boundary case
- one anti-regression case

## When To Use Other Skills

- use `sdr-agent-diagnosis-skill` when the root cause is still uncertain or the live binding is not proved
- use `sdr-agent-local-skill` after the live edit to validate the change with multi-turn regression

## Output Shape

When this skill completes, return:

1. `目标对象`
2. `修改前确认`
3. `拟修改内容`
4. `是否已保存`
5. `修改后证据`
6. `回归建议`

## References

Read these only when needed:

- [live-edit-safety.md](./references/live-edit-safety.md): safety boundaries, save rules, and rollback-minded editing discipline
- [live-edit-playbook.md](./references/live-edit-playbook.md): how to edit prompts, flow bindings, and rule objects with minimal-risk first rounds
- [platform-presets.md](./references/platform-presets.md): stable entry URLs and page-specific operating notes borrowed from the diagnosis skill
- [skill-integration.md](./references/skill-integration.md): how this skill coordinates with `sdr-agent-diagnosis-skill` and `sdr-agent-local-skill`
- [runner-config.md](./references/runner-config.md): JSON config structure and example step sequences for the executable runner
