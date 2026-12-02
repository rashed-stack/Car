# Changes made by the application builder to files the brain-core builder owns

No existing module of the brain core was changed. Every code change of the application builder is in
new files (listed in README.md, section "Application layer").

Existing files that were added to, not rewritten:
- `README.md`: a new section "Application layer (product mode, owner mode, voice, viewer)" at the end.
- `VERIFICATION.md`: a new part "Application layer" at the end.
- `SPEC_ISSUES.md`: a new section "D. Application layer" at the end.

Things in the core that the application works around instead of changing (details in SPEC_ISSUES.md D):
- `Reflexes.thinking(False)` puts the head back where it was before the thinking pose, which would undo a
  head move the model makes. `RishaApp._end_thinking()` ends the pose early and, before a head tool, sets
  the private attributes `Reflexes._thinking = False` and `Reflexes._before_thinking = None` instead of
  calling `thinking(False)`. A public `thinking(False, restore=False)` would be cleaner.
- `Reflexes.thinking(True)` awaits the whole thinking gesture (about 400 ms); the application runs it as a
  task so that it never delays the model request.
- `ToolResult.as_mcp()` returns the Agent SDK's `is_error` key; the stdio MCP server maps it to the MCP
  `isError` field itself.
