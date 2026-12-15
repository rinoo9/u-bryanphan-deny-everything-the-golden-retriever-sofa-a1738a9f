# Deny Everything: The Golden Retriever Sofa Cushion Contest

[![make.fun](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/competitions/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/rinoo9/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/rank.svg)](https://make.fun/competitions/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/rinoo9/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/reward.svg)](https://make.fun/competitions/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

An editorial cartoon of a golden retriever sitting upright on a teal sofa,
one paw raised in solemn denial, stuffing on its head and still in its
mouth, beside the torn orange cushion it has allegedly never seen:
"I HAVE NEVER SEEN THAT CUSHION."

`main.py` is pure Python standard library — its own rasterizer (ellipses,
polygons, thick lines, a tiny 5x7 bitmap font) draws the scene into an RGB
framebuffer, and a hand-rolled PNG encoder (zlib + CRC) writes a
deterministic 1024x1024 `entry.png` to `$MAKEFUN_OUTPUT_DIR`
(default `/output`), mode `0644`. No Pillow, no third-party packages.

## Run

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
```

## License

MIT — see [LICENSE](LICENSE).
