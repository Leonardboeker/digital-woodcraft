three.js 0.180.0 (MIT licence, see three.LICENSE.txt), as published in the npm package `three`:
`build/three.module.min.js`, `build/three.core.min.js`, `examples/jsm/controls/OrbitControls.js` and
`examples/jsm/exporters/STLExporter.js`.
The only change: OrbitControls.js and STLExporter.js import `./three.module.min.js` instead of `three`, so the viewer runs
without a build step.
