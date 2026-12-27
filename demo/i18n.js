/**
 * English display text for the demo. Turkish stays the source language: telemetry,
 * scoring and API payloads are never translated, only what is written on screen.
 */
const EN = {
  // Units and shared words
  'sn': 's',
  'Deprem': 'Earthquake',
  'Yangın': 'Fire',

  // Static page text
  'LUNA · Afet simülasyonu': 'LUNA · Disaster simulation',
  'Senaryo varyasyonu': 'Scenario variation',
  '18 Gerçek Afet Vakası': 'Real disaster cases',
  'Sesli asistana sor': 'Ask the voice assistant',
  'Oyuncu profili': 'Player profile',
  'Senaryo zorluğu': 'Scenario difficulty',
  'AI Vurgulu Tekrar Oynatma': 'AI-highlighted replay',
  'Tekrar zaman çizelgesi': 'Replay timeline',
  'Oyuncu 1': 'Player 1',
  'Oyuncu 2': 'Player 2',
  'Oyuncu 3': 'Player 3',
  'Oyuncu 4': 'Player 4',
  'Başlangıç': 'Beginner',
  'Standart': 'Standard',
  'İleri': 'Advanced',
  'Alıştırmayı başlat': 'Start practice',
  'Sakin & İlerliyor': 'Calm & Progressing',
  'Panik: 0%': 'Panic: 0%',
  'Gerçekçilik: 50%': 'Realism: 50%',
  'Tereddüt: 0.0 sn': 'Hesitation: 0.0 s',
  'S6 Persona: Analiz…': 'S6 Persona: Analyzing…',
  'Canlı davranış telemetrisi ve BKT ustalığı izleniyor…': 'Monitoring live behavior telemetry and BKT mastery…',

  // Buttons and status text set at runtime
  '🎲 Rastgele Varyasyon': '🎲 Random Variation',
  '20 Gerçek Vakadan Seç…': 'Select from 20 Real Cases…',
  '[F] Fener': '[F] Flashlight',
  '[F] Fener: Açık': '[F] Flashlight: On',
  'Ses: Açık': 'Audio: On',
  'Ses: Kapalı': 'Audio: Off',
  'Grafik: Yüksek': 'Graphics: High',
  'Grafik: Akıcı': 'Graphics: Smooth',
  'Kamera: Hafif sarsıntı': 'Camera: Subtle shake',
  'Kamera: Sabit': 'Camera: Steady',
  'Python API Bağlı': 'Python API Connected',
  'API Hatası': 'API Error',
  'Baraj altında': 'Under limit',
  'Baraj tetiklendi': 'Gate triggered',
  'JSON kaydedildi': 'JSON saved',
  'Kayıt başarısız': 'Save failed',
  'Profil yüklenemedi.': 'Could not load the profile.',
  'Kaynaklar yükleniyor…': 'Loading sources…',
  'Kaynak bulunamadı.': 'No sources found.',
  'Kaynaklara erişilemedi.': 'Could not reach the sources.',
  'VR açılamadı · Tekrar dene': 'Could not start VR · Try again',
  'Sol çubuk: yürü   ·   Sağ: dön   ·   Tetik: etkileşim   ·   Kavrama: çömel':
    'Left stick: walk   ·   Right: turn   ·   Trigger: interact   ·   Grip: crouch',

  // Scenario variations
  'Gece · Elektrik Kesintisi': 'Night · Power Outage',
  'Şiddetli Sarsıntı + Artçı': 'Strong Shaking + Aftershock',
  'Uzun Süreli Şiddetli Deprem': 'Long, Strong Earthquake',
  'Ön Uyarısız Ani S-Dalgası': 'Sudden S-Wave, No Warning',
  'Yoğun Duman · Sıcak Kapı İzolasyonu': 'Dense Smoke · Hot Door Shelter-in-Place',
  'Gece Yangını · Boş Tüp + Kesinti': 'Night Fire · Empty Extinguisher + Outage',
  'Hızlı Büyüyen Başlangıç Yangını': 'Fast-Growing Early Fire',

  // Banners
  'SARSINTI DURDU — SİGORTA/ÇANTA KONTROLÜ YAP & MERDİVENLERDEN TAHLİYE OL!':
    'SHAKING STOPPED — CHECK BREAKER, GRAB KIT & EVACUATE BY THE STAIRS!',
  'TAHLİYE TAMAMLANDI — MERDİVENLERDEN GÜVENLİ ÇIKIŞA ULAŞTINIZ!':
    'EVACUATION COMPLETE — YOU REACHED THE SAFE EXIT BY THE STAIRS!',
  'ARTÇI SARSINTI! SABİT KAL, ÇÖMEL & EŞYALARA DİKKAT ET!':
    'AFTERSHOCK! STAY PUT, CROUCH & WATCH FOR FALLING ITEMS!',
  'KAPI AŞIRI SICAK! AÇMA — KAPI ALTINI ISLAK HAVLUYLA KAPAT [E]!':
    'DOOR IS EXTREMELY HOT! DO NOT OPEN — SEAL THE GAP WITH A WET TOWEL [E]!',
  'KAPI İZOLE EDİLDİ — PENCEREYE GİDİP 112 / İTFAİYEYE SİNYAL VER [E]!':
    'DOOR SEALED — GO TO THE WINDOW AND SIGNAL 112 / FIRE BRIGADE [E]!',
  'ASANSÖR KULLANMA! SAĞDAKİ TAHLİYE MERDİVENİNDEN AŞAĞI İNİN →':
    'DO NOT USE THE ELEVATOR! TAKE THE EVACUATION STAIRS ON THE RIGHT →',
  'YANGIN KONTROL ALTINDA — KAPIYI KONTROL EDİP MERDİVENLERE YÖNELİN':
    'FIRE UNDER CONTROL — CHECK THE DOOR, THEN HEAD FOR THE STAIRS',
  'YANGIN ALARMI — ALARMA BAS, DUMAN ALTINDA ÇÖMEL, PASS UYGULA!':
    'FIRE ALARM — TRIGGER THE ALARM, CROUCH BELOW THE SMOKE, USE PASS!',

  // Interactable objects
  'Sağlam Masa (Çök-Kapan-Tutun)': 'Sturdy Desk (Drop, Cover & Hold On)',
  'Sigorta Kutusu (Tehlike Kontrol)': 'Breaker Box (Hazard Check)',
  'AFAD Afet Çantası': 'AFAD Emergency Kit',
  'Yangın Alarm Butonu': 'Fire Alarm Button',
  'Yangın Söndürücü (PASS)': 'Fire Extinguisher (PASS)',
  'Çıkış Kapısı Sıcaklık Kontrol': 'Exit Door Temperature Check',
  'Kapı Altını Islak Havluyla Kapat (Oda İzolasyonu)': 'Seal the Door Gap with a Wet Towel (Shelter-in-Place)',
  'Pencereden 112 / İtfaiyeye Sinyal Ver': 'Signal 112 / Fire Brigade from the Window',
  'Çıkış Kapısını Aç (Koridora Çık)': 'Open the Exit Door (to the Corridor)',
  'Asansör Çağır (TEHLİKELİ!)': 'Call the Elevator (DANGEROUS!)',

  // Event details
  'Tahliye merdivenlerinden inilerek güvenli çıkışa ulaşıldı!': 'Reached the safe exit by the evacuation stairs!',
  'Pencere cam riskinden uzaklaşıldı': 'Moved away from the window glass hazard',
  'Sağlam masa yanında Çök-Kapan-Tutun yapıldı': 'Performed Drop, Cover & Hold On beside the sturdy desk',
  'Sarsıntı durdu; kontrol sonrası merdivenlerden tahliye olun': 'Shaking stopped; check for hazards, then evacuate by the stairs',
  'Artçı sarsıntıda anında Çök-Kapan pozisyonu alındı!': 'Took cover immediately when the aftershock hit!',
  'Duman tabakasının altında çömelerek hareket edildi': 'Moved in a crouch below the smoke layer',
  'KRİTİK HATA (-25): Afette asansör kullanılmaz! Tahliye merdivenini kullanın.':
    'CRITICAL ERROR (-25): Never use an elevator in a disaster! Take the evacuation stairs.',
  'KRİTİK HATA (-25): Sarsıntı bitmeden çıkış kapısı açıldı!': 'CRITICAL ERROR (-25): The exit door was opened before the shaking stopped!',
  'KRİTİK HATA (-25): Aşırı sıcak kapı açıldı — koridor dumanı odaya doldu!':
    'CRITICAL ERROR (-25): An extremely hot door was opened — corridor smoke filled the room!',
  'Yangın alarmı aktive edildi ve 112 bildirildi': 'Fire alarm triggered and 112 notified',
  'SÜRPRİZ KRİZ: Yangın tüpü basınçsız/boş çıktı! Müdahaleyi bırakıp hemen tahliyeye geç.':
    'SURPRISE CRISIS: The extinguisher has no pressure! Stop fighting the fire and evacuate now.',
  'PASS yöntemiyle başlangıç yangını söndürüldü': 'Put out the early-stage fire with the PASS method',
  'KAPI AŞIRI SICAK! Koridorda yoğun duman/alev var — KAPIYI AÇMA, Oda İzolasyonu uygula!':
    'DOOR IS EXTREMELY HOT! Dense smoke or flames in the corridor — DO NOT OPEN, shelter in place!',
  'Kapı yüzeyi sıcaklığı kontrol edildi — güvenli': 'Door surface temperature checked — safe',
  'Kapı altı ıslak havluyla izole edildi — duman sızması yavaşlatıldı': 'Door gap sealed with a wet towel — smoke seepage slowed',
  'Pencereden 112/itfaiyeye görünür sinyal verildi — AFAD Oda İzolasyonu başarıyla tamamlandı!':
    'Gave a visible signal to 112/fire brigade from the window — AFAD shelter-in-place completed!',

  // Report dialog
  'Devam et': 'Continue',
  'Kapat': 'Close',
  'Duraklat': 'Pause',
  'Oynat': 'Play',
  'Baştan Oynat': 'Play Again',
  'Hesaplanıyor…': 'Calculating…',
  'Rapor alınamadı. Sunucuyu kontrol edip R ile yeniden dene.': 'Could not load the report. Check the server and press R to retry.',
  'Tekrar izlemek için en az birkaç saniyelik oturum kaydı gerekiyor.': 'A replay needs at least a few seconds of recorded session.',
  '0.0 / 0.0 sn': '0.0 / 0.0 s',
  'Oturum tekrarı hazırlanıyor...': 'Preparing the session replay...',
  'Kişiselleştirilmiş AFAD değerlendirmesi (S11)': 'Personalized AFAD debrief (S11)',
  'Davranışsal & bilişsel analiz (AI Yönetmen)': 'Behavioral & cognitive analysis (AI Director)',
  'Yansıtıcı koçluk sorusu (ReVeRse)': 'Reflective coaching question (ReVeRse)',
  'Gerçek Hayattan Karşılık (Doğrulanmış Vaka)': 'Real-Life Parallel (Verified Case)',
  'Doğrulanmış Tanıklık': 'Verified testimony',
  'Ölçüm bekleniyor': 'awaiting measurement',
  'Henüz yok': 'none yet',
  'Oturum analizi': 'Session analysis',
  'Tamamlanan adımlar': 'Completed steps',
  'Henüz adım tamamlanmadı.': 'No steps completed yet.',
  'Eksik adımlar': 'Missing steps',
  'Tüm adımlar tamamlandı.': 'All steps completed.',
  'Kritik hatalar': 'Critical errors',
  'Barajın altında': 'Under the limit',
  'Baraj aşıldı': 'Limit exceeded',
  'Olay': 'Event',
  'Hedef süre aşıldı': 'Target time exceeded',
  'Ön koşul tamamlanmadı': 'Prerequisite not completed',
  'Puan hesabı': 'Score calculation',
  'Tekrar çalış': 'Practice again',
  'Sonraki alıştırma': 'Next practice',
  'Kayıt': 'Saved',
  'Tamamlanan oturum bu bilgisayara kaydedildi.': 'The completed session was saved on this computer.',

  // Debrief (components/debrief_agent/debrief.py)
  'Kritik Hata': 'Critical Error',
  'Sıra İhlali': 'Wrong Order',
  'Gecikme': 'Delay',
  'Eksik Adım': 'Missing Step',
  'tahliye adımları': 'evacuation steps',
  'Pencereden Uzaklaşma': 'Moving Away from the Window',
  'Sarsıntı başlar başlamaz cam kırılması ve devrilme riskine karşı pencereden iç duvarlara/sağlam masaya uzaklaş.':
    'As soon as shaking starts, move from the window toward interior walls or a sturdy desk to avoid breaking glass and toppling items.',
  'Sarsıntı başladığında odadaki en güvenli noktayı kaç saniyede belirleyebildin?':
    'When the shaking started, how many seconds did it take you to identify the safest spot in the room?',
  'Çök-Kapan-Tutun': 'Drop, Cover & Hold On',
  'Sağlam bir masanın veya koruyucu eşyanın yanında diz üstü çök, baş ve boynunu koru ve eşyaya tutun.':
    'Drop to your knees beside a sturdy desk or protective furniture, cover your head and neck, and hold on to it.',
  'Çök-Kapan-Tutun pozisyonuna geçerken gecikmene ne sebep oldu ve bunu nasıl hızlandırabilirsin?':
    'What delayed you in getting into Drop, Cover & Hold On, and how could you do it faster?',
  'Sigorta ve Tehlike Kontrolü': 'Breaker and Hazard Check',
  'Sarsıntı tamamen durduktan sonra elektrik sigortasını, doğalgaz ve su vanalarını kontrol ederek ikincil yangın riskini önle.':
    'Once the shaking has fully stopped, check the circuit breaker and the gas and water valves to prevent a secondary fire.',
  'Deprem sonrası tahliyeden önce elektrik/gaz kontrolünü atlamak ne tür ikincil riskler doğurur?':
    'What secondary risks arise if you skip the electricity/gas check before evacuating after an earthquake?',
  'Çıkış yolundaki afet ve acil durum çantasını yanına alarak ilk 72 saatlik temel ihtiyaçlarını güvenceye al.':
    'Take the emergency kit on your way out to cover your basic needs for the first 72 hours.',
  'Afet çantasını kolay ulaşılır bir çıkış noktasında tutmak tahliye süreni nasıl etkiler?':
    'How does keeping the emergency kit within easy reach of an exit affect your evacuation time?',
  'Yangın Alarmı & 112 Bildirimi': 'Fire Alarm & 112 Call',
  "Yangını fark ettiğin anda önce alarm butonuna basarak binadaki herkesi uyar ve 112'ye bildirilmesini sağla.":
    'The moment you notice a fire, press the alarm button first to warn everyone in the building and make sure 112 is notified.',
  'Müdahaleden önce yangın alarmına basmak bina tahliyesinde neden ilk adımdır?':
    'Why is triggering the fire alarm the first step in evacuating a building, before fighting the fire?',
  'Duman Altında Çömelme': 'Crouching Below Smoke',
  'Sıcak ve zehirli duman yukarı yükselir; çömelerek temiz hava tabakasından nefes al ve çıkışa ilerle.':
    'Hot, toxic smoke rises; crouch, breathe from the cleaner air layer and move toward the exit.',
  'Dumanlı ortamda ayakta kalmak yerine çömelmek görüş ve solunum açısından neyi değiştirir?':
    'In smoke, what does crouching instead of standing change for your vision and breathing?',
  'Küçük başlangıç yangınlarında PASS adımlarını uygula: Pimi çek, alevin tabanına yönelt, tetiği sık, süpür.':
    'On small, early-stage fires follow PASS: Pull the pin, Aim at the base of the flames, Squeeze the handle, Sweep.',
  'Söndürücüyü alevin üstüne değil tabanına yöneltmek neden kritik önem taşır?':
    'Why is it critical to aim the extinguisher at the base of the flames and not at the top?',
  'Kapı Sıcaklığı Kontrolü': 'Door Temperature Check',
  'Çıkış kapısını açmadan önce elinin tersiyle sıcaklığını kontrol et; aşırı sıcaksa kapıyı açma ve alternatif çıkış ara.':
    'Before opening the exit door, check its temperature with the back of your hand; if it is very hot, do not open it and look for another way out.',
  'Kapıyı kontrol etmeden aniden açmak koridordaki yangın ve dumanı odaya nasıl çekebilir?':
    'How could opening the door suddenly, without checking it, draw fire and smoke from the corridor into the room?',
  'Merdivenden Güvenli Tahliye': 'Safe Stair Evacuation',
  'Asansörü kesinlikle kullanmadan tahliye merdivenlerinden inip güvenli toplanma alanına ulaş.':
    'Never use the elevator; go down the evacuation stairs and reach the safe assembly area.',
  'Tahliye sırasında asansör yerine merdiven kullanmak neden hayati bir kuraldır?':
    'Why is taking the stairs instead of the elevator a life-saving rule during evacuation?',
  'Asansör Kullanmama Kuralı': 'No-Elevator Rule',
  'Deprem ve yangında asansörler elektrik kesintisi, halat arızası veya duman bacası etkisi nedeniyle ölümcül tuzaktır; daima merdiven kullan.':
    'In earthquakes and fires, elevators are deadly traps because of power cuts, cable failure or the chimney effect of smoke; always take the stairs.',
  'Afet anında asansör kabininde mahsur kalmanın yaratacağı riskleri göz önüne alarak bir sonraki denemede hangi rotayı izleyeceksin?':
    'Considering the risks of being trapped in an elevator during a disaster, which route will you take next time?',
  'Sıcak Kapıyı Açmama (Oda İzolasyonu)': 'Keeping a Hot Door Closed (Shelter-in-Place)',
  "Elinin tersiyle kontrol ettiğin çıkış kapısı aşırı sıcaksa koridorda yoğun duman/alev vardır; kapıyı asla açma, altını ıslak havluyla kapatıp pencereden 112'ye sinyal ver.":
    'If the exit door feels very hot to the back of your hand, there is dense smoke or fire in the corridor; never open it, seal the gap with a wet towel and signal 112 from the window.',
  'Çıkış kapısının aşırı sıcak olduğunu fark ettiğinde alternatif oda izolasyonu kararına nasıl geçebilirsin?':
    'When you notice the exit door is very hot, how can you switch to sheltering in place?',
  'Kapı Altını Islak Havluyla İzole Etme': 'Sealing the Door Gap with a Wet Towel',
  'Koridor dumanlı veya kapı sıcaksa kapı altındaki boşluğu ıslak havluyla kapatarak zehirli dumanın odaya sızmasını geciktir.':
    'If the corridor is smoky or the door is hot, seal the gap under the door with a wet towel to delay toxic smoke entering the room.',
  'Oda izolasyonu sırasında kapı altını kapatmak sana kurtarma ekibi gelene kadar ne kadar kritik süre kazandırır?':
    'While sheltering in place, how much critical time does sealing the door gap buy you until rescuers arrive?',
  'Pencereden Kurtarma Sinyali Verme': 'Signaling for Rescue from the Window',
  'Tahliye yolu kapandığında balkondan atlamadan pencereden el feneri veya bez sallayarak 112 ve itfaiye ekiplerine konumunu bildir.':
    'If the evacuation route is blocked, do not jump from the balcony; wave a flashlight or cloth from the window to show 112 and fire crews where you are.',
  'Tahliye yolu kapalıyken panikle atlamak yerine pencereden görünür sinyal vermek neden hayati önem taşır?':
    'When the evacuation route is blocked, why is a visible signal from the window vital instead of jumping in panic?',
  'Bu adımı AFAD güvenlik sırasına uygun şekilde zamanında tamamla.': 'Complete this step on time, in the AFAD safety order.',
  'Bir sonraki denemede bu adımı nasıl daha güvenli uygulayabilirsin?': 'How could you do this step more safely next time?',
  'Bir sonraki denemede en çok zorlandığın adımı daha hızlı nasıl tamamlayabilirsin?':
    'How could you complete the step you struggled with most faster next time?',
  'Gerçek bir afet anında panik veya karanlık koşullarında bu doğru sırayı korumak için evinde hangi ön hazırlığı yapabilirsin?':
    'What could you prepare at home so that you keep this correct order in a real disaster, in panic or darkness?',
  'Tehlike Maruziyeti Yüksek': 'High Hazard Exposure',
  'Yüksek Stres / Panik Eğilimi': 'High Stress / Panic Tendency',
  'Normalcy Bias / Gecikmiş İlk Tepki': 'Normalcy Bias / Delayed First Reaction',
  'Soğukkanlı & Kontrollü Tepki': 'Calm & Controlled Response',

  // AI Director (components/ai_director/director.py)
  'Yüksek Tehlike Maruziyeti': 'High Hazard Exposure',
  'Panik / Düzensiz Hareket': 'Panic / Erratic Movement',
  'Tereddüt / Donma (Normalcy Bias)': 'Hesitation / Freeze (Normalcy Bias)',
  'Kontrollü & Hızlı (Ustalık)': 'Controlled & Fast (Mastery)',
  'Soğukkanlı & Sistemli': 'Thorough & Systematic',
  'Aceleci / Hızlı Risk Alan': 'Hasty / High-Risk',
  'Tereddütlü / Donan': 'Hesitant / Freezing',
  'Panik / Tehlike Körlüğü': 'Panic / Risk-Blind',
  'Oyuncu akışı izleniyor; ek müdahale gerekmedi.': 'Monitoring the player; no extra intervention needed.',
  'Sıcak kapı tespit edildi; AFAD Oda İzolasyonu (Shelter-in-Place) alternatif kararına yönlendirildi.':
    'Hot door detected; player guided to the AFAD shelter-in-place alternative.',
  'Koridorda asansör bölgesine yaklaşım algılandı; kritik hata öncesi uyarı verildi.':
    'Player approached the elevator in the corridor; warned before a critical error.',
  'Sarsıntı sırasında yüksek riskli konum/duruş algılandı; yönlendirici koçluk devreye alındı.':
    'High-risk position or posture detected during shaking; guidance coaching started.',
  'Dumanlı ortamda ayakta kalma tespit edildi; solunum güvenliği uyarısı gönderildi.':
    'Player standing upright in smoke; breathing-safety warning sent.',
  'Yüksek gerçekçilik uyarlaması: sarsıntı yükü altında gerçek afetlerdeki ani elektrik kesintisi simüle edildi.':
    'High-realism adaptation: simulated the sudden power cut seen in real disasters under shaking.',
  'Tahliye hazırlığı sırasında gerçekçi artçı sarsıntı (aftershock) enjekte edildi; refleks test ediliyor.':
    'Realistic aftershock injected during evacuation prep; testing reflexes.',
  'Yangın büyüme dinamiği: tavan dumanı yoğunlaştı, alçak görüş ve sürünme disiplini test ediliyor.':
    'Fire growth: ceiling smoke thickened; testing low-visibility and crawling discipline.',
  'Gerçek yangın dinamikleri (Kartalkaya/bina yangınları): karanlıkta duman altı tahliye koşulu oluşturuldu.':
    'Real fire dynamics (Kartalkaya/building fires): created a low-smoke evacuation in the dark.',
  'Kapı aşırı sıcak! Kapıyı kesinlikle açma — kapı altını ıslak havluyla kapat (E) ve pencereden kurtarma sinyali ver.':
    'The door is extremely hot! Do not open it — seal the gap with a wet towel (E) and signal for rescue from the window.',
  'Dur! Asansör afet anında ölümcül tuzaktır; hemen sağdaki yeşil tahliye merdivenine yönel.':
    'Stop! An elevator is a deadly trap in a disaster; head for the green evacuation stairs on the right now.',
  'Pencere camına çok yakınsın! Hemen iç tarafa, sol köşedeki sağlam ahşap masanın yanına çömel.':
    'You are too close to the window glass! Move inside now and crouch beside the sturdy wooden desk in the left corner.',
  'Sarsıntı sürüyor! Ayakta bekleme, sağlam masanın yanında C tuşuyla Çök-Kapan-Tutun yap.':
    'It is still shaking! Do not stay standing; press C beside the sturdy desk to Drop, Cover and Hold On.',
  'Zehirli duman yukarıda birikiyor! Hemen C ile çömel veya X ile sürünerek temiz hava tabakasına in.':
    'Toxic smoke is building up above you! Crouch with C or crawl with X now to get down to cleaner air.',
  'Sakin ol, donup kalma. Pencereden uzaklaşıp sağlam ahşap masanın yanına çömel.':
    'Stay calm, do not freeze. Move away from the window and crouch beside the sturdy wooden desk.',
  'Sarsıntı durdu. Doğu duvarındaki sigorta kutusunu kontrol edip kırmızı afet çantanı al.':
    'The shaking has stopped. Check the breaker box on the east wall and take your red emergency kit.',
  'Çıkış kapısına ilerleyip E ile aç ve sağdaki tahliye merdivenlerinden in.':
    'Go to the exit door, open it with E and take the evacuation stairs on the right.',
  'Vakit kaybetme! Kapının sağındaki kırmızı yangın alarm butonuna bas ve çömel.':
    'Do not lose time! Press the red fire alarm button to the right of the door and crouch.',
  'Duman altında çömelerek güneydoğu köşedeki kırmızı yangın tüpüne ulaşıp PASS uygula.':
    'Crouch below the smoke, reach the red extinguisher in the southeast corner and use PASS.',
  'Çıkış kapısının sıcaklığını E ile kontrol et, ardından merdivenlerden tahliye ol.':
    'Check the exit door temperature with E, then evacuate by the stairs.',
  'Şebeke elektriği kesildi! Panik yapma, F tuşuyla el fenerini kullanıp güvenli pozisyonunu koru.':
    'The power is out! Do not panic; use your flashlight with F and keep your safe position.',
  'Dikkat, artçı sarsıntı başladı! Olduğun yerde hemen çömel ve düşebilecek eşyalardan uzak dur.':
    'Watch out, an aftershock has started! Crouch where you are and stay away from items that could fall.',
  'Duman tabakası hızla aşağı iniyor! X tuşuyla sürünerek görüşünü aç ve yangına tabandan müdahale et.':
    'The smoke layer is dropping fast! Crawl with X to see better and fight the fire at its base.',
  'Yangın elektrik hattını etkiledi, ışıklar kesildi! Fenerle yeşil çıkış tabelasını takip et.':
    'The fire hit the power line and the lights are out! Follow the green exit sign with your flashlight.',
  'Elektrikler kesildi! Acil el feneri açıldı, masanın yanında kal ve sarsıntı bitince yeşil çıkışa yönel.':
    'The power is out! Your emergency flashlight is on. Stay beside the desk and head for the green exit when the shaking stops.',

  // Runtime hints (components/hint_policy/adaptive_copilot.py)
  'Pencereden uzaklaş, sol köşedeki ahşap masaya yönel.': 'Move away from the window toward the wooden desk in the left corner.',
  'Sağlam ahşap masanın yanında C veya E ile Çök-Kapan-Tutun yap.': 'Beside the sturdy wooden desk, press C or E to Drop, Cover and Hold On.',
  'Doğu duvarındaki sigorta kutusunu E ile kontrol et.': 'Check the breaker box on the east wall with E.',
  'Kapı yanındaki kırmızı AFAD afet çantasını E ile al.': 'Take the red AFAD emergency kit by the door with E.',
  'Kapı sağındaki kırmızı yangın alarm butonuna E ile bas.': 'Press the red fire alarm button to the right of the door with E.',
  'Duman yukarıda birikiyor — hemen C ile çömel veya X ile sürün.': 'Smoke is building up above — crouch with C or crawl with X now.',
  'Güneydoğu köşedeki kırmızı yangın tüpüne yaklaşıp E ile PASS uygula.': 'Go to the red extinguisher in the southeast corner and use PASS with E.',
  'Çıkış kapısına yaklaşıp E ile kapı sıcaklığını kontrol et.': 'Go to the exit door and check its temperature with E.',
  'Kapı aşırı sıcak! Kapı altını E ile ıslak havluyla izole et.': 'The door is extremely hot! Seal the gap with a wet towel using E.',
  'Kuzey penceresine yaklaşıp E ile 112 ve itfaiyeye sinyal ver.': 'Go to the north window and signal 112 and the fire brigade with E.',
  'Çıkış kapısını açıp asansöre binmeden sağdaki merdivenlerden in.': 'Open the exit door, skip the elevator and take the stairs on the right.',

  // Scenario lab and real cases
  'S15 derleniyor ve S17 Critic 4 AI oyuncu ile denetliyor…': 'S15 is compiling and the S17 Critic is auditing with 4 AI players…',
  'Senaryo derlenemedi.': 'Could not compile the scenario.',
  ' · 3B sahneye uygulandı!': ' · Applied to the 3D scene!',
  'S16 AI ajanları + S18 sentetik kohort çalıştırılıyor…': 'Running S16 AI agents + S18 synthetic cohort…',
  'Sentetik kohort çalıştırılamadı.': 'Could not run the synthetic cohort.',
  'Gerçek vaka 3B senaryoya derleniyor ve S17 Critic ile denetleniyor…': 'Compiling the real case into a 3D scenario and auditing it with the S17 Critic…',
  'Gerçek vaka derlenemedi.': 'Could not compile the real case.',

  // Real cases (data/scenarios/real_life_scenarios.json): event names
  '6 Şubat 2023 Kahramanmaraş Depremleri (M7.7)': 'Kahramanmaraş Earthquakes, 6 Feb 2023 (M7.7)',
  '6 Şubat 2023 Kahramanmaraş Depremleri': 'Kahramanmaraş Earthquakes, 6 Feb 2023',
  '23 Ekim 2011 Van Depremi (M7.2)': 'Van Earthquake, 23 Oct 2011 (M7.2)',
  '17 Ağustos 1999 Marmara Depremi (M7.4, 03:02)': 'Marmara Earthquake, 17 Aug 1999 (M7.4, 03:02)',
  '30 Ekim 2020 İzmir Seferihisar/Bayraklı Depremi (M6.6)': 'İzmir Seferihisar/Bayraklı Earthquake, 30 Oct 2020 (M6.6)',
  '11 Mart 2011 Büyük Doğu Japonya Depremi (M9.0, 14:46)': 'Great East Japan Earthquake, 11 Mar 2011 (M9.0, 14:46)',
  '17 Ekim 1989 Loma Prieta Depremi (M6.9, 17:04)': 'Loma Prieta Earthquake, 17 Oct 1989 (M6.9, 17:04)',
  'Burdur Armağan İlci Mahallesi Apartman Yangını': 'Burdur Armağan İlci Apartment Fire',
  'The Wellington Apartments Konut Yangını': 'The Wellington Apartments Fire',
  '21 Ocak 2025 Bolu Kartalkaya Grand Kartal Otel Yangını': 'Bolu Kartalkaya Grand Kartal Hotel Fire, 21 Jan 2025',
  '2 Nisan 2024 İstanbul Beşiktaş Gayrettepe Yangını': 'Istanbul Beşiktaş Gayrettepe Fire, 2 Apr 2024',
  '7 Ocak 2026 İstanbul Esenyurt İşçi Konteyneri Yangını': 'Istanbul Esenyurt Worker Container Fire, 7 Jan 2026',
  'İstanbul Avcılar Merkez Mahallesi Elektrik Kontağı Yangını': 'Istanbul Avcılar Electrical Short-Circuit Fire',
  'Trenton Konut Yangını (American Red Cross Belgelenmiş Vaka)': 'Trenton House Fire (case documented by the American Red Cross)',
  '29 Kasım 2016 Adana Aladağ Öğrenci Yurdu Yangını': 'Adana Aladağ Student Dormitory Fire, 29 Nov 2016',

  // Narrators
  'Hüseyin Berber (basında 62/67 yaş)': 'Hüseyin Berber (62/67 in press reports)',
  'Mete Deniz (28, sınıf öğretmeni) & Rıdvan Işık (21)': 'Mete Deniz (28, primary school teacher) & Rıdvan Işık (21)',
  'Ertan Özdemir (50, %94 bedensel engelli) & Emel Özdemir': 'Ertan Özdemir (50, 94% physically disabled) & Emel Özdemir',
  'İnci Okan (16, konservatuvar öğrencisi)': 'İnci Okan (16, conservatory student)',
  'Kazuko Maruyama (Yönetici Asistanı)': 'Kazuko Maruyama (executive assistant)',
  'Laura McCamy (Hukuk bürosu çalışanı)': 'Laura McCamy (law office employee)',
  'Fadimana Tolu (53, emekli Sağlık Meslek Lisesi öğretmeni)': 'Fadimana Tolu (53, retired health vocational school teacher)',
  'Silverdale 3. kat sakini (Theresa MacLennan, Central Kitsap Fire and Rescue aktarımlı resmi vaka)':
    'Silverdale 3rd-floor resident (official case, reported by Theresa MacLennan, Central Kitsap Fire and Rescue)',
  'Fatih Güller (67, emekli jimnastik antrenörü)': 'Fatih Güller (67, retired gymnastics coach)',
  'Alper Erken (49, otel misafiri)': 'Alper Erken (49, hotel guest)',
  'Ümit Gültekin (görgü tanığı ve kurtulan)': 'Ümit Gültekin (eyewitness and survivor)',
  'B.G. (11), R.İ. (13) & Z.S.D. (13) — Savcılık İfadeleri': 'B.G. (11), R.İ. (13) & Z.S.D. (13) — statements to prosecutors',
  'Mehmet Tahir Nama (33, otel fotoğrafçısı)': 'Mehmet Tahir Nama (33, hotel photographer)',

  // Locations and publishers
  'Kahramanmaraş, Türkiye (Trabzon Bulvarı, Anadolu Apartmanı B Blok, 7. kat)': 'Kahramanmaraş, Türkiye (Anadolu Apartments Block B, 7th floor)',
  'Gaziantep, Türkiye (Şehitkamil, Gölgeler Apartmanı)': 'Gaziantep, Türkiye (Şehitkamil, Gölgeler Apartments)',
  'Hatay, Türkiye (Antakya, Cebrail Mahallesi, 15 katlı Eser Apartmanı zemin kat)': 'Hatay, Türkiye (Antakya, 15-story Eser Apartments, ground floor)',
  'Van, Türkiye (Erciş, Erişen Apartmanı 7. kat & ilçe merkezi)': 'Van, Türkiye (Erciş, Erişen Apartments, 7th floor & town center)',
  'Kocaeli, Türkiye (Gölcük, 5. kat apartman dairesi)': 'Kocaeli, Türkiye (Gölcük, 5th-floor apartment)',
  'Yalova, Türkiye (Vatan Caddesi, 5 katlı apartman 3. kat)': 'Yalova, Türkiye (5-story apartment building, 3rd floor)',
  'İzmir, Türkiye (Bayraklı, Rıza Bey Apartmanı)': 'İzmir, Türkiye (Bayraklı, Rıza Bey Apartments)',
  'Yokohama, Japonya (36 katlı ofis binası, 36. kat)': 'Yokohama, Japan (36-story office building, 36th floor)',
  'San Francisco, ABD (Financial District, Sansome St, 5. kat ofis)': 'San Francisco, USA (Financial District, Sansome St, 5th-floor office)',
  'İzmir, Türkiye (Bayraklı, Yılmaz Erbek Apartmanı zemin kat market)': 'İzmir, Türkiye (Bayraklı, Yılmaz Erbek Apartments, ground-floor market)',
  'Burdur, Türkiye (Armağan İlci Mahallesi, 4 katlı apartman 3. kat)': 'Burdur, Türkiye (4-story apartment building, 3rd floor)',
  'Silverdale, Washington, ABD (3 katlı apartman 3. kat, 05:30)': 'Silverdale, Washington, USA (3-story apartment building, 3rd floor, 05:30)',
  'Bolu, Türkiye (Kartalkaya, 10. kat -> 8. kat)': 'Bolu, Türkiye (Kartalkaya, 10th floor -> 8th floor)',
  'Bolu, Türkiye (Kartalkaya, 8. kat)': 'Bolu, Türkiye (Kartalkaya, 8th floor)',
  'İstanbul, Türkiye (Beşiktaş, Gayrettepe, 16 katlı bina yanı kapalı otopark)': 'Istanbul, Türkiye (Gayrettepe, indoor car park next to a 16-story building)',
  'İstanbul, Türkiye (Esenyurt, Orhangazi Mahallesi, 3 katlı 400 m² işçi konteyneri)': 'Istanbul, Türkiye (Esenyurt, 3-story, 400 m² worker container building)',
  'İstanbul, Türkiye (Avcılar, Merkez Mahallesi, 4 katlı apartman 3. kat)': 'Istanbul, Türkiye (Avcılar, 4-story apartment building, 3rd floor)',
  'Trenton, Missouri, ABD (Bitişik garajlı tek katlı ev)': 'Trenton, Missouri, USA (single-story house with attached garage)',
  'Anadolu Ajansı (AA)': 'Anadolu Agency (AA)',
  'Kitsap Sun (Central Kitsap Fire & Rescue açıklaması)': 'Kitsap Sun (Central Kitsap Fire & Rescue statement)',

  // First training lesson of each case
  'İlk 5-10 saniyede gecikmeden sağlam bir masa altına veya yanına çöküp başı korumak hayati zaman kazandırır.':
    'Dropping under or beside a sturdy table and protecting your head within the first 5-10 seconds buys vital time.',
  "Hafif ilk sarsıntı hissedildiğinde beklemek veya 'geçer' diye düşünmek yerine derhal koruyucu pozisyona geçilmelidir.":
    "When you feel the first light tremor, take a protective position at once instead of waiting or thinking 'it will pass'.",
  'Sarsıntı anında çıkışa koşmak yerine hemen yere çöküp kapanmak yaşam alanı şansını artırır.':
    'Dropping and covering at once, instead of running for the exit, raises your chance of keeping a survival space.',
  "Sarsıntı anında 'dışarı kaçma' dürtüsünü bastırmak ve yatak/masa yanında başı kollarla korumak zorunludur.":
    "During shaking you must resist the urge to 'run outside' and protect your head with your arms beside a bed or table.",
  'Bina yıkılmasa bile sabitlenmemiş TV ve dolaplar ölümcül yaralanmalara yol açabilir.':
    'Even if the building does not collapse, unsecured TVs and cabinets can cause fatal injuries.',
  'Uykudan sarsıntıyla uyanıldığında refleksle yatak üstünde doğrulmak yerine yan tarafa çöküp başı korumak gerekir.':
    'If shaking wakes you, drop beside the bed and protect your head instead of sitting up in bed by reflex.',
  'Acil durumda ilk arama kısa tutulmalı (konum ve sağlık durumu) ve cihaz pil tasarrufuna alınmalıdır.':
    'In an emergency keep the first call short (location and condition) and switch your phone to battery saving.',
  'LUNA 3D sahnesindeki titreyen monitör ve sallanan kitaplık/dolap objelerinin gerçek ofis deneyimindeki birebir karşılığıdır.':
    'This is the real office counterpart of the shaking monitor and swaying bookcase in the LUNA 3D scene.',
  'Depremin ilk saniyesi hafif görünse bile eğitim protokolünü (Çök-Kapan-Tutun) tereddütsüz uygulamak hayat kurtarır.':
    'Even if the first second feels mild, following the drill (Drop, Cover & Hold On) without hesitation saves lives.',
  'Alışveriş gibi günlük anlarda yakalanıldığında panik yerine sakin oksijen yönetimi ve SMS/ışık ile yer bildirimi hayati önem taşır.':
    'When caught in an everyday moment such as shopping, conserving oxygen calmly and signaling your location by SMS or light is vital.',
  "Tahliye yolu siyah dumanla kaplıysa güvenli oda stratejisi (kapıyı kapat, altını ıslak bezle mühürle, 112'yi bekle) hayat kurtarır.":
    'If the way out is full of black smoke, the safe-room strategy (close the door, seal the gap with a wet cloth, wait for 112) saves lives.',
  'LUNA simülasyonundaki CHECK_DOOR_TEMP adımının gerçek hayattaki birebir karşılığıdır: Sıcak kapı koridorun kapalı olduğunu gösterir.':
    'This is the real-life counterpart of the CHECK_DOOR_TEMP step in LUNA: a hot door means the corridor is blocked.',
  'Yangında eşya almaya çalışmak ölümcül gecikmeye yol açar; öncelik yalnızca can güvenliğidir.':
    'Trying to collect belongings in a fire causes deadly delay; the only priority is saving lives.',
  'Asansör çevresinin dumanın en yoğun geldiği ölümcül nokta olduğu gerçek tanıklıkla doğrulanmıştır.':
    'Real testimony confirms that the area around the elevator is the deadly spot where smoke is densest.',
  'LUNA simülasyonundaki CROUCH_BELOW_SMOKE (duman altında çömelme) kuralının hayatta kalmayı belirlediği somut bir gerçek vakadır.':
    'A concrete real case in which the CROUCH_BELOW_SMOKE rule from LUNA decided survival.',
  'İlk müdahale aracı (tüp) yetersiz kaldığında veya yangın büyüdüğünde vakit kaybetmeden tahliyeye geçmek sıfır can kaybı sağladı.':
    'Evacuating without delay when the extinguisher failed and the fire grew meant that no lives were lost.',
  'Yangında ikincil patlamaları önlemek için güvenli konumdaysa doğalgaz vanasının kapatılması kritik bir güvenlik adımıdır.':
    'Closing the gas valve, if it is safe to reach, is a critical step to prevent secondary explosions in a fire.',
  "Duman alarmı duyulduğunda 'küçük bir şeydir' varsayımını hızla aşıp fiziksel kontrol sonrası derhal tahliyeye geçmek gerekir.":
    "When a smoke alarm sounds, quickly drop the assumption that 'it is nothing', check, and evacuate at once.",
  'Elektrik kesintisi ve yoğun duman altında panik yapmadan bezle solunum yolunu korumak ve pencereden temiz hava almak kritik süre kazandırır.':
    'In a power cut and dense smoke, calmly covering your nose and mouth with cloth and getting fresh air at a window buys critical time.',
  'Otel veya iş yerine girildiğinde acil çıkış kapılarının konumunu önceden kontrol etmek karanlıkta hayati fark yaratır.':
    'Checking where the emergency exits are when you enter a hotel or workplace makes a vital difference in the dark.',
};

