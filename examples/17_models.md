---
title: "3D models"
subtitle: "Example 17: the `model` fence"
abstract: "STL and OBJ models shown with Online3DViewer, with a placeholder in other output formats."
---

# A model file

`src` is a file next to the document. The model is stored inside the HTML page, so it opens from a
file without a web server. Drag to turn, scroll to zoom.

```model {#fig-torus}
src: data/torus.stl
caption: A torus (binary STL)
color: "#2563eb"
height: 380
```

Other formats work the same way; list the model first, then any `.mtl`, `.bin` or texture files:

```model
src: data/pyramid.obj
caption: A square pyramid (OBJ)
background: "#f3f4f6"
```

STEP, IGES and BREP files are read with occt-import-js, which ships with MathMark; browsers only
allow that when the page is served over HTTP (`python -m http.server`), not from a `file:` address.
