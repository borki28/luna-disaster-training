import * as THREE from 'three';

function paintedTexture(size, paint, srgb = true) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  paint(canvas.getContext('2d'));
  const texture = new THREE.CanvasTexture(canvas);
  if (srgb) texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

export function particleTexture(flame) {
  return paintedTexture(128, ctx => {
    const gradient = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
    gradient.addColorStop(0, flame ? '#fff5bf' : '#26242aee');
    gradient.addColorStop(0.36, flame ? '#ff7700cf' : '#35313bcc');
    gradient.addColorStop(0.73, flame ? '#fd30002b' : '#37363e55');
    gradient.addColorStop(1, 'transparent');
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, 128, 128);
  });
}

export function makeWoodBumpTexture(planks = true) {
  const tex = paintedTexture(512, ctx => {
    ctx.fillStyle = '#808080';
    ctx.fillRect(0, 0, 512, 512);
    for (let i = 0; i < 220; i++) {
      const shade = i % 2 ? 112 : 144;
      ctx.fillStyle = `rgb(${shade},${shade},${shade})`;
      ctx.fillRect(0, (i * 19.3) % 512, 512, 1.5 + (i % 3));
    }
    if (planks) {
      ctx.strokeStyle = '#242424';
      ctx.lineWidth = 4;
      for (let y = 0; y <= 512; y += 64) {
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(512, y); ctx.stroke();
      }
      for (let row = 0; row < 8; row++) {
        const x = ((row * 173) % 390) + 60;
        ctx.beginPath(); ctx.moveTo(x, row * 64); ctx.lineTo(x, (row + 1) * 64); ctx.stroke();
      }
    }
  }, false);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  return tex;
}

export function makePlasterBumpTexture() {
  const tex = paintedTexture(256, ctx => {
    ctx.fillStyle = '#808080';
    ctx.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 2400; i++) {
      const v = 108 + ((i * 37) % 40);
      ctx.fillStyle = `rgb(${v},${v},${v})`;
      ctx.fillRect((i * 73) % 256, (i * 131) % 256, 2, 2);
    }
  }, false);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(3, 2);
  return tex;
}

export function makeMarbleTexture() {
  const tex = paintedTexture(512, ctx => {
    ctx.fillStyle = '#f4efe6';
    ctx.fillRect(0, 0, 512, 512);
    for (let v = 0; v < 14; v++) {
      ctx.strokeStyle = v % 3 === 0 ? 'rgba(130,126,120,0.22)' : 'rgba(175,168,158,0.16)';
      ctx.lineWidth = 1.2 + (v % 3) * 1.4;
      ctx.beginPath();
      let x = (v * 67) % 512;
      let y = 0;
      ctx.moveTo(x, y);
      for (let step = 0; step < 12; step++) {
        x += Math.sin(step * 0.9 + v) * 28 + 12;
        y += 46;
        ctx.lineTo(x, y);
      }
      ctx.stroke();
    }
  }, true);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(2, 1);
  return tex;
}

/**
 * Generates a lightweight procedural studio/room environment map for crisp PBR reflections.
 */
export function createRoomEnvMap(renderer) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color(0x1a2639);

  const warmPanel = new THREE.Mesh(
    new THREE.PlaneGeometry(6, 4),
    new THREE.MeshBasicMaterial({ color: 0xffddb0, side: THREE.DoubleSide })
  );
  warmPanel.position.set(0, 4.5, 0);
  warmPanel.rotation.x = Math.PI / 2;
  envScene.add(warmPanel);

  const coolWindow = new THREE.Mesh(
    new THREE.PlaneGeometry(8, 4),
    new THREE.MeshBasicMaterial({ color: 0x6ea8fe, side: THREE.DoubleSide })
  );
  coolWindow.position.set(0, 1.5, -5);
  envScene.add(coolWindow);

  const floorBounce = new THREE.Mesh(
    new THREE.PlaneGeometry(10, 10),
    new THREE.MeshBasicMaterial({ color: 0x5c422c, side: THREE.DoubleSide })
  );
  floorBounce.position.set(0, -3, 0);
  floorBounce.rotation.x = -Math.PI / 2;
  envScene.add(floorBounce);

  const envRT = pmrem.fromScene(envScene, 0.04);
  pmrem.dispose();
  return envRT.texture;
}

