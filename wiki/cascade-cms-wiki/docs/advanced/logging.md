# Logging & Debugging

The library operates in either normal or debug mode, determined entirely by whether a debug configuration dictionary is passed to the `Cascade` constructor. Both modes record a complete transcript of the session to a log file, while normal mode keeps console output streamlined and debug mode captures detailed network and payload files.

---

## Normal Mode Output

Normal mode prints and logs session lifecycle markers, a single summary line per operation chain, and batch completion tallies. Logfiles are written to the directory specified in the configuration, using the server label to name the log file.

### Normal Logfile Format

```text
[INIT] cascade_url=... script_name=...
[CHAIN] e868f539ac1001062cfa029c4c5df4d0 (folder): read
[CHAIN] 1a2b... (page): read -> edit -> publish
v !ERROR: [CASCADE-REST-CMS] asset not found
[BATCH-END] succeeded=1 total=2 has_reportable_failure=True
[EXIT-CODE]: FAILURE
```

---

## Enabling Debug Mode

To turn debug mode on, pass a `debug` configuration dictionary to the `Cascade` constructor along with your environment variables:

```python
debug_config = {
    "log_dir": "./logs",                # logfile plus {uuid}_request.json / {uuid}_response.json
    "show_network_headers": False,      # also log HTTP request/response headers
}

with Cascade(environment_variables, debug=debug_config) as cascade:
    ...
```

When debug mode is active, the logger additionally writes request details, method URLs, network headers (if enabled), and isolated JSON files for request and response payloads.

---

## Debug Configuration Options

| Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `log_dir` | `str \| os.PathLike` | None | Directory where the logfile and per-request JSON files (`{uuid}_request.json` / `{uuid}_response.json`) are written. Can also be set via the `log_dir` constructor parameter on `Cascade`. |
| `show_network_headers` | `bool` | False | Controls whether HTTP request and response headers are written to the logfile. |

---

## Debug Logfile Format

The debug logfile captures the session alongside individual operation steps, writing `{uuid}_request.json` and `{uuid}_response.json` files to the designated logs folder for requests. Trivial success or failure responses containing only `success` or `message` keys are omitted from response files since their data is already fully represented on the chain line.

### Sample Debug Log

```text
[INIT] cascade_url=... script_name=...
[CHAIN] e868f539ac1001062cfa029c4c5df4d0 (folder): read
[METHOD] GET /api/v1/read/folder/e868f539ac1001062cfa029c4c5df4d0
[RESULT]: read successful
[BATCH-END] succeeded=1 total=1 has_reportable_failure=False
[EXIT-CODE]: SUCCESS
```

---

## Interpreting Errors in Debug Mode

When a chain fails, the log records the exact step index where the failure occurred, accompanied by a `v` alignment marker and an `!ERROR:` block. Failures are categorized into four distinct categories via `FailureCategory`: `CASCADE` (when the CMS API rejects the request with a `CascadeError`), `NETWORK` (a network-layer exception at a step), `LIBRARY` (internal parsing, request building, or gathering errors), and `CALLBACK` (an exception raised within user-supplied callback functions). Network and library errors prepend `[NETWORK]` or `[CASCADE-REST-CMS]` to the error message, while cascade and callback errors do not. Check the failing step's category and review the corresponding `{uuid}_request.json` or `{uuid}_response.json` files in the log directory to diagnose the root cause.

<!-- synthesized-for: 3.10.2 -->
