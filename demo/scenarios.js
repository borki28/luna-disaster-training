/**
 * Dynamic Earthquake & Fire scenario variations grounded in real-life disaster dynamics.
 * Supports non-repeating random selection on each run AND manual override by the user.
 */
export const SCENARIO_VARIATIONS = {
  earthquake: [
    {
      id: 'eq_night_blackout',
      label: 'Gece · Elektrik Kesintisi',
      theme: 'night_storm',
      brief: 'Pencere yakınında yakalandın; S-dalgası zirvesinde elektrikler kesilecek.',
      shakingSeconds: 13,
      pWaveSec: 2.2,
      crackAt: 4.8,
      blackoutAt: 5.2,
      aftershockAt: null,
      spawn: { x: -0.45, z: -1.96, yaw: 0.16 },
      ambientLight: 1.0,
    },
    {
      id: 'eq_strong_aftershock',
      label: 'Şiddetli Sarsıntı + Artçı',
      theme: 'dusk_amber',
      brief: 'Yemek alanında yakalandın; tahliye hazırlığında kısa bir artçı sarsıntı gelecek.',
      shakingSeconds: 11,
      pWaveSec: 1.6,
      crackAt: 4.2,
      blackoutAt: null,
      aftershockAt: 16.5,
      spawn: { x: 1.35, z: 0.45, yaw: -0.85 },
      ambientLight: 1.05,
    },
    {
      id: 'eq_daylight_long',
      label: 'Uzun Süreli Şiddetli Deprem',
      theme: 'daylight_bright',
      brief: 'Salon ortasında uzun süreli güçlü yanal sarsıntı; kırık cam ve devrilen eşyalara dikkat.',
      shakingSeconds: 15,
      pWaveSec: 2.5,
      crackAt: 5.5,
      blackoutAt: null,
      aftershockAt: null,
      spawn: { x: -1.15, z: 0.25, yaw: 0.42 },
      ambientLight: 1.15,
    },
    {
      id: 'eq_sudden_jolt',
      label: 'Ön Uyarısız Ani S-Dalgası',
      theme: 'sunset_home',
      brief: 'P-dalgası neredeyse yok; ilk saniyede şiddetli sarsıntı ve erken elektrik kesintisi.',
      shakingSeconds: 12,
      pWaveSec: 0.5,
      crackAt: 3.1,
      blackoutAt: 3.8,
      aftershockAt: null,
      spawn: { x: 0.65, z: -1.45, yaw: 0.65 },
      ambientLight: 0.92,
    },
  ],
  fire: [
    {
      id: 'fire_dense_smoke',
      label: 'Yoğun Duman · Sıcak Kapı İzolasyonu',
      theme: 'dusk_amber',
      brief: 'Duman hızla tavanı kaplıyor ve koridor kapısı aşırı sıcak olabilir; çömel/sürün ve kapı sıcaksa oda izolasyonu uygula.',
      shakingSeconds: 0,
      blackoutAt: null,
      smokeFogStanding: 0.125,
      fireGrowthRate: 0.02,
      spawn: { x: 0.1, z: 0.52, yaw: -0.78 },
      ambientLight: 0.9,
      crisisTwists: { hotDoor: true, emptyExtinguisher: false, gasLeakRisk: false },
    },
    {
      id: 'fire_night_blackout',
      label: 'Gece Yangını · Boş Tüp + Kesinti',
      theme: 'night_storm',
      brief: 'Elektrik kesintisi ve basınçsız yangın tüpü sürprizi! Tüp boş çıkarsa vakit kaybetmeden tahliyeye geç.',
      shakingSeconds: 0,
      blackoutAt: 4.5,
      smokeFogStanding: 0.095,
      fireGrowthRate: 0.018,
      spawn: { x: -1.65, z: -0.35, yaw: -1.15 },
      ambientLight: 0.85,
      crisisTwists: { hotDoor: false, emptyExtinguisher: true, gasLeakRisk: false },
    },
    {
      id: 'fire_rapid_spread',
      label: 'Hızlı Büyüyen Başlangıç Yangını',
      theme: 'daylight_bright',
      brief: 'Alevler hızla büyüyor; vakit kaybetmeden alarm + PASS söndürücü uygula.',
      shakingSeconds: 0,
      blackoutAt: null,
      smokeFogStanding: 0.1,
      fireGrowthRate: 0.036,
      spawn: { x: -0.45, z: 1.45, yaw: -0.55 },
      ambientLight: 1.0,
      crisisTwists: { hotDoor: false, emptyExtinguisher: false, gasLeakRisk: false },
    },
  ],
};

const lastPicked = { earthquake: null, fire: null };

export function pickVariation(scenario, requestedId = 'random') {
  const list = SCENARIO_VARIATIONS[scenario] || SCENARIO_VARIATIONS.earthquake;
  if (requestedId && requestedId !== 'random') {
    const exact = list.find(v => v.id === requestedId);
    if (exact) {
      lastPicked[scenario] = exact.id;
      return exact;
    }
  }
  const pool = list.length > 1 ? list.filter(v => v.id !== lastPicked[scenario]) : list;
  const chosen = pool[Math.floor(Math.random() * pool.length)];
  lastPicked[scenario] = chosen.id;
  return chosen;
}
