# Logging & Debugging

The library operates in either normal or debug mode, determined entirely by the presence and contents of the `debug` dictionary passed to the `Cascade` context manager. Both modes record a complete transcript of the session to a structured log file on disk.

---

## Normal Mode Output

In normal mode, the library writes execution lifecycle markers, per-chain pipeline lines, batch summaries, and a final exit code to the log file. The log file is created inside the directory specified by `log_dir` or the library's default location.

### Normal Logfile Format

```text
[INIT] cascade_url=... script_name=...
[BATCH-START]
[CHAIN-START] e868f539ac1001062cfa029c4c5df4d0 folder
e868f539ac1001062cfa029c4c5df4d0 folder -> read
[BATCH-END] succeeded=1 total=1 has_reportable_failure=False
[EXIT-CODE]: success
```

---

## Enabling Debug Mode

To enable debug mode, pass a `debug` configuration dictionary to the `Cascade` constructor alongside your environment variables. 

```python
debug_config = {
    "log_dir": "./logs",
    "show_network_headers": False,
}

with Cascade(environment_variables, debug=debug_config) as cascade:
    ...
```

When debug mode is active, the logger also records request details, request payloads, and response bodies for server-touching operations.

---

## Debug Configuration Options

| Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `log_dir` | `str \| os.PathLike` | None | Directory where the session log file and per-request JSON files are written. |
| `show_network_headers` | `bool` | False | When True, logs HTTP request and response headers in verbose mode. |

---

## Debug Logfile Format

The debug log file captures the same pipeline and batch records as normal mode, interspersed with individual request methods, destination URLs, and payload references. When verbose logging is active, the library also writes `{uuid}_request.json` and `{uuid}_response.json` files to the log directory for each server request, skipping response files for trivial success/fail shapes.

### Sample Debug Log

```text
[INIT] cascade_url=... script_name=...
[BATCH-START]
[METHOD] GET https://cascade.example.com/api/v1/read/folder/e868f539ac1001062cfa029c4c5df4d0
[CHAIN-START] e868f539ac1001062cfa029c4c5df4d0 folder
e868f539ac1001062cfa029c4c5df4d0 folder -> read
[BATCH-END] succeeded=1 total=1 has_reportable_failure=False
[EXIT-CODE]: success
```

---

## Interpreting Errors in Debug Mode

When a chain fails, the log file records the failure via a `v` marker and an `!ERROR:` block immediately following the completed pipeline text. The error category indicates where and why the chain stopped: `CASCADE` if the API rejected the request with a `CascadeError`, `NETWORK` for network-layer exceptions, `LIBRARY` for parsing, request building, or gathering exceptions, and `CALLBACK` for exceptions raised by user callback code. For `NETWORK` and `LIBRARY` failures, `[NETWORK]` or `[CASCADE-REST-CMS]` is prepended to the error message. Look to the failing step index and the accompanying `{uuid}_request.json` and `{uuid}_response.json` files in the log directory to diagnose the root cause.

<!-- synthesized-for: 3.10.2 -->
