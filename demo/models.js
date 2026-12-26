import * as THREE from 'three';
import { GLTFLoader } from './vendor/loaders/GLTFLoader.js';

const loader = new GLTFLoader();
const cache = new Map();

function loadRawGLB(url) {
  if (!cache.has(url)) {
    cache.set(
      url,
      new Promise((resolve, reject) => {
        loader.load(url, gltf => resolve(gltf.scene), undefined, reject);
      })
    );
  }
  return cache.get(url).then(scene => scene.clone(true));
}

function tuneMaterials(root, envMapIntensity = 0.85) {
  root.traverse(obj => {
    if (!obj.isMesh) return;
    obj.castShadow = true;
    obj.receiveShadow = true;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    for (const m of mats) {
      if (!m) continue;
      if ('envMapIntensity' in m) m.envMapIntensity = envMapIntensity;
      m.needsUpdate = true;
    }
  });
}

/**
 * Fits a loaded GLB scene cleanly into a target bounding box / height.
 * - align: 'ground' places bottom at y=0, 'center' centers vertically at y=0, 'ceiling' places top at y=0.
 * - mode: 'uniform' scales uniformly by targetHeight (or best fit within width/depth/height),
 *         'exact' scales X/Y/Z independently to match support surface heights (e.g. desk/tabletops for physics.js).
 */
function fitModel(root, {
  width = null,
  height = null,
  depth = null,
  rotY = 0,
  align = 'ground',
  mode = 'uniform',
  offset = [0, 0, 0],
  envMapIntensity = 0.85,
} = {}) {
  const pivot = new THREE.Group();
  root.rotation.y = rotY;
  root.updateMatrixWorld(true);

  const box = new THREE.Box3().setFromObject(root);
  const size = new THREE.Vector3();
  const center = new THREE.Vector3();
  box.getSize(size);
  box.getCenter(center);

  if (size.x < 1e-4 || size.y < 1e-4 || size.z < 1e-4) {
    pivot.add(root);
    return pivot;
  }

  let sx = 1, sy = 1, sz = 1;
  if (mode === 'exact') {
    sx = width ? width / size.x : 1;
    sy = height ? height / size.y : 1;
    sz = depth ? depth / size.z : 1;
  } else {
    const candidates = [];
    if (width) candidates.push(width / size.x);
    if (height) candidates.push(height / size.y);
    if (depth) candidates.push(depth / size.z);
    const s = candidates.length ? Math.min(...candidates) : 1;
    sx = sy = sz = s;
  }

  // Center X/Z and align Y inside wrapper
  root.position.set(
    -center.x * sx,
    align === 'ground'
      ? -box.min.y * sy
      : align === 'ceiling'
        ? -box.max.y * sy
        : -center.y * sy,
    -center.z * sz
  );
  root.scale.set(sx, sy, sz);
  tuneMaterials(root, envMapIntensity);

  pivot.add(root);
  pivot.position.set(offset[0], offset[1], offset[2]);
  return pivot;
}

/**
 * Loads a GLB model, fits it to the target slot, attaches it to `parent`,
 * and hides the `fallback` procedural group only after the GLB succeeds.
 */
export async function swapWithGLB({
  url,
  parent,
  fallback = null,
  width = null,
  height = null,
  depth = null,
  rotY = 0,
  align = 'ground',
  mode = 'uniform',
  offset = [0, 0, 0],
  envMapIntensity = 0.85,
}) {
  try {
    const raw = await loadRawGLB(url);
    const fitted = fitModel(raw, { width, height, depth, rotY, align, mode, offset, envMapIntensity });
    parent.add(fitted);
    if (fallback) fallback.visible = false;
    return fitted;
  } catch (err) {
    console.warn(`[LUNA GLB] Fallback kept for ${url}:`, err);
    return null;
  }
}

/**
 * Upgrades apartment furniture & props with CC0 GLB 3D models while keeping
 * apartment.json coordinates, AABB colliders, and physics.js supports intact.
 */
export async function upgradeSceneWithGLB({
  sofaGroup,
  sofaFallback,
  deskGroup,
  deskFallback,
  shelfGroup,
  shelfFallback,
  plantGroup,
  plantFallback,
  extGroup,
  extFallback,
  coffeeGroup,
  coffeeFallback,
  diningChairs = [],
  vaseGroup = null,
  vaseFallback = null,
  pendantGroup = null,
  pendantFallback = null,
}) {
  const jobs = [
    swapWithGLB({
      url: './models/sofa.glb',
      parent: sofaGroup,
      fallback: sofaFallback,
      width: 0.92,
      height: 0.86,
      depth: 1.92,
      rotY: Math.PI / 2,
      align: 'ground',
      mode: 'exact',
      envMapIntensity: 0.75,
    }),
    swapWithGLB({
      url: './models/desk.glb',
      parent: deskGroup,
      fallback: deskFallback,
      width: 1.54,
      height: 0.79,
      depth: 0.82,
      rotY: 0,
      align: 'ground',
      mode: 'exact',
      envMapIntensity: 0.85,
    }),
    swapWithGLB({
      url: './models/bookshelf.glb',
      parent: shelfGroup,
      fallback: shelfFallback,
      width: 0.42,
      height: 2.02,
      depth: 1.06,
      rotY: -Math.PI / 2,
      align: 'ground',
      mode: 'exact',
      envMapIntensity: 0.8,
    }),
    swapWithGLB({
      url: './models/plant.glb',
      parent: plantGroup,
      fallback: plantFallback,
      height: 1.05,
      rotY: 0.4,
      align: 'ground',
      mode: 'uniform',
      envMapIntensity: 0.7,
    }),
    swapWithGLB({
      url: './models/extinguisher.glb',
      parent: extGroup,
      fallback: extFallback,
      height: 0.68,
      rotY: -Math.PI / 3,
      align: 'ground',
      mode: 'uniform',
      envMapIntensity: 1.0,
    }),
    swapWithGLB({
      url: './models/coffee_table.glb',
      parent: coffeeGroup,
      fallback: coffeeFallback,
      width: 0.72,
      height: 0.44,
      depth: 1.26,
      rotY: 0,
      align: 'ground',
      mode: 'exact',
      envMapIntensity: 0.9,
    }),
  ];

  for (const ch of diningChairs) {
    jobs.push(
      swapWithGLB({
        url: './models/dining_chair.glb',
        parent: ch.group,
        fallback: ch.fallback,
        height: 0.88,
        rotY: ch.rotY,
        align: 'ground',
        mode: 'uniform',
        envMapIntensity: 0.85,
      })
    );
  }

  if (vaseGroup) {
    jobs.push(
      swapWithGLB({
        url: './models/vase.glb',
        parent: vaseGroup,
        fallback: vaseFallback,
        height: 0.27,
        align: 'center',
        mode: 'uniform',
        envMapIntensity: 1.0,
      })
    );
  }

  if (pendantGroup) {
    jobs.push(
      swapWithGLB({
        url: './models/pendant_lamp.glb',
        parent: pendantGroup,
        fallback: pendantFallback,
        height: 1.18,
        align: 'ceiling',
        mode: 'uniform',
        envMapIntensity: 1.1,
      })
    );
  }

  const results = await Promise.all(jobs);
  return results.filter(Boolean).length;
}
