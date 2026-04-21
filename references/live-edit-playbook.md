# Live Edit Playbook

Use this when the user explicitly wants to modify the live SDR platform through a chosen browser login state.

## 1. Prompt Template Edit

Use this path when the issue is primarily:

- `用户问题识别` prompt behavior
- `实时话术生成V2` prompt behavior
- weak answer policy
- repeated fallback
- over-aggressive qualification
- unsupported-claim risk

### Minimal Prompt Edit Shapes

Good first edits:

- add `先答当前问题，再决定是否追问`
- add `不要重复追问用户已明确给出的信息`
- add `如果当前证据不足，不要编造具体事实`
- add `优先使用检索到的事实生成一句直接回答`

For the current SDR pricing issue, especially prefer:

- `没有价格证据时，禁止输出价格区间 / 起步价 / 计费模式`
- `用户明确拒绝继续补充人数/行业时，本轮不要继续追问这些字段`

But also check for rule conflicts before you strengthen this further:

- if the same prompt also requires `必须先回答收费方式 / 按人数还是按版本`
- and another higher-priority rule forbids saying anything about `按人头 / 按版本 / 套餐`
- the model may collapse to the only safe surviving template such as `会结合规模和功能配置评估`
- in that case, adding more `不要重复` rules usually will not help; you must first create one allowed response path for rough, non-committal pricing logic

Avoid:

- full prompt rewrites on round one
- mixing business-strategy changes with wording cleanup

Save rule:

- when the prompt platform supports versioning, save the change as a new version first
- after saving the new version, verify whether the live Flow binding still points to the intended prompt api name / version path
- do not assume `保存为新版本` means runtime is updated; some pages stay on the old visible version or keep the old version enabled until you manually switch and click `使用此版本`
- after `handleSave()` or `saveTemplateAction()`, the editor stays on the OLD version; you MUST call `handleChangeVersion(newVersion)` then `handleUseVersion()` to switch to it
- the exact save-and-switch sequence on this platform:
  1. call `studio.handleSave()` (updates current) or `studio.saveTemplateAction(...)` (creates new version)
  2. call `studio.getVersionListAction()` to refresh the version dropdown
  3. find the target version in `studio.versionList`
  4. call `studio.handleChangeVersion(targetVersion)` — loads it into editor
  5. call `studio.handleUseVersion()` — marks it as current
  6. verify `studio.promptData.isCurrent === true` and `studio.promptData.version === targetVersion`
- `handleSave` calls the `prompt/update` API (in-place update of current version); `saveTemplateAction` calls `prompt/newVersion` API (creates a new version)
- do NOT create dozens of junk versions by repeatedly saving without switching — if the first save succeeds, switch to it before re-saving

### Practical Prompt-Page Notes

- lock the real debug browser port first; if multiple CDP ports exist, verify the authenticated one before editing
- when multiple prompt tabs are open, lock to a specific page id instead of relying on generic prompt-page matching
- on this platform the prompt editor is a Tiptap / ProseMirror instance; prefer using the mounted editor API such as `editor.getHTML()` and `editor.commands.setContent(...)` over raw DOM text mutation or `execCommand`
- raw `textContent` mutation may look changed in the DOM but fail to persist in editor state
- `execCommand('insertText')` may dirty the editor state but can introduce bad paragraph spacing; use it only as fallback
- **do NOT use `dispatchEvent(new Event('input'))` to fill Vue form fields** — Vue reactivity does not respond to programmatic DOM events; use Playwright `fill()` or keyboard typing instead
- when validating a save, separately confirm:
  - new version number exists
  - the intended text is present in that new version
  - the target version is actually marked `已启用`

### Adding Scene Variables (基础信息配置)

When you need to register a new input variable (sceneVariable) for a prompt template:

1. navigate to the prompt editor, click `基础信息配置` tab
2. click the `添加` link in the scene-variable form
3. find the last 4 visible inputs in `.aigc-prompt-template-input-form` (name, key, type, description)
4. use Playwright `locator.fill()` to set name and key — `fill()` triggers Vue reactivity, `dispatchEvent` does NOT
5. for the type field (cascader/dropdown), `fill("字符串")` may set the display text but does NOT confirm the selection in the cascader component; you must also:
   - click the type input to focus it
   - press `ArrowDown` to open the dropdown
   - press `Enter` to confirm the selection
   - verify with `inputValue()` that it shows "字符串"
6. after adding, click `下一步` to switch to the body page
7. verify `studio.promptData.sceneVariable` contains the new key — if lost on page switch, the fill did not trigger Vue reactivity
8. proceed with save-and-switch (see Save Rule above)

**Critical: tag label ↔ sceneVariable name matching**

