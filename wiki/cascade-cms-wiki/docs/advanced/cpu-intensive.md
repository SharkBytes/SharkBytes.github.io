# CPU-Intensive Tasks

By default, synchronous callbacks run on the event loop during chain execution. Heavy CPU work performed directly in these callbacks blocks the event loop and slows down the entire batch. Passing a process pool moves that computational work off the main thread and into separate worker processes.

---

## When to Use `ProcessPoolExecutor`

* Resizing or converting large image assets
* Parsing massive XML, JSON, or text files
* Running heavy regular expressions or string transformations over large HTML bodies
* Complex cryptographic or data-aggregation tasks
* Light I/O-bound callbacks (like small API calls or simple logging) that do not require process isolation and can run efficiently in the default thread pool.

---

## Example

```python
from concurrent.futures import ProcessPoolExecutor
from os import cpu_count
from cascade_cms.cmstypes import Asset
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

def optimize_image(asset: Asset) -> Asset:
    return asset

with Cascade(environment_variables) as cascade:
    with ProcessPoolExecutor(max_workers=cpu_count()) as executor:
        cascade.operations.read(id).then(optimize_image)
        results = cascade.submit_requests(executor=executor)
```

---

## Pickling Constraint

Callbacks executed in a `ProcessPoolExecutor` must be **defined at module level**. Python's `multiprocessing` serializes functions via `pickle`, which cannot handle:

- Lambda functions
- Nested/inner functions defined inside another function or class method
- Closures that capture local variables

```python
# ✗ Raises a pickle error at runtime:
cascade.operations.read(id).then(lambda asset: optimize(asset))

# ✓ Correct module-level definition:
def my_callback(asset):
    return optimize(asset)

cascade.operations.read(id).then(my_callback)
```

---

## `ProcessPoolExecutor` vs `ThreadPoolExecutor`

`ProcessPoolExecutor` provides true parallelism across multiple CPU cores using separate memory spaces, but requires all callback functions to be picklable and introduces inter-process communication overhead. `ThreadPoolExecutor` shares memory, requires no pickling, and has lower overhead, making it ideal for I/O-bound operations; however, Python's Global Interpreter Lock (GIL) prevents threads from running CPU-bound work in parallel. The library uses a `ThreadPoolExecutor` by default for I/O-bound work when no executor is specified. Use `ThreadPoolExecutor` for I/O tasks and `ProcessPoolExecutor` for heavy computations.

---

## Performance Considerations

Worker process start-up costs can outweigh any performance benefits for very fast callbacks. Additionally, network I/O concurrency remains bound by the driver's request limit regardless of the executor chosen, where `MAX_REQUESTS = 50`.

<!-- synthesized-for: 3.10.2 -->
