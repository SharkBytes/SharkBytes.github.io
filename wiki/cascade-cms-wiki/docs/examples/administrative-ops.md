# Administrative Operations: Messages & Preferences

These operations manage the signed-in user's inbox and preferences rather than CMS assets, and follow the same session → operations → submit flow as [Main Patterns](main-patterns.md).

---

## Messages: list, mark, delete

```python
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

with Cascade(environment_variables) as cascade:
    cascade.operations.listMessages()
    results = cascade.submit_requests()
    messages = results.success[0].elements

with Cascade(environment_variables) as cascade:
    cascade.operations.markMessage(messages[0])
    cascade.operations.deleteMessage(messages[1])
    cascade.submit_requests()
```

The `markMessage` and `deleteMessage` steps take a `Message` object as their input payload and return a `CascadeSuccess` response upon completion.

---

## Preferences: read, edit

```python
from cascade_cms.cmstypes import preference
from cascade_cms.wrapper import Cascade

environment_variables = {
    "API_KEY": "...",
    "CASCADE_URL": "...",
    "SERVER": "prod",
}

with Cascade(environment_variables) as cascade:
    cascade.operations.readPreferences()
    cascade.operations.editPreference(preference(name="theme", value="dark"))
    results = cascade.submit_requests()
```

The `readPreferences` operation returns a container of current user preferences, and preferences are updated individually via the `editPreference` operation using the `preference` payload.

---

See [Main Patterns](main-patterns.md) for reading, editing, publishing and searching assets.

<!-- synthesized-for: 3.10.2 -->
