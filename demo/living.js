import * as THREE from 'three';
import { RoundedBoxGeometry } from './vendor/RoundedBoxGeometry.js';
import { makeMarbleTexture } from './interior.js';

export function furnish({ scene, addMesh, furniture, deskWood, darkMetal, trimMat, height }) {
  const wood = deskWood;
  const marble = new THREE.MeshStandardMaterial({ map: makeMarbleTexture(), roughness: 0.24, metalness: 0.06 });
  const porcelain = new THREE.MeshStandardMaterial({ color: 0xf8edda, roughness: 0.22, metalness: 0.05 });
  const sage = new THREE.MeshStandardMaterial({ color: 0x487169, roughness: 0.58 });
  const brass = new THREE.MeshStandardMaterial({ color: 0xc39963, metalness: 0.72, roughness: 0.24 });
  const steel = new THREE.MeshStandardMaterial({ color: 0xdbe4ee, metalness: 0.85, roughness: 0.22 });
  const light = new THREE.MeshBasicMaterial({ color: 0xffe0a4 });

  const cabinetHinges = [];
  const diningProps = [];
  const coffeeProps = [];
  const kitchenProps = [];

  function group(id) {
    const result = new THREE.Group();
    result.position.set(furniture[id].x, 0, furniture[id].z);
    scene.add(result);
    return result;
  }
  function box(parent, material, x, y, z, w, h, d) {
    return addMesh(new THREE.BoxGeometry(w, h, d), material, x, y, z, parent);
  }

  const kitchen = group('kitchen');
  // Refrigerator
  box(kitchen, darkMetal, -1.14, 1.06, 0, 0.77, 2.12, 0.69);
  for (const [y, h] of [[0.43, 0.8], [1.49, 1.28]]) {
    box(kitchen, trimMat, -1.14, y, -0.34, 0.75, h, 0.045);
    box(kitchen, steel, -0.86, y, -0.38, 0.025, 0.38, 0.045);
  }
  // Base cabinet & veined marble countertop
  box(kitchen, wood, 0.39, 0.44, 0, 2.26, 0.88, 0.64);
  box(kitchen, marble, 0.39, 0.91, 0, 2.3, 0.065, 0.69);

  for (let i = 0; i < 4; i++) {
    const x = -0.45 + i * 0.56;
    // Hinge two of the lower cabinet doors so they swing open during earthquake!
    if (i === 1 || i === 2) {
      const side = i === 1 ? -1 : 1;
      const pivot = new THREE.Group();
      pivot.position.set(x + side * 0.27, 0.47, -0.33);
      kitchen.add(pivot);
      box(pivot, sage, -side * 0.27, 0, 0, 0.545, 0.79, 0.038);
      box(pivot, brass, -side * 0.27, 0.32, -0.035, 0.22, 0.02, 0.032);
      cabinetHinges.push({ pivot, direction: side });
    } else {
      box(kitchen, sage, x, 0.47, -0.33, 0.545, 0.79, 0.038);
      box(kitchen, brass, x, 0.79, -0.365, 0.22, 0.02, 0.032);
    }
    box(kitchen, wood, x, 2.04, 0.16, 0.55, 0.86, 0.35);
    box(kitchen, brass, x, 1.7, -0.035, 0.19, 0.018, 0.028);
  }
  // Under-cabinet warm LED strip + sink + brass faucet
  box(kitchen, light, 0.37, 1.6, 0.035, 2.19, 0.025, 0.04);
  box(kitchen, darkMetal, 0.8, 0.946, 0, 0.62, 0.012, 0.4);
  addMesh(new THREE.TorusGeometry(0.13, 0.014, 10, 28, Math.PI), brass, 0.8, 1.04, 0.23, kitchen);
  box(kitchen, brass, 0.93, 1, 0.23, 0.028, 0.15, 0.028);

  // Kitchen counter dynamic props: electric kettle + ceramic bowl + cutting board
  const kettle = new THREE.Group();
  kettle.position.set(-0.28, 1.05, 0.02);
  kitchen.add(kettle);
  addMesh(new THREE.CylinderGeometry(0.072, 0.088, 0.21, 24), steel, 0, 0, 0, kettle);
  addMesh(new THREE.TorusGeometry(0.055, 0.01, 8, 16, Math.PI), darkMetal, 0.075, 0.01, 0, kettle).rotation.z = -Math.PI / 2;
  kitchenProps.push({
    mesh: kettle, halfHeight: 0.105, radius: 0.085, friction: 0.26, restitution: 0.2,
    material: 'ceramic', tippable: true, releaseDelay: 2.2
  });

  const bowl = addMesh(new THREE.CylinderGeometry(0.11, 0.07, 0.075, 24), porcelain, 0.14, 0.98, -0.06, kitchen);
  kitchenProps.push({
    mesh: bowl, halfHeight: 0.038, radius: 0.09, friction: 0.22, restitution: 0.28,
    material: 'ceramic', tippable: false, releaseDelay: 1.6
  });

  // Dining table + chairs + dynamic plates & centerpiece vase
  const dining = group('dining');
  const coffee = group('coffee');
  const coffeeFallback = new THREE.Group();
  coffee.add(coffeeFallback);
  for (const [parent, w, d, h] of [[dining, 1.86, 0.87, 0.76], [coffeeFallback, 0.7, 1.26, 0.41]]) {
    addMesh(new RoundedBoxGeometry(w, 0.068, d, 3, 0.029), wood, 0, h, 0, parent);
    for (const x of [-1, 1]) for (const z of [-1, 1]) {
      box(parent, darkMetal, x * (w / 2 - 0.1), h / 2, z * (d / 2 - 0.1), 0.05, h, 0.05);
    }
  }
  const diningChairs = [];
  let plateIdx = 0;
  for (const side of [-1, 1]) for (const x of [-0.47, 0.47]) {
    const chairGroup = new THREE.Group();
    chairGroup.position.set(x, 0, side * 0.62);
    dining.add(chairGroup);
    const chairFallback = new THREE.Group();
    chairGroup.add(chairFallback);
    box(chairFallback, sage, 0, 0.46, -side * 0.04, 0.42, 0.09, 0.43);
    box(chairFallback, sage, 0, 0.7, side * 0.17, 0.42, 0.48, 0.054);
    for (const dx of [-0.17, 0.17]) for (const dz of [-0.16, 0.16]) {
      box(chairFallback, wood, dx, 0.21, -side * 0.04 + dz, 0.036, 0.43, 0.036);
    }
    diningChairs.push({ group: chairGroup, fallback: chairFallback, rotY: side > 0 ? Math.PI : 0 });

    const plate = addMesh(new THREE.CylinderGeometry(0.122, 0.092, 0.023, 32), porcelain, x, 0.806, side * 0.24, dining);
    diningProps.push({
      mesh: plate, halfHeight: 0.012, radius: 0.11, friction: 0.2 + plateIdx * 0.03, restitution: 0.26,
      material: 'ceramic', tippable: false, releaseDelay: 1.5 + plateIdx * 0.7
    });
    plateIdx++;
  }

  const vaseGroup = new THREE.Group();
  vaseGroup.position.set(0, 0.93, 0);
  dining.add(vaseGroup);
  const vaseFallback = addMesh(new THREE.CylinderGeometry(0.07, 0.115, 0.27, 32), sage, 0, 0, 0, vaseGroup);
  diningProps.push({
    mesh: vaseGroup, halfHeight: 0.135, radius: 0.09, friction: 0.22, restitution: 0.25,
    material: 'ceramic', tippable: true, releaseDelay: 1.1
  });

  // Coffee table decorative books (dynamic)
  const cBook1 = box(coffee, porcelain, 0, 0.46, 0.2, 0.27, 0.033, 0.34);
  const cBook2 = box(coffee, sage, 0, 0.49, 0.2, 0.27, 0.028, 0.34);
  cBook2.rotation.y = 0.24;
  coffeeProps.push(
    { mesh: cBook1, halfHeight: 0.017, radius: 0.12, friction: 0.34, restitution: 0.15, material: 'book', tippable: false, releaseDelay: 3.0 },
    { mesh: cBook2, halfHeight: 0.014, radius: 0.12, friction: 0.25, restitution: 0.18, material: 'book', tippable: false, releaseDelay: 1.8 }
  );

  // Brass pendant lamp above dining table (driven by 2-axis pendulum physics!)
  const pendant = new THREE.Group();
  dining.add(pendant);
  pendant.position.y = height;
  const pendantFallback = new THREE.Group();
  pendant.add(pendantFallback);
  box(pendantFallback, darkMetal, 0, -0.51, 0, 0.014, 1.02, 0.014);
  addMesh(new THREE.CylinderGeometry(0.085, 0.32, 0.23, 36), brass, 0, -1.06, 0, pendantFallback);
  addMesh(new THREE.CylinderGeometry(0.29, 0.29, 0.014, 36), light, 0, -1.18, 0, pendantFallback);
  const bulb = new THREE.PointLight(0xffbf76, 2.8, 5, 1.5);
  bulb.position.y = -1.22;
  pendant.add(bulb);

  return {
    pendant,
    pendantFallback,
    cabinetHinges,
    diningProps,
    coffeeProps,
    kitchenProps,
    coffeeGroup: coffee,
    coffeeFallback,
    diningChairs,
    vaseGroup,
    vaseFallback,
  };
}
