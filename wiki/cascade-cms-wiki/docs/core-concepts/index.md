# Core Concepts

Every script in `cascade-cms-rest` is built around a unified mental model that connects a single session object to a fluent operations builder, deferred execution chains, explicit submission, and value-based results. This page explains the pieces every script is built from and how they fit together (session → operations → chains → submit → results).

---

## The session entry point

The primary session entry point is the `Cascade` class (also importable under its alias `CascadeWrapperBase`), which acts as a context manager tying together the logger, REST driver, and Operations builder for a single script/session. Failure handling is owned by this context manager, not the caller: a `CascadeError`, a network error, or a library-side error stops only the chain it occurred on and is recorded on the returned `ChainResults`, while a broken batch raises `CascadeBatchError`. At `__exit__`, with `exit_on_failure=True` (the default), any recorded failure ends the script with a non-zero exit code—code written after the `with` block does not run in that case. Pass `exit_on_failure=False` (e.g. when embedding this in a longer-lived process, such as an MCP server) to have `__exit__` never raise, keeping results available to the caller as values via `.success`/`.failed`.

```python
from cascade_cms import Cascade

environment_variables = {
    "SERVER": "myserver.example.com",
    "API_KEY": "secret-api-key",
    "CASCADE_URL": "http://myserver.example.com:8080/api/v1"
}

with Cascade(environment_variables) as cascade:
    pass
```

### Constructor

```python
def __init__(self, environmentVariables: EnvironmentVars | None = None, *, exit_on_failure: bool = True, log_dir: str | Path | None = None, debug: bool = False, driver: CascadeCMSRestDriver | None = None) -> None
```

| Key | Description |
| :--- | :--- |
| `SERVER` | The Cascade CMS server hostname or IP address. |
| `API_KEY` | The authentication API key for the Cascade instance. |
| `CASCADE_URL` | The base URL for the Cascade REST API endpoints. |

- `environmentVariables`: A dictionary matching the `EnvironmentVars` TypedDict containing server connection parameters.
- `exit_on_failure`: A boolean flag determining whether the context manager exits the script with a non-zero code if any chain fails.
- `log_dir`: Optional directory path to store operation logs.
- `debug`: Enables verbose logging output and request-level detail tracking.
- `driver`: Optional custom `CascadeCMSRestDriver` instance for executing requests.

---

## Operations

The `Operations` builder provides a fluent interface for Cascade CMS REST API requests. Every method call on it starts a **new** `OperationChain` and returns it, so further `.then()` or operation calls extend that chain rather than a shared queue. Chains are collected until `submit_requests()` runs them all concurrently and clears them.

| Method | Description |
| :--- | :--- |
| `read` | Read asset data by identifier or path. |
| `edit` | Save one or more modified assets via a POST request. |
| `delete` | Delete an asset with workflow and unpublish options. |
| `create` | Create a new asset using a payload. |
| `copy` | Copy an asset to a new container/name. |
| `move` | Move an asset to a new container. |
| `publish` | Publish or unpublish an asset. |
| `search` | Search for assets in a site using terms and fields. |
| `checkIn` | Check in a working copy asset with a comment. |
| `checkOut` | Check out an asset to create a working copy. |
| `listSites` | List all sites available in the CMS instance. |
| `readAudits` | Read audit logs matching specified parameters. |
| `listSubscribers` | List subscribers for an asset. |
| `siteCopy` | Copy an entire site configuration. |
| `readAccessRights` | Read access control lists and entries for an asset. |
| `editAccessRights` | Edit access control lists and entries for an asset. |
| `readWorkflowSettings` | Read workflow configurations for an asset. |
| `editWorkflowSettings` | Edit workflow configurations for an asset. |
| `listMessages` | List messages in the user inbox. |
| `markMessage` | Mark an inbox message with a state. |
| `deleteMessage` | Delete a message from the inbox. |
| `readPreferences` | Read user preferences. |
| `editPreference` | Edit a specific user preference. |
| `readWorkflowInformation` | Read active workflow instance information for an asset. |
| `performWorkflowTransition` | Perform a workflow transition action. |

For full method signatures and parameter details, see [the API reference](../operations/operations.md).

---

## Operation chains

An operation chain represents an ordered list of steps (requests and callbacks) executed in sequence for one asset. Every `cascade.operations.<op>()` call starts a chain; `.then()` and any further operation calls append to that chain. Nodes run strictly in order, each receiving the previous node's result, and the chain stops at the first failure. A callback returning `None` is treated as a side effect: the previous result carries through unchanged.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

def report(result):
    print("Result processed:", result)
    return None

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_identifier).then(report)
    results = cascade.submit_requests()
```

---

## Editing with callbacks

The `edit` operation accepts an asset, a list of assets, or a callable (or list of callables) producing them. The callable form is the usual one when transforming an asset read earlier in the chain: it is invoked with the previous node's result when the chain runs, allowing patterns like `read → then(transform) → edit` to write back the modified asset. Each asset's own ID, path, and site fields determine its per-request identifier.

```python
from cascade_cms import Cascade

def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_identifier).edit(rewrite)
    results = cascade.submit_requests()
```

---

## Batch execution

When an identifier-taking operation receives a list, it fans out into one independent chain per identifier (Approach A) rather than one chain covering all of them. Any subsequent `.then()` or operation calls are applied to every wrapped chain in a `ChainGroup`. Chains run concurrently while steps inside a stay sequential, ensuring a partial failure in a batch is reported per-asset instead of collapsing the entire operation set.

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read([id1, id2, id3]).then(report).edit(rewrite)
    results = cascade.submit_requests()
```

---

## Result handling

Submitting requests returns a `ChainResults` object containing one result per chain in creation order. The object provides `.success` (results from chains that completed without error) and `.failed` (a list of `ChainFailure` records naming the exact step and category). Callers do not need `try`/`except` blocks for routine API failures; failures are captured as values (`CascadeError` or exceptions) within the result set.

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_identifier)
    results = cascade.submit_requests()

    for success_item in results.success:
        print("Success:", success_item)

    for failure in results.failed:
        print(f"Chain {failure.chain_index} failed at step {failure.step}: {failure.message}")
```

For more details, see [Result Handling](../getting-started/result-handling.md).

---

## Script logging

The library provides a `script_log` helper for writing custom notes directly into the run's active log file. It can be called from anywhere inside or outside a session context, automatically redacting sensitive configuration values.

```python
from cascade_cms.utils.extension import script_log

script_log.log_note("Starting custom batch asset processing phase.")
```

---

## Identifiers

Assets can be addressed either by an explicit UUID identifier paired with an asset type, or by site and path information using path objects. Helper functions convert raw dictionary representations returned by API responses into structured identifier models.

```python
from cascade_cms.utils.extension import to_identifier, to_identifiers

raw_data = {"id": "12345678-1234-5678-1234-567812345678", "type": "page"}
identifier = to_identifier(raw_data)

folder_children = [{"id": "87654321-4321-8765-4321-87654321dcba", "type": "folder"}]
identifiers = to_identifiers(folder_children)
```

---

## Next Steps

For task-oriented recipes, check out [Examples](../examples/main-patterns.md), or review [Advanced](../advanced/index.md) for custom logging and CPU-heavy callbacks.

<!-- synthesized-for: 3.10.2 -->
