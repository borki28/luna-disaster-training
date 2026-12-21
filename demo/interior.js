import * as THREE from 'three';

function paintedTexture(size, paint) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  paint(canvas.getContext('2d'));
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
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

export function dressRoom({layout, furniture, scene, addMesh, deskGroup, plantGroup, darkMetal, trimMat, deskWood}) {
  const shade = paintedTexture(128, ctx => {
    const gradient = ctx.createRadialGradient(64, 64, 8, 64, 64, 64);
    gradient.addColorStop(0, '#140c06cf');
    gradient.addColorStop(0.6, '#1d130a72');
    gradient.addColorStop(1, '#20100000');
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, 128, 128);
  });
  const shadow = new THREE.MeshBasicMaterial({map: shade, transparent: true, depthWrite: false});
  const curtains = [];
  const wallZ = -layout.room.depth / 2;
  const halfWidth = layout.room.width / 2;
  const sideWidth = halfWidth - layout.door.width/2;
  for (const {x,z,width:w,depth:d,id} of layout.furniture) {
    if (id === 'fire' || id === 'kit') continue;
    const width = w*1.5, depth = d*1.5;
    const patch = addMesh(new THREE.PlaneGeometry(width, depth), shadow, x, 0.005, z, scene, false);
    patch.rotation.x = -Math.PI / 2;
  }

  const curtain = new THREE.MeshStandardMaterial({color: 0xc6b197, roughness: 1, side: THREE.DoubleSide});
  const rod = addMesh(new THREE.CylinderGeometry(0.017, 0.017, layout.window.width+1.1, 16), darkMetal, layout.window.center, 2.73, wallZ+0.24);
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
    const x = layout.window.center + side*(layout.window.width/2 + 0.12);
    cloth.translate(0,-1.3,0);
    curtains.push(addMesh(cloth, curtain, x, 2.69, wallZ+0.26));
    addMesh(new THREE.BoxGeometry(0.045,0.105,layout.room.depth-0.1), trimMat, side*(halfWidth-0.08),0.055,0);
    addMesh(new THREE.BoxGeometry(sideWidth,0.105,0.045), trimMat, side*(halfWidth-sideWidth/2),0.055,-wallZ-0.084);
  }
  addMesh(new THREE.BoxGeometry(layout.room.width-0.1,0.105,0.045), trimMat, 0,0.055,wallZ+0.084);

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
  const rim = addMesh(new THREE.CylinderGeometry(0.237, 0.237, 0.06, 64), darkMetal, furniture.desk.x, 1.95, wallZ+0.11);
  rim.rotation.x = Math.PI / 2;
  addMesh(new THREE.CircleGeometry(0.22, 64), new THREE.MeshStandardMaterial({map: face}), furniture.desk.x, 1.95, wallZ+0.143);
  const keyboard = paintedTexture(512, ctx => {
    ctx.fillStyle = '#191c24';
    ctx.fillRect(0, 0, 512, 512);
    ctx.fillStyle = '#535863';
    for (let row = 0; row < 5; row++) {
      for (let col = 0; col < 14; col++) ctx.fillRect(6 + 36 * col, 9 + row * 100, 31, 85);
    }
  });
  addMesh(new THREE.BoxGeometry(0.42, 0.018, 0.145), new THREE.MeshStandardMaterial({map: keyboard}), -0.04, 0.803, 0.17, deskGroup);
  const mouse = addMesh(new THREE.SphereGeometry(0.045, 20, 12), darkMetal, 0.27, 0.795, 0.17, deskGroup);
  mouse.scale.set(0.8, 0.55, 1.35);
  const ceramic = new THREE.MeshStandardMaterial({color: 0x31818b, roughness: 0.34, side: THREE.DoubleSide});
  addMesh(new THREE.CylinderGeometry(0.048, 0.039, 0.106, 32, 1, true), ceramic, 0.56, 0.843, 0.04, deskGroup);
  addMesh(new THREE.TorusGeometry(0.032, 0.007, 8, 20), ceramic, 0.61, 0.85, 0.04, deskGroup);
  for (let i = 0; i < 3; i++) {
    const book = addMesh(new THREE.BoxGeometry(0.19, 0.023, 0.26), [deskWood, trimMat, darkMetal][i], -0.56, 0.803 + i * 0.024, 0.12, deskGroup);
    book.rotation.y = i * 0.13;
  }
  const leaves = [0x345833, 0x558340, 0x244c34].map(color => new THREE.MeshStandardMaterial({color}));
  const blade = new THREE.SphereGeometry(1, 10, 8);
  for (let i = 0; i < 18; i++) {
    const angle = 2.4 * i;
    const length = 0.23 + 0.1 * (i % 4);
    const leaf = addMesh(blade, leaves[i % 3], 0, 0.34, 0, plantGroup);
    leaf.rotation.set(0, angle, 0.28 + (i % 5) * 0.2, 'YXZ');
    leaf.translateY(length);
    leaf.scale.set(0.055, length, 0.016);
  }
  return curtains;
}
