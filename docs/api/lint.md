# Lint

The checks behind [`pn lint`](cli.md#pn-lint), for running them from a test or an
editor.

```python
from pythonnative.lint import lint_paths

for finding in lint_paths(["app"]):
    print(finding.format())
```

::: pythonnative.lint
    options:
      show_root_heading: false
      show_root_toc_entry: false

## See also

- [Linting](../guides/linting.md): what each rule catches, and how to silence one
