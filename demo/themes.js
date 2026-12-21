import * as THREE from 'three';

/**
 * Distinct Time-of-Day & Room Mood Visual Themes for LUNA scenario variations.
 * Transforms sky, directional sun/moon shaft light, wall tone, and ambient contrast
 * so each Earthquake and Fire variation looks visually distinct and cinematic.
 */
export const VISUAL_THEMES = {
  sunset_home: {
    sky: 0x0b1930,
    fog: 0x0d1b30,
    hemiSky: 0xdbeafe,
    hemiGround: 0x423326,
    hemiIntensity: 0.62,
    keyColor: 0xffb37a,
    keyIntensity: 0.95,
    keyPos: [5, 8, -16],
    room1Color: 0xffdaac,
    room2Color: 0xffebd7,
    wallTint: 0xffffff,
    accentTint: 0xe2e8f0,
    cityTint: 0xffffff,
    exposure: 1.18,
  },
  night_storm: {
    sky: 0x050a14,
    fog: 0x060b16,
    hemiSky: 0x6b8ec4,
    hemiGround: 0x1d1a18,
    hemiIntensity: 0.36,
    keyColor: 0x7aa7ff,
    keyIntensity: 0.72,
    keyPos: [-4, 11, -18],
    room1Color: 0xffe4bc,
    room2Color: 0xdbeafe,
    wallTint: 0xdce6f2,
    accentTint: 0xbfd0e3,
    cityTint: 0x7a8fb0,
    exposure: 1.08,
  },
  daylight_bright: {
    sky: 0x5c8ec9,
    fog: 0x9cb8d9,
    hemiSky: 0xf8fbff,
    hemiGround: 0x6b5847,
    hemiIntensity: 0.92,
    keyColor: 0xfff3dc,
    keyIntensity: 1.65,
    keyPos: [7, 13, -15],
    room1Color: 0xfff5e4,
    room2Color: 0xf4f9ff,
    wallTint: 0xfffdf9,
    accentTint: 0xeaf0f6,
    cityTint: 0xfff5e8,
    exposure: 1.24,
  },
  dusk_amber: {
    sky: 0x1a1426,
    fog: 0x1e1624,
    hemiSky: 0xfed7aa,
    hemiGround: 0x3b261c,
    hemiIntensity: 0.56,
    keyColor: 0xff9452,
    keyIntensity: 1.15,
    keyPos: [-6, 6, -15],
    room1Color: 0xffcfa0,
    room2Color: 0xffe3c2,
    wallTint: 0xfef3e6,
    accentTint: 0xe6d5c5,
    cityTint: 0xffcfa8,
    exposure: 1.16,
  },
};

export function applyVisualTheme(themeKey, {
  scene,
  renderer,
  hemiLight,
  sunLight,
  roomLight1,
  roomLight2,
  wallMat,
  accentWallMat,
  cityMaterial,
}) {
  const t = VISUAL_THEMES[themeKey] || VISUAL_THEMES.sunset_home;
  scene.background.setHex(t.sky);
  scene.fog.color.setHex(t.fog);
  hemiLight.color.setHex(t.hemiSky);
  hemiLight.groundColor.setHex(t.hemiGround);
  hemiLight.intensity = t.hemiIntensity;

  sunLight.color.setHex(t.keyColor);
  sunLight.intensity = t.keyIntensity;
  sunLight.position.set(...t.keyPos);

  roomLight1.color.setHex(t.room1Color);
  roomLight2.color.setHex(t.room2Color);
  wallMat.color.setHex(t.wallTint);
  accentWallMat.color.setHex(t.accentTint);
  cityMaterial.color.setHex(t.cityTint);
  renderer.toneMappingExposure = t.exposure;
}
