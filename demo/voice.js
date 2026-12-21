/**
 * LUNA S12 Voice Gateway Client (Turkish Web Speech ASR + Barge-in + Turkish TTS Coach).
 * Connects browser microphone & quick voice queries to POST /api/voice/query.
 */
export function createVoiceAssistant({
  getState,
  onAction,
  isAudioEnabled,
}) {
  const topBtn = document.getElementById('btnVoice');
  const micBtn = document.getElementById('voiceMicBtn');
  const coachToggle = document.getElementById('voiceCoachToggle');
  const badge = document.getElementById('voiceStatus');
  const transcriptEl = document.getElementById('voiceTranscript');
  const replyEl = document.getElementById('voiceReply');
  const citationEl = document.getElementById('voiceCitation');
  const inputEl = document.getElementById('voiceInput');
  const sendBtn = document.getElementById('voiceSendBtn');
  const quickBtns = document.querySelectorAll('.voice-chip');

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const synth = window.speechSynthesis || null;

  let recognition = null;
  let listening = false;
  let coachEnabled = localStorage.getItem('lunaVoiceCoach') !== 'off';
  let turkishVoice = null;
  let lastAnnouncement = '';
  let lastAnnouncementAt = 0;

  function pickTurkishVoice() {
    if (!synth) return null;
    const voices = synth.getVoices();
    turkishVoice =
      voices.find(v => /^tr(-|_)?TR$/i.test(v.lang)) ||
      voices.find(v => /^tr/i.test(v.lang)) ||
      null;
    return turkishVoice;
  }
  if (synth) {
    pickTurkishVoice();
    synth.onvoiceschanged = pickTurkishVoice;
  }

  function updateCoachButton() {
    if (!coachToggle) return;
    coachToggle.textContent = coachEnabled ? 'Sesli Koç: Açık' : 'Sesli Koç: Kapalı';
    coachToggle.classList.toggle('muted', !coachEnabled);
  }
  updateCoachButton();

  function setStatus(text, cls = 'badge') {
    if (!badge) return;
    badge.textContent = text;
    badge.className = cls;
  }

  function stopSpeaking() {
    if (synth) {
      try { synth.cancel(); } catch { /* ignore */ }
    }
  }

  function speak(text, { force = false } = {}) {
    if (!text || !synth) return;
    if (!force && (!coachEnabled || !isAudioEnabled())) return;
    stopSpeaking();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = 'tr-TR';
    utter.rate = 1.04;
    utter.pitch = 1.0;
    const voice = turkishVoice || pickTurkishVoice();
    if (voice) utter.voice = voice;
    utter.onstart = () => setStatus('Konuşuyor…', 'badge ok');
    utter.onend = () => setStatus(listening ? 'Dinliyor…' : 'Hazır · TR', 'badge ok');
    utter.onerror = () => setStatus('Hazır · TR', 'badge ok');
    try {
      synth.speak(utter);
    } catch {
      // Browser autoplay restriction before user gesture
    }
  }

  function announce(text, { urgent = false } = {}) {
    if (!text || !coachEnabled || !isAudioEnabled()) return;
    const now = performance.now();
    if (!urgent && text === lastAnnouncement && now - lastAnnouncementAt < 4000) return;
    if (!urgent && now - lastAnnouncementAt < 1800) return;
    lastAnnouncement = text;
    lastAnnouncementAt = now;
    if (replyEl) replyEl.textContent = text;
    speak(text);
  }

  async function sendQuery(text, { speakReply = true } = {}) {
    const cleaned = String(text || '').trim();
    if (!cleaned) return;
    if (transcriptEl) transcriptEl.textContent = `“${cleaned}”`;
    setStatus('Yanıtlanıyor…', 'badge');

    try {
      const res = await fetch('/api/voice/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ transcript: cleaned, state: getState() }),
      });
      if (!res.ok) throw new Error('voice query failed');
      const data = await res.json();

      if (replyEl) replyEl.textContent = data.speech_text || 'Sesli yanıt durduruldu.';
      if (citationEl) {
        if (data.citations && data.citations.length > 0) {
          const top = data.citations[0];
          citationEl.textContent = `Kaynak: ${top.source_pdf.replaceAll('_', ' ')} · s. ${top.page_start} (${data.latency_ms} ms)`;
          citationEl.hidden = false;
        } else {
          citationEl.hidden = true;
        }
      }

      if (data.client_action) {
        if (data.client_action === 'stop_speech') stopSpeaking();
        else onAction(data.client_action);
      }

      setStatus('Hazır · TR', 'badge ok');
      if (speakReply && data.speech_text) {
        speak(data.speech_text, { force: isAudioEnabled() });
      }
    } catch {
      setStatus('Ses API Hatası', 'badge err');
      if (replyEl) replyEl.textContent = 'Sesli asistana ulaşılamadı. Sunucuyu kontrol et.';
    }
  }

  function setListeningUI(active) {
    listening = active;
    if (topBtn) {
      topBtn.classList.toggle('active', active);
      topBtn.textContent = active ? '[V] Dinliyor…' : '[V] Sesli Asistan';
    }
    if (micBtn) {
      micBtn.classList.toggle('active', active);
      micBtn.textContent = active ? 'Dinliyor… (Durdur)' : '[V] Konuş (TR)';
    }
    setStatus(active ? 'Dinliyor…' : 'Hazır · TR', active ? 'badge ok' : 'badge ok');
  }

  function toggleListening() {
    if (!SpeechRecognition) {
      setStatus('Mikrofon desteklenmiyor', 'badge');
      if (replyEl) replyEl.textContent = 'Bu tarayıcıda mikrofon ASR yok; aşağıdaki kutudan soru sorabilirsin.';
      inputEl?.focus();
      return;
    }

    if (listening && recognition) {
      recognition.stop();
      setListeningUI(false);
      return;
    }

    // Barge-in: immediately stop assistant speech when user activates mic
    stopSpeaking();

    recognition = new SpeechRecognition();
    recognition.lang = 'tr-TR';
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;
    recognition.continuous = false;

    let finalText = '';
    recognition.onstart = () => {
      setListeningUI(true);
      if (transcriptEl) transcriptEl.textContent = 'Konuşmanı dinliyorum…';
    };
    recognition.onresult = event => {
      let interim = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const chunk = event.results[i][0].transcript;
        if (event.results[i].isFinal) finalText += chunk;
        else interim += chunk;
      }
      if (transcriptEl) transcriptEl.textContent = `“${(finalText || interim).trim()}”`;
    };
    recognition.onerror = event => {
      setListeningUI(false);
      if (event.error === 'not-allowed') {
        setStatus('Mikrofon izni gerekli', 'badge err');
      } else {
        setStatus('Hazır · TR', 'badge ok');
      }
    };
    recognition.onend = () => {
      setListeningUI(false);
      if (finalText.trim()) sendQuery(finalText.trim(), { speakReply: true });
    };

    try {
      recognition.start();
    } catch {
      setListeningUI(false);
    }
  }

  if (topBtn) topBtn.onclick = toggleListening;
  if (micBtn) micBtn.onclick = toggleListening;
  if (coachToggle) {
    coachToggle.onclick = () => {
      coachEnabled = !coachEnabled;
      localStorage.setItem('lunaVoiceCoach', coachEnabled ? 'on' : 'off');
      if (!coachEnabled) stopSpeaking();
      updateCoachButton();
    };
  }
  if (sendBtn && inputEl) {
    const submit = () => {
      const q = inputEl.value.trim();
      if (!q) return;
      inputEl.value = '';
      sendQuery(q, { speakReply: true });
      inputEl.blur();
    };
    sendBtn.onclick = submit;
    inputEl.addEventListener('keydown', e => {
      if (e.key === 'Enter') {
        e.preventDefault();
        submit();
      }
    });
  }
  quickBtns.forEach(btn => {
    btn.onclick = () => sendQuery(btn.dataset.q || btn.textContent, { speakReply: true });
  });

  // Check backend voice gateway readiness on load
  fetch('/api/voice/status')
    .then(r => (r.ok ? r.json() : null))
    .then(info => {
      if (info && info.status === 'ok') {
        setStatus('Hazır · TR', 'badge ok');
      }
    })
    .catch(() => setStatus('Çevrimdışı', 'badge err'));

  return { toggleListening, sendQuery, announce, stopSpeaking, inputEl };
}
