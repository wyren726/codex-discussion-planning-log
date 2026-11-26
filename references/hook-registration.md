# Hook registration

The skill works without hooks as a first-turn fallback. For automatic
initialization and compaction recovery, add the following handler groups to the
user's existing `hooks.json`. Merge them with existing groups instead of
replacing the file.

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume|clear|compact|fork",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"${CODEX_HOME:-$HOME/.codex}/skills/discussion-planning-log/scripts/planning_log_hook.py\"",
            "timeout": 10,
            "additionalContextLimit": 5000
          }
        ]
      }
    ],
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"${CODEX_HOME:-$HOME/.codex}/skills/discussion-planning-log/scripts/planning_log_hook.py\"",
            "timeout": 10,
            "additionalContextLimit": 5000
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"${CODEX_HOME:-$HOME/.codex}/skills/discussion-planning-log/scripts/planning_log_hook.py\"",
            "timeout": 10
          }
        ]
      }
    ],
    "SessionEnd": [
      {
        "matcher": "other",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"${CODEX_HOME:-$HOME/.codex}/skills/discussion-planning-log/scripts/planning_log_hook.py\"",
            "timeout": 3
          }
        ]
      }
    ]
  }
}
```

The command reads one event object from standard input and writes only the
JSON output required by that event. Keep the `Stop` handler optional until its
extra continuation behavior has been observed in the user's normal workflow.
