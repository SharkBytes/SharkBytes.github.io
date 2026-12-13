# Core Concepts

Every Cascade CMS REST script is built around a cohesive session model that separates request construction from execution. This page explains how the session entry point, the operations builder, operation chains, batch execution, and result handling fit together.

---

## The session entry point

The primary context manager for any script is `Cascade` (which also has the alias `CascadeWrapperBase`). It ties together the logger, REST driver, and operations builder for a single session. When the `with` block exits, `Cascade` automatically handles failure reporting and script exit behavior: by default (`exit_on_failure=True`), any recorded failure ends the script with a non-zero exit code so that code written after the block does not run. For long-lived processes like an MCP server, pass `exit_on_failure=False` so `__exit__` never raises and results remain available as values via `.success` and `.failed`.

```python
from cascade_cms import Cascade

env = {
    "SERVER": "cascade.example.com",
    "API_KEY": "your-api-key",
    "CASCADE_URL": "http://cascade.example.com:8080/api/v1",
}

with Cascade(env) as cascade:
    pass
```

### Constructor

```python
def __init__(environment_variables: EnvironmentVars, exit_on_failure: bool = True, debug: bool = False, log_file: str | Path | None = None) -> None
```

| Key | Description |
| :--- | :--- |
| `SERVER` | The Cascade CMS server hostname or IP address. |
| `API_KEY` | The authentication API key for the Cascade CMS instance. |
| `CASCADE_URL` | The full base URL for the Cascade CMS REST API. |

* `environment_variables`: A dictionary of type `EnvironmentVars` containing the required connection keys.
* `exit_on_failure`: A boolean determining whether to exit the script with a non-zero code upon encountering failures when exiting the context manager.
* `debug`: A boolean enabling verbose logging mode.
* `log_file`: An optional path to write session log entries.

---

## Operations

The operations builder (`cascade.operations`) provides a fluent interface for interacting with Cascade CMS. Every call on it starts a **new** `OperationChain` and returns it, allowing you to chain further operations or callbacks rather than executing immediately.

| Method | Description |
| :--- | :--- |
| `read` | Retrieve an asset or list of assets. |
| `create` | Create a new asset using a payload. |
| `edit` | Save one or more modified assets via a POST request. |
| `delete` | Delete an asset. |
| `copy` | Copy an asset to a new container. |
| `move` | Move an asset to a new location. |
| `publish` | Publish or unpublish an asset. |
| `search` | Search for assets across a site using query parameters. |
| `checkIn` | Check in a working copy with a comment. |
| `checkOut` | Check out an asset to create a working copy. |
| `listSites` | List available sites in Cascade CMS. |
| `readAudits` | Read audit log entries matching parameters. |
| `listSubscribers` | List subscribers for an asset. |
| `siteCopy` | Copy an entire site. |
| `readAccessRights` | Read access control entries for an asset. |
| `editAccessRights` | Modify access control entries for an asset. |
| `readWorkflowSettings` | Read workflow configurations for an asset. |
| `editWorkflowSettings` | Modify workflow settings for an asset. |
| `listMessages` | List inbox messages. |
| `markMessage` | Mark an inbox message with a state. |
| `deleteMessage` | Delete an inbox message. |
| `readPreferences` | Read user preferences. |
| `editPreference` | Modify a specific user preference. |
| `readWorkflowInformation` | Read active workflow details and steps for an asset. |
| `performWorkflowTransition` | Perform a transition on an active workflow. |

For full signatures and parameters, see [the API reference](../operations/operations.md).

---

## Operation chains

An operation chain represents an ordered list of steps consisting of requests and callbacks. Each step receives the previous step's result as its input. Nothing is sent to the server until the batch is submitted via `submit_requests()`. A callback returning `None` is treated as a side effect, passing the previous result through unchanged.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

def report(result):
    print("Processed:", result)
    return None

with Cascade(env) as cascade:
    page_id = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
    cascade.operations.read(page_id).then(report)
    results = cascade.submit_requests()
```

---

## Editing with callbacks

The `edit` step accepts an `Asset`, a list of `Asset` objects, or a callable returning an asset or list of assets. The callable form is typically used in a `read → then(transform) → edit` pipeline, where it receives the output of the preceding read or callback. The edited asset's per-request identifier is automatically built from its internal id, type, and site fields.

```python
def rewrite(asset):
    return asset

with Cascade(env) as cascade:
    page_id = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
    cascade.operations.read(page_id).edit(rewrite)
    results = cascade.submit_requests()
```

---

## Batch execution

When an operation that accepts identifiers is given a list, it fans out into one independent chain per identifier rather than a single batch call. Any subsequent `.then()` or operation calls are applied to every individual chain. Chains run concurrently, while the individual steps within each chain execute sequentially. The failure of one chain does not impact or halt any other chain in the batch.

```python
with Cascade(env) as cascade:
    page_ids = [
        IdentifierType(identifier="11111111-1111-1111-1111-111111111111", asset_type="page"),
        IdentifierType(identifier="22222222-2222-2222-2222-222222222222", asset_type="page")
    ]
    cascade.operations.read(page_ids).then(report)
    results = cascade.submit_requests()
```

---

## Result handling

Submitting requests returns a `ChainResults` object containing one result per chain in the exact creation order. It provides `.success` (holding values from successful chains) and `.failed` (holding `ChainFailure` records for failed chains). Chain execution stops at the first error, and the error object (such as a `CascadeError` or callback exception) is returned directly as-is rather than raised or wrapped, meaning callers do not need complex `try/except` blocks during iteration.

```python
with Cascade(env) as cascade:
    cascade.operations.read(page_id)
    results = cascade.submit_requests()

    for success_item in results.success:
        print("Success:", success_item)

    for failure in results.failed:
        print(f"Failed at step {failure.step} ({failure.step_name}): {failure.message}")
```

For more details, see [Result Handling](../getting-started/result-handling.md).

---

## Script logging

The library provides a built-in `script_log` helper to inject custom notes or log entries directly into the run's logfile. It can be called from anywhere within a script; when called outside an active `Cascade` session it handles logging safely without raising errors, and sensitive strings like secrets are automatically redacted.

```python
from cascade_cms.utils.extension import script_log

script_log.log_note("Starting custom asset migration workflow.")
```

---

## Identifiers

Assets in Cascade CMS can be addressed in two primary ways: by an explicit identifier pairing its UUID and asset type (`IdentifierType`), or by its site and path (`Path`). You can build these objects directly or convert raw dictionaries returned by API responses using helper utilities.

```python
from cascade_cms.cmstypes import IdentifierType, Path
from cascade_cms.utils.extension import to_identifier, to_identifiers

raw_dict = {"id": "12345678-1234-5678-1234-567812345678", "type": "page"}
identifier = to_identifier(raw_dict)

path_obj = Path(path="/index", site_name="default", asset_type="page")
```

---

## Next Steps

Head over to [Examples](../examples/main-patterns.md) for task-oriented recipes or explore [Advanced](../advanced/index.md) for custom logging setups and CPU-heavy callback parallelization.

<!-- synthesized-for: 3.10.2 -->
