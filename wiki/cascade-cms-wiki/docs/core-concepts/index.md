# Core Concepts

Every Cascade CMS REST script is built around a unified flow: a session manager owns your connection, the operations builder starts request chains, chains queue up steps without executing them immediately, and `submit_requests()` runs everything concurrently and returns results as values. This page breaks down how these pieces fit together.

---

## The session entry point

The primary entry point for any script is the `Cascade` class (also importable under the alias `CascadeWrapperBase`), which acts as a context manager tying together the logger, REST driver, and Operations builder for your session. When the `with` block exits, `Cascade` handles failure reporting. By default, `exit_on_failure=True` is enabled, meaning any recorded failure ends the script with a non-zero exit code, preventing any code written after the `with` block from running. You can pass `exit_on_failure=False` when embedding this in a longer-lived process (such as an MCP server) to prevent `__exit__` from ever raising, leaving results available as values via `.success` and `.failed`.

```python
from cascade_cms import Cascade

environment_variables = {
    "SERVER": "myserver.com",
    "API_KEY": "12345678-abcd-ef01-2345-6789abcdef01",
    "CASCADE_URL": "http://myserver.com:8080/api/v1"
}

with Cascade(environment_variables) as cascade:
    pass
```

### Constructor

```python
Cascade(environment_variables: EnvironmentVars, *, exit_on_failure: bool = True, log_file: str | None = None, debug: bool = False)
```

| Key | Description |
| :--- | :--- |
| `SERVER` | The Cascade CMS server hostname or IP address. |
| `API_KEY` | The authentication API key provided by Cascade. |
| `CASCADE_URL` | The base URL endpoint for the Cascade REST API. |

- `environment_variables`: A dictionary mapping the required configuration keys.
- `exit_on_failure`: A boolean flag determining whether the script exits with a non-zero exit code upon encountering a failure during `__exit__`. Defaults to `True`.
- `log_file`: Optional custom path string for outputting operation logs.
- `debug`: Optional boolean flag enabling verbose debug logging and per-request details.

---

## Operations

The operations builder (`Operations`) lets you initiate requests fluently. Every method called on `cascade.operations` starts a **new** `OperationChain` and returns it, meaning further `.then()` or operation calls extend that specific chain rather than a global queue. 

| Method | Description |
| :--- | :--- |
| `read` | Read an asset's data by its identifier or path. |
| `create` | Create a new asset using a payload. |
| `edit` | Save one or more modified assets. |
| `delete` | Delete an asset or folder. |
| `copy` | Copy an asset or folder to a destination container. |
| `move` | Move an asset or folder to a new location. |
| `publish` | Publish an asset. |
| `checkIn` | Check in a checked-out asset with a comment. |
| `checkOut` | Check out an asset to create a working copy. |
| `search` | Search for assets in a site using search criteria. |
| `listSites` | List all accessible sites in the CMS. |
| `readAudits` | Read audit log entries matching parameters. |
| `listSubscribers` | List subscribers for an asset. |
| `siteCopy` | Copy an entire site. |
| `readAccessRights` | Read access control lists for an asset. |
| `editAccessRights` | Update access control lists for an asset. |
| `readWorkflowSettings` | Read workflow settings for an asset. |
| `editWorkflowSettings` | Update workflow settings for an asset. |
| `listMessages` | List messages in the user inbox. |
| `markMessage` | Mark an inbox message with a state. |
| `deleteMessage` | Delete an inbox message. |
| `readPreferences` | Read user preferences. |
| `editPreference` | Edit a user preference. |
| `readWorkflowInformation` | Read active workflow information for an asset. |
| `performWorkflowTransition` | Perform a workflow action transition. |

For full method signatures and parameter details, see [the API reference](../operations/operations.md).

---

## Operation chains

An operation chain represents an ordered list of steps consisting of REST requests and local callbacks. Each step receives the previous step's result as its input. Crucially, **nothing executes until the batch is submitted** via `submit_requests()`. If a callback returns `None`, it is treated as a side effect and passes the previous result through unchanged.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

def report(asset):
    print(f"Read asset: {asset.internal_type}")
    return asset

with Cascade(environment_variables) as cascade:
    page_id = IdentifierType(identifier="12345678-1234-1234-1234-1234567890ab", asset_type="page")
    cascade.operations.read(page_id).then(report)
    results = cascade.submit_requests()
```

---

## Editing with callbacks

The `edit` operation accepts an `Asset`, a list of `Asset` objects, or a callable that produces them. The callable form is the usual pattern used to modify assets retrieved earlier in the chain. When the chain runs, the callback receives the previous node's result. The edited asset's own identifier and path fields determine how it is addressed by the REST API.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    page_id = IdentifierType(identifier="12345678-1234-1234-1234-1234567890ab", asset_type="page")
    cascade.operations.read(page_id).edit(rewrite)
    results = cascade.submit_requests()
```

---

## Batch execution

When an operation that takes an identifier receives a list, the library fans out the request into one independent chain per identifier rather than combining them into a single batch request. Any chained `.then()` or `.edit()` calls apply to every chain in the group. Chains run concurrently, but the steps inside each individual chain remain strictly sequential. One chain failing will not halt or affect any other chain in the batch.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

with Cascade(environment_variables) as cascade:
    p1 = IdentifierType(identifier="11111111-1111-1111-1111-111111111111", asset_type="page")
    p2 = IdentifierType(identifier="22222222-2222-2222-2222-222222222222", asset_type="page")
    
    cascade.operations.read([p1, p2]).publish()
    results = cascade.submit_requests()
```

---

## Result handling

Submitting a batch returns a `ChainResults` collection containing one result per chain in the exact creation order. Callers do not need to use `try/except` blocks to handle API-level errors; instead, errors are returned as values. A failed chain yields a `ChainFailure` object accessible via `.failed`, while successful executions are available via `.success`. 

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).then(report)
    results = cascade.submit_requests()

    for success_item in results.success:
        print("Success:", success_item)

    for failure_item in results.failed:
        print(f"Failed at step {failure_item.step} ({failure_item.step_name}): {failure_item.message}")
```

For more details, see [Result Handling](../getting-started/result-handling.md).

---

## Script logging

The library provides a built-in script logger utility (`script_log`) to write your own custom notes and context directly into the run's logfile alongside automated requests. It can be called from anywhere inside a session; calls made outside an active session are safely ignored, and sensitive values are redacted automatically.

```python
from cascade_cms import Cascade
from cascade_cms.utils.extension import script_log

with Cascade(environment_variables) as cascade:
    script_log.log_note("Starting batch maintenance workflow")
    results = cascade.submit_requests()
```

---

## Identifiers

Assets in Cascade can be referenced in two ways: explicitly by their UUID and asset type using `IdentifierType`, or via path-based structures. Helper functions like `to_identifier` and `to_identifiers` convert raw dictionaries from API responses into proper identifier objects.

```python
from cascade_cms.cmstypes import IdentifierType, Path
from cascade_cms.utils.extension import to_identifier, to_identifiers

raw_data = {"id": "12345678-1234-1234-1234-1234567890ab", "type": "page"}
parsed_id = to_identifier(raw_data)
```

---

## Next Steps

For task-oriented code recipes, head over to [Examples](../examples/main-patterns.md). For information on structured logging and handling CPU-heavy callbacks, check out [Advanced](../advanced/index.md).

<!-- synthesized-for: 3.10.2 -->
