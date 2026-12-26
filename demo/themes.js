import * as THREE from 'three';

/**
 * Distinct Time-of-Day & Room Mood Visual Themes for LUNA scenario variations.
 * Transforms sky dome, Bosphorus horizon shader, exterior buildings, directional
 * sun/moon shaft light, wall tone, and ambient contrast for cinematic realism.
 */
export const VISUAL_THEMES = {
  sunset_home: {
    sky: 0x162642,
    skyZenith: 0x0c1a34,
    skyHorizon: 0x3b4d71,
    sunColor: 0xffb870,
    sunUv: [0.58, 0.62],
    sunSize: 0.045,
    dayMix: 0.32,
    starIntensity: 0.28,
    cityLift: 0.08,
    cityGain: 1.05,
    facadeTint: 0xd8dced,
    streetLampOn: true,
    fog: 0x111f36,
    hemiSky: 0xdbeafe,
    hemiGround: 0x423326,
    hemiIntensity: 0.65,
    keyColor: 0xffb37a,
    keyIntensity: 1.05,
    keyPos: [5, 8, -16],
    room1Color: 0xffdaac,
    room2Color: 0xffebd7,
    wallTint: 0xffffff,
    accentTint: 0xe2e8f0,
    cityTint: 0xffe6cc,
    exposure: 1.15,
  },
  night_storm: {
    sky: 0x050a14,
    skyZenith: 0x030710,
    skyHorizon: 0x0e1c33,
    sunColor: 0xcbe0ff,
    sunUv: [0.36, 0.72],
    sunSize: 0.032,
    dayMix: 0.0,
    starIntensity: 0.85,
    cityLift: 0.0,
    cityGain: 0.88,
    facadeTint: 0x7c8ea8,
    streetLampOn: true,
    fog: 0x060b16,
    hemiSky: 0x6b8ec4,
    hemiGround: 0x1d1a18,
    hemiIntensity: 0.38,
    keyColor: 0x7aa7ff,
    keyIntensity: 0.78,
    keyPos: [-4, 11, -18],
    room1Color: 0xffe4bc,
    room2Color: 0xdbeafe,
    wallTint: 0xdce6f2,
    accentTint: 0xbfd0e3,
    cityTint: 0x8ea4c9,
    exposure: 1.06,
  },
  daylight_bright: {
    sky: 0x6ba6e0,
    skyZenith: 0x3b82c4,
    skyHorizon: 0xdbeeff,
    sunColor: 0xfff8e1,
    sunUv: [0.64, 0.76],
    sunSize: 0.055,
    dayMix: 0.88,
    starIntensity: 0.0,
    cityLift: 0.24,
    cityGain: 1.38,
    facadeTint: 0xfff8ef,
    streetLampOn: false,
    fog: 0x9cb8d9,
    hemiSky: 0xf8fbff,
    hemiGround: 0x6b5847,
    hemiIntensity: 0.96,
    keyColor: 0xfff3dc,
    keyIntensity: 1.72,
    keyPos: [7, 13, -15],
    room1Color: 0xfff5e4,
    room2Color: 0xf4f9ff,
    wallTint: 0xfffdf9,
    accentTint: 0xeaf0f6,
    cityTint: 0xfff6eb,
    exposure: 1.18,
  },
  dusk_amber: {
    sky: 0x241932,
    skyZenith: 0x161229,
    skyHorizon: 0xd97343,
    sunColor: 0xff8a3d,
    sunUv: [0.46, 0.56],
    sunSize: 0.052,
    dayMix: 0.48,
    starIntensity: 0.18,
    cityLift: 0.1,
    cityGain: 1.12,
    facadeTint: 0xf5c8a8,
    streetLampOn: true,
    fog: 0x1e1624,
    hemiSky: 0xfed7aa,
    hemiGround: 0x3b261c,
    hemiIntensity: 0.58,
    keyColor: 0xff9452,
    keyIntensity: 1.22,
    keyPos: [-6, 6, -15],
    room1Color: 0xffcfa0,
    room2Color: 0xffe3c2,
    wallTint: 0xfef3e6,
    accentTint: 0xe6d5c5,
    cityTint: 0xffcfa8,
    exposure: 1.12,
  },
};

/**
 * Creates a time-of-day atmospheric Bosphorus backdrop ShaderMaterial.
 * Blends the Bosphorus skyline texture with a dynamic day/sunset/dusk/night sky gradient,
 * sun or moon disc, subtle stars at night, and atmospheric daylight haze.
 */