// The API cuts these testimonies to 240 characters, so they are matched by case id.
export const CASE_SUMMARIES_EN = {
  eq_real_01_rumeysa_yalcinkaya:
    'When the shaking began, Rümeysa Yalçınkaya took her phone and got under a table at once. The 7-story building collapsed in about 10 seconds and a column fell on her. She called out for help and was rescued after 27 hours.',
  eq_real_02_adnan_korkut:
    'Adnan Korkut, 17, mistook the first light tremor for a shiver. The building collapsed with him inside. He rationed his phone light, set alarms to stay awake, answered when he heard voices above, and was rescued in the 96th hour.',
  eq_real_03_huseyin_berber:
    'Hüseyin Berber dropped to the floor when he could not reach the exit and was trapped in a gap between a fallen wall and furniture. Diabetic, he survived with a bottle of water and his medicine nearby, and was rescued after about 183-185 hours.',
  eq_real_04_mete_deniz:
    'Teacher Mete Deniz stood up to run outside and was hit by falling concrete. Trapped face down, he stayed still to avoid further injury and tapped on wood with his feet when he heard voices. He was rescued after 11 hours.',
  eq_real_05_ertan_ozdemir:
    'Ertan Özdemir, who is physically disabled, saw an unsecured television fall right by his feet. The building stood, and after the shaking his family and neighbors carried him down five floors in a bed sheet and waited outside for aftershocks.',
  eq_real_06_yalcin_tore:
    'Yalçın Töre and his wife jumped out of bed as the shaking hit, and the ceiling collapsed on them. With no room to move, they waited 9 hours until neighbors helped dig them out. Their 5-year-old son lost his life.',
  eq_real_07_inci_okan:
    'İnci Okan, 16, was trapped with rubble on her legs in total darkness. She told her family and friends her condition by phone before the battery died, focused on protecting her dog, saved her energy and was rescued after 17 hours.',
  eq_real_08_kazuko_maruyama:
    'On the 36th floor, Kazuko Maruyama first took the long waves for dizziness, then got under the desk with her colleagues. A cabinet that was not fixed to the ceiling fell onto a desk. Elevators were out, so they used the stairs.',
  eq_real_09_laura_mccamy:
    'Remembering her drill, Laura McCamy crawled under her desk as soon as the mild shaking began. It then grew stronger and boxes fell from tall metal shelves behind her. When it stopped and the power went out, she walked down the stairs carefully.',
  eq_real_10_fadimana_tolu:
    'Fadimana Tolu was shopping when the ceiling collapsed on her. A health teacher, she guided two women trapped beside her to stay calm and save oxygen, rationed her phone battery, signaled AFAD teams with its light and was rescued after 15.5 hours.',
  fire_real_01_guzide_donmez:
    'Güzide Dönmez opened her front door, saw the stairwell full of black smoke and closed it again at once. She put two wet towels along the bottom of the door. Firefighters rescued the 6 people trapped in the building unharmed.',
  fire_real_02_silverdale_resident:
    'Woken by a smoke alarm, the resident found her closed bedroom door too hot to touch. She did not go into the corridor; she held on at the window ledge until firefighters rescued her by ladder within minutes.',
  fire_real_03_fatih_guller:
    "Fatih Güller told people 'nobody take anything' and led them down two floors until dense smoke stopped them. He guided them to a brighter room, broke the windows for air, knotted sheets and blankets, and helped 11 people down before leaving last.",
  fire_real_04_alper_erken:
    'Alper Erken said the power failed soon after he opened his door, and that the concrete fire stairs and elevator shaft acted as a chimney for toxic smoke. His family sealed the door gap with wet towels and climbed down to a neighboring roof on sheets.',
  fire_real_05_umit_gultekin:
    'Ümit Gültekin was moving vehicles out of a car park beside the fire when the smoke grew so dense that standing was impossible. They only got out by crawling close to the ground, coughing, and were nearly trapped inside.',
  fire_real_06_orhan_coban:
    'Orhan Çoban saw smoke under a door and grabbed the extinguisher, but it was empty. The workers left phones, wallets and IDs behind and quickly evacuated everyone from the 3-story building. No one was killed or injured.',
  fire_real_07_mehmet_donmekli:
    'Mehmet Dönmekli closed the gas valve as soon as he noticed the fire and got his wife out. Six residents who could not use the smoky stairs waited on their balconies for fresh air. Firefighters rescued 7 people in total by ladder.',
  fire_real_08_carla_dobbs:
    'Carla Dobbs first thought the smoke alarm was burning food. When she saw smoke filling the living room, she left at once with her child and three dogs. The fire destroyed the house within minutes, but the whole family survived.',
  fire_real_09_aladag_students:
    'The power failed and the stairs filled with smoke. Three surviving students covered their noses with cloth, broke the windows for air and escaped by a ladder that neighbors put up. Statements say the 3rd-floor fire exit was unusable or locked.',
  fire_real_10_mehmet_tahir_nama:
    'Hotel photographer Mehmet Tahir Nama could get only two floors down the smoky stairs, so he moved to a room on the clear side and put a wet towel under the door. After helping lower the children on sheets, he was injured in a fall of about 2 meters.',
};

