# Core Concepts

Every Cascade CMS REST script is built around a unified flow: a session manager, an operations builder, independent operation chains, explicit batch submission, and structured value-based results. This page explains how these pieces fit together to power your automation tasks.

---

## The session entry point

The `Cascade` class (also importable as `CascadeWrapperBase`) serves as the core context-manager entry point tying together the logger, REST driver, and Operations builder for a single script or session. Failure handling is owned by this context manager rather than the caller: a `CascadeError`, network error, or library-side error stops only the chain it occurred on and is recorded on the returned `ChainResults`, while a broken batch raises `CascadeBatchError`. At exit, with `exit_on_failure=True` (the default), any recorded failure ends the script with a non-zero exit code so that code written after the `with` block does not run in that case. Pass `exit_on_failure=False` (such as when embedding this in a longer-lived process like an MCP server) to have `__exit__` never raise, keeping results available as values via `.success` and `.failed`.

```python
from cascade_cms import Cascade

environment_variables = {
    "SERVER": "cascade.example.com",
    "API_KEY": "your-api-key",
    "CASCADE_URL": "http://cascade.example.com/api/v1"
}

with Cascade(environment_variables) as cascade:
    pass
```

### Constructor

```python
Cascade(environment_variables: EnvironmentVars, *, log_level: str | None = None, log_file: str | None = None, exit_on_failure: bool = True)
```

| Key | Description |
| :--- | :--- |
| `SERVER` | The Cascade CMS server hostname or IP. |
| `API_KEY` | The API authentication key for connecting to Cascade. |
| `CASCADE_URL` | The base URL endpoint for the Cascade REST API. |

* `log_level`: Optional logging verbosity level.
* `log_file`: Optional file path to write run logs to.
* `exit_on_failure`: Boolean flag determining whether the context manager exits the script on the first chain failure (`True` by default).

---

## Operations

The `Operations` builder provides a fluent interface for Cascade CMS REST API operations. Every method called on it starts a **new** `OperationChain` and returns it, meaning further `.then()` or operation calls extend that specific chain rather than a shared queue. Chains are collected until `submit_requests()` runs them all concurrently and clears them.

| Method | Description |
| :--- | :--- |
| `read` | Read an asset by its identifier or path. |
| `edit` | Start a chain with POST `edit` saving one or more modified assets. |
| `delete` | Delete an asset. |
| `create` | Create a new asset from a payload. |
| `copy` | Copy an asset to a destination container. |
| `move` | Move an asset to a destination container. |
| `publish` | Publish or unpublish an asset. |
| `search` | Search for assets across a site using search parameters. |
| `checkIn` | Check in a checked-out working copy with a comment. |
| `checkOut` | Check out an asset to create a working copy. |
| `listSites` | List available sites. |
| `readAudits` | Read audit logs based on audit parameters. |
| `listSubscribers` | List subscribers for an asset. |
| `siteCopy` | Copy an entire site. |
| `readAccessRights` | Read access control entries and rights for an asset. |
| `editAccessRights` | Edit access control rights and entries. |
| `readWorkflowSettings` | Read workflow configuration settings for an asset. |
| `editWorkflowSettings` | Edit workflow configuration settings. |
| `listMessages` | List messages in the user inbox. |
| `markMessage` | Mark an inbox message with a specific status. |
| `deleteMessage` | Delete a message from the inbox. |
| `readPreferences` | Read user preferences. |
| `editPreference` | Edit a user preference. |
| `readWorkflowInformation` | Read active workflow information and steps for an asset. |
| `performWorkflowTransition` | Perform a workflow action or transition. |

For full method signatures and options, see [the API reference](../operations/operations.md).

---

## Operation chains

An operation chain represents an ordered list of steps consisting of operations and callbacks. Each step receives the previous step's result. Nothing executes until the batch is explicitly submitted via `submit_requests()`, and a callback returning `None` acts as a side effect, passing the previous result through unchanged.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

def report(asset):
    print(f"Inspected: {asset.internal_type}")
    return asset

with Cascade(environment_variables) as cascade:
    page_id = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
    cascade.operations.read(page_id).then(report)
    results = cascade.submit_requests()
```

---

## Editing with callbacks

The `edit` operation accepts an `Asset`, a list of `Asset`s, or a callable returning an `Asset` or list of `Asset`s. The callable form is the usual pattern in a `read → then(transform) → edit` pipeline, receiving the previous node's result when the chain executes. Each asset's own id, path, and site fields are used to determine its per-request identifier automatically.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType, Asset

def rewrite(asset: Asset) -> Asset:
    return asset

with Cascade(environment_variables) as cascade:
    page_id = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
    cascade.operations.read(page_id).then(rewrite).edit(rewrite)
    results = cascade.submit_requests()
```

---

## Batch execution

When an identifier-taking operation receives a list of identifiers, it fans out into one independent chain per identifier (Approach A). Any further chained methods like `.then()` or `.edit()` are automatically applied to every generated chain. Chains run concurrently while steps inside each individual chain stay strictly sequential, meaning a failure on one chain will never halt or affect the execution of others.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

with Cascade(environment_variables) as cascade:
    p1 = IdentifierType(identifier="11111111-1111-1111-1111-111111111111", asset_type="page")
    p2 = IdentifierType(identifier="2222222-2222-2222-2222-222222222222", asset_type="page")
    
    cascade.operations.read([p1, p2]).then(lambda a: a)
    results = cascade.submit_requests()
```

---

## Result handling

Submitting a batch returns a `ChainResults` container holding one entry per chain in creation-order, along with computed `.success` and `.failed` lists. Callers do not need `try/except` blocks for routine API failures; errors are caught gracefully and recorded as value objects (`CascadeError` or `ChainFailure`) on the respective chain results.

```python
with Cascade(environment_variables) as cascade:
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

The library provides a global `script_log` helper for writing custom notes directly into the run's logfile and console output. It can be called from anywhere inside or outside an active session context, and handles data formatting safely.

```python
from cascade_cms.utils.extension import script_log

script_log.log_note("Starting batch migration tasks for selected assets.")
```

---

## Identifiers

Assets can be addressed in Cascade using either their UUID identifier combined with their asset type via `IdentifierType`, or via path-based structures. Helpers like `to_identifier` and `to_identifiers` transform raw dictionaries from API responses into validated identifier objects.

```python
from cascade_cms.cmstypes import IdentifierType
from cascade_cms.utils.extension import to_identifier

raw_data = {"id": "12345678-1234-5678-1234-567812345678", "type": "page"}
identifier = to_identifier(raw_data)
```

---

## Next Steps

Explore the [Examples](../examples/main-patterns.md) section for task-oriented recipes or visit [Advanced](../advanced/index.md) for deep-dives into custom logging and CPU-heavy callbacks.

<!-- synthesized-for: 3.10.2 -->
