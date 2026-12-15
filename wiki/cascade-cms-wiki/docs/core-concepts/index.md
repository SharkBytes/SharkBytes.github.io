# Core Concepts

Every Cascade CMS script is built around a single session object that provides an operations builder, enabling you to construct operation chains that run only when explicitly submitted, returning results as values. This page explains the core pieces every script relies on and how they fit together.

---

## The session entry point

The `Cascade` class is the context-manager entry point that ties together the logger, REST driver, and operations builder for a single script or session. (`CascadeWrapperBase` is an alias for `Cascade`, but `Cascade` is the preferred name). Failure handling is owned by this context manager: a `CascadeError`, network error, or library-side error stops only the chain it occurred on and is recorded on the returned `ChainResults`, while a broken batch raises `CascadeBatchError`. At `__exit__`, with `exit_on_failure=True` (the default), any recorded failure ends the script with a non-zero exit code, meaning code written after the `with` block does not run. You can pass `exit_on_failure=False` when embedding this in a longer-lived process (such as an MCP server) to have `__exit__` never raise, leaving results available as values via `.success` and `.failed`.

```python
from cascade_cms import Cascade

environment_variables = {
    "SERVER": "myserver",
    "API_KEY": "my-api-key",
    "CASCADE_URL": "https://cascade.example.com/api/v1"
}

with Cascade(environment_variables) as cascade:
    pass
```

### Constructor

```python
def __init__(self, environment_variables: EnvironmentVars, *, exit_on_failure: bool = True, debug: bool = False, log_file: str | None = None) -> None: ...
```

| Environment Key | Description |
| :--- | :--- |
| `SERVER` | The Cascade server hostname or identifier. |
| `API_KEY` | The API authentication key for accessing Cascade. |
| `CASCADE_URL` | The base URL for the Cascade REST API. |

* `exit_on_failure`: Controls whether `__exit__` exits the script with a non-zero code if any chain fails. Defaults to `True`.
* `debug`: Enables verbose logging when set to `True`. Defaults to `False`.
* `log_file`: Optional custom file path for writing operation logs. Defaults to `None`.

---

## Operations

The operations builder acts as a fluent interface where every method call starts a new chain and returns it rather than executing immediately.

| Method | Description |
| :--- | :--- |
| `read` | Reads an asset by identifier or path. |
| `create` | Creates a new asset using a payload. |
| `edit` | Saves one or more modified assets via a POST request. |
| `delete` | Deletes an asset. |
| `copy` | Copies an asset to a new container or name. |
| `move` | Moves an asset to a new container. |
| `publish` | Publishes or unpublishes an asset. |
| `search` | Searches for assets matching criteria. |
| `checkIn` | Checks in a checked-out asset with a comment. |
| `checkOut` | Checks out an asset to create a working copy. |
| `listSites` | Lists available sites. |
| `readAudits` | Reads audit records. |
| `listSubscribers` | Lists asset subscribers. |
| `siteCopy` | Copies an entire site. |
| `readAccessRights` | Reads access control rights for an asset. |
| `editAccessRights` | Updates access control rights. |
| `readWorkflowSettings` | Reads workflow settings for an asset. |
| `editWorkflowSettings` | Updates workflow settings. |
| `listMessages` | Lists inbox messages. |
| `markMessage` | Marks a message with a status. |
| `deleteMessage` | Deletes an inbox message. |
| `readPreferences` | Reads user preferences. |
| `editPreference` | Updates a single user preference. |
| `readWorkflowInformation` | Reads active workflow information for an asset. |
| `performWorkflowTransition` | Performs a workflow transition. |

For full method signatures and parameter details, see [the API reference](../operations/operations.md).

---

## Operation chains

An operation chain is an ordered sequence of steps consisting of operations and callbacks. Each step receives the previous step's result as its input, and nothing is executed until the batch is submitted via `submit_requests()`. A callback returning `None` is treated as a side effect, passing the previous result through unchanged.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

def report(asset):
    print(asset)
    return None

page_id = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_id).then(report)
    results = cascade.submit_requests()
```

---

## Editing with callbacks

The `.edit()` method accepts an asset, a list of assets, or a callable that produces an asset or list of assets from the previous node's result. Using a callable is the usual pattern in a pipeline (`read → then(transform) → edit`), where the transformed asset is written back automatically based on its own identifier fields.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

def rewrite(asset):
    return asset

page_id = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_id).then(rewrite).edit(rewrite)
    results = cascade.submit_requests()
```

---

## Batch execution

When an identifier-taking operation receives a list of identifiers, it automatically fans out into one independent chain per identifier (Approach A). Any subsequent `.then()` or operation calls are applied to every chain in the group. Chains run concurrently, while steps inside each chain remain strictly sequential, meaning one chain's failure does not affect or halt the others.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import IdentifierType

page_one = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
page_two = IdentifierType(identifier="87654321-4321-8765-4321-876543210987", asset_type="page")

with Cascade(environment_variables) as cascade:
    cascade.operations.read([page_one, page_two]).then(report)
    results = cascade.submit_requests()
```

---

## Result handling

Submitting requests returns a `ChainResults` object containing one result per chain in chain-creation order. It includes `.success` (results from chains that completed successfully) and `.failed` (a list of `ChainFailure` records naming the exact step and failure category). As the code facts and docstrings note, results are returned as values (such as a `CascadeError` or exception) rather than being re-raised or wrapped in exceptions during normal execution, so callers do not need try/except blocks to catch chain failures.

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_id)
    results = cascade.submit_requests()

    for success_res in results.success:
        print("Success:", success_res)

    for failure_rec in results.failed:
        print(f"Failed at step {failure_rec.step} ({failure_rec.step_name}): {failure_rec.message}")
```

For more details, see [Result Handling](../getting-started/result-handling.md).

---

## Script logging

The `script_log` helper allows you to write your own custom notes and diagnostic messages directly into the run's log file. It can be called from anywhere in your script, safely handles being called outside an active session, and automatically redacts sensitive data.

```python
from cascade_cms.utils.extension import script_log

script_log.log_note("Starting custom asset migration process.")
```

---

## Identifiers

Assets can be addressed in two primary ways: by an explicit asset ID and type using `IdentifierType`, or via path-based references. API responses containing raw dictionaries can be converted into robust identifier objects using `to_identifier` or `to_identifiers`.

```python
from cascade_cms.cmstypes import IdentifierType, Path
from cascade_cms.utils.extension import to_identifier, to_identifiers

identifier = IdentifierType(identifier="12345678-1234-5678-1234-567812345678", asset_type="page")
path_ref = Path(path="/about", asset_type="page", site_name="default")

raw_dict = {"id": "12345678-1234-5678-1234-567812345678", "type": "page"}
parsed_id = to_identifier(raw_dict)
parsed_list = to_identifiers([raw_dict])
```

---

## Next Steps

Head over to [Examples](../examples/main-patterns.md) for practical, task-oriented recipes and [Advanced](../advanced/index.md) for deeper dives into logging and CPU-heavy callbacks.

<!-- synthesized-for: 3.10.2 -->