function makeArtworkTexture(palette) {
  return paintedTexture(256, ctx => {
    ctx.fillStyle = palette.bg;
    ctx.fillRect(0, 0, 256, 256);
    ctx.fillStyle = palette.accent1;
    ctx.beginPath();
    ctx.arc(92, 118, 62, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = palette.accent2;
    ctx.beginPath();
    ctx.moveTo(28, 224);
    ctx.lineTo(138, 102);
    ctx.lineTo(232, 224);
    ctx.closePath();
    ctx.fill();
    ctx.strokeStyle = palette.line;
    ctx.lineWidth = 6;
    ctx.strokeRect(14, 14, 228, 228);
  });
}

export function dressRoom({ layout, furniture, scene, addMesh, deskGroup, plantGroup, plantFallback = plantGroup, darkMetal, trimMat, deskWood }) {
  const shade = paintedTexture(128, ctx => {
    const gradient = ctx.createRadialGradient(64, 64, 8, 64, 64, 64);
    gradient.addColorStop(0, '#140c06cf');
    gradient.addColorStop(0.6, '#1d130a72');
    gradient.addColorStop(1, '#20100000');
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, 128, 128);
  });
  const shadow = new THREE.MeshBasicMaterial({ map: shade, transparent: true, depthWrite: false });
  const curtains = [];
  const wallFrames = [];
  const deskProps = [];
  const wallZ = -layout.room.depth / 2;
  const halfWidth = layout.room.width / 2;
  const sideWidth = halfWidth - layout.door.width / 2;

  for (const { x, z, width: w, depth: d, id } of layout.furniture) {
    if (id === 'fire' || id === 'kit') continue;
    const width = w * 1.5, depth = d * 1.5;
    const patch = addMesh(new THREE.PlaneGeometry(width, depth), shadow, x, 0.005, z, scene, false);
    patch.rotation.x = -Math.PI / 2;
  }

  const curtain = new THREE.MeshStandardMaterial({ color: 0xc6b197, roughness: 0.96, side: THREE.DoubleSide });
  const rod = addMesh(new THREE.CylinderGeometry(0.017, 0.017, layout.window.width + 1.1, 16), darkMetal, layout.window.center, 2.73, wallZ + 0.24);
  rod.rotation.z = Math.PI / 2;
  for (const side of [-1, 1]) {
    const cloth = new THREE.PlaneGeometry(0.54, 2.6, 72, 14);
    const vertices = cloth.attributes.position;
    for (let i = 0; i < vertices.count; i++) {
      const x = vertices.getX(i);
      const y = vertices.getY(i);
      const wave = Math.sin(x * 59 + y * 0.35);
      vertices.setZ(i, wave * 0.052);
      vertices.setX(i, x * (1.08 - y * 0.12) + side * Math.cos(y * 2.4) * 0.028);
    }
    cloth.computeVertexNormals();
    const x = layout.window.center + side * (layout.window.width / 2 + 0.12);
    cloth.translate(0, -1.3, 0);
    curtains.push(addMesh(cloth, curtain, x, 2.69, wallZ + 0.26));
    addMesh(new THREE.BoxGeometry(0.045, 0.105, layout.room.depth - 0.1), trimMat, side * (halfWidth - 0.08), 0.055, 0);
    addMesh(new THREE.BoxGeometry(sideWidth, 0.105, 0.045), trimMat, side * (halfWidth - sideWidth / 2), 0.055, -wallZ - 0.084);
  }
  addMesh(new THREE.BoxGeometry(layout.room.width - 0.1, 0.105, 0.045), trimMat, 0, 0.055, wallZ + 0.084);

  // Wall clock (pivoted near top so it tilts subtly during tremor)
  const face = paintedTexture(512, ctx => {
    ctx.fillStyle = '#f0e9d9';
    ctx.fillRect(0, 0, 512, 512);
    ctx.translate(256, 256);
    ctx.fillStyle = '#262a2f';
    for (let i = 0; i < 60; i++) {
      ctx.fillRect(-3, -231, i % 5 ? 3 : 8, i % 5 ? 12 : 31);
      ctx.rotate(Math.PI / 30);
    }
    const time = new Date();
    ctx.rotate(Math.PI / 6 * (time.getHours() + time.getMinutes() / 60));
    ctx.fillRect(-9, -130, 18, 142);
    ctx.resetTransform();
    ctx.translate(256, 256);
    ctx.rotate(Math.PI / 30 * time.getMinutes());
    ctx.fillRect(-6, -190, 12, 202);
  });
  const clockPivot = new THREE.Group();
  clockPivot.position.set(furniture.desk.x, 2.18, wallZ + 0.11);
  scene.add(clockPivot);
  const rim = addMesh(new THREE.CylinderGeometry(0.237, 0.237, 0.06, 64), darkMetal, 0, -0.23, 0, clockPivot);
  rim.rotation.x = Math.PI / 2;
  addMesh(new THREE.CircleGeometry(0.22, 64), new THREE.MeshStandardMaterial({ map: face, roughness: 0.4 }), 0, -0.23, 0.033, clockPivot);
  wallFrames.push(clockPivot);

  // Framed artworks on West & East walls (hung from top nail so they swing during earthquake!)
  const frameConfigs = [
    {
      x: -halfWidth + 0.09, y: 2.12, z: 0.85, ry: Math.PI / 2, w: 0.72, h: 0.56,
      palette: { bg: '#f4efe6', accent1: '#c26836', accent2: '#234252', line: '#1e293b' }
    },
    {
      x: halfWidth - 0.09, y: 2.14, z: -2.05, ry: -Math.PI / 2, w: 0.68, h: 0.54,
      palette: { bg: '#eae4d8', accent1: '#3d6b66', accent2: '#c09852', line: '#1e293b' }
    }
  ];
  for (const cfg of frameConfigs) {
    const pivot = new THREE.Group();
    pivot.position.set(cfg.x, cfg.y, cfg.z);
    pivot.rotation.y = cfg.ry;
    scene.add(pivot);
    const frameMat = new THREE.MeshStandardMaterial({ color: 0x262930, roughness: 0.4, metalness: 0.25 });
    addMesh(new THREE.BoxGeometry(cfg.w + 0.06, cfg.h + 0.06, 0.03), frameMat, 0, -cfg.h / 2, 0, pivot);
    addMesh(
      new THREE.PlaneGeometry(cfg.w, cfg.h),
      new THREE.MeshStandardMaterial({ map: makeArtworkTexture(cfg.palette), roughness: 0.55 }),
      0, -cfg.h / 2, 0.017, pivot, false
    );
    wallFrames.push(pivot);
  }

  // Desk keyboard & mouse
  const keyboard = paintedTexture(512, ctx => {
    ctx.fillStyle = '#191c24';
    ctx.fillRect(0, 0, 512, 512);
    ctx.fillStyle = '#535863';
    for (let row = 0; row < 5; row++) {
      for (let col = 0; col < 14; col++) ctx.fillRect(6 + 36 * col, 9 + row * 100, 31, 85);
    }
  });
  addMesh(new THREE.BoxGeometry(0.42, 0.018, 0.145), new THREE.MeshStandardMaterial({ map: keyboard, roughness: 0.5 }), -0.04, 0.803, 0.17, deskGroup);
  const mouse = addMesh(new THREE.SphereGeometry(0.045, 20, 12), darkMetal, 0.27, 0.795, 0.17, deskGroup);
  mouse.scale.set(0.8, 0.55, 1.35);

  // Ceramic mug grouped as a single dynamic physics body!
  const ceramic = new THREE.MeshStandardMaterial({ color: 0x31818b, roughness: 0.22, metalness: 0.08, side: THREE.DoubleSide });
  const mugGroup = new THREE.Group();
  mugGroup.position.set(0.56, 0.843, 0.04);
  deskGroup.add(mugGroup);
  addMesh(new THREE.CylinderGeometry(0.048, 0.039, 0.106, 32, 1, true), ceramic, 0, 0, 0, mugGroup);
  addMesh(new THREE.CircleGeometry(0.039, 24), ceramic, 0, -0.052, 0, mugGroup).rotation.x = Math.PI / 2;
  addMesh(new THREE.TorusGeometry(0.032, 0.007, 8, 20), ceramic, 0.05, 0.007, 0, mugGroup);
  deskProps.push({
    mesh: mugGroup, halfHeight: 0.053, radius: 0.048, friction: 0.24, restitution: 0.22,
    material: 'ceramic', tippable: true, releaseDelay: 1.4
  });

  // Desk books (top 2 slide & can fall off during strong tremor)
  for (let i = 0; i < 3; i++) {
    const book = addMesh(new THREE.BoxGeometry(0.19, 0.023, 0.26), [deskWood, trimMat, darkMetal][i], -0.56, 0.803 + i * 0.024, 0.12, deskGroup);
    book.rotation.y = i * 0.13;
    if (i >= 1) {
      deskProps.push({
        mesh: book, halfHeight: 0.012, radius: 0.08, friction: 0.28 + i * 0.04, restitution: 0.18,
        material: 'book', tippable: false, releaseDelay: 2.0 + i * 0.9
      });
    }
  }

  // Potted plant foliage
  const leaves = [0x345833, 0x558340, 0x244c34].map(color => new THREE.MeshStandardMaterial({ color, roughness: 0.65 }));
  const blade = new THREE.SphereGeometry(1, 10, 8);
  for (let i = 0; i < 18; i++) {
    const angle = 2.4 * i;
    const length = 0.23 + 0.1 * (i % 4);
    const leaf = addMesh(blade, leaves[i % 3], 0, 0.34, 0, plantFallback);
    leaf.rotation.set(0, angle, 0.28 + (i % 5) * 0.2, 'YXZ');
    leaf.translateY(length);
    leaf.scale.set(0.055, length, 0.016);
  }
  return { curtains, wallFrames, deskProps };
}
