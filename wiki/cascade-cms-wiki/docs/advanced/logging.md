# Logging & Debugging

Cascade CMS REST provides two distinct output modes—normal and debug—driven entirely by the configuration passed to the `Cascade` context manager. Both modes record run details to a logfile, while normal mode keeps console output concise and debug mode opens up granular request/response tracking.

---

## Normal Mode Output

In normal mode, the library logs execution lifecycle markers, per-chain success and failure lines, and a final batch summary tally to the designated log directory. The logfile name incorporates the server label and script details to keep concurrent runs isolated.

### Normal Logfile Format

```text
[INIT] cascade_url=... script_name=...
[CHAIN-START] e868f539ac1001062cfa029c4c5df4d0 (folder)
[RESULT] read: Asset
[CHAIN-END] success
[BATCH-END] succeeded=1 total=1 has_reportable_failure=False
[EXIT-CODE]: success
```

---

## Enabling Debug Mode

To turn debug mode on, configure the `debug` dictionary and pass it along with the `environmentVariables` when initializing the `Cascade` session. The log directory is specified inside the debug configuration dictionary as shown below.

```python
debug_config = {
    "log_dir": "./logs",                # logfile plus {uuid}_request.json / {uuid}_response.json
    "show_network_headers": False,      # also log HTTP request/response headers
}

with Cascade(environment_variables, debug=debug_config) as cascade:
    ...
```

---

## Debug Configuration Options

| Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `log_dir` | `str \| os.PathLike` | None | Directory where the main logfile and verbose per-request `{uuid}_request.json` / `{uuid}_response.json` files are written. |
| `show_network_headers` | `bool` | `False` | Controls whether HTTP request and response headers are logged in detail. |

---

## Debug Logfile Format

The debug logfile captures all normal mode entries while appending verbose operation details, such as outgoing method calls, URLs, payload references, and optional HTTP headers. Additionally, verbose mode writes `{uuid}_request.json` and `{uuid}_response.json` files directly to the logs folder for non-trivial transactions.

### Sample Debug Log

```text
[INIT] cascade_url=... script_name=...
[CHAIN-START] e868f539ac1001062cfa029c4c5df4d0 (folder)
[METHOD] GET /api/v1/read/folder/e868f539ac1001062cfa029c4c5df4d0
[RESULT] read: Asset
[CHAIN-END] success
[BATCH-END] succeeded=1 total=1 has_reportable_failure=False
[EXIT-CODE]: success
```

---

## Interpreting Errors in Debug Mode

When a chain fails, the log records the exact failing step index along with one of four failure categories defined in `FailureCategory`: `CASCADE` (the API rejected the request via a `CascadeError`), `NETWORK` (a network-layer exception encountered at an operation step), `LIBRARY` (an internal exception during request building or parsing), or `CALLBACK` (an exception raised within user callback code). Network and library failures prepend `[NETWORK]` or `[CASCADE-REST-CMS]` markers to the error message, whereas cascade and callback errors do not. Inspect the trailing `!ERROR:` block and the associated `{uuid}_request.json` / `{uuid}_response.json` files in the log directory to determine the root cause.

<!-- synthesized-for: 3.10.2 -->
