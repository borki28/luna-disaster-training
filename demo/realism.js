import * as THREE from 'three';
import { particleTexture } from './interior.js';

/**
 * LUNA Real-Life Disaster Realism & Sensory Engine.
 * Translates verified real-world earthquake & fire survivor phenomena into
 * 3D visual effects, lighting dynamics, and procedural soundscapes:
 *   - Window crack fractures & broken glass shards (Gaziantep / Gölcük)
 *   - Hairline wall plaster cracks during S-wave peak
 *   - Volumetric flashlight beam & automatic power outage (6 Şubat / Loma Prieta)
 *   - Elevator shaft stack-effect smoke (Kartalkaya)
 *   - Smoke stratification & breathing/cough cue when upright (Gayrettepe)
 *   - Structural concrete creak & glass crunch audio
 */

function makeCrackTexture(heavy = true) {
  const c = document.createElement('canvas');
  c.width = c.height = 512;
  const g = c.getContext('2d');
  g.clearRect(0, 0, 512, 512);

  function branch(x, y, angle, len, width, depth) {
    if (depth <= 0 || len < 8) return;
    g.strokeStyle = heavy ? 'rgba(225,242,255,0.78)' : 'rgba(55,62,74,0.48)';
    g.lineWidth = width;
    g.beginPath();
    g.moveTo(x, y);
    const nx = x + Math.cos(angle) * len;
    const ny = y + Math.sin(angle) * len;
    g.lineTo(nx, ny);
    g.stroke();

    branch(nx, ny, angle + (Math.random() - 0.5) * 0.65, len * 0.72, width * 0.75, depth - 1);
    if (Math.random() > 0.42) {
      branch(nx, ny, angle + (Math.random() > 0.5 ? 0.55 : -0.55), len * 0.56, width * 0.65, depth - 1);
    }
  }

  // Deterministic-looking spiderweb fractures
  const origins = heavy ? [[170, 210], [360, 290]] : [[250, 90]];
  for (const [ox, oy] of origins) {
    const rays = heavy ? 6 : 3;
    for (let r = 0; r < rays; r++) {
      branch(ox, oy, (r / rays) * Math.PI * 2 + 0.3, heavy ? 54 : 68, heavy ? 2.4 : 1.8, heavy ? 4 : 3);
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function createRealismEffects({
  scene,
  camera,
  layout,
  hallEndZ,
  ensureAudio,
  roomLight1,
  roomLight2,
  sofaLampLight,
  setFlashlight,
  onBlackout,
}) {
  const halfW = layout.room.width / 2;
  const halfD = layout.room.depth / 2;
  const winW = layout.window.width;
  const winH = layout.window.top - layout.window.sill;
  const winCX = layout.window.center;
  const winCY = (layout.window.sill + layout.window.top) / 2;

  // 1. Window fracture overlay (appears during S-wave peak)
  const windowCrackMat = new THREE.MeshBasicMaterial({
    map: makeCrackTexture(true),
    transparent: true,
    opacity: 0,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  const windowCrack = new THREE.Mesh(new THREE.PlaneGeometry(winW - 0.1, winH - 0.1), windowCrackMat);
  windowCrack.position.set(winCX, winCY, -halfD + 0.025);
  windowCrack.visible = false;
  scene.add(windowCrack);

  // 2. Broken glass shards on floor in front of window
  const glassGroup = new THREE.Group();
  glassGroup.visible = false;
  const shardMat = new THREE.MeshStandardMaterial({
    color: 0xdcf4ff,
    roughness: 0.08,
    metalness: 0.2,
    transparent: true,
    opacity: 0.72,
    side: THREE.DoubleSide,
  });
  const shardGeo = new THREE.ConeGeometry(0.055, 0.008, 3);
  for (let i = 0; i < 22; i++) {
    const shard = new THREE.Mesh(shardGeo, shardMat);
    const sx = winCX + (((i * 0.73) % 1) - 0.5) * (winW * 0.88);
    const sz = -halfD + 0.25 + ((i * 0.39) % 1) * 0.95;
    shard.position.set(sx, 0.012, sz);
    shard.rotation.y = i * 1.1;
    shard.scale.set(0.6 + (i % 4) * 0.35, 1, 0.6 + (i % 3) * 0.3);
    glassGroup.add(shard);
  }
  scene.add(glassGroup);

  // 3. Subtle hairline plaster cracks on East & West walls
  const wallCrackMat = new THREE.MeshBasicMaterial({
    map: makeCrackTexture(false),
    transparent: true,
    opacity: 0,
    depthWrite: false,
  });
  const wallCracks = [];
  for (const [x, z, ry] of [
    [-halfW + 0.075, -1.5, Math.PI / 2],
    [halfW - 0.075, 0.2, -Math.PI / 2],
  ]) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 1.4), wallCrackMat);
    m.position.set(x, 1.85, z);
    m.rotation.y = ry;
    m.visible = false;
    scene.add(m);
    wallCracks.push(m);
  }

  // 4. Volumetric translucent flashlight cone attached to camera
  const coneGeo = new THREE.ConeGeometry(0.95, 4.6, 20, 1, true);
  coneGeo.translate(0, -2.3, 0);
  coneGeo.rotateX(Math.PI / 2);
  const coneMat = new THREE.MeshBasicMaterial({
    color: 0xfff3d1,
    transparent: true,
    opacity: 0.065,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });
  const flashlightCone = new THREE.Mesh(coneGeo, coneMat);
  flashlightCone.position.set(0.21, -0.15, -0.52);
  flashlightCone.visible = false;
  camera.add(flashlightCone);

  // 5. Elevator shaft stack-effect smoke (Kartalkaya fire realism)
  const elevSmokeGroup = new THREE.Group();
  elevSmokeGroup.position.set(-1.65, 0, hallEndZ - 0.16);
  elevSmokeGroup.visible = false;
  scene.add(elevSmokeGroup);
  const elevSmokeMat = new THREE.SpriteMaterial({
    map: particleTexture(false),
    color: 0x2a2d36,
    transparent: true,
    opacity: 0.55,
    depthWrite: false,
  });
  const elevWisps = Array.from({ length: 8 }, (_, i) => {
    const sp = new THREE.Sprite(elevSmokeMat);
    sp.userData = { offset: i / 8, drift: (i % 2 ? 1 : -1) * 0.14 };
    elevSmokeGroup.add(sp);
    return sp;
  });

  // Procedural sensory audio cues
  let lastCreakAt = 0;
  let lastGlassAt = 0;
  let lastCoughAt = 0;

  function playCreak(intensity = 0.5) {
    const now = performance.now();
    if (now - lastCreakAt < 1100) return;
    lastCreakAt = now;
    const ctx = ensureAudio(); if (!ctx) return;
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = 'sawtooth';
    o.frequency.setValueAtTime(92 + Math.random() * 28, ctx.currentTime);
    o.frequency.exponentialRampToValueAtTime(52, ctx.currentTime + 0.42);
    const filt = ctx.createBiquadFilter();
    filt.type = 'bandpass';
    filt.frequency.value = 180;
    g.gain.setValueAtTime(0.025 + intensity * 0.04, ctx.currentTime);
    g.gain.exponentialRampToValueAtTime(0.0008, ctx.currentTime + 0.45);
    o.connect(filt); filt.connect(g); g.connect(ctx.destination);
    o.start(); o.stop(ctx.currentTime + 0.45);
  }

  function playGlassCrunch() {
    const now = performance.now();
    if (now - lastGlassAt < 650) return;
    lastGlassAt = now;
    const ctx = ensureAudio(); if (!ctx) return;
    const dur = 0.09;
    const buf = ctx.createBuffer(1, Math.floor(ctx.sampleRate * dur), ctx.sampleRate);
    const d = buf.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * Math.exp(-i / (ctx.sampleRate * 0.018));
    const src = ctx.createBufferSource(); src.buffer = buf;
    const filt = ctx.createBiquadFilter(); filt.type = 'highpass'; filt.frequency.value = 2600;
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.06, ctx.currentTime);
    g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + dur);
    src.connect(filt); filt.connect(g); g.connect(ctx.destination);
    src.start();
  }

  function playSmokeCough() {
    const now = performance.now();
    if (now - lastCoughAt < 4200) return;
    lastCoughAt = now;
    const ctx = ensureAudio(); if (!ctx) return;
    const dur = 0.22;
    const buf = ctx.createBuffer(1, Math.floor(ctx.sampleRate * dur), ctx.sampleRate);
    const d = buf.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * Math.sin((i / d.length) * Math.PI);
    const src = ctx.createBufferSource(); src.buffer = buf;
    const filt = ctx.createBiquadFilter(); filt.type = 'bandpass'; filt.frequency.value = 620; filt.Q.value = 2.4;
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.045, ctx.currentTime);
    g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + dur);
    src.connect(filt); filt.connect(g); g.connect(ctx.destination);
    src.start();
  }

  let cracked = false;
  let blackoutTriggered = false;

  function reset() {
    cracked = false;
    blackoutTriggered = false;
    windowCrack.visible = false;
    windowCrackMat.opacity = 0;
    glassGroup.visible = false;
    wallCrackMat.opacity = 0;
    for (const m of wallCracks) m.visible = false;
    elevSmokeGroup.visible = false;
    flashlightCone.visible = false;
  }

  function setConeVisible(on) {
    flashlightCone.visible = Boolean(on);
  }

  function triggerBlackout(state) {
    if (blackoutTriggered) return;
    blackoutTriggered = true;
    state.blackoutActive = true;
    roomLight1.intensity = 0.16;
    roomLight2.intensity = 0.08;
    sofaLampLight.intensity = 0.0;
    setFlashlight(true);
    if (onBlackout) onBlackout();
  }

  function update({ dt, now, elapsed, state, active, speedMps, variation }) {
    const pWaveSec = variation?.pWaveSec ?? 2.2;
    const crackAt = variation?.crackAt ?? 5.0;
    const blackoutAt = variation?.blackoutAt ?? null;

    if (state.scenario === 'earthquake') {
      elevSmokeGroup.visible = false;

      // Structural creak during S-wave
      if (active && elapsed >= pWaveSec) {
        playCreak(0.6);
      }

      // Window fracture & broken glass at S-wave peak
      if (!cracked && crackAt !== null && elapsed >= crackAt) {
        cracked = true;
        windowCrack.visible = true;
        glassGroup.visible = true;
        for (const m of wallCracks) m.visible = true;
        playGlassCrunch();
      }
      if (cracked) {
        windowCrackMat.opacity = Math.min(0.82, windowCrackMat.opacity + dt * 1.4);
        wallCrackMat.opacity = Math.min(0.52, wallCrackMat.opacity + dt * 0.7);
      }

      // Realistic electrical power outage (when variation includes blackout)
      if (!blackoutTriggered && blackoutAt !== null && elapsed >= blackoutAt && active) {
        blackoutTriggered = true;
        state.blackoutActive = true;
        roomLight1.intensity = 0.18;
        roomLight2.intensity = 0.1;
        sofaLampLight.intensity = 0.0;
        setFlashlight(true);
        if (onBlackout) onBlackout();
      }

      // Broken glass crunch if player walks near the fractured window
      if (cracked && speedMps > 0.35 && state.z < -halfD + 1.25 && Math.abs(state.x - winCX) < winW * 0.5) {
        playGlassCrunch();
      }
    } else {
      // Fire scenario: optional blackout + elevator stack-effect smoke + upright smoke cough cue
      if (!blackoutTriggered && blackoutAt !== null && elapsed >= blackoutAt && !state.completed) {
        blackoutTriggered = true;
        state.blackoutActive = true;
        roomLight1.intensity = 0.15;
        roomLight2.intensity = 0.08;
        sofaLampLight.intensity = 0.0;
        setFlashlight(true);
        if (onBlackout) onBlackout();
      }

      elevSmokeGroup.visible = true;
      for (const sp of elevWisps) {
        const u = (now * 0.00038 + sp.userData.offset) % 1;
        sp.position.set(
          Math.sin(u * 5 + sp.userData.offset * 8) * sp.userData.drift,
          0.3 + u * 2.3,
          -u * 0.25
        );
        sp.scale.setScalar(0.32 + u * 0.85);
      }

      const standingInSmoke = state.z < halfD && !state.crouching && !state.fireExtinguished && !state.completed;
      if (standingInSmoke && elapsed > 3.0) {
        playSmokeCough();
      }
    }
  }

  return { reset, update, setConeVisible, triggerBlackout };
}