export function createBosphorusSkyMaterial(skylineTexture) {
  const t = VISUAL_THEMES.sunset_home;
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    fog: false,
    toneMapped: false,
    uniforms: {
      uMap: { value: skylineTexture },
      uSkyZenith: { value: new THREE.Color(t.skyZenith) },
      uSkyHorizon: { value: new THREE.Color(t.skyHorizon) },
      uSunColor: { value: new THREE.Color(t.sunColor) },
      uCityTint: { value: new THREE.Color(t.cityTint) },
      uSunUv: { value: new THREE.Vector2(...t.sunUv) },
      uSunSize: { value: t.sunSize },
      uDayMix: { value: t.dayMix },
      uStarIntensity: { value: t.starIntensity },
      uCityLift: { value: t.cityLift },
      uCityGain: { value: t.cityGain },
    },
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform sampler2D uMap;
      uniform vec3 uSkyZenith;
      uniform vec3 uSkyHorizon;
      uniform vec3 uSunColor;
      uniform vec3 uCityTint;
      uniform vec2 uSunUv;
      uniform float uSunSize;
      uniform float uDayMix;
      uniform float uStarIntensity;
      uniform float uCityLift;
      uniform float uCityGain;
      varying vec2 vUv;

      float hash21(vec2 p) {
        p = fract(p * vec2(234.34, 435.345));
        p += dot(p, p + 34.23);
        return fract(p.x * p.y);
      }

      void main() {
        vec3 tex = texture2D(uMap, vUv).rgb;
        float texLuma = dot(tex, vec3(0.299, 0.587, 0.114));

        // Vertical atmospheric sky gradient (horizon sits around vUv.y ~ 0.48)
        float skyGrad = smoothstep(0.46, 0.92, vUv.y);
        vec3 skyCol = mix(uSkyHorizon, uSkyZenith, pow(skyGrad, 0.72));

        // Sun / Moon disc + soft atmospheric halo
        vec2 aspectUv = vec2((vUv.x - uSunUv.x) * 2.1, vUv.y - uSunUv.y);
        float dSun = length(aspectUv);
        float disc = smoothstep(uSunSize, uSunSize * 0.45, dSun);
        float halo = exp(-dSun * 7.5) * (0.45 + 0.35 * uDayMix);
        skyCol += uSunColor * (disc * 1.15 + halo * 0.65);

        // Crisp circular procedural stars in upper sky during night/dusk
        if (uStarIntensity > 0.01 && vUv.y > 0.54) {
          vec2 starUv = vUv * vec2(260.0, 130.0);
          vec2 grid = floor(starUv);
          vec2 cell = fract(starUv) - 0.5;
          float h = hash21(grid);
          if (h > 0.991) {
            float starBright = (h - 0.991) / 0.009;
            float starDot = smoothstep(0.28, 0.04, length(cell));
            skyCol += vec3(0.88, 0.94, 1.0) * starBright * starDot * uStarIntensity * smoothstep(0.54, 0.76, vUv.y);
          }
        }

        // City & Bosphorus water treatment: lift shadows in daylight, preserve warm lights at night
        vec3 cityCol = (tex * uCityGain + vec3(uCityLift) * uSkyHorizon) * uCityTint;
        // Subtle blue-sky reflection on Bosphorus water band (lower third)
        float waterBand = 1.0 - smoothstep(0.18, 0.44, vUv.y);
        cityCol = mix(cityCol, cityCol * 0.68 + uSkyHorizon * 0.42, waterBand * uDayMix * 0.45);
        // Atmospheric aerial haze near horizon in daylight/sunset
        float haze = exp(-abs(vUv.y - 0.49) * 14.0) * (0.18 + 0.32 * uDayMix);
        cityCol = mix(cityCol, uSkyHorizon, haze);

        // Blend upper sky over the baked dark sky of bosphorus.png
        float upperMask = smoothstep(0.49, 0.64, vUv.y);
        float darkSkyMask = 1.0 - smoothstep(0.28, 0.58, texLuma);
        float skyMix = clamp(upperMask * (0.58 + 0.42 * darkSkyMask) + smoothstep(0.72, 0.9, vUv.y) * 0.45, 0.0, 1.0);

        vec3 finalCol = mix(cityCol, skyCol, skyMix);
        gl_FragColor = vec4(finalCol, 1.0);
      }
    `,
  });
}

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
  setStreetTheme = null,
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

  if (cityMaterial.uniforms) {
    cityMaterial.uniforms.uSkyZenith.value.setHex(t.skyZenith);
    cityMaterial.uniforms.uSkyHorizon.value.setHex(t.skyHorizon);
    cityMaterial.uniforms.uSunColor.value.setHex(t.sunColor);
    cityMaterial.uniforms.uCityTint.value.setHex(t.cityTint);
    cityMaterial.uniforms.uSunUv.value.set(...t.sunUv);
    cityMaterial.uniforms.uSunSize.value = t.sunSize;
    cityMaterial.uniforms.uDayMix.value = t.dayMix;
    cityMaterial.uniforms.uStarIntensity.value = t.starIntensity;
    cityMaterial.uniforms.uCityLift.value = t.cityLift;
    cityMaterial.uniforms.uCityGain.value = t.cityGain;
  } else if (cityMaterial.color) {
    cityMaterial.color.setHex(t.cityTint);
  }

  if (setStreetTheme) setStreetTheme(t);
  renderer.toneMappingExposure = t.exposure;
}
