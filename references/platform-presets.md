# Platform Presets

This file captures stable page-entry knowledge borrowed from `sdr-agent-diagnosis-skill`.

Use these as the first presets when building live-edit runner configs.

## Prompt Template Page

- entry: `https://www.fxiaoke.com/XV/UI/manage#prompttemplate`

Use this page to:

- inspect `prompt_m1a72__c`
- inspect `prompt_cxx1s__c`
- inspect `prompt_27g8i__c`
- prepare a prompt patch
- save a new prompt version when the UI supports versioning

What to verify before editing:

- prompt name
- prompt api name
- whether this prompt is actually the one used in the real trace

## Flow Log Page

- entry: `https://www.fxiaoke.com/XV/UI/manage#crmmanage/=/module-workflowhistory`

Important UI behavior:

- the page does not default to `流`
- switch to:
  - first selector: `流`
  - second selector: `执行日志`
  - third selector: `流程API Name查询`
- current target Flow API Name: `hAthTBkRRE__oneflow`

Use this page before live edits when you must confirm:

- the bad case trace
- the real prompt api name fetched in the trace
- whether the runtime path actually includes the node you plan to edit

## Agent Page

- entry: `https://www.fxiaoke.com/XV/UI/manage#aigcagent`
- current Agent API Name: `n05sd76dxm__c`

Typical path:

1. search `n05sd76dxm__c`
2. open target row
3. open `事件日志`
4. filter by `traceId`

Use this page to confirm whether the bad output was already wrong before any live edit.

## Important Cross-Page Rule

Do not edit prompt text just because the prompt page shows a newer visible version.

Diagnosis evidence already proved that:

- the page may show `prompt_m1a72__c`
- the real trace may still fetch `prompt_cxx1s__c`

So the safe workflow is:

1. confirm real trace on Flow log page
2. confirm target prompt on prompt template page
3. edit prompt
4. save as new version when possible
5. re-check binding / runtime path
