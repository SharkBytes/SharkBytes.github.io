# CPU-Intensive Tasks

Synchronous callbacks run by default on the event loop, which can block network concurrency if they perform heavy computations. Moving this work to a `ProcessPoolExecutor` isolates heavy tasks in worker processes, keeping the event loop responsive.

---

## When to Use `ProcessPoolExecutor`

* Resizing or transcoding binary image data loaded from Cascade assets.
* Parsing, validating, or transforming massive XML/JSON files attached to pages.
* Running intensive regular expressions or natural language processing over large HTML bodies.
* Light property modifications or simple logger callbacks, which run fast enough in-place on the event loop without needing a process pool.

---

## Example

```python
from concurrent.futures import ProcessPoolExecutor
from os import cpu_count
from cascade_cms.cmstypes import Asset
from cascade_cms.wrapper import Cascade

# Module-level function for pickling compatibility
def optimize_image(asset: Asset) -> Asset:
    # Heavy image processing logic goes here
    return asset

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

with Cascade(environment_variables) as cascade:
    # Create a process pool using available CPU cores
    with ProcessPoolExecutor(max_workers=cpu_count()) as executor:
        cascade.operations.read(id).then(optimize_image)
        # Pass the executor to submit_requests
        results = cascade.submit_requests(Asset, executor=executor)
```

---

## Pickling Constraint

Callbacks executed in a `ProcessPoolExecutor` must be **defined at module level**. Python's `multiprocessing` serializes functions via `pickle`, which cannot handle:

- Lambda functions
- Nested/inner functions defined inside another function or class method
- Closures that capture local variables

```python
# ✗ Raises a pickling error at runtime: lambdas cannot be pickled
cascade.operations.read(id).then(lambda asset: asset)

# ✓ Correct: module-level function reference
cascade.operations.read(id).then(optimize_image)
```

---

## `ProcessPoolExecutor` vs `ThreadPoolExecutor`

The process pool provides true parallelism across multiple CPU cores with separate memory spaces, but requires all callbacks to be top-level and picklable, and incurs inter-process communication overhead. Conversely, a thread pool shares memory and requires no pickling, but the Global Interpreter Lock (GIL) prevents CPU-bound Python code from executing in parallel. When no executor is specified, the library defaults to a `ThreadPoolExecutor` for I/O-bound tasks. Use a `ThreadPoolExecutor` for network-heavy or I/O-bound work, and a `ProcessPoolExecutor` for CPU-bound computations.

---

## Performance Considerations

Worker process start-up and inter-process communication overhead can sometimes outweigh the computational benefits for very fast callbacks. Additionally, total network concurrency remains bounded by the driver's request limit of `MAX_REQUESTS = 50` regardless of which executor you use.

<!-- synthesized-for: 3.10.2 -->
