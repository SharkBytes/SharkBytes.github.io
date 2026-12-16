# Logging & Debugging

The `cascade_cms` library provides normal and debug logging modes, determined by the presence and contents of the `debug` configuration dictionary passed when starting a session. Both modes write a complete audit trail to a logfile, with normal mode focusing on operation lifecycles and results, and debug mode capturing additional request/response detail.

---

## Normal Mode Output

In normal mode, the library logs lifecycle events, per-chain execution lines, and batch summaries. Each run writes output to a logfile located in the configured log directory.

### Normal Logfile Format

```text
[INIT]: url=... script=...
[BATCH-START]
[CHAIN-START] e868.../folder read
[RESULT]: read e868.../folder
[CHAIN-END] e868.../folder read
[BATCH-END] succeeded=1 total=1 has_reportable_failure=False
[EXIT-CODE]: SUCCESS
```

---

## Enabling Debug Mode

To turn debug mode on, pass a `debug` dictionary when opening a `Cascade` session with `debug_config` parameters:

```python
debug_config = {
    "log_dir": "./logs",                # logfile plus {uuid}_request.json / {uuid}_response.json
    "show_network_headers": False,      # also log HTTP request/response headers
}

with Cascade(environment_variables, debug=debug_config) as cascade:
    ...
```

When debug mode is active, verbose request and response details, as well as optional network headers, are recorded alongside the standard execution flow.

---

## Debug Configuration Options

| Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `log_dir` | `str \| os.PathLike` | None | Directory where the logfile and verbose payload files are written. Can also be set via the `log_dir` constructor parameter (constructor parameter takes precedence if both are supplied). |
| `show_network_headers` | `bool` | False | When True, logs HTTP request and response headers in verbose mode. |

---

## Debug Logfile Format

The debug logfile captures the session activity under the designated log directory alongside per-request files (`{uuid}_request.json` and `{uuid}_response.json`) written in verbose mode.

### Sample Debug Log

```text
[INIT]: url=... script=...
[BATCH-START]
[METHOD] GET https://.../api/v1/read/folder/e868f539ac1001062cfa029c4c5df4d0
[CHAIN-START] e868.../folder read
[RESULT]: read e868.../folder
[CHAIN-END] e868.../folder read
[BATCH-END] succeeded=1 total=1 has_reportable_failure=False
[EXIT-CODE]: SUCCESS
```

---

## Interpreting Errors in Debug Mode

When a chain fails, the log records the failure by writing the stopped chain's line followed by an alignment block containing the `v` marker and `!ERROR:` message. The failure category identifies where and why the chain stopped: `CASCADE` for API-rejected requests (`CascadeError`), `NETWORK` for network-layer exceptions, `LIBRARY` for parsing, request building, or non-Exception base errors, and `CALLBACK` for user-defined callback code exceptions. For `NETWORK` and `LIBRARY` failures, `[NETWORK]/[CASCADE-REST-CMS]` is prepended to the `!ERROR:` message, while `CASCADE` and `CALLBACK` errors receive no prefix. Inspect the matching `{uuid}_request.json` and `{uuid}_response.json` files in the log directory to review the exact payload and response associated with the failure.

<!-- synthesized-for: 3.10.2 -->
