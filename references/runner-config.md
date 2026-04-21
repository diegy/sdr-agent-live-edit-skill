# Runner Config

Use this file when preparing a config for `scripts/live_edit_runner.py`.

## Command

```bash
/Users/diegyc/AI_work/skyvern-test/venv311/bin/python \
  /Users/diegyc/AI_work/sdr-agent-live-edit-skill/scripts/live_edit_runner.py \
  --config /absolute/path/to/config.json
```

## Top-Level Shape

```json
{
  "browser": {
    "name": "chrome",
    "cdp_url": "http://localhost:9222"
  },
  "page": {
    "url": "https://www.fxiaoke.com/XV/UI/manage#prompttemplate",
    "wait_selector": "body"
  },
  "output_dir": "/absolute/path/to/output-root",
  "steps": []
}
```

## Browser Options

### Reuse existing logged-in browser

Use:

```json
{
  "browser": {
    "name": "chrome",
    "cdp_url": "http://localhost:9222"
  }
}
```

This is preferred when you already logged in manually and want the runner to attach.

### Local smoke test

Use:

```json
{
  "browser": {
    "name": "chromium",
    "user_data_dir": "/tmp/sdr-live-edit-profile",
    "headless": true
  }
}
```

This is mainly for local verification of the runner itself, not for real business login reuse.

### Launch a persistent local profile

Use:

```json
{
  "browser": {
    "name": "chrome",
    "user_data_dir": "/Users/diegyc/AI_work/skyvern-test/chrome_data",
    "profile_dir": "Default"
  }
}
```

## Common Step Patterns

### Inspect only

```json
{
  "action": "snapshot",
  "name": "prompt-page",
  "full_page": true
}
```

### Export current prompt body

```json
{
  "action": "export_text",
  "selector": "textarea",
  "name": "prompt-before"
}
```

### Replace one prompt rule

```json
{
  "action": "replace_text",
  "selector": "textarea",
  "find": "请先收集客户联系方式",
  "replace": "请先回答当前问题，只有在必要时再收集客户联系方式",
  "backup_name": "prompt-before",
  "after_name": "prompt-after"
}
```

### Save and verify

```json
[
  {
    "action": "click",
    "selector": "button:has-text('保存')"
  },
  {
    "action": "assert_contains",
    "selector": "body",
    "text": "保存成功"
  }
]
```

### Open a row that needs double click

```json
{
  "action": "dblclick",
  "selector": ".td-apiname .tb-cell:text-is('prompt_27g8i__c')"
}
```

## Good First-Round Use

Prefer configs that:

- open one known page
- change one known prompt rule
- click one save button
- verify one visible success signal

Do not begin with configs that try to navigate and rewrite multiple objects in one run.
