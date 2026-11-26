---
title: "A Robot Arm Is More Than a Mesh"
subtitle: "3D engines, scene trees, transforms and model files"
lang: en
abstract: >
  Inspect an original three-part robot model, then reconstruct its parent-child
  relationships. A transform calculation explains why a tool follows its
  shoulder, while a small Three.js example connects geometry to a rendered scene.
---

# Geometry answers one question; a scene answers several

A mesh stores a surface through vertices and primitives. A scene adds objects,
transforms and relationships, and an engine organizes rendering and interaction.
Godot introduces scenes as trees of nodes [@godot]; Three.js exposes parent-child
relationships through `Object3D` [@three].
See [Godot's introduction](https://docs.godotengine.org/en/stable/getting_started/step_by_step/nodes_and_scenes.html)
and the [Three.js object reference](https://threejs.org/docs/pages/Object3D.html).

These are related abstractions, not identical APIs. Rendering a mesh does not
automatically add rigid-body physics, joint limits or collision handling.

```model {#fig-robot}
src: data/teaching-robot.gltf
poster: data/teaching-robot.png
caption: Original glTF teaching robot - a base, a raised boom and an orange tool
alt: A dark base supports a cyan boom tilted upward, with an orange tool at its end
height: 430
```

Drag [[#fig-robot]] to inspect the shape in HTML. The bundled model has no
animation: the shoulder is authored at 30 degrees. The model viewer displays
that pose; it does not run the JavaScript example later in this lesson.

# Read the tree as a set of coordinate systems

```mermaid {#fig-tree caption="The actual node hierarchy in the supplied glTF asset"}
flowchart TB
  W[World] --> B[Base mesh]
  W --> S[Shoulder pivot]
  S --> M[Boom mesh]
  S --> T[Tool mesh]
```

The base stays under `World`. The shoulder translates upward by 0.2 units and
rotates about the z-axis. The boom extends along its local x-axis; the tool node
is two units along the same axis. In [[#fig-tree]], changing the shoulder's
transform affects both descendants while leaving the base unchanged.

With column vectors, a child's world transform composes parent and local
transforms:

$$
M_{\mathrm{world,child}}
=M_{\mathrm{world,parent}}M_{\mathrm{local,child}}.
$$ {#eq-transform}

Order matters. Translating along a rotated local axis generally differs from
translating along a world axis and rotating afterwards.

For the tool node's local origin $(2,0,0)$, the 30-degree shoulder rotation
and 0.2-unit vertical offset give:

$$
x=2\cos(\pi/6)=\sqrt{3},\qquad
y=0.2+2\sin(\pi/6)=1.2,\qquad z=0.
$$ {#eq-tool}

This is the **node origin**, not the geometric centre of the orange box. Its mesh
extends a further 0.3 units along local x. Distinguishing origins from centres
prevents surprisingly common pivot bugs.

# Rebuild the relationship in Three.js

The following browser-module source uses the `three` package through a bundler.
Run `npm install three` in a separate demo project and place this in its entry
module. A scene and camera are supplied, so the program can render on its own.
It recreates the hierarchy; it does not import the glTF file.

```javascript {.numberLines title="robot_scene.js"}
import * as THREE from "three";

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf6f8fc);
const camera = new THREE.PerspectiveCamera(45, 720 / 460, 0.1, 100);
camera.position.set(4, 3, 5);
camera.lookAt(0.8, 0.7, 0);

function part(width, height, depth, color) {
  return new THREE.Mesh(
    new THREE.BoxGeometry(width, height, depth),
    new THREE.MeshStandardMaterial({ color })
  );
}

const base = part(0.9, 0.2, 0.9, 0x2e476e);
base.position.y = 0.1;
scene.add(base);

const shoulder = new THREE.Group();
shoulder.position.y = 0.2;
shoulder.rotation.z = Math.PI / 6;
scene.add(shoulder);

const boom = part(2, 0.16, 0.26, 0x1f99bd);
boom.position.x = 1;
shoulder.add(boom);

const tool = new THREE.Group();
tool.position.x = 2;
const toolMesh = part(0.3, 0.6, 0.4, 0xf59c2e);
toolMesh.position.x = 0.15;
tool.add(toolMesh);
shoulder.add(tool);

scene.add(new THREE.HemisphereLight(0xffffff, 0x526070, 3));
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(720, 460);
document.body.appendChild(renderer.domElement);
renderer.render(scene, camera);
```

Changing `shoulder.rotation.z` changes the pose. Call `renderer.render` again
after an update. For continuous animation, an engine loop would update state
and render repeatedly; it should also handle resizing and resource disposal.

# Choose a file for its information

| Format | Useful distinction in this lesson |
| --- | --- |
| STL | Triangles; no standard scene hierarchy or full material model |
| OBJ | Geometry with grouping and optional material references |
| glTF | Runtime asset structure with nodes, meshes and materials |
| GLB | Binary container for glTF data, often used to package resources together |

Khronos describes [glTF as a runtime asset-delivery format](https://www.khronos.org/gltf/)
[@gltf]. Our `teaching-robot.gltf` embeds its binary buffer as a data URI;
it needs no external textures, decoder or mesh file. The PNG poster is a
separate original thumbnail for static and print output.

# Inspect, change, explain

The standard-library program `generate_learning_assets.py` regenerates the
model and poster. Open its JSON output and find `nodes`, `meshes`, `accessors`
and `buffers`: they describe relationships, surface primitives and storage at
different levels.

**Challenge:** reparent the tool directly under `World` without changing its
local translation. Predict where it moves. Then calculate a new local transform
that preserves its original world pose using [[#eq-transform]].

::: bibtex
@misc{godot,
  author = {Godot Engine Contributors},
  title = {Nodes and Scenes},
  year = {n.d.},
  url = {https://docs.godotengine.org/en/stable/getting_started/step_by_step/nodes_and_scenes.html}
}
@misc{three,
  author = {Three.js Contributors},
  title = {Object3D Documentation},
  year = {n.d.},
  url = {https://threejs.org/docs/pages/Object3D.html}
}
@misc{gltf,
  author = {The Khronos Group},
  title = {glTF: Runtime 3D Asset Delivery},
  year = {n.d.},
  url = {https://www.khronos.org/gltf/}
}
:::
