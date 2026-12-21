import * as THREE from 'three';
import {particleTexture} from './interior.js';

// Relative motion is measured against the apartment floor. The horizon stays fixed.
export function neighborhood(scene, layout) {
  const street = new THREE.Group();
  street.position.set(0, -10, -layout.room.depth / 2);
  scene.add(street);
  const faces = [];
  const facade = new THREE.TextureLoader().load('./facade.png', () => {
    for (const texture of faces) texture.needsUpdate = true;
  });
  facade.colorSpace = THREE.SRGBColorSpace;
  facade.anisotropy = 4;
  const concrete = new THREE.MeshStandardMaterial({color: 0x93929b});
  const metal = new THREE.MeshStandardMaterial({color: 0x303441});
  const glow = new THREE.MeshBasicMaterial({color: 0xffdb99, toneMapped: false});
  const box = new THREE.BoxGeometry();
  function block(parent, material, x, y, z, w, h, d) {
    const mesh = new THREE.Mesh(box, material);
    mesh.scale.set(w,h,d);
    mesh.position.set(x,y,z);
    parent.add(mesh);
    return mesh;
  }
  block(street, metal, 0, -0.12, -12, 60, 0.22, 27);
  const buildings = [];
  const wallMaterials = [];
  for (const [x,z,height,angle,tint] of [
    [-11.8,-14.8,15,0.12,0xe4e9ff], [11.2,-16.5,14,-0.17,0xbacfff],
    [0.3,-22.5,8.5,-0.08,0xffd6c4]
  ]) {
    const tower = new THREE.Group();
    tower.position.set(x,0,z);
    street.add(tower);
    buildings.push(tower);
    const body = new THREE.Group();
    body.rotation.y = angle;
    tower.add(body);
    const map = facade.clone();
    map.repeat.y = height / 15;
    map.offset.y = 1 - map.repeat.y;
    faces.push(map);
    const wall = new THREE.MeshBasicMaterial({map, color:tint, toneMapped:false});
    wall.userData.baseTint = new THREE.Color(tint);
    wallMaterials.push(wall);
    block(body, wall, 0,height/2,0, 13,height,9);
    block(body, concrete, 0,height,0, 13.35,0.24,9.35);
    block(body, metal, 1,height+0.55,-1, 3,1,3);
    for (const side of [-1,1]) {
      block(body, concrete, side*4.5,height+0.6,1, 0.7,1.2,0.72);
      block(body, metal, side*4.5,height+1.25,1, 0.92,0.12,0.9);
      block(body, metal, side*2.75,height+1.1,2, 0.035,2.2,0.035);
      block(body, metal, side*2.75,height+1.95,2, 0.85,0.025,0.04);
    }
  }

  const poles = [];
  for (const side of [-1, 1]) {
    const pole = new THREE.Group();
    pole.position.set(side * 4.85,0,-6.7);
    street.add(pole);
    poles.push(pole);
    block(pole,metal,0,5.3,0, 0.115,10.6,0.115);
    block(pole,metal,-side*0.52,10.46,0, 1.22,0.07,0.09);
    block(pole,metal,-side*1.14,10.41,0, 0.68,0.14,0.36);
    block(pole,glow,-side*1.14,10.33,0, 0.6,0.04,0.32);
  }
  const wire = new THREE.Line(
    new THREE.BufferGeometry().setFromPoints(Array.from({length:41}, () => new THREE.Vector3())),
    new THREE.LineBasicMaterial({color:0x171a23})
  );
  wire.frustumCulled = false;
  street.add(wire);
  const dustMap = particleTexture(false);
  const dust = Array.from({length:14}, (_,i) => {
    const puff = new THREE.Sprite(new THREE.SpriteMaterial({
      map:dustMap, color:0xffdbbb, transparent:true, depthWrite:false, fog:false
    }));
    street.add(puff);
    return puff;
  });
  let atRest = false;
  function update(time, active) {
    if (!active && atRest) return;
    atRest = !active;
    const remaining = layout.shakingSeconds - time;
    const envelope = active ? Math.max(0, Math.min(1,time*2,remaining/1.8)) : 0;
    const ground = envelope * (0.08*Math.sin(time*15) + 0.04*Math.sin(time*23));
    street.position.x = ground;
    buildings.forEach((tower,i) => {
      const sway = Math.sin(time*(4.9 + i*0.52) - i*1.9);
      tower.rotation.z = envelope * (0.013*sway + 0.004*Math.sin(time*12+i));
    });
    poles.forEach((pole,i) => {
      pole.rotation.z = envelope * (0.023*Math.sin(time*7 + i) + 0.008*Math.sin(time*16));
    });
    const points = wire.geometry.attributes.position;
    for (let i=0; i<points.count; i++) {
      const u = i/(points.count-1);
      const a = poles[0].rotation.z, b = poles[1].rotation.z;
      const sag = Math.sin(Math.PI*u);
      points.setXYZ(i, 9.7*(u-0.5)-10.1*((1-u)*Math.sin(a)+u*Math.sin(b)),
        10.1 - sag*(0.76 + envelope*0.21*Math.sin(time*8)), -6.7 + sag*ground*2);
    }
    points.needsUpdate = true;
    dust.forEach((puff,i) => {
      const age = (time - 1.4 - i*0.43)/4.5;
      puff.visible = active && age>0 && age<1;
      if (!puff.visible) return;
      const side = i%2 ? 1 : -1;
      puff.position.set(side*(4.7 - age*2), 6.9 + age*5 + Math.sin(i), -10.2 + age*2);
      puff.scale.setScalar(0.4 + 5*age);
      puff.material.opacity = 0.65*envelope*Math.sin(age*Math.PI);
    });
  }
  update.setTheme = theme => {
    const tint = new THREE.Color(theme.facadeTint ?? 0xffffff);
    for (const wall of wallMaterials) {
      wall.color.copy(wall.userData.baseTint).multiply(tint);
    }
    glow.color.setHex(theme.streetLampOn === false ? 0x6b7280 : 0xffdb99);
  };
  return update;
}
