# Main Patterns

These are common task-oriented recipes for the everyday asset workflow using version 3.10.2 of the library. Every recipe below assumes the following shared setup:

```python
from cascade_cms.cmstypes import Asset, IdentifierType, SearchInformation
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

identifier = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="folder")
page_a = IdentifierType(identifier="1234567890abcdef1234567890abcdef", asset_type="page")
page_b = IdentifierType(identifier="abcdef1234567890abcdef1234567890", asset_type="page")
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

A read request returns a `ChainResults` collection containing the loaded `Asset` objects. You can access the successfully retrieved items via `.success`.

---

## Edit and save

```python
def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(page_a, rewrite)
    results = cascade.submit_requests()

for failure in results.failed:
    print(f"Failed step {failure.step_name}: {failure.message}")
```

The edit step receives the transformed asset from the previous node and saves it back to Cascade. Failures for individual chains are captured in `.failed` without stopping other concurrent chains when using the default behavior.

---

## Publish

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(page_a, rewrite).publish(page_a)
    cascade.operations.publish(page_b)
    results = cascade.submit_requests()
```

When publishing after an edit, the publish operation runs on the same chain after the write completes. You can also trigger a publish on its own without passing a payload when using the default parameters.

---

## Search

```python
from cascade_cms.cmstypes import SearchInformation

with Cascade(environment_variables) as cascade:
    search_payload = SearchInformation(
        site_name="default",
        search_terms="news",
        search_fields=["title"],
        search_types=["page"]
    )
    cascade.operations.search(search_payload)
    results = cascade.submit_requests()

for match in results.success:
    for element in match.elements:
        print(element)
```

This uses the `SearchInformation` payload and `ListElements` result container imported from `cascade_cms.cmstypes`.

---

## Bulk operations

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read([page_a, page_b]).edit(page_a, rewrite).publish([page_a, page_b])
    results = cascade.submit_requests()

print(f"Success count: {len(results.success)}")
print(f"Failure count: {len(results.failed)}")
for failure in results.failed:
    print(f"Chain {failure.chain_index} failed at {failure.step_name}: {failure.message}")
```

Passing a list of identifiers to an operation fans the request out into a `ChainGroup` of independent, concurrently executed chains.

---

## Handling failures by category

```python
with Cascade(environment_variables, exit_on_failure=False) as cascade:
    cascade.operations.read(identifier)
    results = cascade.submit_requests(Asset)

for failure in results.failed:
    if failure.category == FailureCategory.CASCADE:
        print(f"API rejected request: {failure.message}")
    elif failure.category == FailureCategory.NETWORK:
        print(f"Network layer exception: {failure.message}")
    elif failure.category == FailureCategory.LIBRARY:
        print(f"Library error: {failure.message}")
    elif failure.category == FailureCategory.CALLBACK:
        print(f"Callback exception: {failure.message}")
```

Passing `exit_on_failure=False` to the `Cascade` constructor keeps longer-lived processes like an MCP server alive when errors occur, allowing you to inspect the `FailureCategory` (CASCADE, NETWORK, LIBRARY, or CALLBACK).

---

## Script logging

```python
from cascade_cms.utils.extension import script_log

with Cascade(environment_variables) as cascade:
    script_log.log_note("Starting batch synchronization job")
    cascade.operations.read(page_a)
    results = cascade.submit_requests()
    script_log.log_note("Batch job completed")
```

The script log helper can be imported and called directly from your script to record custom notes and run milestones.

<!-- synthesized-for: 3.10.2 -->
