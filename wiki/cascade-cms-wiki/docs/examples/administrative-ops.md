# Administrative Operations: Messages & Preferences

These operations manage the signed-in user's inbox and preferences rather than CMS assets, and follow the same session → operations → submit flow as [Main Patterns](main-patterns.md).

---

## Messages: list, mark, delete

```python
from cascade_cms import Cascade

with Cascade(environment_variables) as cascade:
    cascade.operations.listMessages()
    results = cascade.submit_requests()
    messages = results.success[0].elements

    # Mark the first message and delete the second in a subsequent batch
    cascade.operations.markMessage(messages[0])
    cascade.operations.deleteMessage(messages[1])
    cascade.submit_requests()
```

The `markMessage` and `deleteMessage` steps take a `Message` object as input and return `CascadeSuccess` upon completion.

---

## Preferences: read, edit

```python
from cascade_cms import Cascade
from cascade_cms.cmstypes import preference

with Cascade(environment_variables) as cascade:
    cascade.operations.readPreferences()
    results = cascade.submit_requests()

    cascade.operations.editPreference(preference(name="my-preference", value="new-value"))
    cascade.submit_requests()
```

Reading preferences returns a `SimplePayload` container, and preferences are updated individually via the `editPreference` operation taking a `preference` payload.

---

See [Main Patterns](main-patterns.md) for reading, editing, publishing and searching assets.

<!-- synthesized-for: 3.10.2 -->