const list = names => names.split(', ').map(L).join(', ');

// Sentences with numbers or names filled in by the page or the Python components.
const PATTERNS = [
  [/^(İLK SARSINTI \(P-DALGASI\)|ŞİDDETLİ DEPREM \(S-DALGASI\)) \((-?\d+)s\) — PENCEREDEN UZAKLAŞ & MASAYA ÇÖMEL!$/,
    (wave, s) => `${wave.startsWith('İLK') ? 'FIRST TREMOR (P-WAVE)' : 'STRONG SHAKING (S-WAVE)'} (${s}s) — MOVE AWAY FROM THE WINDOW & CROUCH BY THE DESK!`],
  [/^(Deprem|Yangın) · (.+)$/, (scenario, label) => `${L(scenario)} · ${L(label)}`],
  [/^(.+) tamamlandı$/, name => `${L(name)} completed`],
  // compiler.py cuts the event name to 32 characters
  [/^Gerçek Vaka · (.+)$/, cut => `Real Case · ${EN[Object.keys(EN).find(key => key.startsWith(cut))] ?? cut}`],
  [/^(Deprem|Yangın) oturumunda (\d+) kritik güvenlik hatası nedeniyle baraj aşıldı \(puan: (\d+)\/100\)\. .+$/,
    (scenario, n, score) => `The critical error limit was exceeded in the ${L(scenario).toLowerCase()} session with ${n} critical safety error(s) (score: ${score}/100). Remove the critical errors first, then repeat the safe evacuation sequence.`],
  [/^(Deprem|Yangın) senaryosunu (\d+)\/100 puanla güvenli biçimde tamamladın\. .+$/,
    (scenario, score) => `You completed the ${L(scenario).toLowerCase()} scenario safely with ${score}/100. You followed all the core AFAD steps in the right order and evacuated in a controlled way.`],
  [/^(Deprem|Yangın) oturumunda (\d+)\/100 puan aldın ve (\d+) adımı tamamladın\. Geliştirilmesi gereken öncelikli alanlar: (.+)\.$/,
    (scenario, score, n, areas) => `You scored ${score}/100 in the ${L(scenario).toLowerCase()} session and completed ${n} step(s). Priority areas to improve: ${list(areas)}.`],
  [/^Davranışsal profil: (.+)\. Stres altında yön\/hareket istikrarı %(\d+), korumasız tehlike maruziyeti ([\d.]+) sn(?:, ilk tepki gecikmesi ([\d.]+) sn)?\.$/,
    (label, pct, exposure, delay) => `Behavioral profile: ${L(label)}. Direction/movement stability under stress ${pct}%, unprotected hazard exposure ${exposure} s${delay ? `, first reaction delay ${delay} s` : ''}.`],
  [/^Normalcy bias \/ tereddüt \(([\d.]+) sn\) algılandı; .+$/,
    s => `Normalcy bias / hesitation (${s} s) detected; calm step guidance given.`],
  [/^S8 Akış\+UCB seçimi: '(.+)' \(Hedef beceri: (.+), 2PL-IRT başarı tahmini %(\d+), S7 zayıflık skoru ([\d.]+), akış farkı (-?[\d.]+)\)\.$/,
    (event, skills, pct, weakness, gap) => `S8 Flow+UCB pick: '${L(event)}' (Target skill: ${skills}, 2PL-IRT predicted success ${pct}%, S7 weakness score ${weakness}, flow gap ${gap}).`],
];

/** Return the English text while the page is in English; unknown text comes back unchanged. */
export function L(text) {
  if (document.documentElement.lang !== 'en' || !text) return text;
  if (Object.hasOwn(EN, text)) return EN[text];
  for (const [pattern, render] of PATTERNS) {
    const match = pattern.exec(text);
    if (match) return render(...match.slice(1));
  }
  return text;
}
