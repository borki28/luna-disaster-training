import * as THREE from 'three';
import { L } from './i18n.js';

// The rig handles locomotion. The XR runtime owns the camera pose and projections.
export function createVR({renderer, scene, camera, state, startScenario, interact, resize}) {
  const button = document.getElementById('btnVR');
  const rig = new THREE.Group();
  scene.add(rig);
  rig.add(camera);
  renderer.xr.enabled = true;
  renderer.xr.setReferenceSpaceType('local-floor');
  const offset = new THREE.Vector3();
  const previous = new THREE.Vector3();
  const angles = new THREE.Euler(0,0,0,'YXZ');
  const orientation = new THREE.Quaternion();
  let tracked = false;
  let heading = 0;
  let canTurn = true;
  let low = false;

  const canvas = document.createElement('canvas');
  canvas.width = 1024;
  canvas.height = 128;
  const context = canvas.getContext('2d');
  const map = new THREE.CanvasTexture(canvas);
  map.colorSpace = THREE.SRGBColorSpace;
  const prompt = new THREE.Mesh(new THREE.PlaneGeometry(1.36,0.17),
    new THREE.MeshBasicMaterial({map,transparent:true,depthTest:false,depthWrite:false,toneMapped:false}));
  prompt.visible = false;
  prompt.renderOrder = 100;
  camera.add(prompt);
  prompt.position.set(0,-0.52,-1.6);
  let lastMessage = '';

  function display(message) {
    if (lastMessage === message) return;
    lastMessage = message;
    context.clearRect(0,0,1024,128);
    context.fillStyle = '#091626e6';
    context.fillRect(0,0,1024,128);
    context.textAlign = 'center';
    context.font = 'bold 34px sans-serif';
    context.fillStyle = '#ffffff';
    context.fillText(message,512,53,976);
    context.font = '26px sans-serif';
    context.fillStyle = '#9edcff';
    context.fillText(L('Sol çubuk: yürü   ·   Sağ: dön   ·   Tetik: etkileşim   ·   Kavrama: çömel'),512,102,980);
    map.needsUpdate = true;
  }
  function select() {
    if (!state.completed) interact();
  }
  function squeeze() {
    low = !low;
  }
  if (navigator.xr) {
    navigator.xr.isSessionSupported('immersive-vr').then(supported => {
      button.hidden = !supported;
    }).catch(() => { button.hidden = true; });
  }
  button.onclick = async () => {
    button.disabled = true;
    let session;
    try {
      session = await navigator.xr.requestSession('immersive-vr', {requiredFeatures:['local-floor']});
      await renderer.xr.setSession(session);
      session.addEventListener('select',select);
      session.addEventListener('squeeze',squeeze);
      tracked = low = false;
      canTurn = true;
      startScenario(state.scenario);
      heading = state.yaw;
      prompt.visible = true;
      button.textContent = 'VR';
    } catch {
      if (session) await session.end().catch(() => {});
      button.textContent = L('VR açılamadı · Tekrar dene');
    } finally {
      button.disabled = false;
    }
  };
  renderer.xr.addEventListener('sessionend', () => {
    prompt.visible = false;
    rig.position.set(0,0,0);
    rig.rotation.set(0,0,0);
    camera.fov = 76;
    resize();
  });

  function read(frame, resolveCollisions) {
    const pose = frame?.getViewerPose(renderer.xr.getReferenceSpace());
    if (!pose) return {forward:0, right:0};
    let forward = 0, right = 0, turn = 0;
    for (const source of frame.session.inputSources) {
      const axes = source.gamepad?.axes;
      if (!axes || axes.length < 2) continue;
      if (source.handedness === 'right') turn = axes.at(-2);
      else {
        right = axes.at(-2);
        forward = -axes.at(-1);
      }
    }
    const {position, orientation:q} = pose.transform;
    offset.set(position.x, 0, position.z);
    if (tracked) {
      const dx = offset.x-previous.x, dz = offset.z-previous.z;
      const c = Math.cos(heading), s = Math.sin(heading);
      [state.x,state.z] = resolveCollisions(state.x+c*dx+s*dz, state.z-s*dx+c*dz);
    }
    previous.copy(offset);
    tracked = true;
    if (Math.abs(turn)<0.25) canTurn = true;
    if (canTurn && Math.abs(turn)>0.7) {
      heading -= Math.sign(turn)*Math.PI/6;
      canTurn = false;
    }
    rig.rotation.y = heading;
    offset.applyQuaternion(rig.quaternion);
    angles.setFromQuaternion(orientation.set(q.x,q.y,q.z,q.w),'YXZ');
    state.yaw = heading + angles.y;
    state.pitch = angles.x;
    state.crouching = low || position.y < 1.18;
    state.headHeight = position.y;
    return {forward:Math.abs(forward)>0.15 ? forward : 0, right:Math.abs(right)>0.15 ? right : 0};
  }
  function place(floor, hint) {
    const height = state.headHeight ?? 1.65;
    const drop = low ? Math.max(0,height-1.05) : 0;
    rig.position.set(state.x-offset.x,floor-drop,state.z-offset.z);
    state.curCamY = floor + height - drop;
    display(state.nearby ? 'Tetik · ' + state.nearby.name : hint);
  }
  return {read, place};
}
