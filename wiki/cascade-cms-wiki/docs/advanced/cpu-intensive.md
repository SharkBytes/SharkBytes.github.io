# CPU-Intensive Tasks

By default, synchronous callbacks run on the main event loop thread via `submit_requests()` or `OperationChain.execute()`. When a callback performs heavy computation, it blocks that thread and slows down the entire concurrent batch. Handing a `ProcessPoolExecutor` to the batch offloads that work to separate worker processes, keeping the event loop responsive.

---

## When to Use `ProcessPoolExecutor`

* Resizing or transcoding high-resolution images retrieved from Cascade
* Parsing, transforming, or validating massive XML/HTML files or JSON trees
* Running complex regular expressions over large text bodies
* Heavy mathematical calculations or cryptographic hashing on asset payloads
* Light I/O-bound callbacks (e.g., small status logs, simple field updates) do not need it and run efficiently on the default thread pool executor.

---

## Example

```python
from concurrent.futures import ProcessPoolExecutor
from os import cpu_count
from cascade_cms.cmstypes import Asset
from cascade_cms.wrapper import Cascade

# Module-level callback required for pickling
def optimize_image(asset):
    # Perform heavy CPU-bound image manipulation here
    return asset

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

with Cascade(environment_variables) as cascade:
    # Create a process pool using available CPU cores
    with ProcessPoolExecutor(max_workers=cpu_count()) as executor:
        cascade.operations.read(identifier).then(optimize_image)
        # Pass the process pool executor to submit_requests
        results = cascade.submit_requests(Asset, executor=executor)
```

---

## Pickling Constraint

Callbacks executed in a `ProcessPoolExecutor` must be **defined at module level**. Python's `multiprocessing` serializes functions via `pickle`, which cannot handle:

- Lambda functions
- Nested/inner functions defined inside another function or class method
- Closures that capture local variables

```python
# ✗ Raises a pickling error at runtime:
cascade.operations.read(identifier).then(lambda asset: asset)

# ✓ Correct module-level function:
def my_callback(asset):
    return asset

cascade.operations.read(identifier).then(my_callback)
```

---

## `ProcessPoolExecutor` vs `ThreadPoolExecutor`

A `ProcessPoolExecutor` provides true parallelism by running tasks in separate Python processes with their own memory space, making it ideal for CPU-bound computations. However, it requires all callbacks and arguments to be picklable and incurs a serialization overhead per task. A `ThreadPoolExecutor`, which `submit_requests()` uses by default when no executor is specified, shares memory space and requires no pickling, making it lightweight and ideal for I/O-bound tasks, though Python's GIL prevents it from achieving true parallel execution for CPU-heavy code.

---

## Performance Considerations

For fast callbacks, the overhead of starting worker processes and pickling data between them can outweigh the performance benefit. Additionally, network and HTTP request concurrency is bounded by the driver's maximum request limit (`MAX_REQUESTS = 50`), regardless of which executor you choose.

<!-- synthesized-for: 3.10.2 -->
