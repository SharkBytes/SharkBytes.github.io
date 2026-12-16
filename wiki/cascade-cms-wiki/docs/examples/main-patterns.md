# Main Patterns

These are common recipes for everyday asset workflows using cascade-cms-rest version 3.10.2.

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import Asset, IdentifierType, Path, SearchInformation, publishInformation
from cascade_cms.utils.failures import FailureCategory

environment_variables = {
    "API_KEY": "your-api-key",
    "CASCADE_URL": "https://cascade.example.com/api/v1",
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

A read operation returns a dynamic `Asset` wrapper instance containing the raw payload dictionary. The `.success` property on the returned `ChainResults` filters out any chains that encountered errors.

---

## Edit and save

```python
def rewrite(asset: Asset):
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(rewrite).publish(page_a)
    results = cascade.submit_requests()

for failure in results.failed:
    print(f"Failed at step {failure.step} ({failure.step_name}): {failure.message}")
```

The `edit` step automatically uses the asset's own identifier fields from the preceding read step to target the correct resource. Passing a callable transforms the asset in-flight before the writeback payload is built.

---

## Publish

```python
# Publish after edit in the same chain
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(rewrite).publish(page_a, publishInformation(unpublish=False))
    results = cascade.submit_requests()

# Publish on its own
with Cascade(environment_variables) as cascade:
    cascade.operations.publish(page_b)
    results = cascade.submit_requests()
```

You can pass an optional `publishInformation` payload to control publishing parameters such as whether to unpublish.

---

## Search

```python
search_payload = SearchInformation(
    siteName="default",
    searchTerms="keyword",
    searchFields=["name", "title"],
    searchTypes=["page"]
)

with Cascade(environment_variables) as cascade:
    cascade.operations.search(search_payload)
    results = cascade.submit_requests()

for res in results.success:
    for element in res.elements:
        print(element)
```

The search payload uses `SearchInformation` imported from `cascade_cms.cmstypes`, and the search results return a `ListElements` container whose matched items populate `.elements`.

---

## Bulk operations

```python
identifiers = [page_a, page_b]

with Cascade(environment_variables) as cascade:
    cascade.operations.read(identifiers).then(rewrite).edit(rewrite).publish(identifiers)
    results = cascade.submit_requests()

print(f"Success: {len(results.success)}, Failed: {len(results.failed)}")
for failure in results.failed:
    print(f"Identifier {failure.identifier} failed with category {failure.category}: {failure.message}")
```

Passing a sequence of identifiers to operations like `read` automatically fans out the work into independent chains, producing a collection of results that can be processed collectively.

---

## Handling failures by category

```python
with Cascade(environment_variables, exit_on_failure=False) as cascade:
    cascade.operations.read(page_a).delete(page_a)
    results = cascade.submit_requests()

cascade_errors = [f for f in results.failed if f.category == FailureCategory.CASCADE]
network_errors = [f for f in results.failed if f.category == FailureCategory.NETWORK]
library_errors = [f for f in results.failed if f.category == FailureCategory.LIBRARY]
callback_errors = [f for f in results.failed if f.category == FailureCategory.CALLBACK]

print(f"Cascade: {len(cascade_errors)}, Network: {len(network_errors)}, Library: {len(library_errors)}, Callback: {len(callback_errors)}")
```

Setting `exit_on_failure=False` allows long-lived processes (like workers or servers) to inspect failure categories (`CASCADE`, `NETWORK`, `LIBRARY`, `CALLBACK`) without terminating execution prematurely.

---

## Script logging

```python
from cascade_cms.utils.extension import script_log

with Cascade(environment_variables) as cascade:
    script_log.log_note("Starting batch synchronization script.")
    cascade.operations.read(page_a)
    results = cascade.submit_requests(Asset)
    script_log.log_note("Batch synchronization script completed.")
```

The `script_log` helper instance can be called directly within your scripts to append custom notes to the execution logfile.

<!-- synthesized-for: 3.10.2 -->
