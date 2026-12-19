three.js 0.180.0 (MIT licence, see three.LICENSE.txt), as published in the npm package `three`:
`build/three.module.min.js`, `build/three.core.min.js` and `examples/jsm/controls/OrbitControls.js`.
The only change: OrbitControls.js imports `./three.module.min.js` instead of `three`, so the viewer runs without a build step.
