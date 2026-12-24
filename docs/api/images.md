# Images

Work with the platform's image cache directly. To show a picture, use the
[`Image`](components/image.md) component.

```python
import pythonnative as pn


async def prepare_gallery() -> None:
    await pn.Images.prefetch("https://example.com/photo.jpg")
    size = await pn.Images.get_size("https://example.com/photo.jpg")
    print(size.width, size.height)
```

::: pythonnative.native_modules.images
    options:
      show_root_heading: false
      show_root_toc_entry: false

## See also

- [Images, fonts, and icons](../guides/assets.md)
