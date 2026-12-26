import * as THREE from 'three';
import { RoundedBoxGeometry } from './vendor/RoundedBoxGeometry.js';

/**
 * First-person embodied arms & hands for LUNA desktop walk-mode.
 * Animates smoothly across: idle, walk, sprint, crouch, drop-cover-hold,
 * crawl (alternating reach), interact reach, and handheld 3D flashlight.
 * Automatically hidden in WebXR VR mode so headset controllers own the hands.
 */
export function createFirstPersonArms(camera) {
  const root = new THREE.Group();
  root.position.set(0, 0, 0);
  camera.add(root);

  const sleeveMat = new THREE.MeshStandardMaterial({ color: 0x263547, roughness: 0.82, metalness: 0.04 });
  const cuffMat = new THREE.MeshStandardMaterial({ color: 0x1b2635, roughness: 0.88 });
  const skinMat = new THREE.MeshStandardMaterial({ color: 0xd9a786, roughness: 0.62, metalness: 0.02 });
  const metalMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, metalness: 0.72, roughness: 0.28 });
  const lensMat = new THREE.MeshBasicMaterial({ color: 0xfff4cc });

  function buildArm(side) {
    // side: -1 = left, +1 = right
    const arm = new THREE.Group();

    // Forearm sleeve
    const forearm = new THREE.Mesh(new THREE.CylinderGeometry(0.044, 0.056, 0.36, 14), sleeveMat);
    forearm.rotation.x = Math.PI / 2;
    forearm.position.set(0, 0, 0.14);
    arm.add(forearm);

    // Sleeve cuff
    const cuff = new THREE.Mesh(new THREE.CylinderGeometry(0.046, 0.046, 0.04, 14), cuffMat);
    cuff.rotation.x = Math.PI / 2;
    cuff.position.set(0, 0, -0.04);
    arm.add(cuff);

    // Wrist & palm
    const palm = new THREE.Mesh(new RoundedBoxGeometry(0.072, 0.032, 0.095, 2, 0.012), skinMat);
    palm.position.set(0, -0.004, -0.105);
    arm.add(palm);

    // Fingers block (slightly curved forward)
    const fingers = new THREE.Mesh(new RoundedBoxGeometry(0.066, 0.024, 0.068, 2, 0.009), skinMat);
    fingers.position.set(0, -0.012, -0.175);
    fingers.rotation.x = -0.22;
    arm.add(fingers);

    // Thumb
    const thumb = new THREE.Mesh(new RoundedBoxGeometry(0.022, 0.022, 0.055, 2, 0.008), skinMat);
    thumb.position.set(-side * 0.042, -0.002, -0.115);
    thumb.rotation.y = side * 0.45;
    arm.add(thumb);

    root.add(arm);
    return arm;
  }

  const leftArm = buildArm(-1);
  const rightArm = buildArm(1);

  // Handheld 3D metallic flashlight mounted in the right hand
  const torch = new THREE.Group();
  torch.position.set(-0.015, 0.018, -0.13);
  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.017, 0.016, 0.16, 14), metalMat);
  body.rotation.x = Math.PI / 2;
  torch.add(body);
  const head = new THREE.Mesh(new THREE.CylinderGeometry(0.024, 0.018, 0.04, 14), metalMat);
  head.rotation.x = Math.PI / 2;
  head.position.z = -0.095;
  torch.add(head);
  const lens = new THREE.Mesh(new THREE.CircleGeometry(0.021, 14), lensMat);
  lens.position.z = -0.116;
  lens.rotation.y = Math.PI;
  torch.add(lens);
  torch.visible = false;
  rightArm.add(torch);

  // Set initial resting pose
  leftArm.position.set(-0.29, -0.27, -0.36);
  rightArm.position.set(0.29, -0.27, -0.36);

  let interactPulse = 0;
  function triggerInteract() {
    interactPulse = 1.0;
  }

  function lerpArm(arm, tx, ty, tz, rx, ry, rz, alpha) {
    arm.position.x += (tx - arm.position.x) * alpha;
    arm.position.y += (ty - arm.position.y) * alpha;
    arm.position.z += (tz - arm.position.z) * alpha;
    arm.rotation.x += (rx - arm.rotation.x) * alpha;
    arm.rotation.y += (ry - arm.rotation.y) * alpha;
    arm.rotation.z += (rz - arm.rotation.z) * alpha;
  }

  function update({ dt, now, posture, sprinting, speedMps, walkPhase, flashlightOn, dropCoverActive, inVR }) {
    root.visible = !inVR;
    if (inVR) return;

    torch.visible = Boolean(flashlightOn);
    if (interactPulse > 0) interactPulse = Math.max(0, interactPulse - dt * 3.4);

    const alpha = Math.min(1, dt * 11);
    const breath = Math.sin(now * 0.0022) * 0.005;
    const moving = speedMps > 0.25;
    const reach = Math.sin(interactPulse * Math.PI);

    // Default idle/walk pose
    let lx = -0.28, ly = -0.26 + breath, lz = -0.34, lrx = 0.08, lry = 0.14, lrz = -0.06;
    let rx = 0.28, ry = -0.26 + breath, rz = -0.34, rrx = 0.08, rry = -0.14, rrz = 0.06;

    if (dropCoverActive && posture !== 'stand') {
      // Protective Drop-Cover-Hold: left arm shields head/neck, right hand braces forward
      lx = -0.17; ly = -0.06; lz = -0.30; lrx = 0.58; lry = 0.52; lrz = -0.45;
      rx = 0.22; ry = -0.20; rz = -0.44; rrx = -0.18; rry = -0.22; rrz = 0.12;
    } else if (posture === 'crawl') {
      // Alternating floor-level crawl stroke!
      const stroke = moving ? Math.sin(walkPhase) : 0;
      const liftL = moving ? Math.max(0, Math.cos(walkPhase)) * 0.045 : 0;
      const liftR = moving ? Math.max(0, -Math.cos(walkPhase)) * 0.045 : 0;
      lx = -0.22; ly = -0.18 + liftL; lz = -0.46 - stroke * 0.11;
      lrx = -0.24; lry = 0.18; lrz = -0.08;
      rx = 0.22; ry = -0.18 + liftR; rz = -0.46 + stroke * 0.11;
      rrx = -0.24; rry = -0.18; rrz = 0.08;
    } else if (posture === 'crouch') {
      // Low balanced protective crouch pose
      const sway = moving ? Math.sin(walkPhase) * 0.035 : 0;
      lx = -0.25; ly = -0.21 + breath + Math.abs(sway) * 0.4; lz = -0.38 - sway;
      lrx = 0.18; lry = 0.24; lrz = -0.14;
      rx = 0.25; ry = -0.21 + breath + Math.abs(sway) * 0.4; rz = -0.38 + sway;
      rrx = 0.18; rry = -0.24; rrz = 0.14;
    } else if (sprinting && moving) {
      // Energetic sprinting arm pump!
      const pump = Math.sin(walkPhase);
      const pumpCos = Math.cos(walkPhase);
      lx = -0.25; ly = -0.21 + pump * 0.065; lz = -0.36 - pumpCos * 0.095;
      lrx = 0.34 + pump * 0.28; lry = 0.26; lrz = -0.16;
      rx = 0.25; ry = -0.21 - pump * 0.065; rz = -0.36 + pumpCos * 0.095;
      rrx = 0.34 - pump * 0.28; rry = -0.26; rrz = 0.16;
    } else if (moving) {
      // Natural walking arm swing
      const swing = Math.sin(walkPhase) * 0.032;
      lx = -0.28; ly = -0.255 + Math.abs(swing) * 0.4; lz = -0.35 - swing;
      lrx = 0.10 + swing * 1.4; lry = 0.14; lrz = -0.06;
      rx = 0.28; ry = -0.255 + Math.abs(swing) * 0.4; rz = -0.35 + swing;
      rrx = 0.10 - swing * 1.4; rry = -0.14; rrz = 0.06;
    }

    // Override right hand when holding flashlight upright/crouched
    if (flashlightOn && posture !== 'crawl') {
      rx = 0.21;
      ry = -0.17 + breath + (moving ? Math.sin(walkPhase) * 0.012 : 0);
      rz = -0.40;
      rrx = 0.06;
      rry = -0.12;
      rrz = 0.04;
    }

    // Interact reach-out pulse on right hand
    if (reach > 0.01) {
      rz -= reach * 0.18;
      ry += reach * 0.06;
      rrx -= reach * 0.22;
    }

    lerpArm(leftArm, lx, ly, lz, lrx, lry, lrz, alpha);
    lerpArm(rightArm, rx, ry, rz, rrx, rry, rrz, alpha);
  }

  return { update, triggerInteract };
}
