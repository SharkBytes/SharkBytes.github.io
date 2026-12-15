# Main Patterns

These are common recipes for everyday asset workflows using cascade-cms-rest version 3.10.2, assuming the standard initialization and setup below.

```python
from cascade_cms.cmstypes import Asset, IdentifierType, Path, SearchInformation
from cascade_cms.utils.extension import script_log
from cascade_cms.utils.failures import FailureCategory
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "your-api-key",
    "CASCADE_URL": "https://cascade.example.com/api/v1",
    "SERVER": "prod",
}

page_a = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="page")
page_b = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d1", asset_type="page")
old_page = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d2", asset_type="page")
```

---

## Read a single asset

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a)
    results = cascade.submit_requests(Asset)
    
    for asset in results.success:
        print(asset.internal_type)
```

A read operation fetches the asset payload from Cascade, returning a dynamic `Asset` wrapper instance on success.

---

## Edit and save

```python
def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).then(rewrite).edit(page_a)
    results = cascade.submit_requests()
    
    for failure in results.failed:
        print(f"Failed on step {failure.step}: {failure.message}")
```

The `edit` step infers which asset to save directly from the payload or the previous node's output in the chain.

---

## Publish

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).then(rewrite).edit(page_a).publish(page_a)
    cascade.operations.publish(page_b)
    results = cascade.submit_requests()
```

You pass a `publishInformation` payload only when custom options like unpublish behavior need to be explicitly configured.

---

## Search

```python
search_info = SearchInformation(
    site_name="Default",
    search_terms="news",
    search_fields=["title", "summary"],
    search_types=["page"]
)

with Cascade(environment_variables) as cascade:
    cascade.operations.search(search_info)
    results = cascade.submit_requests()
    
    for element in results.success:
        for match in element.elements:
            print(match)
```

The search payload (`SearchInformation`) and resulting list elements container (`ListElements`) are imported directly from `cascade_cms.cmstypes`.

---

## Bulk operations

```python
identifiers = [page_a, page_b]

with Cascade(environment_variables) as cascade:
    cascade.operations.read(identifiers).then(rewrite).edit(identifiers).publish(identifiers)
    results = cascade.submit_requests()
    
    print(f"Success: {len(results.success)}, Failed: {len(results.failed)}")
    for failure in results.failed:
        print(f"Identifier {failure.identifier} failed: {failure.message}")
```

Passing a sequence of identifiers to an operation fans the call out into independent chains processed concurrently.

---

## Handling failures by category

```python
with Cascade(environment_variables, exit_on_failure=False) as cascade:
    cascade.operations.read(old_page)
    results = cascade.submit_requests(Asset)

    cascade_errors = [f for f in results.failed if f.category == FailureCategory.CASCADE]
    network_errors = [f for f in results.failed if f.category == FailureCategory.NETWORK]
    library_errors = [f for f in results.failed if f.category == FailureCategory.LIBRARY]
    callback_errors = [f for f in results.failed if f.category == FailureCategory.CALLBACK]
```

Disabling `exit_on_failure` keeps long-lived processes alive (such as an MCP server), with categories identifying whether failures stemmed from API rejections, network drops, library parsing issues, or user callback code.

---

## Script logging

```python
script_log.log_note("Starting batch synchronization job.")

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a)
    results = cascade.submit_requests(Asset)

script_log.log_note("Batch synchronization job completed.")
```

The `script_log` helper is imported directly from `cascade_cms.utils.extension` and can be called anywhere in your script to write notes to the run's log.

<!-- synthesized-for: 3.10.2 -->
