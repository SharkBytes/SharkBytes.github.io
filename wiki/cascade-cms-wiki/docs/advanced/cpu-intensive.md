# CPU-Intensive Tasks

Synchronous callbacks run by default on the event loop via `OperationChain.execute()`, `OperationChain.execute_async()`, or `Cascade.submit_requests()`. Placing heavy computation in these callbacks can block the event loop and slow down the entire batch of concurrent requests. Handing a `ProcessPoolExecutor` to the library moves that work off the main thread and into separate worker processes.

---

## When to Use `ProcessPoolExecutor`

* Resizing, compressing, or transforming high-resolution images retrieved from Cascade CMS.
* Parsing massive XML, JSON, or text payloads off the network.
* Running heavy regular expressions or deep AST transformations over large HTML bodies.
* Light metadata adjustments or simple property lookups that do not require process isolation (use default thread execution for these instead).

---

## Example

```python
from concurrent.futures import ProcessPoolExecutor
from os import cpu_count
from cascade_cms.cmstypes import Asset
from cascade_cms.wrapper import Cascade

# CPU-bound callback defined at module level for pickling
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
        cascade.operations.read(identifier).then(optimize_image)
        # Pass the executor to submit_requests for CPU-bound task execution
        results = cascade.submit_requests(executor=executor)
```

---

## Pickling Constraint

Callbacks executed in a `ProcessPoolExecutor` must be **defined at module level**. Python's `multiprocessing` serializes functions via `pickle`, which cannot handle:

- Lambda functions
- Nested/inner functions defined inside another function or class method
- Closures that capture local variables

```python
# ✗ Incorrect: Lambda functions cannot be pickled and will raise an error
cascade.operations.read(identifier).then(lambda asset: optimize_image(asset))

# ✓ Correct: Module-level functions are picklable
cascade.operations.read(identifier).then(optimize_image)
```

---

## `ProcessPoolExecutor` vs `ThreadPoolExecutor`

The process pool provides true parallelism and separate memory spaces, but requires picklable callbacks and introduces overhead for task serialization. The thread pool shares memory and requires no pickling, but the Global Interpreter Lock (GIL) prevents CPU-bound Python work from running concurrently. Use `ThreadPoolExecutor` for I/O-bound work and `ProcessPoolExecutor` for CPU-bound transformations.

---

## Performance Considerations

The process startup cost and serialization overhead can outweigh the benefits for very fast, lightweight callbacks. Additionally, network concurrency remains bound by the driver's maximum request limit (`MAX_REQUESTS = 50`), regardless of which executor you choose.

<!-- synthesized-for: 3.10.2 -->
