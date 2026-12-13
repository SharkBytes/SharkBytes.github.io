# Administrative Operations: Messages & Preferences

These administrative operations manage the signed-in user's inbox and account preferences rather than CMS assets. They follow the same session → operations → submit flow as [Main Patterns](main-patterns.md).

---

## Messages: list, mark, delete

```python
from cascade_cms.cmstypes import Message, ListElements
from cascade_cms.wrapper import Cascade

with Cascade(environment_variables) as cascade:
    cascade.operations.listMessages()
    results = cascade.submit_requests(ListElements)
    
    inbox = results.success[0]
    first_message = inbox.elements[0]
    second_message = inbox.elements[1]

with Cascade(environment_variables) as cascade:
    cascade.operations.markMessage(first_message)
    cascade.operations.deleteMessage(second_message)
    results = cascade.submit_requests()
```

The `markMessage` and `deleteMessage` steps take a `Message` object as input and return `CascadeSuccess` upon completion.

---

## Preferences: read, edit

```python
from cascade_cms.cmstypes import preference, SimplePayload
from cascade_cms.wrapper import Cascade

with Cascade(environment_variables) as cascade:
    cascade.operations.readPreferences()
    results = cascade.submit_requests(SimplePayload)

with Cascade(environment_variables) as cascade:
    pref = preference(name="dateFormat", value="YYYY-MM-DD")
    cascade.operations.editPreference(pref)
    results = cascade.submit_requests()
```

The `readPreferences` operation returns a `SimplePayload` containing the user preferences. Preferences are updated individually via the `editPreference` operation using the `preference` payload type rather than in bulk.

---

See [Main Patterns](main-patterns.md) for reading, editing, publishing and searching assets.

<!-- synthesized-for: 3.10.2 -->
