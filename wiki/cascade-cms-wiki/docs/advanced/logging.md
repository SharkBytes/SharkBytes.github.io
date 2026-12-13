# Logging & Debugging

The library operates in either normal or debug mode, determined entirely by the presence and contents of the `debug` dictionary passed to the session. Both modes automatically write session activity to a logfile, with normal mode keeping output concise and debug mode enabling full request/response introspection.

---

## Normal Mode Output

In normal mode, the session writes concise lifecycle markers, per-chain execution lines, and batch tally summaries to a logfile in the configured log directory. The logfile is named using the `SERVER` label provided in the environment variables.

### Normal Logfile Format

```text
[INIT] cascade_url=... script=...
[BATCH-START]
[CHAIN-COMPLETE] folder:e868f539ac1001062cfa029c4c5df4d0 -> read -> complete
[CHAIN-ERROR] folder:e868f539ac1001062cfa029c4c5df4d0 -> read -> error
v
!ERROR: [CASCADE-REST-CMS] asset not found
[BATCH-END] succeeded=1 total=2 has_reportable_failure=True
[EXIT-CODE]: failure
```

---

## Enabling Debug Mode

To turn debug mode on, pass a `debug` configuration dictionary to the `Cascade` constructor alongside your environment variables. 

```python
debug_config = {
    "log_dir": "./logs",                # logfile plus {uuid}_request.json / {uuid}_response.json
    "show_network_headers": False,      # also log HTTP request/response headers
}

with Cascade(environment_variables, debug=debug_config) as cascade:
    ...
```

When debug mode is active, the logger enables verbose logging, writing additional per-request files and network details to disk.

---

## Debug Configuration Options

| Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `log_dir` | `str \| os.PathLike` | None | Directory where the logfile and verbose request/response JSON files are written. Can also be passed as the `log_dir` parameter to `Cascade()`. |
| `show_network_headers` | `bool` | False | Controls whether HTTP request and response headers are logged in verbose mode. |

---

## Debug Logfile Format

The debug logfile follows the same naming pattern as normal mode but includes per-request method and URL details. In verbose mode, individual request and response payloads are written to separate files alongside the logfile using the pattern `{uuid}_request.json` and `{uuid}_response.json`.

### Sample Debug Log

```text
[INIT] cascade_url=... script=...
[BATCH-START]
[METHOD] GET https://cascade.example.com/api/v1/read/folder/e868f539ac1001062cfa029c4c5df4d0
[CHAIN-COMPLETE] folder:e868f539ac1001062cfa029c4c5df4d0 -> read -> complete
[BATCH-END] succeeded=1 total=1 has_reportable_failure=False
[EXIT-CODE]: success
```

---

## Interpreting Errors in Debug Mode

When an operation chain fails, the log records the exact failing step index, the category of failure, and the error message. Failures are categorized into four distinct types via `FailureCategory`: `CASCADE` for API-level rejections, `NETWORK` for network-layer exceptions, `LIBRARY` for parsing, request building, or base exceptions, and `CALLBACK` for exceptions raised within user-supplied callback code. For `NETWORK` and `LIBRARY` failures, the error block prepends `[NETWORK]/[CASCADE-REST-CMS]` to the message, whereas `CASCADE` and `CALLBACK` errors do not receive a prefix. Review the `!ERROR:` alignment block and check the corresponding `{uuid}_request.json` or `{uuid}_response.json` files in the log directory to inspect the exact payload that triggered the failure.

<!-- synthesized-for: 3.10.2 -->
