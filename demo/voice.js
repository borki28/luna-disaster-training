/**
 * LUNA S12 Voice Gateway Client (Bilingual TR/EN Web Speech ASR + Barge-in + TTS Coach).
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

  let lang = localStorage.getItem('lunaLang') === 'en' ? 'en' : 'tr';
  let recognition = null;
  let listening = false;
  let coachEnabled = localStorage.getItem('lunaVoiceCoach') !== 'off';
  let turkishVoice = null;
  let englishVoice = null;
  let lastAnnouncement = '';
  let lastAnnouncementAt = 0;

  const isEn = () => lang === 'en';
  const readyLabel = () => (isEn() ? 'Ready · EN' : 'Hazır · TR');

  function pickVoices() {
    if (!synth) return;
    const voices = synth.getVoices() || [];
    turkishVoice =
      voices.find(v => /microsoft.*emel|google.*türk|google.*turkish/i.test(v.name)) ||
      voices.find(v => /^tr(-|_)?TR$/i.test(v.lang)) ||
      voices.find(v => /^tr/i.test(v.lang)) ||
      null;
    // Strict native American English (en-US) priority — never fall back to a Turkish voice
    englishVoice =
      voices.find(v => /google us english/i.test(v.name)) ||
      voices.find(v => /microsoft.*(aria|jenny|guy|andrew|brian|emma|ava).*online.*english.*united states/i.test(v.name)) ||
      voices.find(v => /microsoft.*(aria|jenny|guy|mark|david|zira)/i.test(v.name) && /^en[-_]US/i.test(v.lang)) ||
      voices.find(v => /^en[-_]US$/i.test(v.lang) && !/turkish|türk/i.test(v.name)) ||
      voices.find(v => /^en[-_]/i.test(v.lang) && !/turkish|türk/i.test(v.name)) ||
      null;
  }
  if (synth) {
    pickVoices();
    synth.onvoiceschanged = pickVoices;
  }

  function updateCoachButton() {
    if (!coachToggle) return;
    coachToggle.textContent = isEn()
      ? (coachEnabled ? 'Voice Coach: On' : 'Voice Coach: Off')
      : (coachEnabled ? 'Sesli Koç: Açık' : 'Sesli Koç: Kapalı');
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

  function setLang(nextLang) {
    lang = nextLang === 'en' ? 'en' : 'tr';
    stopSpeaking();
    updateCoachButton();
    setStatus(readyLabel(), 'badge ok');
    if (micBtn && !listening) {
      micBtn.textContent = isEn() ? '[V] Speak (EN)' : '[V] Konuş (TR)';
    }
    if (replyEl && (!lastAnnouncement || replyEl.textContent.includes('Mikrofona') || replyEl.textContent.includes('Click mic'))) {
      replyEl.textContent = isEn()
        ? 'Press mic or type an English question for AFAD-grounded guidance.'
        : 'Mikrofona basıp Türkçe soru sorabilir veya komut verebilirsin.';
    }
  }

  function speak(text, { force = false } = {}) {
    if (!text || !synth) return;
    if (!force && (!coachEnabled || !isAudioEnabled())) return;
    stopSpeaking();
    pickVoices();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = isEn() ? 'en-US' : 'tr-TR';
    utter.rate = isEn() ? 1.0 : 1.04;
    utter.pitch = 1.0;
    const chosen = isEn() ? englishVoice : turkishVoice;
    if (chosen) {
      utter.voice = chosen;
      utter.lang = chosen.lang || utter.lang;
    }
    utter.onstart = () => setStatus(isEn() ? 'Speaking…' : 'Konuşuyor…', 'badge ok');
    utter.onend = () => setStatus(listening ? (isEn() ? 'Listening…' : 'Dinliyor…') : readyLabel(), 'badge ok');
    utter.onerror = () => setStatus(readyLabel(), 'badge ok');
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
    setStatus(isEn() ? 'Answering…' : 'Yanıtlanıyor…', 'badge');

    try {
      const payloadState = { ...getState(), lang };
      const res = await fetch('/api/voice/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ transcript: cleaned, state: payloadState }),
      });
      if (!res.ok) throw new Error('voice query failed');
      const data = await res.json();

      if (replyEl) {
        replyEl.textContent = data.speech_text || (isEn() ? 'Voice output stopped.' : 'Sesli yanıt durduruldu.');
      }
      if (citationEl) {
        if (data.citations && data.citations.length > 0) {
          const top = data.citations[0];
          const prefix = isEn() ? 'Source' : 'Kaynak';
          const pg = isEn() ? 'p.' : 's.';
          citationEl.textContent = `${prefix}: ${top.source_pdf.replaceAll('_', ' ')} · ${pg} ${top.page_start} (${data.latency_ms} ms)`;
          citationEl.hidden = false;
        } else {
          citationEl.hidden = true;
        }
      }

      if (data.client_action) {
        if (data.client_action === 'stop_speech') stopSpeaking();
        else onAction(data.client_action);
      }

      setStatus(readyLabel(), 'badge ok');
      if (speakReply && data.speech_text) {
        speak(data.speech_text, { force: isAudioEnabled() });
      }
    } catch {
      setStatus(isEn() ? 'Voice API Error' : 'Ses API Hatası', 'badge err');
      if (replyEl) {
        replyEl.textContent = isEn()
          ? 'Could not reach the voice assistant. Check the server.'
          : 'Sesli asistana ulaşılamadı. Sunucuyu kontrol et.';
      }
    }
  }

  function setListeningUI(active) {
    listening = active;
    if (topBtn) {
      topBtn.classList.toggle('active', active);
      topBtn.textContent = active
        ? (isEn() ? '[V] Listening…' : '[V] Dinliyor…')
        : (isEn() ? '[V] Voice Coach' : '[V] Sesli Asistan');
    }
    if (micBtn) {
      micBtn.classList.toggle('active', active);
      micBtn.textContent = active
        ? (isEn() ? 'Listening… (Stop)' : 'Dinliyor… (Durdur)')
        : (isEn() ? '[V] Speak (EN)' : '[V] Konuş (TR)');
    }
    setStatus(active ? (isEn() ? 'Listening…' : 'Dinliyor…') : readyLabel(), 'badge ok');
  }

  function toggleListening() {
    if (!SpeechRecognition) {
      setStatus(isEn() ? 'Mic unsupported' : 'Mikrofon desteklenmiyor', 'badge');
      if (replyEl) {
        replyEl.textContent = isEn()
          ? 'Speech recognition is unavailable in this browser; type your question below.'
          : 'Bu tarayıcıda mikrofon ASR yok; aşağıdaki kutudan soru sorabilirsin.';
      }
      inputEl?.focus();
      return;
    }

    if (listening && recognition) {
      recognition.stop();
      setListeningUI(false);
      return;
    }

    stopSpeaking();

    recognition = new SpeechRecognition();
    recognition.lang = isEn() ? 'en-US' : 'tr-TR';
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;
    recognition.continuous = false;

    let finalText = '';
    recognition.onstart = () => {
      setListeningUI(true);
      if (transcriptEl) transcriptEl.textContent = isEn() ? 'Listening to you…' : 'Konuşmanı dinliyorum…';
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
        setStatus(isEn() ? 'Mic permission needed' : 'Mikrofon izni gerekli', 'badge err');
      } else {
        setStatus(readyLabel(), 'badge ok');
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
    btn.onclick = () => {
      const q = isEn() ? (btn.dataset.qEn || btn.textContent) : (btn.dataset.q || btn.textContent);
      sendQuery(q, { speakReply: true });
    };
  });

  fetch('/api/voice/status')
    .then(r => (r.ok ? r.json() : null))
    .then(info => {
      if (info && info.status === 'ok') {
        setStatus(readyLabel(), 'badge ok');
      }
    })
    .catch(() => setStatus(isEn() ? 'Offline' : 'Çevrimdışı', 'badge err'));

  return { toggleListening, sendQuery, announce, stopSpeaking, setLang, inputEl };
}
