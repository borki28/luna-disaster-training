import * as THREE from 'three';
import {RoundedBoxGeometry} from './vendor/RoundedBoxGeometry.js';

export function furnish({scene, addMesh, furniture, deskWood, darkMetal, trimMat, height}) {
  const wood = deskWood;
  const porcelain = new THREE.MeshStandardMaterial({color:0xf8edda, roughness:0.35});
  const sage = new THREE.MeshStandardMaterial({color:0x487169, roughness:0.65});
  const brass = new THREE.MeshStandardMaterial({color:0xc39963, metalness:0.43, roughness:0.35});
  const light = new THREE.MeshBasicMaterial({color:0xffe0a4});
  function group(id) {
    const result = new THREE.Group();
    result.position.set(furniture[id].x,0,furniture[id].z);
    scene.add(result);
    return result;
  }
  function box(parent, material, x,y,z, w,h,d) {
    return addMesh(new THREE.BoxGeometry(w,h,d), material, x,y,z, parent);
  }
  const kitchen = group('kitchen');
  box(kitchen, darkMetal, -1.14,1.06,0, 0.77,2.12,0.69);
  for (const [y,h] of [[0.43,0.8],[1.49,1.28]]) {
    box(kitchen, trimMat, -1.14,y,-0.34, 0.75,h,0.045);
    box(kitchen, darkMetal, -0.86,y,-0.38, 0.025,0.38,0.045);
  }
  box(kitchen, wood, 0.39,0.44,0, 2.26,0.88,0.64);
  box(kitchen, porcelain, 0.39,0.91,0, 2.3,0.065,0.69);
  for (let i=0; i<4; i++) {
    const x = -0.45 + i*0.56;
    box(kitchen, sage, x,0.47,-0.33, 0.545,0.79,0.038);
    box(kitchen, brass, x,0.79,-0.365, 0.22,0.02,0.032);
    box(kitchen, wood, x,2.04,0.16, 0.55,0.86,0.35);
    box(kitchen, brass, x,1.7,-0.035, 0.19,0.018,0.028);
  }
  box(kitchen, light, 0.37,1.6,0.035, 2.19,0.025,0.04);
  box(kitchen, darkMetal, 0.8,0.946,0, 0.62,0.012,0.4);
  addMesh(new THREE.TorusGeometry(0.13,0.014,10,28,Math.PI), brass, 0.8,1.04,0.23,kitchen);
  box(kitchen, brass, 0.93,1,0.23, 0.028,0.15,0.028);
  const dining = group('dining');
  const coffee = group('coffee');
  for (const [parent,w,d,h] of [[dining,1.86,0.87,0.76],[coffee,0.7,1.26,0.41]]) {
    addMesh(new RoundedBoxGeometry(w,0.068,d,3,0.029),wood,0,h,0,parent);
    for (const x of [-1,1]) for (const z of [-1,1]) {
      box(parent,darkMetal,x*(w/2-0.1),h/2,z*(d/2-0.1),0.05,h,0.05);
    }
  }
  for (const side of [-1,1]) for (const x of [-0.47,0.47]) {
    box(dining,sage,x,0.46,side*0.58,0.42,0.09,0.43);
    box(dining,sage,x,0.7,side*0.79,0.42,0.48,0.054);
    for (const dx of [-0.17,0.17]) for (const dz of [-0.16,0.16]) {
      box(dining,wood,x+dx,0.21,side*0.58+dz,0.036,0.43,0.036);
    }
    addMesh(new THREE.CylinderGeometry(0.122,0.092,0.023,32),porcelain,x,0.806,side*0.24,dining);
  }
  addMesh(new THREE.CylinderGeometry(0.07,0.115,0.27,32),sage,0,0.93,0,dining);
  box(coffee,porcelain,0,0.46,0.2,0.27,0.033,0.34);
  box(coffee,sage,0,0.49,0.2,0.27,0.028,0.34).rotation.y = 0.24;
  const pendant = new THREE.Group();
  dining.add(pendant);
  pendant.position.y = height;
  box(pendant,darkMetal,0,-0.51,0,0.014,1.02,0.014);
  addMesh(new THREE.CylinderGeometry(0.085,0.32,0.23,36),brass,0,-1.06,0,pendant);
  addMesh(new THREE.CylinderGeometry(0.29,0.29,0.014,36),light,0,-1.18,0,pendant);
  const bulb = new THREE.PointLight(0xffbf76,2.6,4,1.6);
  bulb.position.y = -1.22;
  pendant.add(bulb);
  return pendant;
}