The platform matches tag `attrs.label` in editorContent to `sceneVariable.name` (NOT `key`). If a tag's label does not match any sceneVariable name, the server silently drops the sceneVariable entry on save.

- correct pattern: tag `label: "聊天记录"` matches sceneVariable `name: "聊天记录"`, `key: "chatRecords"`
- broken pattern: tag `label: "followupMode"` does NOT match `name: "追问模式"` — server strips the variable on save

Before saving a version with a new sceneVariable, always verify:
- tag `attrs.value` contains `${sence_variables.custom_sence.<key>}`
- tag `attrs.label` matches the sceneVariable `name` exactly
- `editorContent` contains the fixed label (check with `JSON.stringify`)

### Adding Flow Variables (资源管理 → 新建变量)

When flow publish fails with "所选变量: custom_variable##X 不存在", the variable is missing from the flow's variable registry. Steps:

1. open flow editor → click `资源管理` icon in the left sidebar to expand the resource panel
2. click `新建` button at the top of the `资源列表` section
3. in the `新建变量` dialog:
   - **变量名称**: human-readable name (e.g. `追问模式`)
   - **API Name**: the suffix after `custom_variable##` (e.g. `followupMode`)
   - **数据类型**: click the cascader trigger (`.custom-trigger` at ~center coords) → select `字符串` from `.el-cascader-node` options
4. click `确定`
5. if error "Apiname不允许重复" → variable already exists, no action needed
6. verify it appears in the resource list

**Critical**: `getVariables4Saving()` derives variables from the UI registry, NOT from `outputList`. You cannot add flow variables programmatically — they must exist in the resource panel first.

After registration, patch node inputs/bindings via `page.evaluate()` using Vue component refs, then `saveRequest()` + `FHHApi` publish.

### Diagnosis-Driven Edit Notes

- do not patch the generation prompt just because the symptom is “重复”
- first confirm whether the live Flow trace shows unsupported detail generation
- if `用户问题识别` already outputs the right `userQuery` and `question_answer`, prefer fixing `实时话术生成V2` first
- for the current SDR chain, latest live traces showed:
  - intent node stayed on `prompt_cxx1s__c`
  - intent output was correct
  - generation node still invented pricing facts
  so the first live edit should stay focused on `prompt_27g8i__c`

For the April 17 pricing regression round, a newer live finding also matters:

- after activating `prompt_cxx1s__c` Version 20, the multi-turn price case still repeated boundary-style pricing replies
- root issue moved from `当前轮问题没有保留` to `prompt_27g8i__c` internal pricing rules conflicting with each other
- the practical fix was to save a new generation-prompt version that explicitly allows a `粗粒度预算判断框架` when exact price facts are missing
- after saving a new prompt version, always re-run the same multi-turn case; a prompt can be structurally improved but still remain behaviorally anchored by stronger old safety wording or upstream examples

## 2. Flow Binding Or Routing Edit

Use this path when:

- the wrong prompt version is actually bound
- branch behavior contradicts the intended policy
- stage routing, not wording, is the real issue

Good first edits:

- fix prompt binding to the intended version
- tighten a routing condition
- prevent premature leave-contact when the current user turn is still product Q&A

Avoid:

- changing many branch nodes at once
- editing routing before proving the prompt output is acceptable

### Flow Save Rule

- when the Flow platform saves as a new version, do not assume the canvas has automatically switched to that version
- after save, explicitly verify:
  - the new version number exists in version history
  - the editor is really looking at that new version
  - the Flow has been `发布` / `已启用` if runtime activation depends on publish
- do not stop at `保存成功`; on this platform, `保存成功` can still leave the new version in non-active state

### Blank-Canvas Bad-Version Pattern

If one Flow version opens blank in the editor but an older version still renders normally:

- do not assume the whole Flow was deleted
- first compare:
  - `definition.activities`
  - `definition.transitions`
  - `definition.extension.diagram`
- a common bad-version shape is:
  - new nodes / edges were added in `definition`
  - but the corresponding diagram items were not added
  - or an old edge still remains in `diagram`

This means the new version is often a `definition updated, diagram stale` bad save.

Preferred repair order:

1. go back to the latest good visible version
2. rebuild the intended topology there
3. save as a fresh new version
4. switch to and publish that fresh version

Only patch the broken version in place if you have already proved you can sync both definition and X6 graph safely.

## 3. Rule Object Edit

Use this path when:

- aggressive lead-capture or stage policy is hard-coded outside the prompt
- answer constraints come from rule objects rather than prompt wording

Good first edits:

- tighten one stage-entry rule
- correct one policy field
- remove one clearly over-aggressive qualification requirement

## 4. Handoff After Save

After the live edit, always define:

- the primary symptom the change should improve
- one positive regression direction
- one boundary regression direction
- one anti-regression direction

Then hand off to `sdr-agent-local-skill`.
