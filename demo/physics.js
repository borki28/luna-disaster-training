import * as THREE from 'three';

/**
 * Lightweight 3D seismic rigid-body, pendulum, and hinge physics engine for LUNA.
 * Designed for 200+ FPS in desktop and WebXR VR without external WASM overhead.
 */
export function createPhysicsWorld({ scene, layout, onImpact }) {
  const GRAVITY = -9.81;
  const bodies = [];
  const pendulums = [];
  const hinges = [];
  const tilts = [];

  const tmpPos = new THREE.Vector3();
  const tmpQuat = new THREE.Quaternion();
  const tmpScale = new THREE.Vector3();

  // Authentic 2-phase seismic ground acceleration (m/s^2) + optional post-quake aftershock
  let pWaveSec = 2.2;
  let aftershockAt = null;
  function configure(variation = {}) {
    pWaveSec = variation.pWaveSec ?? 2.2;
    aftershockAt = variation.aftershockAt ?? null;
  }

  function seismicAcceleration(time, active) {
    // Brief secondary aftershock tremor during evacuation prep (if scenario includes one)
    if (!active && aftershockAt !== null && time >= aftershockAt && time <= aftershockAt + 3.6) {
      const aTime = time - aftershockAt;
      const env = Math.sin((aTime / 3.6) * Math.PI) * 0.42;
      return {
        ax: env * (3.0 * Math.sin(time * 16.0) + 1.5 * Math.cos(time * 23.0)),
        az: env * (2.4 * Math.cos(time * 14.5)),
        envelope: env,
        phase: 'aftershock',
      };
    }
    if (!active || time <= 0 || time >= layout.shakingSeconds) {
      return { ax: 0, az: 0, envelope: 0, phase: 'rest' };
    }
    const remaining = layout.shakingSeconds - time;
    const decay = Math.min(1, remaining / 1.8);
    if (time < pWaveSec) {
      const pEnv = Math.min(1, time / Math.max(0.3, pWaveSec * 0.35)) * 0.24;
      const ax = pEnv * (2.6 * Math.sin(time * 24.0) + 1.4 * Math.cos(time * 31.5));
      const az = pEnv * (2.2 * Math.cos(time * 22.5) + 1.1 * Math.sin(time * 29.0));
      return { ax, az, envelope: pEnv, phase: 'p_wave' };
    }
    const sTime = time - pWaveSec;
    const sAttack = Math.min(1, sTime / 0.85);
    const pulse = 0.78 + 0.36 * Math.sin(Math.PI * Math.min(1, sTime / Math.max(1, layout.shakingSeconds - pWaveSec)))
      + 0.2 * Math.exp(-Math.pow((time - layout.shakingSeconds * 0.64) / 1.2, 2));
    const envelope = Math.max(0, sAttack * decay * pulse);
    const ax = envelope * (
      3.5 * Math.sin(time * 13.2) +
      2.0 * Math.sin(time * 21.7 + 0.8) +
      1.0 * Math.cos(time * 7.4)
    );
    const az = envelope * (
      2.7 * Math.cos(time * 11.4 + 0.5) +
      1.6 * Math.sin(time * 18.9 + 1.7) +
      0.85 * Math.sin(time * 6.1)
    );
    return { ax, az, envelope, phase: 's_wave' };
  }

  /**
   * Register a mesh or group as a dynamic rigid body resting on a support surface.
   * support: { minX, maxX, minZ, maxZ, y } in world coordinates.
   */
  function addBody(mesh, {
    halfHeight = 0.08,
    radius = 0.08,
    friction = 0.34,
    restitution = 0.24,
    material = 'wood',
    support = null,
    tippable = false,
    releaseDelay = 0,
    pushDir = null, // optional world-space bias (e.g. off shelf edge)
  } = {}) {
    mesh.updateWorldMatrix(true, false);
    const homeParent = mesh.parent;
    const homeLocalPos = mesh.position.clone();
    const homeLocalRot = mesh.rotation.clone();
    const worldPos = new THREE.Vector3();
    const worldQuat = new THREE.Quaternion();
    const worldScale = new THREE.Vector3();
    mesh.matrixWorld.decompose(worldPos, worldQuat, worldScale);

    const body = {
      mesh,
      homeParent,
      homeLocalPos,
      homeLocalRot,
      homeWorldPos: worldPos.clone(),
      homeWorldQuat: worldQuat.clone(),
      homeWorldScale: worldScale.clone(),
      pos: worldPos.clone(),
      vel: new THREE.Vector3(),
      angVel: new THREE.Vector3(),
      halfHeight,
      radius,
      friction,
      restitution,
      material,
      support,
      tippable,
      releaseDelay,
      pushDir: pushDir ? new THREE.Vector3(...pushDir) : null,
      detached: false,
      onSupport: Boolean(support),
      tipped: false,
      sleeping: false,
      impactCooldown: 0,
    };
    bodies.push(body);
    return body;
  }

  /**
   * Second-order damped 2-axis pendulum (chandelier, hanging frames, curtains).
   */
  function addPendulum(object, {
    length = 1.1,
    damping = 0.65,
    gain = 1.0,
    axisX = true,
    axisZ = true,
    maxAngle = 0.55,
  } = {}) {
    pendulums.push({
      object,
      length,
      damping,
      gain,
      axisX,
      axisZ,
      maxAngle,
      baseRx: object.rotation.x,
      baseRz: object.rotation.z,
      rx: 0,
      rz: 0,
      vx: 0,
      vz: 0,
    });
  }

  /**
   * Spring-damper tilt for tall furniture (bookshelf, monitor, floor lamp, plant).
   */
  function addTilt(object, {
    stiffness = 38,
    damping = 4.5,
    gain = 0.014,
    maxAngle = 0.14,
    phase = 0,
  } = {}) {
    tilts.push({
      object,
      stiffness,
      damping,
      gain,
      maxAngle,
      phase,
      baseRx: object.rotation.x,
      baseRz: object.rotation.z,
      rx: 0,
      rz: 0,
      vx: 0,
      vz: 0,
    });
  }

  /**
   * Hinged door (e.g., kitchen cabinet door swinging open during tremor).
   */
  function addHinge(pivot, {
    minAngle = 0,
    maxAngle = 1.15,
    direction = 1,
    damping = 1.8,
    gain = 0.35,
    latchThreshold = 2.4,
  } = {}) {
    hinges.push({
      pivot,
      minAngle,
      maxAngle,
      direction,
      damping,
      gain,
      latchThreshold,
      baseRy: pivot.rotation.y,
      angle: 0,
      vel: 0,
      unlatched: false,
    });
  }

  function reset() {
    for (const b of bodies) {
      if (b.detached && b.homeParent) {
        b.homeParent.add(b.mesh);
      }
      b.mesh.position.copy(b.homeLocalPos);
      b.mesh.rotation.copy(b.homeLocalRot);
      b.mesh.scale.copy(b.homeWorldScale);
      b.mesh.updateWorldMatrix(true, false);
      b.mesh.matrixWorld.decompose(tmpPos, tmpQuat, tmpScale);
      b.pos.copy(tmpPos);
      b.vel.set(0, 0, 0);
      b.angVel.set(0, 0, 0);
      b.detached = false;
      b.onSupport = Boolean(b.support);
      b.tipped = false;
      b.sleeping = false;
      b.impactCooldown = 0;
    }
    for (const p of pendulums) {
      p.rx = p.rz = p.vx = p.vz = 0;
      p.object.rotation.x = p.baseRx;
      p.object.rotation.z = p.baseRz;
    }
    for (const t of tilts) {
      t.rx = t.rz = t.vx = t.vz = 0;
      t.object.rotation.x = t.baseRx;
      t.object.rotation.z = t.baseRz;
    }
    for (const h of hinges) {
      h.angle = 0;
      h.vel = 0;
      h.unlatched = false;
      h.pivot.rotation.y = h.baseRy;
    }
  }

  function detachToScene(b) {
    if (b.detached) return;
    b.mesh.updateWorldMatrix(true, false);
    b.mesh.matrixWorld.decompose(tmpPos, tmpQuat, tmpScale);
    scene.add(b.mesh);
    b.mesh.position.copy(tmpPos);
    b.mesh.quaternion.copy(tmpQuat);
    b.mesh.scale.copy(tmpScale);
    b.pos.copy(tmpPos);
    b.detached = true;
  }

  function triggerImpact(b, speed) {
    if (b.impactCooldown > 0 || speed < 0.55) return;
    b.impactCooldown = 0.18;
    if (onImpact) {
      onImpact(b.material, Math.min(1, (speed - 0.4) / 4.5));
    }
  }

  const halfW = layout.room.width / 2 - 0.14;
  const halfD = layout.room.depth / 2 - 0.14;

  function step(dt, elapsed, active) {
    const { ax, az, envelope } = seismicAcceleration(elapsed, active);
    const accelMag = Math.hypot(ax, az);

    // 1. Update pendulums (2nd-order damped harmonic oscillator)
    for (const p of pendulums) {
      const gOverL = 9.81 / p.length;
      if (p.axisZ) {
        const torqueZ = -gOverL * Math.sin(p.rz) - p.damping * p.vz - (ax * p.gain) / p.length;
        p.vz += torqueZ * dt;
        p.rz = THREE.MathUtils.clamp(p.rz + p.vz * dt, -p.maxAngle, p.maxAngle);
        p.object.rotation.z = p.baseRz + p.rz;
      }
      if (p.axisX) {
        const torqueX = -gOverL * Math.sin(p.rx) - p.damping * p.vx + (az * p.gain) / p.length;
        p.vx += torqueX * dt;
        p.rx = THREE.MathUtils.clamp(p.rx + p.vx * dt, -p.maxAngle, p.maxAngle);
        p.object.rotation.x = p.baseRx + p.rx;
      }
    }

    // 2. Update spring-damper furniture tilts
    for (const t of tilts) {
      const driveX = active ? (ax * Math.cos(t.phase) - az * Math.sin(t.phase)) : 0;
      const driveZ = active ? (az * Math.cos(t.phase) + ax * Math.sin(t.phase)) : 0;
      const alphaZ = -t.stiffness * t.rz - t.damping * t.vz - driveX * t.gain * t.stiffness * 0.28;
      const alphaX = -t.stiffness * t.rx - t.damping * t.vx + driveZ * t.gain * t.stiffness * 0.28;
      t.vz += alphaZ * dt;
      t.vx += alphaX * dt;
      t.rz = THREE.MathUtils.clamp(t.rz + t.vz * dt, -t.maxAngle, t.maxAngle);
      t.rx = THREE.MathUtils.clamp(t.rx + t.vx * dt, -t.maxAngle, t.maxAngle);
      t.object.rotation.z = t.baseRz + t.rz;
      t.object.rotation.x = t.baseRx + t.rx;
    }

    // 3. Update hinged cabinet doors
    for (const h of hinges) {
      if (!h.unlatched && active && accelMag > h.latchThreshold && elapsed > 1.8) {
        h.unlatched = true;
        h.vel = h.direction * (1.2 + 0.4 * Math.random());
      }
      if (!h.unlatched) continue;
      const torque = (active ? ax * h.gain * h.direction : 0) - h.damping * h.vel;
      h.vel += torque * dt;
      h.angle += h.vel * dt;
      if (h.angle < h.minAngle) {
        h.angle = h.minAngle;
        if (Math.abs(h.vel) > 0.7) triggerImpact({ material: 'wood', impactCooldown: 0 }, Math.abs(h.vel));
        h.vel = -h.vel * 0.35;
      } else if (h.angle > h.maxAngle) {
        h.angle = h.maxAngle;
        h.vel = -h.vel * 0.3;
      }
      h.pivot.rotation.y = h.baseRy + h.angle;
    }

    // 4. Update dynamic rigid bodies
    for (const b of bodies) {
      if (b.impactCooldown > 0) b.impactCooldown = Math.max(0, b.impactCooldown - dt);
      if (b.sleeping && !active) continue;

      const staticThreshold = b.friction * 9.81;

      if (!b.detached) {
        if (!active || elapsed < b.releaseDelay) continue;
        if (accelMag <= staticThreshold * 0.85) continue;
        detachToScene(b);
        if (b.pushDir) {
          b.vel.x += b.pushDir.x * 0.45;
          b.vel.z += b.pushDir.z * 0.45;
        }
      }

      b.sleeping = false;

      // Determine current floor/support elevation
      const s = b.support;
      const withinSupport = s &&
        b.pos.x >= s.minX && b.pos.x <= s.maxX &&
        b.pos.z >= s.minZ && b.pos.z <= s.maxZ;
      const surfaceY = (b.onSupport && withinSupport) ? s.y : 0;
      const restY = surfaceY + (b.tipped ? b.radius : b.halfHeight);
      const grounded = b.pos.y <= restY + 0.008 && b.vel.y <= 0.05;

      if (b.onSupport && !withinSupport) {
        // Slid off the edge of the desk/table/shelf! Add tipping angular impulse.
        b.onSupport = false;
        const edgeX = b.pos.x < s.minX ? -1 : (b.pos.x > s.maxX ? 1 : 0);
        const edgeZ = b.pos.z < s.minZ ? -1 : (b.pos.z > s.maxZ ? 1 : 0);
        b.angVel.z -= edgeX * (3.5 + Math.random() * 2.2);
        b.angVel.x += edgeZ * (3.5 + Math.random() * 2.2);
        b.angVel.y += (Math.random() - 0.5) * 3.0;
      }

      if (grounded) {
        b.pos.y = restY;
        b.vel.y = 0;

        // Horizontal inertial force from ground shaking minus Coulomb kinetic friction
        let fx = active ? -ax * 0.55 : 0;
        let fz = active ? -az * 0.55 : 0;
        if (active && b.pushDir && b.onSupport) {
          fx += b.pushDir.x * envelope * 2.4;
          fz += b.pushDir.z * envelope * 2.4;
        }

        // Tall objects (vase, mug) tip over when horizontal shaking exceeds stability
        if (b.tippable && !b.tipped && active && accelMag > staticThreshold * 1.05) {
          b.tipped = true;
          b.angVel.x += (Math.random() - 0.5) * 5.0;
          b.angVel.z += (ax > 0 ? -1 : 1) * (4.0 + Math.random() * 2.5);
          b.vel.x += -ax * 0.14;
          b.vel.z += -az * 0.14;
          triggerImpact(b, 1.8);
        }

        b.vel.x += fx * dt;
        b.vel.z += fz * dt;

        // Kinetic friction deceleration
        const horizSpeed = Math.hypot(b.vel.x, b.vel.z);
        const fricDecel = b.friction * 9.81 * dt;
        if (horizSpeed <= fricDecel) {
          b.vel.x = 0;
          b.vel.z = 0;
        } else {
          const scale = (horizSpeed - fricDecel) / horizSpeed;
          b.vel.x *= scale;
          b.vel.z *= scale;
        }

        // Spin damping on surface
        const angDamp = Math.exp(-7.5 * dt);
        b.angVel.multiplyScalar(angDamp);
      } else {
        // Free-fall under gravity
        b.vel.y += GRAVITY * dt;
      }

      // Integrate position
      b.pos.x += b.vel.x * dt;
      b.pos.y += b.vel.y * dt;
      b.pos.z += b.vel.z * dt;

      // Floor / support collision & bounce
      const newSurfaceY = (b.onSupport && withinSupport) ? s.y : 0;
      const newRestY = newSurfaceY + (b.tipped ? b.radius : b.halfHeight);
      if (b.pos.y < newRestY) {
        const impactSpeed = Math.abs(b.vel.y);
        b.pos.y = newRestY;
        if (impactSpeed > 0.45) {
          triggerImpact(b, impactSpeed);
          b.vel.y = impactSpeed * b.restitution;
          b.vel.x *= 0.72;
          b.vel.z *= 0.72;
          b.angVel.x += (Math.random() - 0.5) * impactSpeed * 1.4;
          b.angVel.z += (Math.random() - 0.5) * impactSpeed * 1.4;
          if (!b.tipped && impactSpeed > 1.2) b.tipped = true;
        } else {
          b.vel.y = 0;
        }
      }

      // Room wall bounds collision
      if (b.pos.x < -halfW) { b.pos.x = -halfW; b.vel.x = Math.abs(b.vel.x) * 0.4; }
      if (b.pos.x > halfW) { b.pos.x = halfW; b.vel.x = -Math.abs(b.vel.x) * 0.4; }
      if (b.pos.z < -halfD) { b.pos.z = -halfD; b.vel.z = Math.abs(b.vel.z) * 0.4; }
      if (b.pos.z > halfD) { b.pos.z = halfD; b.vel.z = -Math.abs(b.vel.z) * 0.4; }

      // Integrate rotation
      b.mesh.position.copy(b.pos);
      if (b.angVel.lengthSq() > 1e-5) {
        b.mesh.rotation.x += b.angVel.x * dt;
        b.mesh.rotation.y += b.angVel.y * dt;
        b.mesh.rotation.z += b.angVel.z * dt;
      }

      // Gently settle tipped objects flat on floor when nearly stopped
      if (!active && grounded && b.vel.lengthSq() < 0.0004 && b.angVel.lengthSq() < 0.002) {
        b.vel.set(0, 0, 0);
        b.angVel.set(0, 0, 0);
        b.sleeping = true;
      }
    }
  }

  return { addBody, addPendulum, addTilt, addHinge, step, reset, configure, seismicAcceleration };
}
