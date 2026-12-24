# Storage

Values that stay on the device between launches, stored under string keys. For a
setting that a component shows, start with
[`use_persisted_state`][pythonnative.use_persisted_state]. Use
[`AsyncStorage`][pythonnative.AsyncStorage] from everywhere else.

Neither is encrypted. Put tokens and passwords in
[`SecureStore`][pythonnative.SecureStore], and larger data in files with
[`FileSystem`][pythonnative.FileSystem].

::: pythonnative.storage
    options:
      show_root_heading: false
      show_root_toc_entry: false

## See also

- [Managing state](../guides/state.md): which state to persist
