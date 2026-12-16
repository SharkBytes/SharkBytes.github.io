# Main Patterns

Here are common recipes for everyday asset workflows using version 3.10.2 of the library, assuming the following shared setup:

```python
from cascade_cms.cmstypes import Asset, IdentifierType, Path, SearchInformation, publishInformation
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "your-api-key",
    "CASCADE_URL": "https://cascade.example.com/api/v1",
    "SERVER": "prod",
}

identifier = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="folder")
page_a = Path(path="/folder/page-a", asset_type="page")
page_b = Path(path="/folder/page-b", asset_type="page")
old_page = IdentifierType(identifier="e868f539ac1001062cfa029c4c5df4d0", asset_type="page")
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

A read operation returns an `Asset` wrapper instance containing the raw underlying dictionary data. Unpacking the result via `.success` provides access to successfully retrieved assets.

---

## Edit and save

```python
def rewrite(asset):
    return asset

with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(page_a, rewrite)
    results = cascade.submit_requests()
    
    for failure in results.failed:
        print(f"Failed at step {failure.step}: {failure.message}")
```

The edit step inspects the asset's own fields to automatically determine its identifier payload. Passing a callback to `.edit()` allows you to transform the asset received from the previous `read` step before writing it back.

---

## Publish

```python
with Cascade(environment_variables) as cascade:
    cascade.operations.read(page_a).edit(page_a, rewrite).publish(page_a, publishInformation(unpublish=True))
    cascade.operations.publish(page_b, publishInformation(unpublish=False))
    results = cascade.submit_requests()
```

You pass a `publishInformation` payload to control parameters like unpublish settings during a publish step.

---

## Search

```python
with Cascade(environment_variables) as cascade:
    search_payload = SearchInformation(
        siteName="Default",
        searchTerms="news",
        searchFields=["name", "title"],
        searchTypes=["page"]
    )
    cascade.operations.search(search_payload)
    results = cascade.submit_requests()
    
    for res in results.success:
        print(res.elements)
```

The search payload is built using `SearchInformation` and executed through `cascade.operations.search()`, returning a `ListElements` result container imported from `cascade_cms.cmstypes`.

---

## Bulk operations

```python
with Cascade(environment_variables) as cascade:
    identifiers = [page_a, page_b]
    cascade.operations.read(identifiers).edit(rewrite).publish()
    results = cascade.submit_requests()

    print(f"Success count: {len(results.success)}")
    print(f"Failure count: {len(results.failed)}")
    for failure in results.failed:
        print(f"Chain {failure.chain_index} failed in category {failure.category}: {failure.message}")
```

Passing a sequence of identifiers instead of a single identifier automatically fans out the fluent builder call into independent `ChainGroup` operations.

---

## Handling failures by category

```python
from cascade_cms.utils.failures import FailureCategory

with Cascade(environment_variables, exit_on_failure=False) as cascade:
    cascade.operations.read(identifier)
    results = cascade.submit_requests(Asset)

    for failure in results.failed:
        if failure.category == FailureCategory.CASCADE:
            print(f"API rejected request: {failure.message}")
        elif failure.category == FailureCategory.NETWORK:
            print(f"Network error occurred: {failure.message}")
        elif failure.category == FailureCategory.LIBRARY:
            print(f"Library/parsing error: {failure.message}")
        elif failure.category == FailureCategory.CALLBACK:
            print(f"User callback exception: {failure.message}")
```

Setting `exit_on_failure=False` prevents the context manager from raising exceptions on failure, making it ideal for long-running processes or MCP servers where failures must be handled gracefully by category (`CASCADE`, `NETWORK`, `LIBRARY`, or `CALLBACK`).

---

## Script logging

```python
from cascade_cms.utils.extension import script_log

with Cascade(environment_variables) as cascade:
    script_log.log_note("Starting batch synchronization job")
    cascade.operations.read(identifier)
    results = cascade.submit_requests(Asset)
    script_log.log_note("Batch synchronization completed")
```

The `script_log` helper instance can be called directly from anywhere within your script to append custom notes to the execution logfile.

<!-- synthesized-for: 3.10.2 -->
