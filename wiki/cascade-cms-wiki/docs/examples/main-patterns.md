# Main Patterns

These are common recipes for everyday asset workflows using version 3.10.2 of the `cascade_cms` library, assuming the shared setup block below for imports, environment variables, and sample asset identifiers:

```python
from cascade_cms.cmstypes import Asset, IdentifierType, Path, SearchInformation
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

identifier = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="folder")
page_a = Path(path="/_folder/page-a", asset_type="page")
page_b = Path(path="/_folder/page-b", asset_type="page")
old_page = Path(path="/_folder/old-page", asset_type="page")
```

---

## Read a single asset

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(identifier)
    results = cascade.submit_requests(Asset)
    for asset in results.success:
        print(asset.internal_type)
```

A read operation returns an `Asset` wrapper instance containing the raw JSON payload internally. `results.success` yields only the successfully retrieved assets from the batch.

---

## Edit and save

```python
def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).then(rewrite).edit(payload=rewrite)
    results = cascade.submit_requests()
```

The `edit` step automatically derives the identity of the asset being saved from the payload or the previous node. If any chain in the batch fails, execution is halted on exit and recorded via `.failed`.

---

## Publish

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(payload=rewrite).publish(page_a)
    cascade.operations.publish(page_b)
    results = cascade.submit_requests()
```

Pass a `publishInformation` payload to the publish step when you need to configure unpublish options; otherwise, omitting it defaults to the standard publish call.

---

## Search

```python
search_payload = SearchInformation(
    site_name="default",
    search_terms="news",
    search_fields=["title", "keywords"],
    search_types=["page"]
)

with Cascade(environment_variables) as cascade:
    cascade.operations.search(search_payload)
    results = cascade.submit_requests()
    for element in results.success[0].elements:
        print(element)
```

The search payload is a `SearchInformation` instance imported from `cascade_cms.cmstypes`, and the search results are returned inside a `ListElements` container.

---

## Bulk operations

```python
identifiers = [page_a, page_b]

with Cascade(environment_variables) as cascade:
    cascade.operations.read(identifiers).then(rewrite).edit(payload=rewrite).publish(identifiers)
    results = cascade.submit_requests()

print(f"Success: {len(results.success)}, Failed: {len(results.failed)}")
for failure in results.failed:
    print(f"Chain {failure.chain_index} failed at step {failure.step}: {failure.message}")
```

Passing a sequence of identifiers instead of a single identifier to an operation automatically fans out the work into independent `ChainGroup` chains, executing them concurrently while tracking failures individually.

---

## Handling failures by category

```python
with Cascade(environment_variables, exit_on_failure=False) as cascade:
    cascade.operations.read(old_page)
    results = cascade.submit_requests(Asset)

cascade_errors = [f for f in results.failed if f.category == "CASCADE"]
network_errors = [f for f in results.failed if f.category == "NETWORK"]
library_errors = [f for f in results.failed if f.category == "LIBRARY"]
callback_errors = [f for f in results.failed if f.category == "CALLBACK"]

print(f"Cascade: {len(cascade_errors)}, Network: {len(network_errors)}")
```

Setting `exit_on_failure=False` prevents the context manager from raising on errors, allowing long-running background processes or MCP servers to inspect failure categories (`CASCADE`, `NETWORK`, `LIBRARY`, or `CALLBACK`) directly from the `results.failed` list.

---

## Script logging

```python
from cascade_cms.utils.extension import script_log

script_log.log_note("Starting batch synchronization script.")

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a)
    results = cascade.submit_requests(Asset)

script_log.log_note("Batch synchronization complete.")
```

The `script_log` helper instance can be imported directly from `cascade_cms.utils.extension` and called anywhere in your script to write notes or messages into the library's active logfile output.

<!-- synthesized-for: 3.10.2 -->
