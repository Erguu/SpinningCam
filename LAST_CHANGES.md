# Son Değişiklikler

Bu dosya önemli düzeltme ve geliştirmeleri kronolojik sırayla tutar.
Sorun çıkarsa buraya bak — hangi satır değişti, neden, ne bekleniyor.

---

## 2026-12-11 — v1.044: reçete zinciri sürümü (`version.py` 1.043 → 1.044, `changelog.py` 1.044 girdisi; commit YOK)

## 2026-12-11 — Reçete zinciri: PLC uyarıları (bölme geri çekilmesi)

- Bölme geri çekilmesi artık **G0 (CMD=0, F=0)**: exact stop, makinenin hızlı hareket hızı; 2400 mm/dk'yı geçmez
  (eskiden CMD=1 F=3000 idi).
- Ek geri çekilme **sadece takım pasın ucundayken** eklenir: son hareket G0 ise (zaten açıkta) ya da son hareketten
  sonra takım değişimi varsa (takım değişim noktasında) eklenmez. Maliyet modeli bunu bölme başına sayar (`Split.retract`).
- Geri çekilme noktası 0'ın altına inmez (X ve Z `max(0, …)`).
- Gerçek saha programlarında (180926/280926) bölme noktalarının çoğu G1 ile biter (tek paslı op'lar) → orada eklenir;
  kendi G0 retract'ı olan paslarda eklenmez.
- Testler: `_test_recipe_chain.py` "split retract" bölümü yeniden yazıldı.
- **TotalOps (3. uyarı) YAPILMADI** — eski bilinçli sapmayla çelişiyor (Op 5/4), kullanıcıya soruldu.

## 2026-12-10 — Reçete zinciri (CMD=96/97/98): uzun program birden çok slota — branch `feature/recipe-chain`

**İstek:** PLC mektupları `letter_spinningcam_recipe_chain.md` + `_2.md`; cevap `reply_spinningcam_recipe_chain.md`.
Slot artık 800 satır (8 × 100, PLC iş belleği %97); büyük ürünler sığmıyor.

- Makine ▸ PLC: "Uzun programı birden çok reçete slotuna böl" (VARSAYILAN KAPALI) + bölmede geri çekilme X/Z (10/10 mm).
- SCL aktarımı açıkken yeni pencere: ürün adı, ilk slot, slot sayısı, slot başına satır, bölme başına açılır liste.
  Seçimler programda saklanır (`plc_chain_export`).
- Bölme SADECE op ya da ileri pas başında. Nokta azaltma slot sayısına uyar (`auto_fit_chain_tolerance`).
- Her bölmede ek geri çekilme (CMD=1), pasın kendi geri çekilmesine HER ZAMAN eklenir. Z yönü makinenin
  `retract_z` işaretinden (ID111'de −Z; ilk taslak +Z varsaymıştı, gerçek fixture'da yakalandı).
- Sonraki slotlar: STAGE → giriş bloğu (takım, mil, BackSupport) → ENTRY → [CMD=50 tekrarı].
- Reçete DB düzeni penceresinin UYARI referansı 10 × 100 → **8 × 100** (PLC 2. mektup). Kayıtlı düzen değişmedi.
- Özel komut M96/M97/M98 artık reddedilir (PLC bunları zincir işareti olarak okuyor).

**Kapalıyken:** `parse_gcode` yalnızca `boundaries` listesini doldurur (çıktıya girmez); reçete aynı.
**Doğrulama:** `_test_recipe_chain.py` (59), `_test_recipe_chain_gui.py`; ilgili 15 test dosyası + golden programlar geçti.
Gerçek fixture'larda: tek slotta eski auto-tune ile aynı tolerans (v1: 0.0395 / 0.0396); kalin2 100'lük slotta 3 slot 0.077 mm, 5 slot 0.0033 mm.
**Makinede DENENMEDİ** — PLC tarafı da henüz uygulanmadı (mektup: "DESIGNED, not yet implemented").
**Geri alma:** `plc_chain` kapalı = eski aktarım. Kod: `recipe_chain.py`, `recipe_chain_dialog.py`, `_export_scl_chain` dalı.

## 2026-11-05 — v1.043: Makine sıfırı referansı (Kesme / Kıvırma / Nokta HMI sayılarıyla) + Spline Kavisi

v1.043 ayrıca 2026-11-02'de yazılan **Spline Kavisi**ni (`spline_bow`, `spline_bow_bias`) ve program
simgesini (`logo.ico`) içerir. Spline Kavisi doğrulaması: 29 kayıtlı program eski/yeni kod ile birebir aynı.

**İstek (kullanıcı):** HMI eksenleri makine sıfırından gösteriyor, CAM mandrel merkezinden
ölçüyor; jog yapılan noktayı yazmak için her seferinde küçük hesap gerekiyordu.

- Kesme/kıvırma: yeni op alanı `plunge_ref` ("Neye göre": Mandrel merkezi / Makine sıfırı).
  Nokta: `point_mode` listesine `machine_zero`.
- Çeviri emitter'ın post-işlemcisinin TAM TERSİ (`machine_zero_to_real`), yani yazılan
  sayı .nc'de ve reçetede AYNEN çıkar — kalibrasyon makineye giden sayıyı değiştiremez.
- Seçimi değiştirmek sayıları ÇEVİRİR (aynı nokta korunur); alanların altında canlı gri
  "aynı nokta" satırı. Toplu düzenleme bu seçimi değiştiremez (çevirmezdi).
- Makine sıfırı konumu MAKİNEYE sabittir: mandrel değişince paslar kayar, bu op kaymaz
  (kullanıcı onayladı).
- Alan YOKSA davranış birebir eski: anahtar yok → `mandrel`.

**Doğrulama:** `_test_machine_zero.py` (6, 64 makine kombinasyonu × .nc + reçete),
`_test_machine_zero_gui.py`, `_test_param_wiring.py` yeni problar; tam süit: 127/129,
kalan 2 değişiklikle İLGİSİZ (`_test_zero_rapids` HEAD'de de aynı düşüyor;
`_test_break_points_ui` sadece cp1254 konsol kodlaması, UTF-8'de 35/35).
**Geri alma:** `plunge_ref` / `machine_zero` dallarını sil; anahtarı olmayan op etkilenmez.

---

## 2026-10-28 — v1.042: kaydedilmemiş değişiklik "*", Ctrl+S, kaydetme soruları, yedek kopyalar, Ayarlar menüsü

**İstek (kullanıcı):** "programlar büyük değişiklikten önce uyarır" (örn. farklı STEP
mandrel) + otomatik kayıt + değiştirilebilir ayarlar için bir yer.

1. **"*" başlıkta:** `unsaved_changes.py` parmak izi = `save_project`'in yazdığı EKSİ
   makine anahtarları + görünüm/kamera/oturum/`pref_` anahtarları. Hiçbir düzenleme
   kendini bildirmez; saniyede bir karşılaştırılır (~2 ms). Referans: başlangıç,
   açma (alanlar tazelendikten SONRA), kaydetme. **Ölçüldü:** 7 golden programda
   hesap + reçete parmak izini değiştirmiyor.
2. **Kaydet / Ctrl+S** (`main_window.save_project_quick`); başarısız kayıt artık
   hata kutusu (eskiden sessizdi).
3. **Kaydet / Kaydetme / İptal** sorusu: program açma, farklı model, kapatma
   (`_ok_to_drop_program`). Ayar yedeği geri yüklemede soru kopyalamadan ÖNCE.
4. **Model değişimi penceresi** her zaman (eski→yeni, açık op sayısı, blank yarıçapı,
   mm ölçeklenmez; kaydedilmemişse "Kaydet, sonra değiştir"). Kilitli satır varsa
   kaydetme sorusu + mevcut kilit penceresi. Başlangıç oto-yüklemesi sormaz.
5. **Yedek kopyalar** (`autosave.py`): 10 dk'da bir yalnız kaydedilmemişken, aynı
   hâl iki kez yazılmaz, model yüklenirken yazılmaz; model değişiminden hemen önce
   `model_…`; her türden en yeni 10; `.ssp` + `backup_of`. Kendi .ssp'ye DOKUNMAZ.
6. **Çökme kurtarma:** program klasöründe `session_running.json` (yedek klasörünü de
   taşır), normal kapanış siler; varsa o oturumun en yeni kopyası teklif edilir,
   programın KENDİ adıyla açılır, "*" kalır.
7. **Ayarlar menüsü** (Görünüm ile Yardım arası, `ui/dialogs/app_settings_dialog.py`):
   Dil (eski Dil menüsü KALKTI), yedek aç/kapa/klasör/dakika/adet, başlangıç
   klasörleri (10 dosya penceresi), gizlenen uyarıları geri getir + Yenilikler,
   log klasörü. `pref_*` anahtarları: .ssp'ye YAZILMAZ, .ssp'den ALINMAZ.
8. "Dosya" menüsü → **"Proje"**.

**Geri alma:** makineye giden çıktı (.nc / reçete / SCL) DEĞİŞMEDİ — motor
dokunulmadı. Sorun olursa `autosave/` klasörü ve `session_running.json` silinebilir.
Testler: `_test_unsaved_changes.py`, `_test_autosave.py`, `_test_app_settings.py`.

---

## 2026-10-24 — v1.041: model değişimi güvenliği + blank yarıçapı + blank takip görünürlüğü

**Saha raporu:** iş arkadaşı 18 → 20/22/24/30 konik kap yüklediğinde "paslar
değişmiyor"; bazen paslardan bazılarının klerensi değişip bazılarının değişmemesi.
**Kök neden:** arka plan hesap işçisi `mandrel_mgr`'ı CANLI okuyor; hesap sürerken
model yüklenince yarısı eski, yarısı yeni modelle hesaplanıyor, eski sonuç da
yüklemenin taze hesabından SONRA gelip üstüne çiziliyordu.

1. **Yarış:** `main.discard_background_calc()` (işçiyi bekle + `_calc_gen` artır),
   `program_tab._poll_calc_queue` eski nesil sonucu atar. Mandrel X/Z/döndürme
   değişiminde ve kilit işçisinde de aynı koruma.
2. **Bekleme penceresi** (girdi kilidi) + "Model yüklendi / YÜKLENMEDİ" kutusu;
   hesap hatasında eski paslar silinir (dışa aktarılamasın). Model adı başlıkta +
   sağ altta. `main_window._open_wait_window/_close_wait_window`.
3. **Kilitli satırlar + farklı model:** sor → Boşluk (yeni yüzeyde yeniden kilitle,
   test edilen PLC toleransı korunur, `pass_lock.relock_for_new_model`) / kilidi aç /
   iptal. Kapalı kilitli satırlar açılır. Kilitlenirken model yükleme reddedilir.
4. **Blank yarıçapı:** STEP yükleme ARTIK TAHMİN YAZMAZ (eski: taban ×1.1 —
   18 konik kap X90'da 77.8; gerçek saclar 150–220). Elle (programda saklanır) /
   Önerilen (taban ×1.1; model yokken 155). Motor hâlâ yalnız `blank_radius`
   okur. Eski program/ayar = Elle + kendi değeri (`config_schema.migrate_blank_radius_mode`).
5. **.ssp'nin STEP'i kayıtlı yerde yoksa:** önce HİÇBİR ŞEY yüklenmez, ad hazır
   dosya seçici; iptal/okunamayan model = hiçbir şey açılmaz. STEP params'tan ÖNCE
   geçici bir okuyucuyla okunur (`load_project(step_path=, progress=)`).
6. **Blank takip görünürlüğü:** motor her pasın kullandığı blank'i ve takip
   reach'ini kaydeder (`path_generator.last_op_follow`, SADECE kayıt — yol
   değişmez). Editördeki eski "oto a→b" UI tahmini (eğim/offset/taban yoktu)
   yerine bu gösterilir. Elle reach'e düşen satırlar için durum çubuğu + uyarı.
   **Ölçüldü:** asas/280926/program.ssp'de ~110 takip satırının HİÇBİRİ blank'i
   takip etmiyor (77.8 hemen bitiyor, gizli elle reach kullanılıyor).
7. **Mandrel ölçüm önbelleği:** aynı girdiyle 2–6 s ölçüm tekrarlanmaz.
8. "Sheet/Sac" → "Blank" (EN+TR; ES "disco").

**Uyumluluk kanıtı:** 17 atölye .ssp'si v1.040 ile bu sürümde (load_project gibi
açılıp) `.nc` VE reçete bayt bayt aynı (yalnız `(Generated: …)` başlık satırı hariç).
Golden 7/7 aynı. Tam süit 122/123 — düşen `_test_zero_rapids.py` v1.040'ta da aynı
(210926: 3, 280926: 11) düşüyor; eski.
**Yeni testler:** `_test_step_load_race.py`, `_test_relock_new_model.py`,
`_test_mandrel_geometry_cache.py`, `_test_follow_record.py`.
**Geri alma:** v1.040 = `c5bdd38`. Blank tahmini geri istenirse `main.load_step_file`
içindeki `apply_blank_radius_mode()` çağrısı eski `base_r * 1.1` bloğuyla değiştirilir.
GUI pencereleri (kilit sorusu, eksik model, uyarı) gerçek programda elle DENENMEDİ.

---

## 2026-10-16 (c) — Check-up düzeltmeleri (kilit + toplu) + liste hızlandırma

Salt-okunur check-up'ta bulundu, kullanıcı "fix them and commit" dedi:
1. **Toplu: Konformal klerens sessizce hiçbir şey yapmıyordu** — dokunulmamış satır
   genel ayarı izler (`resolve_conformal`); Toplu düz False okuyordu → "Kapalı"
   gösterip Kapalı'ya atarken satırı ATLIYORDU. `batch_fields.current_value(params=)`.
2. **Kilit arka planda sürerken satır taşınır/silinirse kilit YANLIŞ satıra
   yazılıyordu** (satır NUMARASIYLA). Artık satır nesnesiyle; işçi tıklama anındaki
   satır listesinin kendi kopyasını okur.
3. **Hızlı toplu "Reach kaynağı: sacı takip et"i kopyalamıyordu** — o anahtar kendi
   geri-al adımını kaydediyor, hızlı toplu bunu "bir düğme yaptı" sanıp
   duraklıyordu. Hızlı toplu açıkken o adımı atlıyor (hızlı toplunun tek adımı yeter).
4. **Liste tazeleme 27 → 10 ms** (172 satır, aynı koşuda ölçüldü): `_cell_value`
   her HÜCREDE tür alan listesini yeniden kuruyordu (2.400 kez/tazeleme).
Testler: `_test_quick_batch_gui.py` §14–15, `_test_pass_lock_gui.py` §11.
Tam süit (düzeltmeler öncesi) 118/119 — düşen `_test_zero_rapids.py` eskiden beri.

---

## 2026-10-16 (b) — Toplu: her alan + Hızlı toplu ("Seçili hepsini değiştir")

**İstek (kullanıcı):** (1) Toplu'da daha çok / tüm parametreler. (2) Çoklu seçimde
açık satırın editöründe yapılan değişiklik seçili tüm satırlara (o alan varsa)
uygulansın. Kullanıcı kararı: (2) için ANAHTAR, varsayılan KAPALI ("ileride
varsayılan açık yapabiliriz").

**Ne yapıldı:** yeni saf `batch_fields.py`. Toplu penceresi artık 72 alan sunuyor
(önce 42 sayı): aç/kapat + seçim alanları ("=" ile, açılır liste), Nokta satırları,
eksik 15 sayı alanı (geri çekilme, takım değişim konumu, nokta konumu, bağlantı
mesafesi…). Özelleştir "Toplu" işaretleri artık FAVORİ (listede üstte). Takım
toplu değişince her satırın r_tool'u kütüphaneden. Hızlı toplu: 2+ satır seçiliyken
editör üstünde anahtar; açıkken turuncu çerçeve; sadece GERÇEKTEN değişen alan
kopyalanır; kilitli/alanı olmayan satır atlanır, durum çubuğu söyler; tek Ctrl+Z.
Ayrıntı: `CODE_NAVIGATION.md` §23e.

**Ölçüldü / test:** `_test_quick_batch_gui.py` 31/31 (dahil: "satırdan çıkınca her
alan yeniden yazılır → sadece değişen kopyalanır"). İlgili 15 test dosyası geçti.
Motor/reçete DEĞİŞMEDİ (sadece arayüz) → golden etkilenmez.

**Geri alma:** hızlı toplu = `program_tab.py` `_qb_*` + 4 kanca satırı; Toplu'nun
eski davranışı = `_batch_param_options`'ı `_BATCH_ELIGIBLE` ∩ işaretlilere döndür.

---

## 2026-10-16 — Pas kilidi (satır başına 🔒)

**İstek (kullanıcı):** PLC modunda paslar tek satır bütçesini paylaşıyor; yarısını
kapatınca kalanların nokta sayısı/eğrisi değişiyor → operatör test ettiği pasa
güvenemiyor. CAM deterministik olmalı. Kullanıcı tasarımı: her satır tipine
(Nokta dahil) kilit, listede kilit sütunu, kilitli satırı program değiştiremez.
Eskimiş kilit: **uyar ama aktarıma izin ver** (kullanıcı kararı).

**Ne yapıldı:** yeni `pass_lock.py`; `generate_gcode(for_recipe=True)` kilitli
satırın DONMUŞ noktalarını + ayarlarını kullanır; program listesinde 🔒/⚠
sütunu (⚿, gri satır; eskimiş = ⚠ amber), sağ-tık Kilitle/Kilidi Aç, salt-okunur
editör + açıklama bandı, salt-okunur pas tablosu; SCL aktarımında eskimiş kilit
sorusu. Ayrıntı: `CODE_NAVIGATION.md` §23d.

**Aynı gece saha düzeltmeleri (kullanıcı denedi):** (1) kilit hücresine tek tık
kilitliyordu + 🔒 görünmüyordu → normal tıklamalar kilitledi, seçimi yuttu, auto-tune
fit'i UI'ı 4.3 s dondurdu. Şimdi: hücre tıklanamaz, kilit arka planda, ⚿, pop-up yerine
durum çubuğu. (2) "sadece Nokta kilitleniyor": pas↔satır eşlemesi kimlikle yapılıyordu,
pencere hesabı params KOPYASINDA koşuyor → artık `_path_op_idx` (satır no). Test §12.

**Ölçüldü:** gerçek "bundan devam" programında kilitsiz 6 satır kapatınca 6
test satırından 5'i değişti; kilitliyle 6/6 aynı (kapalıyken de, geri açınca
da). 7 golden programda tüm satırları kilitleyip her satıra tıklamak: hiçbir
satır yazılmadı, hiçbiri eskimiş görünmedi. Kilit yoksa reçete bayt-aynı
(golden testi geçti). Tam süit 117/118; düşen `_test_zero_rapids.py` bu
değişiklikten ÖNCE de düşüyordu (canlı saha klasöründeki 210926/280926).

**Geri alma:** `path_generator.py`'deki üç `_pl` bloğunu sil → kilit tamamen
etkisiz (op'lardaki `lock` anahtarı zararsız veri olarak kalır).

---

> **v1.040 = aşağıdaki üç 2026-10-16 girdisi** (pas kilidi, Toplu = her alan + hızlı
> toplu, check-up düzeltmeleri). Operatöre görünen kısmı `changelog.py`'deki `"1.040"`
> girdisi. Branch `feature/mandrel-end-link`, MERGE YOK, EXE YOK, push YOK.

> **v1.039 = aşağıdaki 2026-10-12 girdisi** (başlangıç çökmesi + kendini onarma).
> Operatöre görünen kısmı `changelog.py`'deki `"1.039"` girdisi. Branch
> `feature/mandrel-end-link`, MERGE YOK, EXE YOK.

## 2026-10-12 — Başlangıçta çökme (ters pas) + başlangıç onarımı

**Saha raporu:** operatörün `settings.json`'u ile program penceresi açılmadan
`IndexError: list index out of range` (`path_generator.py` `projections[-1]`).

**Kök neden:** `_create_and_store_pass` projeksiyon çizgisi BOŞ kalınca
`p_list`'e hiçbir şey eklemiyordu ama yolu ekliyordu → `projections` ile
`toolpaths` hizası kayıyordu. Başlangıçta STEP yüklü değil, varsayılan mandrel
Z aralığı 0..100; operatörün pasları Z 127–189 → bütün projeksiyonlar filtrelendi.
İlk ters pas `projections[-1]`'e baktı → çökme. Çökmeyen durumda da sonraki
her pas komşusunun projeksiyon/sapma verisiyle eşleşiyordu (sadece görüntü;
takım yolu/dosya etkilenmez).

**Düzeltme:** `path_generator.py` — her pasa HER ZAMAN bir projeksiyon girdisi
(boşsa `np.array([])`; aşağı akış v1.037'den beri boşu kaldırıyor).
Test: `test_projection_parallel.py` (düzeltmesiz saha hatasıyla düşer).

**Başlangıç onarımı (yeni):** `startup_repair.py` + `main_tk.py` döngüsü.
Pencere kurulamazsa: yedek (`settings_backup_<tarih>_<saat>.json`) → başlangıç
hesabı (`probe`) kopyalar üzerinde tekrarlanır → açık op'lar tek tek geri
açılır, çökmeyi geri getiren kapalı kalır → operatöre sorulur. Yetmezse:
fabrika ayarı, op'lar KORUNUR (kapalı) + dil + `_` lisans alanları. O da
yetmezse orijinal geri konur, asıl hata gösterilir. Her adım bir kez → sonsuz
döngü yok. Yardım ▸ "Eski ayarlarımı geri getir…" yedeği geri koyar ve
kaydetmeden kapatır (`_settings_restored`). i18n EN/TR/ES, yardım penceresi
EN/TR, `packaging_manifest` CRITICAL_MODULES, `.gitignore`.

**Saha doğrulaması:** düzeltme geçici geri alınınca operatörün dosyasında
onarım 0.2 sn'de 48/50/52 (üç ters pas) buldu; kapatılınca hesap geçti.
Test: `test_startup_repair.py`. **GUI'de diyalog akışı elle denenmedi.**
Probe yalnızca yol hesabını kapsar; başka yerde çökme → doğrudan sıfırlama adımı.

**Geri alma:** `main_tk.py` döngüsü kaldırılırsa eski davranış; `startup_repair.py`
başka yerden çağrılmıyor (Yardım menüsü hariç).

---

> **v1.038 = aşağıdaki 2026-09-28/29 girdisi** (SCL İnceleyici + çoklu seçimde Aç/Kapat).
> Operatöre görünen kısmı `changelog.py`'deki `"1.038"` girdisi. Branch
> `feature/mandrel-end-link`, master'a MERGE YOK, EXE YOK.

## 2026-09-28/29 — SCL İnceleyici dışa aktarımla BİREBİR + çoklu seçimde Aç/Kapat

**Saha raporu (280926.ssp, Meksika):** "ilk 10 pas tek başına iyi, hepsi açıkken
aynı 10 pas bozuluyor; İnceleyici'de görünmüyor."

**Bulgular:** (1) auto-tune tek satır bütçesini TÜM paslara yayar → 10 op'ta
tolerans 0.001, 62 op'ta 1.497 mm; ilk 10 pas gerçekten kabalaşıyor ve yavaşlıyor
(Op1: 900 → 395 mm/dk). (2) İnceleyici auto-tune'u pas işaretçilerini SAYMADAN
koşuyordu → 0.63 gösteriyordu, dosya 1.50. (3) Operatörün üç SCL'inde (1: tümü +
işaretçi, 2: tümü, 3: ilk 10) ilk 10 pasın başlangıç/bitiş/G0 satırları AYNI;
fazladan retract YOK → "erken kesme + X hareketi" dosyada değil.

**Değişiklikler — `ui/dialogs/scl_inspector.py`:**
- İnceleyici reçeteyi export'un KENDİ adımlarıyla kurar (işaretçi + sürekli plan).
  280926: `DB_RecipeProgram1.scl` ve `2.scl` ile 500/500 satır aynı.
- PLC modu kapalı → sadece not (`reason=plc_off`). Açıkken 1 sn'de bir izler.
- Her hareket (`gcode_motion_kinds` = etiketlerden kesin; `.scl` için
  `heuristic_kinds`), katman onay kutuları, zoom/kaydır, ☑ ile pas gizleme,
  ilerleme rengi + tam duruş (`stops_after` = PLC harmanlama kuralı), satır no /
  Satıra git, `.scl` aç / karşılaştır (iki dosya aynı görünürlük ayarlarını paylaşır).
- `machine_transform` = `generate_gcode` post-işlemcisinin aynası (test round-trip).

**`ui/tabs/program_tab.py` `toggle_op_enabled`:** sadece `sel[0]`'ı değiştiriyordu →
artık tüm seçim; biri açıksa hepsi kapanır, hepsi kapalıysa hepsi açılır; tek undo.

**Açık yan bulgu:** SCL başlığındaki "Machine Origin" `origin_use_home`'u yok sayar
(280926'da 0,0 yazıyor, gerçek −394/−174) — sadece yorum, düzeltilmedi.

**Doğrulama:** `_test_scl_inspector.py`, `_test_program_tab_toolbar.py`,
`_test_i18n_complete.py`, scl/export/decimation/continuous grupları geçti.
Tam süit / golden KOŞULMADI.

**Geri alma:** `scl_inspector.py`'yi a186d1f sürümüne döndür; `toggle_op_enabled`
içinde döngü yerine `sel[0]`.

---

> **v1.037 = 1.036'dan sonraki commit'ler (f6ddc77 … 7912ec6: Stop short, Start
> from last + otomatik kaydırma, back pass'te Exit Max Points, takım değişimi
> rapid'leri asla atılmaz) + 2026-09-24 saha düzeltmesi.** Operatöre görünen kısmı
> `changelog.py`'deki `"1.037"` girdisi. Branch `feature/mandrel-end-link`,
> master'a MERGE YOK, EXE YOK.

## 2026-09-24 — −X makinede boş projeksiyon tüm hesabı çökertiyordu

**Saha raporu:** `SoftSpinner_report_ID111-1_2026-09-24_2115.zip` (ID111-1, v1.036).
Operatör: "program her açılışta aynı STEP'i soruyor; yükleyince sağdaki görünüm
pasları göstermiyor."

**Kök neden:** Op "Ro-Start 105" = `pass_shape: linear_full` + back pass. Back pass
tamamen mandrel `top_z`'nin üstünde → `_compute_proj_and_devs` BOŞ dizi
(`np.array([])`, 1-B) döner. `calculate_paths` sonundaki −X aynası
`_mirror_pts` bunu `a[:, 0]` ile indeksliyordu → `IndexError: too many indices`.
Hesap ölünce paslar çizilmedi; hesap `load_step_file` içinde koştuğu için
başlangıçtaki otomatik STEP yüklemesi "başarısız" sayıldı → her açılışta soru.
+X makineler aynalamaz, o yüzden hiç görülmedi.

**Düzeltme:** `path_generator.py` `_mirror_pts` — `ndim != 2` veya boş dizi
değiştirilmeden geri döner (aşağıdaki control_points aynası zaten böyleydi).
Boş olmayan her yol bayt-aynı.

**Doğrulama:** müşterinin kendi .ssp + STEP'i: önce aynı hata, sonra 13 yol +
.nc + reçete hatasız. Yeni `test_mirror_empty_projection.py` (düzeltmesiz
aynı IndexError ile düşer). Tam süit / golden KOŞULMADI.

**Geri alma:** `_mirror_pts` içindeki iki satırlık `if` bloğunu sil.

---

> **v1.036 = aşağıdaki 2026-09-16g / 2026-09-18 / 2026-09-19 girdileri**
> ("No end retract" etiketinin 15 karakterlik sütuna sığdırılması, satır uzunluğu
> uyarısının düz dille yeniden yazılması + eğri üzerindeki UZUN kiriş uyarısı, ve
> HİÇBİR YERE GİTMEYEN rapid'in artık yazılmaması). Operatöre görünen kısmı
> `changelog.py`'deki `"1.036"` girdisi — orada yalnızca rapid maddesi var; satır
> uzunluğu maddesi 1.035 listesinde kaldı (kod bump'tan sonra indi ama aynı
> yayının parçası, o yayın henüz çıkmadı). Branch `feature/mandrel-end-link`,
> **master'a MERGE YOK, EXE YOK.** Rapid kaldırma sahada DENENMEDİ; 9 saha
> programından yalnızca 140926.ssp'de iki tane vardı. ⚠ 2026-09-19'da ölçüldü:
> operatörün "3 saniye bekliyor" şikâyetinin sebebi BU DEĞİLDİ (düz koldu).

> **v1.035 = aşağıdaki 2026-09-16 / 16b / 16c / 16d / 16e girdileri** (3B duruş
> noktaları, mandrel ucunda geri çekilme yok, köşenin İKİ yanının planlanması,
> 0.012 mm kuralı, PLC reply3'ün 4 düzeltmesi). Operatöre görünen kısmı
> `changelog.py`'deki `"1.035"` girdisi. Branch `feature/mandrel-end-link`,
> **PUSH'LU** (operatör çeksin diye, kullanıcı isteği) — master'a MERGE YOK, EXE YOK,
> **makinede HENÜZ DENENMEDİ**. Sürüm bu yüzden artırıldı: operatörün ekranındaki
> numara `v1.034-field-tested` etiketiyle karışmasın.

> **v1.034 = aşağıdaki iki 2026-09-15 / 2026-09-14 girdisi** (#107 sürekli
> hareket CMD=2 dışa aktarımı + kısa satır uyarısı) **+ #106 açık pas tablosu
> operasyon düzenlemesini anında gösterir** (commit 0256910). Operatöre görünen
> kısmı `changelog.py`'deki `"1.034"` girdisi. Sürekli hareket varsayılan
> KAPALI; KAPALI = SCL bayt-aynı. **SAHADA ÇALIŞTI (2026-09-15):**
> `DB_RecipeProgram1.scl` (16:03, ee7cd0a kodu, 151 satır, 110 CMD=2) deneysel
> PLC'de koştu; ilk denemede `16#000F` sapma hatası → TO smoothing t1 0.3 → 0.06 s
> ile giderildi (PLC tarafı ayarı, CAM değişmedi). Kısa satır uyarısı sahada
> AYRICA denenmedi. Kontrol noktası: git etiketi **`v1.034-field-tested`**.
> Branch `feature/continuous-motion`; **MERGE YOK, EXE YOK.**

> **v1.033 = aşağıdaki 2026-09-10d girdisi** (#106 tek paslı operasyon =
> tek sayı). Operatöre görünen kısmı `changelog.py`'deki `"1.033"` girdisi.
> Bu sürümde de takım yolu DEĞİŞMEDİ — nötrlük nokta nokta ÖLÇÜLÜYOR
> (`_test_single_pass_sync.py` §2) ve golden dosyalar da temiz.
> Branch `feature/single-pass-sync`; **master'a MERGE EDİLMEDİ, EXE ÜRETİLMEDİ.**

> **v1.032 = aşağıdaki üç 2026-09-10 girdisi** (Rapor Gönder + F3 konformal
> düzeltmesi + test altyapısı). Operatöre görünen kısmı `changelog.py`'deki
> `"1.032"` girdisi; test işi bilerek DIŞARIDA (operatör için görünmez).
> Bu sürümde takım yolu DEĞİŞMEDİ — sadece ekranın söylediği düzeldi.

## 2026-09-18 — HİÇBİR YERE GİTMEYEN rapid artık YAZILMIYOR

**ÖNCE SONUCU OKU:** bu değişiklik operatörün "3 saniye bekliyor" şikâyetini
ÇÖZMEDİ. O şikâyetin gerçek sebebi 2026-09-19'da operatörün KENDİ dosyasında
bulundu — aşağıdaki "3 saniyenin gerçek cevabı" girdisine bak. Bu satır
kaldırma işi kendi başına doğru; sebep bu değildi.

**Değişiklik:** `path_generator.drop_zero_length_rapids` — `generate_gcode`'un
SONUNDA çalışan saf fonksiyon. Takımın ZATEN durduğu noktaya giden `G0` yazılmaz.
Bir `G0` ancak **adını andığı HER eksen** zaten o değerdeyse atılır (B/tilt dahil).
Besleme satırı ASLA atılmaz; 0.001 mm bile hareket eden rapid atılmaz; konum
bilinmeden hiçbir şey atılmaz (program başındaki referans rapid'leri hep kalır);
okunamayan satır hem kalır hem konumu unutturur.

**Neden TUTULUYOR (sebep değişti):** PLC ekibi ölçtü — böyle bir satır ~0.135 s,
yani ARANAN 3 saniye DEĞİL (`reply_plc_zero_length_rapid.md` §1). Ama:
(a) hareket etmeyen bir hareket komutu yazmak zaten yanlış,
(b) **1000 satırlık bütçeden yer yiyor** — operatörün 180926.ssp'si 568 satır ve
    kayıtlı kapasite 500, yani satır BAŞINA sıkışık durumda,
(c) PLC ekibi açıkça "drop them, hiçbir şey buna bağlı değil" dedi ve kuralın
    dar kalmasını onayladı (özellikle "konum bilinmeden atma").

**Ölçüldü (İLK ölçüm — AŞAĞIDAKİ 2026-09-19b ile GÜNCELLENDİ):** 140926 iki
satırını kaybediyor (199 → 197), 180926 de iki satır, **diğer 8 program BAYT
AYNI**, golden dahil **108 test dosyası PASS**. Golden set 140926'yı KAPSAMAZ
(canlı dosya, bilerek dışarıda) — onun yerine `_test_zero_rapids.py` o dosyayı
adıyla kilitliyor. ⚠ Bu dört satırın ÜÇÜ takım değişimi güvenlik bloğundaydı ve
2026-09-19b'de MUAF tutuldu; güncel sayılar orada.

**Geri alma:** `generate_gcode` sonundaki `drop_zero_length_rapids` çağrısını sil.

## 2026-09-20e — Pas artık KENDİ KAYIYOR (kullanıcı: "program kendisi hesaplasın")

**Kullanıcı:** *"what I wanted was make the program calculate itself. shifting
maybe. right now to shift it I have to increase zone start z 12 from 10."*

Yani birleşme çizgisi yetmiyordu; pasın KENDİSİ önceki strokun bittiği noktaya
oturmalıydı — kullanıcı bunu elle Başlangıç Z'yi 10'dan 12'ye çıkararak yapıyordu.

**ÖLÇÜLDÜ (kullanıcının dosyası) — ıskalama Başlangıç Z ile DOĞRUSAL:**
1.866 mm @10 · 0.933 @11 · **0.000 @12** · 0.931 @13 → tek bir cevap var,
aranmasına gerek yok, ÇÖZÜLEBİLİR.

**Uygulama:** `start_from_last.shift_to_meet(path, anchor, move_dir, ...)`.
`move_dir` = mandrel yüzey teğeti (`[dr/dz, 0, 1]`) — Başlangıç Z'yi büyütmek
pası BİRİNCİ MERTEBEDEN bu yönde taşır, cevabın kullanıcının elle bulduğu sayıyla
aynı çıkmasının sebebi bu. Motor: kaydır → clearance'ı yeniden otur → TEKRAR çöz
(4 tura kadar).

**İKİ TUZAK, ikisi de ÖLÇÜMLE yakalandı:**
1. **İlk çözücü KİRİŞİ kullanıyordu → +7.3 mm sapma** (doğrusu +2.0). Çıkış kolu
   EĞRİ: çapa kirişten 6.86 mm uzaktaydı ama YOLUN KENDİSİNDEN sadece 1.87 mm.
   Düzeltme: gerçek poliçizgi üzerinde EN YAKIN NOKTA + YEREL TEĞET. (`rate`
   zaten doğruydu: 0.9386, ölçülen 0.933.)
2. **Tek turluk çözüm 0.45 mm artık bırakıyordu** — clearance düzeltmesi pası
   yerleştirdikten SONRA radyal itiyor. Motor tarafında döngüye alındı.

**SONUÇ — ne yazarsan yaz aynı pas:**

| yazılan | kayma dZ | kalan birleşme |
|---|---|---|
| 8.0 | +4.002 | 0.011 mm |
| 10.0 | **+1.999** | 0.002 mm |
| 11.0 | +1.000 | 0.006 mm |
| 12.0 | +0.000 | 0.007 mm |
| 13.0 | −1.000 | 0.007 mm |

Otomatik (yazılan 10) ile kullanıcının elle bulduğu 12.0 arasındaki fark:
**0.0045 mm.** Yani program artık onun elle yaptığını kendisi yapıyor.

**⚠ KABUL EDİLEN BAĞLILIK:** pasın mandrele NEREDE değdiğine artık ÖNCEKİ STROK
karar veriyor, yazılan sayı değil. Önceki op'un `stop_short`'unu değiştirirsen bu
pas duvar boyunca kayar. Kullanıcı seçenek olarak sunulduğunda "otomatik
kaydır"ı seçti. **Bu yüzden kayma GÖRÜNÜR:** `last_start_from_last_shifts` →
pas bilgisi kutusunun EN ÜSTÜNDE "Başlangıç Z 10.00 → 12.00 (+2.00 mm)".
Görünmeyen bir kayma, programın kendi kendine oynaması demektir.

**Birleşme çizgisi KALDI** (kullanıcı "another time için faydalı olabilir" dedi):
kaydırmadan sonra artakalan milimetrenin kesrini kapatıyor.

**YAN DÜZELTME — `test_app_structure` PRE-EXISTING çöküşü.** Mock'lu ortamda
`np.linalg.norm(...).sum()` numpy'ın NESNE dizisi indirgeme yoluna düşüp kendi
sentineli üzerinde patlıyordu (`float() ... not '_NoValueType'`). Kanıt: değişiklik
`git stash`'lenince de düşüyordu. Düzeltme: `np.sum(..., dtype=float)` + saf
yardımcılara "ölçemiyorsan None döndür" koruması (`isfinite`, try/except).
**Saf bir geometri yardımcısı programı ASLA yere sermemeli.**

**Ölçüldü:** **113 test dosyası PASS.**

## 2026-09-20d — Sahadan iki rapor: BOŞLUK ve geri pasın nokta tavanı

Kullanıcı kendi dosyasında (`shortend-continuefromlastpass-test.ssp`) denedi.
İlk pası KOPYALADI, kutuyu işaretledi, **kaymasını bekledi**.

### 1. X'e göre kesmek YANLIŞTI — 1.998 mm boşluk

**Ölçüldü:**
```
Op0 geri pas BİTİŞ    X = -153.383   Z = 39.042
Op1 kesilmiş pas BAŞ  X = -153.383   Z = 37.044   ← 1.998 mm AŞAĞIDA
```

**Kök neden: geri pas, ileri pasın TERSİ DEĞİL.** Operatör
`back_pass_arc_z = 2.0` (2 mm yay) girmiş; ayrıca kendi clearance düzeltmesi var.
Ölçüm: geri pas, uzunluğunun büyük kısmında ileri çizgiden **5.6–8.0 mm** X
uzakta, yalnızca P3'te sıfırlanıyor. `stop_short` onu tam da yayın en büyük
olduğu YERDE (orta bölgede) bitiriyor. Sonuç: boşluk = **tam olarak girdiği 2 mm
yay**. İlk dosyada 0.001 mm çıkması TESADÜFTÜ.

**Düzeltme: kesim artık EN YAKIN NOKTAYA yapılıyor, X'e değil**
(`start_from_last.plan(path, anchor)`), ve pas **çapanın kendisinden BAŞLIYOR**:
`join()` rulonun gerçekten bulunduğu noktayı yolun önüne koyuyor, kısa bir
birleşme çizgisi kendi çizgisine bağlıyor. **Boşluk artık 0.000 mm.**

**Neden PASI KAYDIRMADIK** (kullanıcı "kaymasını bekledim" dedi, seçenek sunuldu,
ajan gerekçesiyle ikinciyi önerdi, kullanıcı onayladı):
* kaydırmak pasın clearance'ını geçersiz kılar (yeniden düzeltme → geri iter → döngü),
* **P3'ü de taşır** — sac kenarının şekillendiği yer; operatör reach'i onun için girdi,
* kayma miktarı KEYFÎ: başka bir strokun yayı kadar. Yayı değiştirsen sonraki
  pasın ucu oynardı — "program yine tuhaf" sınıfı gizli bağ.
Bedeli: birleşme yerinde bir köşe → sürekli harekette tam duruş. Kullanıcı
duruşları zaten kabul etmişti.

### 2. Nokta tavanı geri paslara HİÇ ULAŞMIYORDU

**Ölçüldü (kullanıcının dosyası, `exit_max_points = 10`):** ileri pas 294 → 10
(tavan çalışıyor), **geri pas 293 → 49 (tavan YOK SAYILIYOR)**.

**Kök neden — ÜÇÜNCÜ kez aynı hata:** tavan, yolun hangi kısmının çıkış kolu
olduğunu bilmek zorunda; motor bunu SADECE ileri pas için kaydediyor. Geri pasın
split'i yok → `_cap_of` 0 döndürüyor → tavan sessizce ölü. Aynı sessiz ölüm ters
paslarda 2026-08-30'a kadar vardı, kesilmiş paslarda da dün vardı.

**Düzeltme:** geri pas da `last_exit_only_paths`'e giriyor — zaten TANIM GEREĞİ
tamamı şekillendirme kolu (düz yaklaşma kolu yapısal olarak dışarıda).

**⚠ TOLERANS DEĞİL, TAVAN.** İlk denemede `exit_only` dalı `plc_exit_tolerance`
kullanıyordu → geri pas 142 → **3** noktaya düştü. O ŞEKLİ değiştirir, istenen
buydu değil. Normal `tolerance`'a çevrildi: tavan yokken çıktı AYNI (142 → 17).

**SAHA PROGRAMLARINDA ETKİ ÖLÇÜLDÜ — golden ağı bunu GÖREMEZ** (7 golden
dosyasının HİÇBİRİ `exit_max_points` kullanmıyor; kullanan üç dosya
140926/16092026/180926 golden'da DEĞİL):

| dosya | tavan | satır | nokta |
|---|---|---|---|
| 140926 | 10 | 179 → 179 | 112 → 112 |
| 16092026 | 6 | 136 → 136 | 110 → 110 |
| 180926 | 5, 10 | 525 → 525 | 456 → 456 |
| diğer 7 | yok | değişmedi | değişmedi |
| kullanıcının test dosyası | 10 | **69 → 55** | **54 → 40** |

Yani **hiçbir üretim programı oynamadı**; geri pasları zaten tavanın altında
inceliyordu. Kullanıcının vakasında 14 satır kazanç.

### 3. `_test_zero_rapids` artık kullanıcının deneme dosyalarını ATLIYOR

Adında `test` geçen dosyalar hariç tutuldu: kullanıcı özelliği denerken onları
sürekli değiştiriyor, kilitlemek testi kodla ilgisiz sebeplerle düşürüyordu.
⚠ Hariç tutmadan önce ÖLÇÜLDÜ: **1 rapid atılıyor ve DOĞRU olan** — M artık tam
oturduğu için (boşluk 0.000) iki strok arasındaki rapid hiçbir yere gitmiyor.

**Ölçüldü:** **113 test dosyası PASS.**

## 2026-09-20c — KALDIĞI YERDEN: ileri pasın başını kes (M harfi tamamlandı)

**Kullanıcının tarifi (aynen):** *"a normal roughing pass that the part below a
specific X is removed. But that X, actually that point, is already calculated in
the previous back or reverse short-ended pass."*

Yani YENİ bir pas türü DEĞİL: motor sıradan bir ileri pas kurar (kol + P2
filetosu + çıkış kolu, pasın KENDİ tüm ayarlarıyla), sonra o X'ten öncesini
SİLER. Bu yüzden **kendine ait tek bir parametresi yok** — bir kutu, o kadar.

**ÖLÇÜLDÜ — M harfi, iki özellik birlikte:**

| strok | nokta | uzunluk | başlangıç X/Z | bitiş X/Z |
|---|---|---|---|---|
| Op1 ileri | 21 | 85.449 | 87.000 / −40.000 | 116.641 / 30.000 |
| Op1 geri (erken durdu) | 13 | 22.044 | 117.438 / 30.000 | **99.165** / 17.671 |
| Op2 ileri (KESİLMİŞ) | 12 | 20.975 | **99.165** / 22.268 | 116.553 / 34.000 |
| Op2 geri (TAM) | 20 | 37.044 | 116.553 / 34.000 | 86.912 / 12.405 |

Dönüş noktası birebir tutuyor: Op1'in geri pası X=99.165'te bitti, Op2'nin ileri
pası X=99.165'te başlıyor.

**ÜÇ TASARIM KARARI, hepsi kullanıcıdan:**
1. **SADECE İLK PAS** (`i == 0`). 3 paslı op'ta 2. ve 3. pas eskisi gibi
   mandrelden başlar. Durma noktası OPERASYONDAN öncesine aittir, her pasa değil.
2. **Stroke 3 ayrı parametre seti ALMAZ.** Kesilen pas zaten normal bir pas.
3. **X yazılmaz** — önceki strokun ucundan okunur (`_sfl_anchor`). Nokta op'unun
   `relative` modunun kullandığı ÇAPAYLA AYNI.

**ÜÇ TUZAK (hepsi kodda yorumlu + testli):**
* **Arama yalnızca ÇIKIŞ KOLUNDA.** Yaklaşma kolu neredeyse sabit X'te; tüm yolda
  arasan kesim KOLUN İÇİNE düşerdi. `exit_start = split[1]`.
* **Kesim, geri pas kurulduktan SONRA.** Geri pas `new_path[_line_end:]`'i
  aynalıyor; önce kesersen dönüş stroku da kısalır — oysa M'in bütün mantığı
  dönüşün TAM olması. (Takas tuzağının birebir kardeşi.)
* **`exit_max_points` ölmesin.** Kesilen pasın kolu ve köşesi yok → split'i
  düşürülüyor; split'siz bir yolda nokta tavanı SESSİZCE ölür (2026-08-30'da ters
  paslarda tam olarak bu olmuştu). Çözüm: `last_exit_only_paths` +
  `_decimate_path_for_plc(exit_only=True)` — "bu yolun TAMAMI çıkış kolu".
  `p2_radius_max_points` uygulanmaz; yönettiği köşe kesilip gitti.
  **Saha kanıtı:** 180926.ssp her op'ta `exit_max_points: 10` kullanıyor ve dosya
  568 reçete satırında (kayıtlı kapasite 500) — tavanı sessizce kaybetmek
  kabul edilemezdi.

**Reddettiği iki şey (bildirilir, sessizce atlanmaz):** önce hiçbir şey koşmadıysa
`no_anchor`; pas o X'e ulaşmıyorsa `not_reached` → `last_start_from_last_ignored`.

**Test altyapısı notu:** `_test_param_wiring`'e `lead` koşulu eklendi (probe'dan
ÖNCE bir op koşar). İKİ tuzak vardı: temel op geri pas kuruyor → lead'in SON
stroku mandrelde bitiyor, probe'un çıkış kolu oraya hiç ulaşmıyor; ve tam boy
lead probe'un kendi P3'ünde bitiyor → kesilecek bir şey kalmıyor. İkisinde de
CANLI alan ÖLÜ raporlanıyordu. Lead artık geri passız ve kısa reach'li.

**Ölçüldü:** **113 test dosyası PASS** (golden ağı dâhil).
**Kutu KAPALI = eski çıktı, nokta nokta aynı.**

**Geri alma:** `path_generator`'daki `start_from_last` bloğunu ve decimator'daki
`exit_only` dalını sil.

## 2026-09-20b — Takım yolu DÜZENİ tek kurala bağlandı (İKİ GERÇEK BUG düzeltildi)

**Neden şimdi:** "M" özelliği (bir pasta 2 yerine 4 strok) düzen kuralını
değiştirecek. Önce kuralın DOĞRU ve TEK olması gerekiyordu.

**Araştırma bulgusu:** "TEK GERÇEK KAYNAK" diye belgelenmiş
`op_toolpath_entries` üç kuraldan EN YANLIŞ olanıydı. Motorla karşılaştırıldı
(gerçek referans: `len(toolpaths)` + `last_back_pass_meta`):

| Program | motor | op_toolpath_entries | program_tab | pass_colors |
|---|---|---|---|---|
| Nokta op'u arada | **6** | **7** ✗ | 6 | 6 |
| count = 0 | **2** | **3** ✗ | 2 | **3** ✗ |

**İki kök neden:**
1. `op_toolpath_entries` yalnızca cutting/bending'i ayırıyordu → **Nokta op'u 1
   sayılıyordu**, oysa hiç takım yolu eklemiyor (`calculate_paths` içinde çıplak
   `continue`).
2. `int(op.get("count", 1) or 1)` → **yazılan 0, 1 oluyordu** (0 falsy).
   `or 1` boş string içindi; ama boş alan anahtarı SİLİYOR ("" saklanmıyor) ve
   motor zaten `int("")`'te patlıyor → hiçbir zaman ulaşılamayan bir durumu
   savunuyordu.

**Gerçek zarar ÖLÇÜLDÜ:** op A rulo 25 mm, Nokta, op B rulo 40 mm →
`main._rtool_for_pass` 2. yola **25 mm** veriyor (40 olmalı). Nokta op'undan
sonraki HER indeks bir kayıyor. `_active_fwd_pass_idx` de aynı şekilde:
`[0,0,1,1,2,3,4,5,6,6,7,7,8]` yerine `[0,0,1,1,2,3,4,5,5,6,6,7,7]` olmalıydı.

**Sadece EKRAN** — 3B rulo yarıçapı, pas renkleri, pas gezgini, PDF sayıları.
G-code ETKİLENMİYOR; **golden ağı bu yüzden göremezdi**, testin var olma sebebi bu.

**Düzeltme — ÜÇ AYRI büyüklük, bilerek ayrı:**
* `op_forward_passes(op)` — İLERİ pas sayısı (Nokta = 0, cut/bend = 1)
* `op_toolpath_stride(op)` — pas BAŞINA girdi (1 veya 2)
* `op_toolpath_entries(op)` — op BAŞINA girdi = ikisinin çarpımı

Tek bir sayıya indirgemek YANLIŞ olurdu; kopyalar zaten bu yüzden ayrışmıştı.
`NO_PASS_OP_TYPES` de motora taşındı, `program_tab` artık onu ALIAS ediyor.
Yeniden yazan yerler: `pass_colors.path_categories`,
`program_tab._op_logical_count` / `_op_toolpath_stride`,
`main._active_fwd_pass_idx`.

**İki commit, bilerek:** `d1a229c` testi KIRMIZI ekledi (11 düşen kontrol =
bugların kaydı), sonraki commit yeşile çevirdi. Depo tam BİR commit boyunca
kırmızı; kanıt bir refactor'ün içine gömülmesin diye.

**Ölçüldü:** **111 test dosyası PASS.** Test: `_test_pass_layout.py`.

**Geri alma:** üç yardımcıyı eski tek fonksiyona döndür — ama o zaman Nokta
op'lu programlarda rulo yarıçapı/renk kayması GERİ GELİR.

## 2026-09-20 — ERKEN DUR: içeri giden stroku kırp (yeni özellik, varsayılan KAPALI)

**Kullanıcının sorusu:** *"geri pas veya ters pas için, bitmesi gereken yerden
önce bitirebileceğim bir özellik var mı?"* **Cevap: YOKTU.** Sac çarpanı
(`reach_blank_factor`) o iki strokta YANLIŞ UÇTA çalışıyor — `reach`'i, yani
P2→P3 çıkış kolunu ölçekler; bu uç ileri pasta BİTİŞ, ama geri ve ters pasta
BAŞLANGIÇ'tır.

**KURAL (kullanıcı, 2026-09-20): YÖN, sıra değil.** Sayı yalnızca mandrele
DOĞRU giden stroku etkiler:
* geri pas P3 → mandrel duvarı (T1) — **kırpılır**
* ters pas P3 → düz kolun uzak ucu — **kırpılır**
* ileri pas sac kenarına doğru — **ASLA**; o uç `reach` / sac çarpanının işi

**Takas (back_pass_swapped) tuzağı:** takasta iki strok yer değiştirir. Kod bu
yüzden `_bp_path`'i üretildiği yerde DEĞİL, **swap bloğundan SONRA `bck_path`
üzerinde** kırpar — her iki durumda da içeri giden odur. Yukarıda kırpsaydık
takas açıkken DIŞA gideni keserdik (flanşı sessizce kısaltırdı). Test §B3 tam
olarak bunu ölçüyor.

**Neden `p1_z` yetmiyordu (ters pas için):** kolu kısaltmak pası gerçekten erken
bitirir, AMA kol uzunluğu P2 filetosunu da sınırlar
(`_arc_fillet_at_p2`: `max_len = min(leg1, leg2) * 0.9`), yani bir noktadan
sonra köşe yarıçapını SESSİZCE küçültür. Erken dur köşeye dokunmaz.

**Uygulama:** saf modül `stop_short.py` — `plan(path, mm)` → `(keep, t)`,
`apply`, `apply_parallel`. Mesafe **YOL BOYUNCA** ölçülür (bükülmüş/kıvrılmış
çıkışta da gerçek mm), son nokta interpolasyonla tam yerine konur.
Motor: `path_generator` iki noktada çağırır (ters dalda; swap sonrası).

**Reddettiği iki şey:**
1. **Stroktan uzun kırpma UYGULANMAZ** — pas tam boyunda koşar,
   `last_stop_short_ignored` ile bildirilir. Güdük pas göndermek yok.
2. **Mandrel ucu bağlantısını KAPATIR** — `mandrel_end_link`'e yeni sebep
   `stop_short`. O seçenek "pas mandrelde biter" varsayımına dayanıyor;
   kırpılmış pas orada bitmez.

**Yan bulgu (BU ÖZELLİKTEN DEĞİL, düzeltilmedi):** motor linear_approach pasında
yol noktasından **1 EKSİK projeksiyon** saklıyor (20 vs 21). Kırpma KAPALIYKEN de
var. `apply_parallel` bu yüzden `n` veya `n-1` uzunluğu kabul eder — yoksa
projeksiyon kırpılmadan kalıp kırpılmış yoldan UZUN olurdu, ki bu baştaki
tutarsızlıktan daha kötü.

**UI:** op alanı **"Erken dur (mm)"** (EN "Stop short (mm)", ES "Parar antes"),
Geri Çekilme X/Z'nin altında, altında gri not: *sadece geri paslarda ve ters
paslarda*. Alan yalnızca içeri giden stroku OLAN op'larda görünür
(`stop_short.op_can_use`) — kaba VE perdah (ters perdah pası da içeri gider).
Etiketler 15 karakter sütununa sığıyor, test kilitliyor.

**Ölçüldü:** **110 test dosyası PASS** (golden ağı dâhil).
`_test_param_wiring` alanın gerçekten kablolu olduğunu kanıtlıyor.
**Boş/0 = KAPALI = eski çıktı, nokta nokta aynı** (test §B1).

**Geri alma:** `path_generator`'daki iki `stop_short` bloğunu ve
`mandrel_end_link`'teki `stop_short` sebebini sil.

## 2026-09-19b — Takım değişimi güvenlik satırları MUAF (AÇIK SORU, TODO #108)

**Kullanıcı kararı.** `drop_zero_length_rapids` artık takım değişimi öncesi
güvenlik bloğuna DOKUNMUYOR — o bloktaki rapid hiçbir şeyi hareket ettirmese
bile yazılır.

**Sebep — satırı iki türlü okuyabilirsin:**
* **Hareket:** o zaman silmek bedava, üstelik bir reçete satırı geri kazandırır.
* **SÖZ:** "torete dönmeden önce şu yükseklikte ol" — öncesinde ne olduğuna
  BAKMADAN, her seferinde açıkça söylenir. Silersen program makineye söylemek
  yerine BİZİM konum defterimize güvenmiş olur. Torete tam da yanlış cevabın
  çarpma demek olduğu yer.

**Kanıt YOK, güvenli taraf seçildi** (kullanıcı, 2026-09-19: konuyu tam
anlamadığı için dokunmama kararı). PLC ekibinin cevabı bunu ÇÖZMEZ: onlar
satırın SÜRESİNİ ölçtü (~0.135 s) ve "atın" dedi; soru süre değil, konum
güvenilirliği. Neyin bunu kapatacağı: **TODO #108**.

**Uygulama:** `TOOL_CHANGE_SAFETY_HEADER` — TEK sabit, emitter yazar
(`generate_gcode`), atıcı okur. Blok başlıkla başlar, ilk GERÇEK komutta
(M6/hız) biter; arada boş satır ve yorum blokta sayılır, besleme satırı ve
okunamayan satır bloğu KAPATIR. Böylece başlık yeniden yazılırsa koruma
sessizce kalkamaz — iki taraf aynı sabiti kullanır.

**Ölçüm DEĞİŞTİ (güncel sayılar bunlar):**
* **140926.ssp: 1 atılıyor, 1 korunuyor.** Atılan `G0 X179.391 Z181.000
  (Op21 P1)` — operatörün tarif ettiği ters → ileri dönüşteki pas girişi.
  Korunan `G0 Z181.000 (Tool Change Z, relative)`.
* **180926.ssp: 0 atılıyor, 2 korunuyor.** İkisi de "Tool Change Z". Yani bu
  dosya artık HİÇBİR satır kaybetmiyor.
* Diğer programlar zaten bayt aynıydı, öyle kaldı. **108 test dosyası PASS.**

**Geri alma:** `drop_zero_length_rapids` içindeki `in_tool_change` bayrağını ve
`not in_tool_change` koşulunu sil; blok yeniden normal muamele görür.

## 2026-09-19 — 3 saniyenin gerçek cevabı: DÜZ KOL (straight arm)

**Operatörün gerçek dosyası `180926.ssp` ölçüldü** (gcodes klasörü). Bulgular:

* **"No end retract" kutusu ÇALIŞIYOR.** 16 ters op'un hepsinde işaretli; 15 ters→ileri
  dönüşün **14'ü BAĞLANMIŞ** (gap 0.00, araya HİÇBİR satır yazılmıyor). Tek ret
  Op45→Op46 ve haklı: takım değişimi (parting). "Kutu çalışmıyor" şüphesi ASILSIZ.
* **3 saniye = ileri pasın DÜZ KOLU.** Her ileri pas, yarıçap 0.1–0.26 mm değişirken
  mandrel ekseni boyunca **19–77 mm** kayarak başlıyor. Rulo daha önce şekillendirilmiş
  duvarın üzerinde ilerliyor, DIŞA doğru hiçbir şey olmuyor → operatör "duruyor"
  görüyor. F1000'de **1.2–4.6 s**. 14 tanesinin HEPSİ ileri pas, hepsi bir ters
  pasın hemen ardından. Toplam **28.6 s/parça**.
* **Kendi bağlantımız görünür yaptı:** eskiden iki pas arasında kalkıp geri geliyordu,
  duraklama "konumlanma" gibi okunuyordu. Artık ters pastan doğrudan 4 saniyelik
  yürüyüşe giriyor, arada açıklayıcı hiçbir şey yok. Yürüyüşü BİZ yaratmadık,
  onu gizleyen şeyi kaldırdık.

**Ölçülen ama ayrı olan iki şey (bu şikâyetin sebebi DEĞİL):**

* **Köşe toleransı 0.1 mm ona %50'ye mal oluyor:** programlandığı gibi 9.2 dk besleme,
  hız modu 13.8 dk planlıyor. **0.2 mm'de 9.6 dk** → Makine sekmesinde TEK sayı,
  **parça başına 4.2 dakika**. (T=0.045 zaten doğru, feed_min=180.)
* **568 reçete satırı / kayıtlı kapasite 500** — auto-tune daha çok seyreltmek
  zorunda kalır, satırlar uzar, köşe kuralı daha çok ısırır.
* Satır 566/567: **arka arkaya İKİ `CMD=21`**. `CMD=20`'yi tekilleştiriyoruz,
  `CMD=21`'i etmiyoruz.

**Ders:** bir oturum boyunca BAŞKA dosyalardan akıl yürüttük ve makine hakkındaki
tahminlerin hepsi yanlış çıktı (finishing op'ları, 15 mm sınırı, ilk satırın köşe
yüzünden yavaşlaması, sıfır mesafeli rapid). Operatörün kendi .ssp'si 10 dakikada
cevabı verdi. **Saha şikâyetinde ÖNCE dosyayı iste.**

**Yapılmadı (bilerek):** ileri→ters dönüşlerin kapsanması (onun dosyasında retract 0,
kazanç ~yok), 15 mm varsayılanının yükseltilmesi (kanıt yok), köşeye giren satırın
bölünmesi (önce ücretsiz tolerans denensin), ret sebeplerinin arayüzde gösterilmesi
(hâlâ değerli: bu oturumu başında bitirirdi).

## 2026-09-16g — "No retract" kutusunun etiketi KESİLİYORDU

Kullanıcı kutuyu bulamadı. Sebep: op editöründe etiket sütunu 15 karakter
(`ttk.Label(width=15)`), "No retract at mandrel end" → ekranda "No retract at m".
Etiketler kısaltıldı: EN **"No end retract"**, TR **"Uçta çekme yok"**, ES "Sin retr. final";
"Max link (mm)" / "Maks. bağ. (mm)" / "Enl. máx. (mm)". Yardım + changelog yeri
gösteriyor ("Retract X / Z'nin hemen altında"). `_test_mandrel_end_link_gui.py`
artık bu iki etiketin 3 dilde ≤15 karakter olduğunu kontrol ediyor. Kutunun
kendisi doğru yerdeydi: 140926'da Op20/Op22'de görünüyor (Gelişmiş açık/kapalı),
Op24'te (ileri, geri passız) bilerek görünmüyor.

## 2026-09-16f — EĞRİDE UZUN satır uyarısı + uyarı metinleri sadeleşti

**Kaynak:** PLC tarafının simülasyonu (kullanıcı yapıştırdı): bugünkü
`DB_RecipeProgram1`'de çıkış eğrisi ~42 mm, 5 parça × ~8.4 mm, her noktada 10–15°
dönüş → köşe yavaşlaması (650–767, 800 yerine) + parça başına ~0.2 mm eğri içi hata.
2.4 mm parça ~2× besleme kaldırıyor. Kullanıcı: "add the long chord warning" +
"simplify that warning, my operator doesn't understand it".

**Kural (`short_segments.analyze_long`):** bir satır "eğride uzun" sayılır eğer
uzunluk > 2 × hedef (hedef = max(2.5 mm, 5·F·T)) **VE** tam çözünürlüklü yol ondan
> 0.05 mm sapıyorsa (kiriş hatası). İkinci şart düz çizgileri (yaklaşma kolu, düz
çıkış, kırılma noktası çoklu çizgisi) DIŞARIDA tutar — ne kadar uzun olursa olsun.
PLC noktaları tam yolun ALT KÜMESİ (RDP, sınırlar, 0.012 düşürme hep orijinal
noktayı tutar) → her satırın altındaki gerçek eğri konumdan bulunur.

**Öneri:** o bölümün nokta sınırı DOLUYSA → sınırı yükselt (ceil(uzunluk/hedef)+1);
değilse o bölümün toleransı (çıkış → Çıkış Toleransı, diğerleri → Tolerans) —
**formülle değil DENEMEYLE**: 0.2/0.1/0.05/0.02/0.01/0.005 içinden uzun satır
bırakmayan EN BÜYÜK değer, path_gen'in SIĞ KOPYASINDA yeniden inceltilerek bulunur.
(Sagitta formülü tek temiz yay varsayar ve 0.02 yetecekken 0.005 istedi.)
Auto-tune açıksa tolerans önerilmez, "satır hedefini yükselt" denir. Daha çok nokta
yolu yalnızca tam şekle yaklaştırır → clearance riski YOK.

**Metinler sadeleşti (kısa satır uyarısı da):** operatör anlamıyordu. Artık tek
cümle başlık, op başına tek satır ("N satır çok kısa / eğride çok uzun"), tek
"→ X'i değiştirin: eski → yeni" satırı. "5 × besleme × T", "çoğu çıkış kolunda" vb.
kalktı. İki liste TEK pencerede (`main_window._confirm_short_segments`, artık `_xp`
params alıyor), başlık "Sürekli hareket için satır uzunlukları".

**Test:** yeni `_test_long_chords.py` (yardımcılar, düz çizgi asla, dolu sınır →
sınır önerisi ve uygulanınca temiz, tolerans denemesi ve uygulanınca temiz, önerinin
gereksiz küçük olmaması, auto-tune, 3 dil, uygulamanın path_gen'i dokunulmaz,
140926'da sessiz). `_test_short_segments.py` metin kontrolleri yeni ifadeye uyarlandı.

**Geri alma:** `_confirm_short_segments` içinde `analyze_long` çağrısını sil.

**Renkli pencere (kullanıcı: "önemli kısımları, parametre önerilerini renkle göster"):**
`ui/dialogs/line_length_dialog.py` — messagebox renk gösteremediği için küçük modal
pencere, AYNI metni (`short_segments` üretir, test edilebilir kalır) satır türüne
göre boyar: "→ Değiştirin" satırı kalın YEŞİL bantta ve YENİ değer ayrıca koyu
yeşil vurgulu; "• Op" satırı kalın; "(…)" not satırı gri italik; bölüm başlıkları
kalın lacivert; son soru düz. Düğmeler "Yine de aktar" / "Geri dön"; düğme çubuğu
ÖNCE ve altta paketlenir (DPI kuralı), `dialog_sizing.fit`. Pencere açılamazsa eski
messagebox'a düşer. Test: `_test_line_length_dialog.py`.

**⚠ Bu arada bulunan SAHA RİSKİ (canlı `gcodes/140926.ssp`, 16.09 15:14'te düzenlenmiş):**
Op20 ve Op22 (ters) ile Op24 (SON op) geri çekilmesi **0/0** yapılmış — dün "güvenli
değil" dediğimiz elle geçici çözüm. Ölçüldü: (1) Op24 bitince program sonu **önce Z**
gidiyor, kaldırmadan, sac kenarından (bitmiş parçaya 58 mm ama şekillenmemiş flanş
görünmez); (2) Op22'den sonra Op23 (kesme, T006) takım değişimi **parçanın üstünden
kalkmadan** başlıyor ve programın kendi kontrolü o yolu **parçanın 35 mm İÇİNDEN**
geçiyor diye raporluyor (`[TOOLCHG] ... op #23 'relative' path_gap=-35.2mm`);
(3) Op20 zararsız (sonraki pas aynı noktadan başlıyor). Kullanıcıya bildirildi:
Op22 ve Op24 −10/−10'a dönsün, Op20 için retract 0 yerine "Mandrel ucunda geri
çekilme yok" kutusu. `_test_mandrel_end_link.py` canlı dosyaya sabit sayı beklemiyor
artık ve retract 0'lı op'larda "geri çekilme satırı" aramıyor.

## 2026-09-16e — PLC ekibinin 3. mektubuna göre 4 küçük düzeltme

**Kaynak:** `MexicoMetalSpinning/Program/docs/reply3_spinningcam_velocity_path.md`
(PLC ekibi, 2026-09-16) — bizim `reply2_...md` sorularımıza cevap. Kullanıcı: "small
fixes only" (fren parçası ÖNERİSİ yapılmadı, §5'te duruyor).

1. **Duruş açısı TAVANI 90°** (`continuous_settings`: eski `min(...,180)` → `min(...,90)`).
   Sebep: 90° üstünde PLC'nin "reverse blocked" guard'ı `16#000F` veriyor — hız komutu
   eksenleri yolda GERİ süremez. Büyük değer artık 90 sayılır; tooltip + yardım yazıldı.
2. **≤0.012 mm noktayı at** (eskiden 0.01). PLC testi `<= 0.01` ve float32; tam 0.01000
   bizden geçip PLC'de reddedilebilirdi. Ölçümde 0.01–0.05 arası HİÇ nokta yok, bedava.
3. **T artık "Sürücü yumuşatma T (s)"** — etiket + tooltip + yardım. Sayı DEĞİŞMEDİ
   (0.045 doğru), anlamı değişti: PLC tarama süresi değil, SÜRÜCÜNÜN köşeden sonra hız
   değiştirme süresi. PLC ekibinin kuralı `T ≈ 0.5·t1 + 0.015`; t1 şu an 0.06 s.
   Ayrıca: **besleme override'ı %100'de kalmalı**, üstünde köşe planı geçersiz (yardımda).
   Varsayılan 0.1 KASITLI olarak korundu — ölçülmemiş makinede daha yavaş/güvenli köşe.
4. **Bağlantı satırının beslemesi > 0 testi.** PLC: `CMD=1` + `F=0` satırı RAPID hızda
   koşuyor (`05:2084`) ve ön-tarama F=0'ı sadece CMD=2'de reddediyor. Bizim bağlantı
   satırı zaten ≥1 mm/dak yazıyor; artık test ediyor.

**Ayrıca öğrendik (kod değişikliği yok):** hatanın ASIL sebebi PLC tarama gecikmesi
değil, sürücünün jerk sınırlı hız geçişiymiş (t1 0.3 → 0.06 s ile düzeldi); köşeden
ÇIKAN satırı planlamamız (16c) PLC ekibince DOĞRULANDI — arada 499 planlıydı, çıkan
satır 747 ile gitmiş. Kısa satır uyarımız "tavsiye" olarak kalsın dediler; gerçek sert
sınır ~0.08 mm (catch-up limiti).

**Test:** duruş açısı 90 tavanı + 100°'lik köşe tam duruş; 0.012 sınırı ve tam 0.01'in
atılması; bağlantı satırı F>0. `_test_continuous_motion.py`, `_test_micro_segments.py`,
`_test_mandrel_end_link.py` güncellendi.

**Geri alma:** madde 1 `min(...,90.0)` → `180.0`; madde 2 sabiti 0.01'e çevir.

## 2026-09-16d — 0.01 mm'den kısa satır hız modunda ATILIYOR

**Kullanıcı sorusu:** "gerçekten tam sıfır mı, yoksa bir sınırın altında mı?" →
ÖLÇÜLDÜ: **tam sıfır HİÇ YOK**; PLC'nin (ve checker'ın) kuralı **≤ 0.01 mm**
(`05_RecipeHandler.scl` ve `split_recipe_db.py` aynı float32 ifadesi). Bizim vakamız
0.006 mm. 8 gerçek programda: v1.ssp 1 satır, bigsheet2.ssp 1 satır, diğer altısında
HİÇ; 0.01–0.05 bandında da hiç yok. Kaynak: neredeyse düz köşede P2 yarıçapının
çökmesi (T1–T2 0.006 mm).

**Karar (kullanıcı):** noktayı AT (satırı CMD=1 bırakmak yerine) + **sadece hız modu
açıkken** ("No need to change it if it has absolute for all of them").

**Nerede:** `path_generator._drop_microsegments` + `MICRO_SEGMENT_MM = 0.01`,
`decimate_all_paths`'in SONUNDA, `plc_mode` VE `plc_continuous` iken. Son nokta her
zaman korunur (yakınsa öncekinin yerine geçer) — geri çekilme / mandrel ucu bağlantısı /
pas işaretçisi o noktayı okur.

**Ölçüldü (eski → yeni, hız modu AÇIK):** v1 58→57 satır, bigsheet2 114→113;
140926 ve kalin2 DEĞİŞMEDİ. **Min clearance aynı** (v1 −0.0064 → −0.0064,
bigsheet2 −0.0067 → −0.0067), `.nc` AYNI, `check_scl_geometry` ✓, checksum dosyanın
kendi satırlarından yeniden hesaplanıyor ve PLC checker doğruluyor. **v1 artık PLC
checker'dan GEÇİYOR** (dün REDDEDİLİYORDU). Hız modu KAPALIYKEN reçete bayt aynı →
golden dosyalar oynamıyor.

**Yan etki:** o pasta `short_segments.section_bounds` T1/T2'yi konumdan bulamayabilir
→ pas "other" sınıfına düşer (yalnızca uyarı metnini etkiler).

**Geri alma:** `decimate_all_paths` sonundaki `_drop_microsegments` çağrısını sil.

## 2026-09-16c — Köşeden ÇIKAN satır da planlanıyor (sürekli hareket)

**Kullanıcı sorusu:** "besleme değiştiriciler (feed contact) hız moduyla iyi gider mi?"
→ ölçüm sırasında ASIL bulgu çıktı ve kullanıcı **"her zaman açık"** dedi.

**Bulgu (sahada koşan kodda vardı):** köşe planlayıcı SADECE köşeye GİREN satırı
yavaşlatıyordu (mektubun kuralı). Ama makineyi düşüren sapma (`16#000F`, 499 → 747
mm/dak, 15.5° dönüş) köşeden ÇIKARKEN oluyor: dönüşten sonra eksenler bir an eski
yönde kayarken artık YENİ satırı sürüyor. Ölçüm (gerçek programlar, feed contact
KULLANILMADAN): **140926 10, bundan devam 12, 020926 8, kalin2 21 köşede** çıkan satır
o köşenin kendi sınırının ÜSTÜNDEydi (en kötü kalin2: 84.5°'de 180 → 360, sınır 133).

**Değişiklik (`plan_continuous_motion`, opt-in DEĞİL — sürekli hareket zaten opt-in):**
harmanlanan köşede `tol/(T·sinθ)` sınırı artık `lines[i]` VE `lines[i+1]` için
uygulanır; yeni sayaç `slowed_exits` (SCL başlığı + dışa aktarım mesajı + CLI).
Tam duruşlu köşe (θ ≥ duruş açısı) KAPSAM DIŞI: eksenler duruştan kalkar, kayacak
hız yoktur. F yine sadece DÜŞER, satır eklenmez/silinmez.

**Bedel (ölçüldü, kesme süresi modeli):** 140926 371→376 s (+%1.2), bundan devam
525→533 s (+%1.5), **020926 100→127 s (+%27), kalin2 850→1025 s (+%21)** — pahalı
olanlar 72–85°'lik köşeler; orada tam duruş (duruş açısını düşürmek) daha ucuz.
Değişiklikten sonra 4 programın hiçbirinde sınır üstü köşe KALMADI.

**Feed contact / bölge (zone) hakkında ölçülenler (kullanıcının 4 gerçek programında
HİÇBİRİ kullanılmıyor):** (1) temas beslemesi reçeteye ULAŞIR ve mandrel yakınında
yavaşlatır — iyi; sentetik testte 400→80 geçişi harmanlanan run İÇİNDE 80→400 adımı
yaratıyordu, bu köşedeyse artık sınırlanıyor. (2) **Bölge DEVİR (S) değişimi reçeteye
HİÇ GİRMİYOR:** dönüştürücü mil satırını sadece `M3` içeren satırdan üretir, kesme
satırındaki `G97 S...` eki yok sayılır (.nc'de 2 satır, reçetede sadece baştaki mil
satırı). Bölgenin BESLEMESİ geçer, DEVRİ sessizce düşer — sürekli harekete özel değil,
tüm PLC export'ları için geçerli. DÜZELTİLMEDİ, kullanıcıya bildirildi.

**Test:** `_test_continuous_motion.py` — 45° köşede çıkan satır artık 84 (eskiden 300,
test GÜNCELLENDİ ve NEDENİ yazıldı), `slowed_exits` sayacı, 90°'de çıkan satır tam
beslemede kalır. PLC ekibinin `split_recipe_db.py --check`'i 140926 (131 satır) ve
kalin2'yi (400 satır, 37 bağlantı satırı) yine KABUL etti.

**Geri alma:** `plan_continuous_motion` içindeki `lines[i + 1].f` bloğunu sil.

## 2026-09-16b — Mandrel ucunda geri çekilme yok ("mandrel-end link")

**Kullanıcı:** mandrel ucundaki geri çekilme için *"it can go"*; plan
`backup/PLAN_2026-09-16_mandrel_end_link.md` (§0 = uyumadan önceki cevaplar).
Branch `feature/mandrel-end-link`, **PUSH YOK**, sürüm 1.034 (değişmedi).

**Neden:** ters pas ve geri pas MANDREL UCUNDA biter; sonraki ileri pas ölçülen
gerçek programlarda tam oradan başlıyor (ters→ileri 0.00 mm, geri pas→ileri
0.1–10.5 mm). Bugün: dur → 7–14 mm geri çekil → dur → dümdüz geri gel → dur.

**Ne yapar:** op kutusu `no_retract_mandrel_end` (**varsayılan KAPALI**, sadece
ters kaba op'ta ve geri paslı kaba op'ta görünür) + `mandrel_link_max_mm`
(op başına, varsayılan 15 mm, kullanıcı kararı). Kural `mandrel_end_link.py`:
A = geri pas veya ters kaba pas VE kutu açık; B = hemen sonraki toolpath, İLERİ
KABA pas; arada başka etkin op / takım / devir / besleme modu değişimi / B'nin
pas numarasına bağlı özel komut YOK; boşluk ≤ max; bağlantı çizgisinin clearance'ı
iki ucun YAKIN olanından düşük değil (0.01 tol., ölçülemezse RED). Tutmayan her
şey = bugünkü geri çekilme. Son pasın B'si yok → hep geri çekilir.

**Nasıl:** `calculate_paths` mirror'dan ÖNCE `_apply_mandrel_end_links` ile BİR
KEZ karar verir (toolpath listesi DEĞİŞMEZ; sim sequence'ında iki kesim arası
rapidler silinip boşluk ≥0.05 mm ise ("cut", [A son, B baş]) eklenir; `rapids`
sequence'tan yeniden kurulur, çift kalır). Kayıt `last_mandrel_links` (mirror'da
X'i de aynalanır) / `last_mandrel_link_refused`. `generate_gcode` SADECE takip
eder: A'nın geri çekilme satırlarını TUTAR, B'nin başında araya "makine satırı"
girmiş mi bakar (yorum / boş / G98 / G99 değilse) → girmişse geri çekilmeyi TAM
yerine geri koyar + `last_mandrel_link_fallbacks` + uyarı (güvenlik ağı). Değilse
boşluk <0.05 mm → HİÇ satır; yoksa `G1 X Z F (Link OpN Pi)`, F = A'nın son / B'nin
pas / temas beslemesinin EN DÜŞÜĞÜ. `recipe_to_scl`: `(Link Op` satırı `exact` →
sürekli harekette CMD=1 (seçenek A: parçaya doğru hareket tam iner). 3B: bağlantı
kısa DÜZ GRİ çizgi (turuncu kesikli değil), `show_rapids`'ten bağımsız.

**⚠ 2 DURUŞ BİLEREK (kullanıcı, "fikrimi değiştirebilirim, not düş"):** boşluklu
bağlantıda (geri pas→ileri) CMD=51 pas işaretçisi bağlantı satırından ÖNCE kalır →
run biter → hem geri pas sonunda hem bağlantı sonunda durur. **1 duruş için:** bağlantı
`G1`'ini `(--- OP n: ... PASO i ---)` başlığından ÖNCE yaz (kod yorumunda da yazılı,
`generate_gcode` G0 başlangıç satırı). Aynı nokta (ters→ileri) zaten tek duruş.

**Ölçüm (tüm uygun op'larda kutu açık):** 140926 3 bağlantı / bundan devam 5 /
020926 1 (diğeri RED: sonraki pas yine ters) / kalin 0 (3 RED too_far, 25–41 mm) /
kalin2 37 (2 RED: `M41 Clamp On` özel komut + devir değişimi; + sonraki-pas-ileri-değil) /
v1 4 (1 RED özel komut). **Her programda kesim satırları .nc ve reçetede AYNI;
güvenlik ağı hiç tetiklenmedi; her bağlantının clearance'ı bağımsız yeniden ölçüldü.**
PLC ekibinin `split_recipe_db.py --check`'i sürekli hareket + işaretçi + bağlantılı
reçeteyi (4×100, auto-fit 400) **140926 (131 satır) ve kalin2'de (400 satır, 37 bağlantı
satırı) KABUL etti.** v1'i REDDETTİ — ama bağlantı KAPALIYKEN de aynı sebeple reddediyor
(ölçüldü): **ÖNCEDEN VAR OLAN #107 kusuru**, aşağıda.

**⚠ BULGU (#107 sürekli hareket, DÜZELTİLMEDİ, kullanıcıya soruluyor):** v1'de pas
6'da P2 bölünmesinde 0.006 mm'lik neredeyse-kopya nokta (274.158, 209.997 → 210.003)
CMD=2 olarak yazılıyor; PLC ön-taraması "CMD=2 zero-length" diye TÜM reçeteyi
reddediyor (program başlamaz — güvenli tarafta, yanlış hareket yok). Bizim
`check_scl_geometry` bunu YAKALAMIYOR. Mektup: "0.05 mm'den kısa segment yazma".
Olası düzeltmeler (soruldu): ≤0.01 mm CMD=2 → CMD=1 (bir duruş eklenir, satır sayısı
değişmez) ya da kopya noktayı düşürmek (satır sayısı değişir) + export'ta aynı kontrol.

**Test:** `_test_mandrel_end_link.py` (kural 25 kontrol; 6 gerçek program × 11–12;
güvenlik ağı ZORLA tetiklenir: `blockers` custom_command'ı yutacak şekilde yamanır,
yazıcı M41'i görüp geri çekilmeyi komuttan ÖNCE geri koymalı) +
`_test_mandrel_end_link_gui.py` (kutu sadece uygun op'larda, varsayılan kapalı,
işaretle→anahtar+Maks alanı). `_test_param_wiring`: baseline'da boşluk 32–34 mm >
15 → kutu "ölü" görünüyordu; KOŞUL max 200 mm (doğrulandı), prob 0.001.
Golden 7/7 değişmedi (KAPALI bayt-aynı).

**Açık/bilinen:** `calculate_estimated_time` bağlantıyı bilmez (süre tahmini
eski geri çekilmeyle hesaplar — küçük sapma). Sahada HİÇ denenmedi.

**Geri alma:** `calculate_paths`'teki `_apply_mandrel_end_links` çağrısını sil →
kayıt boş kalır, yazıcı bugünkü gibi yazar.

## 2026-09-16 — 3B'de gerçek duruş noktaları (sürekli hareket)

**Kullanıcı:** sürekli hareketi mutlak (duran) hareketten 3B'de ayırt etmek istedi;
seçenekler arasından **"her duruşta nokta"**yı seçti. Branch `feature/mandrel-end-link`.

**Ne görünür:** pas rengini korur; makinenin GERÇEKTEN durduğu her noktada siyah
küre. Noktasız uzun bölüm = durmadan gider. Sadece Makine ▸ PLC ▸ sürekli hareket
açıkken çizilir. Proses sekmesi ▸ "Duruşları Göster (sürekli hareket)", varsayılan
açık, `_VIEW_ONLY_PREF_KEYS`'te (program dosyası değiştiremez).

**Neden dosyayla aynı:** `motion_stops.py` SCL dışa aktarımının zincirini birebir
koşar — `generate_gcode(for_recipe=True)` (plc_auto_tune açıksa AYNI
`auto_fit_plc_tolerance` ile) → `GCodeToSCLConverter(markers, continuous)` → PLC
kuralı SONRAKİ reçete satırına bakarak (CMD=2 + F>0 + sonraki CMD 1/2 F>0 ise
blend, değilse duruş). İşaretçi satırı araya girerse duruş sayılır — makinedeki gibi.

**Satır → 3B nokta eşlemesi SAYARAK:** path i = 1 G0 + len(last_plc_paths[i])-1 G1.
`exact` satırlar (Nokta op'u; ileride bağlantı satırı) atlanır. **Sayı tutmazsa HİÇ
nokta çizilmez + uyarı loglanır** (yanlış resim yerine resim yok). Havadaki hızlı
hareket sonu da duruştur ama NOKTA KONMAZ: 3B'deki hızlı çizgiler simülasyonun kendi
şeklinden (3 adımlı güvenli rapid) çizilir, reçetedekinden değil — dürüst yer yok.

**Güvenlik/yan etki:** hesap uygulamanın path_gen'inin SIĞ KOPYASINDA koşar
(`generate_gcode` sadece öznitelik yeniden bağlar — ölçüldü: `last_plc_paths` kimliği
değişmiyor). Arka plan hesabı sürerken (`_calc_running`) çizilmez. Sonuç
`StopCache`'te: yol listesi KİMLİĞİ + `show_*` hariç params.

**Ölçüm:** 140926 (auto-tune) 265 ms ilk / bundan devam 55 ms / kalin2 9 ms /
020926 11 ms. Her nokta KENDİ pasının tam çözünürlüklü bir noktasına 1e-6 içinde
oturuyor (4 gerçek program).

**Test:** `_test_motion_stops.py` (kural, eşleme, uyuşmazlık→yok, kapalı→yok, önbellek,
4 gerçek program, çizim: renk/sayı/uç kaydırma/anahtar/arka plan hesabı).
`_test_view_toggles.py` yeni anahtarı da kontrol ediyor.

**Geri alma:** `main.py` `self._draw_motion_stops()` satırını sil; gerisi etkisiz kalır.

## 2026-09-15 — Sürekli harekette kısa satır uyarısı + basit öneri (#107)

**Kullanıcı:** *"A small warning with simple suggestion would be nice"*; öneride
*"current values and suggested values for the specific parameters"* görmek
istedi. Plan gösterildi, *"Yes its seems fine"* ile onaylandı.

**Neden bu yol:** mektubun madde 4'ü (2–3 mm segment) yeni geometri gerektirir
ve kiriş mandrele doğru keser. Bunun yerine program SADECE ÖLÇER ve mevcut
ayarlara değer önerir: "P2 Maks. Nokta" / "Çıkış Maks. Nokta" (clearance'ı
düşürecek değeri zaten REDDEDİYOR) veya auto-tune satır hedefi. **Yol değişmez,
yeni güvenlik riski yok.**

**Ne zaman:** SCL export, **sadece sürekli hareket AÇIKKEN** ve kısa satır varsa,
kaydetme penceresinden ÖNCE, Evet/Hayır. Engellemez.

**Kural** (`short_segments.py`): önerilen uzunluk = 5 × besleme × T, **her
satırın kendi programlanmış beslemesiyle** (köşe planlamasından ÖNCEKİ F).
Öneri = floor(bölüm uzunluğu ÷ önerilen uzunluk) + 1, operasyonun EN KISA
pasında, en az 2; sadece mevcut sınırdan küçükse gösterilir. Bölüm ona
yetmeyecek kadar kısaysa sayı verilmez, açıklanır. P2/çıkış dışındaki kısa
satırlar → sadece not (aşağıda 3. madde). **Deneme koşusu YOK**
(kullanıcının onayladığı "basit" plan) — değer girilince mevcut kapı yargılar.

**Bölüm tespiti:** T1 (yaklaşma kolu sonu) ve T2 (P2 yarıçapı sonu) PLC
seyreltmesinde HER ZAMAN korunuyor → gönderilen noktalarda konumla bulunuyor.
Ters pas `last_reverse_split_idx` ile.

**Motora tek dokunuş — SADECE KAYIT:** `generate_gcode` her G1 noktasının
beslemesini `self.last_path_point_feeds[yol] = {op_idx, op, feeds}`'e yazıyor
(ileri pas + geri pas). Çıktı DEĞİŞMEDİ: 14/14 SCL bayt-aynı (yeniden ölçüldü),
golden testi geçti. Test kaydın reçetenin G1 F'leriyle satır satır aynı olduğunu
pinliyor.

**GERÇEK PROGRAMLARDA ÇIKAN 3 HATA (aynı gün düzeltildi, testleri var):**
1. **Ters pasta P2 yarıçapı YOKKEN** T1 = T2 aynı nokta → yön indeks sırasından
   okunuyordu → çıkış kolundaki satır "diğer" sanıldı (bundan devam Op46). Yön
   artık `last_reverse_split_idx`'in varlığından (`section_bounds` 3. eleman).
2. **Anlamsız öneri "Çıkış Maks. Nokta ∞ → 40":** 7 noktalı uzun bir kolda tek
   kısa satır için formül 40 veriyordu; sınır ancak mevcut noktaların ALTINDA
   etkili. Öneri artık min(formül, bölümün segment sayısı) → bundan devam'da 6.
   Ayrıca "Deneyin" satırı SADECE öneri kısa satırlı bir pasın mevcut nokta
   sayısının ALTINDAYSA çıkıyor (v1: zaten tek çizgi olan P2 yarıçapına "→ 2"
   öneriliyordu, hiçbir şey değiştirmiyordu).
3. **"auto-tune hedefini düşür" önerisi KALDIRILDI — ölçüldü, işe yaramıyor:**
   v1'de hedef 400 → 150 → 130 → 110 satır; geri pastaki kısa satır yerinde
   kaldı (auto-tune önce başka yerleri seyreltiyor). P2/çıkış dışındaki kısa
   satırlar artık "nokta sınırları bunlara ulaşmaz" notu alıyor, "Deneyin" YOK.
   (Planda "auto-tune hedefi, sayı yok" vardı; ölçüm yüzünden çıkarıldı.)
   Ayrıca yaklaşma kolu
   ayrı bölüm: her zaman tek çizgi, hiçbir ayar uzatmaz → bilgi, öneri YOK.
   "En kısa" 2 ondalık (0.007 mm "0.0" görünüyordu — gerçekti: bigsheet2'nin son
   paslarında P2 yarıçapı neredeyse sıfıra iniyor).

**Ölçüm — öneriler programa girilip yeniden export edildi (auto-tune 400):**
| Program | Öneri | Kısa satır | Reçete | En küçük boşluk | Kapı reddi |
|---|---|---|---|---|---|
| bigsheet2 | P2 Maks. Nokta 2 | 64 → 13 | 118 → 69 | -0.007 → -0.007 | yok |
| bundan devam | Çıkış Maks. Nokta 6 (Op46) | 1 → 0 | 108 → 106 | 0.033 → 0.033 | yok |
| v1 | (öneri yok — P2 zaten tek çizgi) | 3 → 3 | 161 | aynı | — |

bigsheet2'de kalan 13 satır, P2 yarıçapı 2 mm'nin altına inen son paslarda —
uyarı bunu zaten "hiçbir nokta sayısı ulaşamaz" diye söylüyor.

| Ne | Nerede |
|---|---|
| Ölçüm + öneri + metin | `short_segments.py` `analyze()`, `format_report()`, `section_bounds()`, `classify()` |
| Besleme kaydı | `path_generator.py` `last_path_point_feeds` (init `last_plc_paths` yanında, 2 kayıt yeri) |
| Uyarı | `ui/main_window.py` `_confirm_short_segments()` — `_confirm_zero_spindle`'dan sonra |
| Metin | `i18n.py` `msg_short_*` (EN/TR/ES); yardım penceresi EN+TR "KISA SATIRLAR" |
| Test | `_test_short_segments.py` (32) |

**GERİ ALMA:** `export_scl_action` içindeki `_confirm_short_segments` çağrısını
sil. Besleme kaydı zararsız, kalabilir.

## 2026-09-14 — Sürekli hareket dışa aktarımı: CMD=2 (#107, opt-in, DENEYSEL PLC)

**Kaynak:** `MexicoMetalSpinning/Program/docs/letter_spinningcam_velocity_path.md`
(PLC ekibi, 2026-09-14, güncellenmiş hâli). Cevap:
`reply_spinningcam_velocity_path.md` (aynı klasör).

**Ne:** PLC bugün her reçete satırında duruyor. Deneysel PLC dalı
(`exp/velocity-path-350`) yeni bir kod tanıyor: **`CMD=2` = durmadan bir
sonrakine akabilen G1**. `CMD=1` tam duruş olarak kalıyor. Makine ▸ PLC ▸
"Sürekli hareket dışa aktarımı (CMD=2) - YALNIZCA DENEYSEL PLC" kutusu,
**varsayılan KAPALI**.

**⚠ Neden kapalı ve neden bu kadar etiketli:** üretim PLC'si CMD=2'yi bilmiyor ve
ATLIYOR → eksenler kalan noktalar arasında atlar, atlanan satırlar soft limitlere
karşı kontrol edilmez. Dosya başlığına ve export mesajına uyarı yazılıyor.

**Kurallar** (`recipe_to_scl.plan_continuous_motion`, `parse_gcode` SONUNDA):
1. Kesme G1'lerinden birinde F=0 → export REDDEDİLİR (`CONT_ZERO_FEED:<satır>`).
2. Her kesme G1 → CMD=2. **İstisna: Nokta op'u** (`(Point OpN)` etiketi) CMD=1 kalır.
3. Köşe ≥ `plc_reversal_deg` (varsayılan 90°) → o köşeye gelen satır CMD=1.
4. Küçük köşe → gelen satırın F'i `tol/(T·sinθ)`, aşağı yuvarlanır, `plc_feed_min`
   altına inmez, programlanandan YUKARI çıkmaz.
5. `plc_stop_slowdown` (varsayılan KAPALI): duruşla biten satır `tol/T`, önceki
   satır iki katı (mektubun 120→60 örneği). Tek başına bir hareket yavaşlatılmaz.

**Satır EKLENMEZ/SİLİNMEZ** → LineCount, auto-tune bütçesi ve takım yolu aynı.
Bu yüzden `auto_fit_plc_tolerance`'a dokunulmadı.

**KULLANICI KARARLARI (2026-09-14'te soruldu):**
- Madde 4 (daha uzun segmentler) **ATLANDI** — "Skip item 4 for now".
- P2 öncesi "fren parçası" (uzun düz satırı bölmek) **YAPILMADI** — kullanıcı
  keskin P2 yerine **P2 yarıçapı** kullanacak ("I probably will use option 3").
  Sebep: F bütün satıra ait; keskin köşeli 100 mm'lik yaklaşma satırı TÜMÜYLE
  yavaşlar.
- Duruş açısı **ayarlanabilir parametre** olmalı ("make it a parameter that can be
  configurable"). **Başlangıç değeri 90° = ajanın seçimi (mektubun değeri), sorulmadı.**
- **Ajanın seçimi, sorulmadı:** Nokta op'u = CMD=1; madde 7 kuralı (tol/T ve 2×);
  kaydetmeden önce ek onay penceresi YOK (uyarı etiket + başlık + mesajda).

**KANIT:**
- **KAPALI = bayt bayt aynı:** 7 golden program × (işaretli/işaretsiz) = 14 SCL,
  değişiklikten ÖNCE ve SONRA üretildi, 14/14 IDENTICAL.
- Açıkken aynı 14 dosya PLC ekibinin `split_recipe_db.py --check`'inden geçti
  (4 × 100 düzeniyle; 10 × 100 ile geçmez — bu dosyanın değil DÜZENİN meselesi).
- `_test_continuous_motion.py` 53 kontrol + `_test_continuous_motion_gui.py` 18
  kontrol (gerçek `<Return>` bağlaması; pencere gizlenmez, ekran dışına alınır —
  gizli pencerede tuş olayı hiç ulaşmıyor). Tam takım 99/99.
- Saha reçeteleri üzerinde (`gcodes/DB_RecipeProgram1/2.scl`): program 1 377/377
  CMD=2, HİÇ yavaşlama yok (en büyük dönüş 2.6°); program 2 (keskin P2) 90°'de 50
  köşe yavaşlıyor (en düşük F 104), 10°'de 45 tam duruş + 5 yavaşlama.

| Ne | Nerede |
|---|---|
| Ayarlar + planlayıcı | `recipe_to_scl.py` `CONTINUOUS_DEFAULTS`, `continuous_settings()`, `plan_continuous_motion()`, `CMD_LINEAR_CONTINUOUS`, `RecipeLineData.exact`, başlık uyarısı `generate_scl`, CLI `--continuous --scan-time --corner-tol --feed-min --reversal-deg --stop-slowdown` |
| Export | `export_manager.py` `export_scl(continuous_motion=)`, `continuous_zero_feed`; `ui/main_window.py` `_cont` (ön-kontrol + 2 export çağrısı + mesaj) |
| UI | `ui/tabs/machine_tab.py` `cb_cont`, `_add_cont_entry`, `cb_stop`, `_sync_plc_states` |
| Anahtarlar | `machine_loader.py` + `main.py`: `plc_continuous`, `plc_scan_time_s`, `plc_corner_tol_mm`, `plc_feed_min`, `plc_reversal_deg`, `plc_stop_slowdown` |
| Metin | `i18n.py` 14 anahtar (EN/TR/ES); yardım penceresi EN+TR |
| Spec | `CAM_INTERFACE_SPEC.md` §4 F satırı, §5 tablo + "LINEAR_CONTINUOUS (CMD=2)" |

**GERİ ALMA:** kutuyu kapat (dosya eskisinin aynısı). Kodu tamamen sökmek için
`parse_gcode` sonundaki `if self.continuous_motion:` bloğu yeterli; geri kalanı
`None`'da hiçbir şey yapmıyor.

**AÇIK:** T ölçülmedi (PLC ekibi gönderecek). Makinede HİÇ çalışmadı. GUI smoke
yapılmadı (Makine sekmesi alanları sadece derleme + i18n testiyle doğrulandı).

## 2026-09-10e — Açık pas tablosu operasyon düzenlemesini canlı izliyor (#106)

**Kullanıcı sorusu:** *"can't we have both ways? the last changed one will
change the other one automatically?"* — Cevap: ZATEN öyle. Taşımadan sonra o
alanın TEK saklama yeri var (`op[...]`); pas tablosu da op editörü de aynı
sayıyı okuyup yazıyor. "Son değiştirilen kazanır" bir mekanizma değil, ikinci
sayının HİÇ olmamasının sonucu. ("Pas tablosu kazanır" kararı SADECE eskiden
kalma çelişkili değerlerin tek seferlik tie-break'iydi, kalıcı hiyerarşi değil.)

**TEK AÇIK BOŞLUK vardı, kapatıldı:** pas tablosu AÇIKKEN arkadaki operasyonu
düzenlersen tablo Yenile'ye basılana kadar eski sayıyı gösteriyordu (saklanan
değer doğruydu, sadece ekran bayattı). Ters yön zaten canlıydı.

| Ne | Nerede |
|---|---|
| Tazeleme | `ui/tabs/program_tab.py` `_refresh_open_pass_table()` |
| Kanca | `refresh_ops_tree()` SONU |
| Kol kurulumu / temizliği | `open_pass_table()` / `PassTableDialog.destroy()` (override) |
| Test | `_test_single_pass_sync_gui.py` §7 (7 kontrol) |

**Kanca neden `refresh_ops_tree`'de:** her op mutasyonunun geçtiği TEK boğaz
noktası (yazılan alan + kutu + combo hepsi) ve zaten `_in_bulk_flush` ile
birleştiriliyor.

**PERFORMANS (kullanıcı endişesi, ÖLÇÜLDÜ 2026-09-10):**
- op seçiminde tıklama (bulk flush): **0.45 µs — DEĞİŞMEDİ**, erken dönüyor.
  Eski donma tam buradaydı ([[project_op_selection_perf]]), dokunulmadı.
- pencere KAPALIYKEN: tek `getattr` (~0.1 µs).
- pencere AÇIKKEN: 20 op'ta `refresh_ops_tree` ~4 ms → ~4.7 ms (**+0.7 ms**).
  Bir ekran karesi 16 ms.

**GERİ ALMA:** `refresh_ops_tree` sonundaki tek `self._refresh_open_pass_table()`
satırını sil.

## 2026-09-10d — Tek paslı operasyon: iki sayı yerine tek sayı (#106, opt-in)

**Müşteri şikâyeti:** bir operatör her operasyonda BİLEREK tek pas kullanıyor
(pasların üzerinde tam kontrol için) ve bazen üstüne pas tablosundan pas-başına
değer giriyor. Sonuç: aynı TEK pas iki kez tarif ediliyor — operasyon "Klerens
1.0" diyor, pas tablosu "0.5". Motor 0.5'i koşuyor, operasyon ekranı 1.0
göstermeye devam ediyor. İkisi de yanlış değil; İKİSİNİN BİRDEN olması yanlış.

**KULLANICI KARARI (2026-09-10'da soruldu):** PAS değeri kazanır ve operasyon
alanına **yukarı kopyalanır**, pin silinir. "Operasyon kazansın" seçeneği
REDDEDİLDİ çünkü mevcut müşteri programlarının takım yolunu sessizce
değiştirirdi. Pas değeri motorun zaten kullandığı değer olduğu için yukarı
kopyalamak yolu DEĞİŞTİRMEZ.

**KULLANICI KARARI 2 (aynı gün, ilk tasarım düzeltildi):** *"this feature should
be enabled for default use. also it should be selected differently in every
operation so can we placed that tickbox to operation parameters"* →
İşlem sekmesindeki GENEL kutu KALDIRILDI (`params["single_pass_op_sync"]` yok).
Yerine **operasyon alanı `single_pass_sync`, VARSAYILAN AÇIK**, op editöründe
Pas Sayısı'nın hemen altında, sadece 1 paslı kaba op'ta görünür.

Anahtar YOKSA AÇIK sayılır → eski .ssp'ler migrasyonsuz davranışı alır.

| Ne | Nerede |
|---|---|
| Saf kurallar + taşıma (Tk YOK) | `single_pass_sync.py` — `OP_FLAG_KEY`, `enabled()`, `applies()` |
| Diyalog bağlama | `ui/dialogs/pass_table.py` — `_lift_pins`, `_sync_target`, `_stage`, `_preview_op` |
| Kutu + sütun | `ui/tabs/program_tab.py` — `on_op_select` (Pas Sayısı altı), `_cell_value` |
| Karşılaştır kaydı | `pass_compare.py` — `_BOOLS` + `_IMPLIED_DEFAULTS` (dördüncü `True`) |
| Test | `_test_single_pass_sync.py` (76), `_test_single_pass_sync_gui.py` (38) |

**Eşleme** (pin → operasyon alanı): `clearance`→`clearance`,
`p2_z_extend`→`p2_z_extend`, `pass_angle`→`pass_angle`, `reach`→`reach`,
**`target_z`→`start_z`** (tek paslı op temas Z'sini Bölge Başlangıç Z'sinden
aynen alır — adı farklı olan tek eşleme).

**TÜM ÖZELLİK TEK BİR İDDİAYA DAYANIYOR — ve o iddia ÖLÇÜLÜYOR, tartışılmıyor:**
`_test_single_pass_sync.py` §2 takım yolunu taşımadan önce ve sonra üretip nokta
nokta karşılaştırıyor (alan alan, beşi birlikte, geri pas ve ters pas dâhil).
`path_generator`'ın çözüm zincirine ileride dokunan bir değişiklik eşitliği
bozarsa o bölüm DÜŞER.

**İKİ PİN TAŞINMIYOR** — taşınsa makine GERÇEKTEN hareket ederdi (§3 bunu yasak
taşımayı yapıp farkı ölçerek kanıtlıyor):
1. `reach` + operasyonda `reach_follow_blank` AÇIK — pin sac takibini yener,
   `op["reach"]` yenmez. Testte strok 60.7 mm → 239.6 mm sıçrıyor.
2. `pass_angle` + operasyon HAM çıkış modunda (`pass_angle` boş) — motor tüm
   polar bloğu o alana bağlıyor, taşımak op'u ham→polar çevirirdi.

İkisi de pas tablosu alt satırında GEREKÇESİYLE yazılıyor, sessizce atlanmıyor.

**KAPSAM:** sadece KABA operasyonlar (motor pas pinlerini zaten sadece orada
okuyor; bitirme op'undaki pin ölü veridir, taşınsa yol DEĞİŞİRDİ). Elle çizilen
çıkış yolu (`exit_points`) ve kırılma noktalarına (`exit_breaks`) DOKUNULMUYOR.
1..n artık slotları (op eskiden çok paslıyken kalanlar) OLDUĞU GİBİ bırakılıyor.

**GERİ ALMA:** o operasyonun kutusunu kapat → yeni düzenlemeler eskisi gibi pin
üretir (operasyon başına, diğerlerini etkilemez). Taşıma program sekmesinin
geri-al yığınına TEK adım olarak giriyor (Ctrl+Z pini geri getirir). Tümünü
kapatmak için: `single_pass_sync.DEFAULT_ENABLED = False`. Kod tarafında
`pass_table.py`'deki `self._sync` dalını kaldırmak yeter; `single_pass_sync.py`
kendi başına hiçbir şey yapmaz.

**⚠ VARSAYILAN AÇIK OLMASININ BEDELİ:** pas tablosunu 1 paslı bir kaba op'ta
AÇMAK artık o op'un pinlerini kendiliğinden operasyona taşıyor. Taşıma
toolpath-nötr ve tek Ctrl+Z adımı — ama yine de kullanıcının istemeden
tetiklediği bir VERİ değişikliği. Nötrlük iddiası bozulursa (bkz. yukarıdaki
test §2) bu varsayılan bozukluğu sessiz ve evrensel yapar.

**TUZAK (yaşandı, çözüldü):** taşımadan sonra operasyon editörünün Tk
değişkenleri hâlâ ESKİ sayıyı tutuyor ve bir sonraki focus-out'ta taşımanın
üzerine bayat değeri geri yazıyor — bkz. [[project_ui_param_var_staleness]].
Hem `_lift_pins` hem `_apply` bu yüzden `on_op_select(None, _flush=False)`
çağırıyor.

**Test durumu:** 98/98 dosya geçiyor (golden dosyalar dâhil — takım yolu
değişmediğinin ikinci bağımsız kanıtı).

## 2026-09-10c — Golden dosyalar: gerçek saha programları regresyon ağı

Diğer hiçbir test **"istemeden bir şey değişti mi"**yi sormuyordu. Artık 7
gerçek saha programı her koşuda yeniden üretilip kayıtlı özetle karşılaştırılıyor
(`020926.ssp`, `bundan devam geçerli olan.ssp`, `bigsheet`, `bigsheet2`,
`kalin`, `kalin2`, `v1`). Toplam 44.596 `.nc` satırı, 213 takım yolu.

| Ne | Nerede |
|---|---|
| Model + CLI | `golden_snapshot.py` |
| Test | `_test_golden_programs.py` |
| Fixture + özetler | `golden/` — **GIT'E GİRMİYOR** (kullanıcı kararı) |

```
python golden_snapshot.py --import-from <klasör> --accept
python golden_snapshot.py            # farkı göster
python golden_snapshot.py --accept   # farkı KABUL et (diff'i commit'le!)
```

**Özet:** tüm `.nc` + reçetenin sha256'sı (her değişikliği yakalar) ve yol
başına satır (nokta sayısı, ilk/son nokta, sınır kutusu → hangi yolun kaydığını
söyler). Ham koordinat saklanmaz, bu yüzden 328 KB fixture → 76 KB özet.

**Fixture'lar KOPYA, referans değil.** Atölye klasöründeki dosyalar canlı —
`bundan devam geçerli olan.ssp` bu modül yazılırken bir saat önce
düzenlenmişti. Canlı dosyaya bakan bir temel her düzenlemede kırılır ve insan
`--accept`'i okumadan basmayı öğrenir. Fixture'ın sha256'sı özette; dosya
değişirse RAPOR EDİLİR.

**Duyarlılık kanıtı testin içinde.** Yakalayamayan bir golden test sonsuza
kadar "başarılı" der. Mandreli 0.37 mm kaydırıp farkın görüldüğü doğrulanıyor.

### Bu iş sırasında bulunan iki gerçek şey

**1. `020926.ssp`'nin 4 açık op'unun HEPSİNDE pas pini var** → op seviyesindeki
`clearance` değişikliği takım yolunu HİÇ kıpırdatmıyor. İlk duyarlılık probu
bunu kullanıyordu ve sahte bir başarısızlık verdi. Bu **öncelik zincirinin
doğru çalışması** (pin > op) — bkz. `_test_reach_priority.py`. Gerçek dünyadan
güzel bir örnek: operatör "clearance'ı değiştirdim, hiçbir şey olmadı" derse
sebep bu olabilir.

**2. `load_project` snapshot için KULLANILAMAZ.** pyvista istiyor VE makine
ayarlarını dosyadan uygulamıyor (UI için doğru: operatörün makinesi kazanır).
Snapshot onu kullansaydı temel, Makine sekmesinin o günkü hâline göre kayardı.
Dosyanın kendi params'ı kullanılıyor.

**96 dosya, hepsi yeşil.**

---

## 2026-09-10b — "Değiştirdim, hiçbir şey olmadı" sınıfı için 4 test

Kullanıcının sorusu: *"testlerimiz yeterli mi? Operatör 'bu pasın reach'i neden
bu kadar büyük' ya da 'clearance neden değişmiyor' diyor — parametreleri her
olasılık için test ediyor muyuz?"*

Cevap HAYIR'dı. Mevcut 91 dosya "bu özellik yazıldığında çalıştı mı"yı iyi
test ediyor. Test EDİLMEYEN sınıf: **her düğme motora ULAŞIYOR mu, ve ekran
makineyle AYNI ŞEYİ mi söylüyor.** F3 tam olarak bu sınıftandı ve HİÇ testi
yoktu (hiçbir test dosyası "conformal" kelimesini içermiyordu).

Bu kombinatorik bir problem DEĞİL — 76 parametrenin DEĞERLERİNİ değil
KABLOLAMASINI test etmek yeterli, o da sonlu.

| Test | Ne | Sonuç |
|---|---|---|
| `_test_conformal_resolve.py` | F3 regresyonu: 3×2 doğruluk tablosu, eğimli yüzeyde bayrağın ölü olmadığı kanıtı, kaynak taraması | 30 kontrol |
| `_test_param_wiring.py` | 63 roughing parametresi tek tek değiştirilir → G-kodu değişmeli | 53 kablolu, 8 gerekçeli etkisiz, **2 AÇIK BULGU** |
| `_test_reach_priority.py` | 32 vaka: pin > follow > fan > op reach > \|p3\| + motor = açıklama | 32 + eşik testleri |
| `_test_engine_screen_agree.py` | 240 konfigürasyonda pas tablosu = motor; + her `resolve_*` hem hesaplayan hem gösteren taraftan çağrılmalı | 240 + 10 yapısal |

### AÇIK BULGULAR — kök neden bulunamadı

**`exit_arc_angle` denenen hiçbir konfigürasyonda takım yolunu değiştirmiyor.**
3 pas şekli × −60°…+85° açılar, hem op alanında hem Process-tab genel ayarında,
curl kapalı ve bow 0 (yani `path_generator.py:2986`'daki onu besleyen dal).
**AYNI konfigürasyonda `exit_bow` yolu değiştiriyor** (20 → 22 → 29 nokta), yani
dal çalışıyor; ve `_tangent_chord_arc` doğrudan çağrıldığında açıya duyarlı.

**`exit_mid_trim` de hiçbir konfigürasyonda etkisiz** — canlı clearance
zeminini kıracak kadar sıkı bir curl yarıçapıyla bile, üç pas şeklinde de.
Kardeşi `exit_bow_trim` aynı koşullarda ısırıyor.

İkisi de `KNOWN_FINDINGS`'te: testi KIRMAZLAR ama her koşuda ekrana basılırlar.
Gizlenmesinler diye bilerek allow-list'e konulmadılar.

### Yanlış alarm OLMAYAN ama bilinmesi gereken: `reach_follow_min`

Ölçülen flanş `reach_follow_min`'in (varsayılan 10 mm) altındaysa follow-blank
**kendini kapatır** ve operasyon paneli bunu göstermez. "Sac kenarını takip'i
açtım, reach değişmedi"in gerçek cevabı bu olabilir.

Üstelik **AÇIYA BAĞLI**: düz flanş tahmini eğik strok uzunluğuna çevrildiği
için aynı sac 120°'de eşiğin ALTINDA, 140°'de ÜSTÜNDE kalıyor. Ölçüm (bu
mandrel, ×1.5 sac, düz flanş 9.815 mm): 90–120° kapalı, 140°+ açık.
2026-07-22'de iyi bir sebeple eklendi (dip yakınında tahmin çöküyor), ama
görünmez. `_test_reach_priority.py` sonunda kilitlendi.

### Test yazarken düşülen 6 tuzak (hepsi testin kendi hatasıydı)

Bunları not ediyorum çünkü bir dahaki sefere aynısı olacak:
1. Bağımlılık kapalıyken ölçmek (`reach_blank_factor` → follow KAPALI iken ölü görünür)
2. Yanlış enum değeri (`tool_change_mode="custom"` diye bir mod YOK → global'e düşer)
3. Aynı değeri "değiştirmek" (`speed_mode: RPM → RPM`)
4. Clearance zorlamasını kapatmak (`min_safety_gap=-999`) → trim bayrakları ölü görünür
5. Eşiğin üstünde duran baseline (×1.5 sac → flanş 9.815 mm, 10 mm zemininin kılpayı altında)
6. Farklı büyüklükleri karşılaştırmak (`last_op_end_z` = temas Z'si, satırın `end_z`'si = çıkış ucu)

---

## 2026-09-10 — "Geliştiricilere Rapor Gönder" + test altyapısı

İki iş: sahadan sorun bildirmeyi tek tıka indirmek, ve test takımını
gerçekten çalıştırılabilir hâle getirmek.

### 1. Yardım ▸ Geliştiricilere Rapor Gönder…

Sorunu yeniden üretmek için gereken her şeyi TEK bir `.zip`'te toplar.
**Hiçbir şey kendiliğinden gönderilmez** (kullanıcı kararı 2026-09-10):
operatör kaydeder, her zamanki yolla gönderir. İnternet gerekmez — fabrika
güvenlik duvarının arkasında çalışan tek yol da budur.

| Dosya | Ne |
|---|---|
| `report_bundle.py` | Toplama + zip yazma. Saf mantık, GUI'siz test edilir. |
| `ui/dialogs/send_report.py` | Pencere: not kutusu, kutucuk listesi, Önizle. |
| `ui/main_window.py` | `open_send_report()` + Yardım menüsü girdisi. |

**İçerik (varsayılan AÇIK):** ekrandaki program (`.ssp`, kaydedilmemiş
düzenlemeler DÂHİL), günlükler, `settings.json`, makine profili (kendi +
fabrika), `tools.json`, üretilen `.nc`. **Varsayılan KAPALI:** mandrel STEP'i
ve `tool_geometry/` — ikisi de MB'larca olabilir ve müşterinin kendi parça
geometrisidir. Tipik paket ≈ 25 KB.

**Her zaman eklenir:** `report.txt` — operatörün notu EN ÜSTTE, sonra sürüm,
parmak izi, makine no, op sayısı.

**LİSANS DOSYASI ASLA GİTMEZ.** Kimliği parmak izi taşır. `_test_report_bundle.py`
bunu ayrı bir testle kilitliyor (klasöre `.lic`/`.pem` koyup zip'te aranıyor).

**Her satırın Önizle düğmesi var** ve boyutu yazıyor — operatör göndermeden
önce her dosyayı okuyabilir. `settings.json` klasör yollarını içerir, listede
öyle yazıyor, tek tıkla çıkarılabilir.

**Toplayıcıların HİÇBİRİ hata fırlatmaz.** Bu özellik zaten bir şeyler
bozukken kullanılıyor; eksik STEP ya da hesaplanmamış yol = tek satır griye
düşer, paket yine oluşur.

**Geri alma:** Yardım menüsündeki `add_command(label=t("menu_send_report"))`
satırını sil. Başka hiçbir yol bu modüllere dokunmuyor.

### 2. `logger_config.py` — önceki oturumun günlüğü artık KORUNUYOR

`mode='w'` her açılışta günlüğü siliyordu. Sahada işe yaramaz: hatayı alan,
programı kapatan ve rapor göndermek için tekrar açan operatör kanıtı çoktan
yok etmiş oluyordu. Artık `spinning_cam.log` → `spinning_cam.prev.log`
taşınıyor, sonra yenisi açılıyor. Bir kuşak geri yeter; disk maliyeti iki
dosyayla sınırlı. Taşıma başarısız olursa (ikinci kopya dosyayı tutuyorsa)
sessizce devam eder — `logger.debug`'a yazar, stdout'a DEĞİL.

### 3. `run_tests.py` + `run_tests.bat` — tek komut, tek çıkış kodu

88 test dosyası vardı ve hepsini çalıştırmanın yolu YOKTU. Sonuç: kimse
çalıştırmıyordu, "zaten kırık" listesi de kodun yanında değil not defterinde
duruyordu.

```
run_tests.bat                 hepsi   (88 dosya, ~141 sn)
run_tests.bat -k point        sadece eşleşenler
run_tests.bat --list          ne çalışacağını göster
```

**ÖNUÇUŞ KONTROLÜ:** `np.linalg.inv` ve `np.polyfit` denenir. Çalışmazsa
HİÇBİR test koşmaz, tek bir net mesaj verir. Aktive edilmemiş env'in MKL
çökmesi (exit 127, traceback yok) bu projede üç kez yanlış teşhise yol açtı.

`TEST_STATUS.md` üretilir (elle DÜZENLENMEZ).

### 4. Beş "bilinen kırık" testin TAMAMI düzeltildi — hiçbiri ürün hatası değildi

| Test | Gerçek sebep |
|---|---|
| `_test_reach_follow.py` | Zaten geçiyordu; liste BAYATTI. |
| `_test_real_end_z.py` | `values[5]` sabit indeksi; soluna sütun eklenmiş. Artık İSİMLE aranıyor. |
| `_test_pass_edits.py` | Oracle `estimate_flange_reach` çağırıyordu; follow-blank düz→eğik geçince motorun cevabı olmaktan çıktı. |
| `_test_program_tab_toolbar.py` | `btn_batch` sağ-tık menüsüne taşınmıştı. Test ORADA ölüyordu — **altındaki 10 kontrol hiç koşmuyordu.** |
| `_test_tool_io.py` | Canlı, git-ignore'lu `tools.json`'ı okuyordu. Artık kendi fixture'ını kuruyor. |

**Ders:** kırmızı bir takım okunmaz hâle gelir, ve ilk hatanın ALTINDAKİ
kontroller sessizce koşmayı bırakır. `KNOWN_BROKEN` artık BOŞ.

`_test_program_start_recipe.py` FLAKY değil artık: iki üretimi diff'leyip
`(Generated: <saat>)` satırını da farka sokuyordu (~2 koşuda 1). `stable_lines()`
o satırı eliyor; ayrıca 1.1 sn'lik bilerek boşlukla DETERMİNİSTİK bir koruma
testi eklendi.

### 5. Dört yeni değişmez (invariant) testi

| Test | Ne kilitliyor |
|---|---|
| `_test_i18n_complete.py` | 939 `t("...")` anahtarı var mı; 1119 girdinin üçü de dolu mu; `{placeholder}`'lar diller arasında tutuyor mu. **İlk koşuşta gerçek bir boşluk buldu** (`rx_col_sev` — kasıtlı boş başlıkmış, kural inceltildi: BAZI dillerde boş = hata, HEPSİNDE boş = karar). |
| `_test_no_pass_mirrors.py` | Pas ÜRETMEYEN op tipleri (`cutting`/`bending`/`point`) dört ayrı yerde tekrar yazılıyor. Motorun GERÇEKTEN ürettiği yol sayısı ile `path_categories` tahmini karşılaştırılıyor — aynaları aynaladıkları şeye karşı ölçer. |
| `_test_packaging_static.py` | `check_packaging.py` zaten VARDI ama onu ÇALIŞTIRAN bir şey yoktu — sürüm öncesi hatırlanacak bir komuttu, ve hatırlanacak adım tam da acele edilen sürümde atlanır. Artık paketleme sapması sıradan test koşusunda, saniyeler içinde kırmızı olur. Tembel import edilen `report_bundle` + `send_report` `CRITICAL_MODULES`'te mi diye ayrıca bakar (tembel import PyInstaller'a GÖRÜNMEZ → sadece exe'de ImportError). |
| `_test_report_bundle*.py` | Yukarıdaki rapor özelliği (16 + 9 kontrol; modal grab devri dâhil). |

**Sonuç: 91 dosya, hepsi yeşil, KNOWN_BROKEN boş.**

---

## 2026-09-10 — F3: "Konformal Klr" kutusu YANLIŞ DURUM gösteriyordu

**Belirti:** Operatör "bir şeye dokundum, clearance davranışı değişti ama
neden göremiyorum" diyor. Kök neden: HESAPLAYAN her yer op bayrağını genel
ayara düşürüyordu, GÖSTEREN her yer ise sabit `False`'a.

| | Önce | Şimdi |
|---|---|---|
| Motor `path_generator.py` | genel ayara düşer | `resolve_conformal()` |
| `main.py` açı danışmanı | genel ayara düşer | `resolve_conformal()` |
| Pas tablosu aynası | genel ayara düşer | `resolve_conformal()` |
| **Kutu** `program_tab.py:2958` | **sabit `False`** | `resolve_conformal()` |
| **Pas diyagramı ×2** `:3499 :3694` | **sabit `False`** | `resolve_conformal()` |

**İki somut sonuç:**
1. Genel "Konformal Yol – Kaba" AÇIKKEN, hiç dokunulmamış bir operasyon
   motorda konformal çalışıyor ama kutusu BOŞ görünüyordu ve diyagram
   konformal OLMAYAN şekli çiziyordu. Resim makineyle çelişiyordu.
2. O kutuyu açıp kapatmak op'a açık `False` yazıyordu. Açık `False` genel
   ayarı devre dışı bırakır → pas normal-izdüşümlü yerleşimden SAF RADYAL
   yerleşime geçiyordu. Kutu öncesi ve sonrası AYNI görünüyordu.

**Tek doğruluk kaynağı:** `path_generator.resolve_conformal(op, params)` +
`conformal_is_inherited(op)` — `resolve_speed_mode` / `resolve_retract_motion`
kalıbının aynısı. Altı çağrı yeri de buna bağlandı (`pass_compare.py` dahil).

**TAKIM YOLU DEĞİŞMEDİ.** `resolve_conformal` eski motor ifadesiyle bire bir
aynı; 12 kombinasyonun tamamında parite testi geçti. Değişen SADECE ekran.

**Devralma artık görünür:** kendi değeri olmayan op'un kutusunun yanında gri
`(genel ayardan)` notu (EN/TR/ES `lbl_conformal_inherited`). Kutuya bir kez
dokunulduğunda not kaybolur — op artık kendi değerini taşır. Formül
görünümünde de aynı not var.

**Geri alma:** altı çağrı yerini `op.get(KEY, False)` (UI) ve
`op.get(KEY, params.get(GLOBAL, False))` (motor) haline döndür.

**Doğrulama:** 83/88 test geçiyor; 5 hata HEAD'de de var (temiz worktree ile
teyit edildi, hiçbiri bu değişiklikle ilgili değil). Ayrıca gerçek saha
dosyasında (`kalin.ssp`) op'lar devralır hale getirilince genel ayar AÇ/KAPA
takım yolunu 0.411 mm oynatıyor — yani kutunun yalan söylediği durum gerçek.

---

## 2026-09-06 — v1.031: PASO İŞARETLERİ: reçetede CMD=50 / CMD=51 (opt-in)

Meksika PLC ekibinin mektubu: `letter_spinningcam_pass_markers.md`.
Cevabımız: `reply_spinningcam_pass_markers.md`. HMI operatöre sadece "Satır 47 /
99" gösterebiliyordu; iş ise pas cinsinden anlatılıyor. Reçeteye **hareketsiz**
iki satır tipi eklendi:

```
CMD=50  Param=operasyon no   F=toplam operasyon   X=Z=0
CMD=51  Param=paso no        F=bu op'taki paso    X=Z=0
```

**Anahtar `plc_pass_markers` (varsayılan False, `MACHINE_PROFILE_KEYS`).
KAPALIYKEN ÇIKTI BAYT BAYT ESKİSİYLE AYNI** — test bunu kilitliyor
(`_test_pass_markers.py`, 22 paket). PLC 0'ı "paso bilgisi yok" sayıp ekranı
boş bırakıyor, yani işaretsiz reçete KALICI olarak desteklenen bir durum.

### Numaralar YENİDEN HESAPLANMIYOR — dosyadaki yorumlardan okunuyor

`scan_pass_markers()` `(Op7: …)` başlık bloğunu ve `(--- OP n: TIP - PASO m ---)`
satırlarını tarar. Ekran ile dosyadaki `[Op1 P2]` etiketleri BU YÜZDEN
çelişemez. İki sonuç kendiliğinden çıktı:
- **Geri pas kendi numarasını ALMAZ** — döndüğü ileri pasın numarasını taşır
  (etiketler zaten öyle; "Paso 2 / 3" kullanıcının yazdığı sayıyla da uyuşur).
- **Pas üretmeyen op** (Nokta) CMD=50 alır, CMD=51 ALMAZ.

### ⚠ MEKTUPTAN BİLEREK SAPILDI — `TotalOps`

Mektup "`TotalOps` = satır ÜRETEN op sayısı" istiyordu. Biz **op listesindeki
SATIR sayısını** (kapalı satırlar dâhil) gönderiyoruz, çünkü `Param` bir SATIR
numarası (`op_idx+1`). Mektubun kuralı + satır numarası = ortadaki bir op
kapatılınca ekranda **"Op 5 / 4"**. Bizimkinde numara ATLAR (Op 2 → Op 4) ama
toplamı AŞMAZ. Kullanıcı kararı 2026-09-06. Geri alma: `scan_pass_markers`'ta
`total_ops`'u üreten op sayısına çevir + `Param`'ı da sırayla yeniden numarala —
**İKİSİ BİRDEN, yoksa yine "Op 5 / 4"**.

### Satır bütçesi: işaretler auto-tune'un İÇİNDE ayrılıyor

`auto_fit_plc_tolerance(..., emit_pass_markers=)` — sonda çıkarma YOK. İşaret
sayısı toleranstan BAĞIMSIZ (seyreltme pas İÇİNDEKİ noktaları atar, pasın
kendisini asla), o yüzden her denemede sayılması tam olarak "önden slot ayırma"
demek ve export'un yazdığıyla ayrışamaz. Bu olmadan fit 999'a oturur, sonra
export `LIMIT_EXCEEDED` fırlatırdı. Auto-tune KAPALIYKEN davranış mektubun
istediği gibi: 1000'i aşarsa REDDET (kesme/sessiz düşürme YOK).

### 255 sınırı

`Param` bir Byte. Op veya paso no > 255 → `ValueError('MARKER_RANGE:n:255')` →
export REDDEDİLİR (`msg_marker_range`, kutuyu kapatmayı söyler). Sarma YOK.
Pratikte 1000 satır tavanı zaten çok önce bağlıyor.

### Dokunulan yerler

| Dosya | Ne |
|---|---|
| `recipe_to_scl.py` | `CMD_OP_MARKER/CMD_PASS_MARKER`, `MAX_MARKER_NUMBER`, `scan_pass_markers()`, `count_pass_markers()`, `GCodeToSCLConverter(emit_pass_markers=)`, `parse_gcode` ekleme, CLI `--pass-markers` |
| `path_generator.py` | `generate_gcode` op döngüsü başına `(--- OP n START: TIP ---)` — **SADECE `for_recipe`**, çünkü mektup .nc'nin değişmemesini istiyor |
| `export_manager.py` | `export_scl(emit_pass_markers=)`, `auto_fit_plc_tolerance(emit_pass_markers=)`, `marker_range_error` |
| `ui/main_window.py` | `_markers` (tek okuma noktası), ön kontrol + auto-tune + iki export çağrısı, başarı kutusunda satır sayısı |
| `ui/tabs/machine_tab.py` | `cb_marks` (PLC modu kapalıyken disabled) |
| `machine_loader.py`, `main.py` | `plc_pass_markers` |
| `i18n.py` | `cb_plc_pass_markers`, `msg_scl_markers_line`, `msg_marker_range` (EN/TR/ES) |
| `CAM_INTERFACE_SPEC.md` | CMD tablosu + "OP_MARKER / PASS_MARKER" bölümü (F'in kural istisnası olduğu YAZILI) |

**`_test_program_start_recipe.py` GÜNCELLENDİ:** ham metin satırı yerine
HAREKET satırı sayıyor. Yeni `(--- OP n START ---)` yorumu reçete yoluna satır
ekliyor; testin derdi "2 hareket düştü", yorum değil.

**ÖLÇÜM:** 5 op (2'si kapalı), 6 pas → 44 satır → **53** (3 op + 6 pas işareti).
Örnek dosyalar reply mektubunda; ikisi de geometry self-check'ten ve kendi
checksum'ından geçiyor.

---

## 2026-09-04 — ÖNERİCİ atölyenin KENDİ programlarına hizalandı (kısmi)

Kullanıcı önericinin çıktısını "doğru görünmüyor" dedi. İki gerçek program açıldı:
`13.07.26.ssp` (geliştirme) ve operatörün saha dosyası
`MexicoMetalSpinning/gcodes/020926.ssp` (78 op, 4'ü açık — operatör adım adım
deniyor, bu yüzden "4 op" bir tasarım değil test durumu).

**UYARI — o dosyanın `reach_blank_factor` değerleri BAYAT** (0.3…1.5). Follow-blank
düz→eğik düzeltmesinden ÖNCE yazıldılar; kullanıcı "artık programını
güncelleyebilir" dedi. Sac ölçeğini o dosyadan ÇIKARMA. Yapıyı çıkar.

### İki dosyanın da hemfikir olduğu (uygulandı)

| Alan | Eski öneri | Yeni |
|---|---|---|
| `pass_shape` (kaba) | `spline` | `linear_approach` |
| `p1_x` / `p1_z` (kaba) | 40 / 15…50 | **0 / 3** |
| `p1_x` / `p1_z` / `p3_z` (bitirme) | 40 / 15…50 / −20 | **0 / 5 / 0** |
| `step` | 1.0 | **0.5** |
| `reach_follow_blank` | (yok) | **True**, `reach_blank_factor` 1.0 |
| `progressive_angle_end` | sabit **180** | **90 + duvar açısı** |
| `pass_angle` (ilk) | `-θ_A + açı/paso` (≈115 ama eğik koldan) | **90 + açı/paso** |

### 180° neden bir HATAYDI

`progressive_angle_end = 180` yalnızca SİLİNDİR için doğru. `linear_approach`
θ_A'yı −90°'ye sabitler, yani θ_B = paso_açısı − 90. 180 → θ_B = +90 = dimdik
yukarı. Ama varsayılan 63.4°'lik konide eski eğik kol θ_A'yı −51.3° yapıyordu ve
180 → θ_B = 128.7°, yani çıkış EKSENE DOĞRU geri dönüyordu. Motor bunu zaten
loglıyordu: `P3 offset → X=-27.94mm ← p3_x<0`. Artık koninin son pasosu
`X=+8.96` — dışarı. Silindirde kural yine tam 180 verir.

**Yeni kural:** 90° = düz sac, 90° + duvar açısı = sac duvara yatmış.
Varsayılan koni: 115° → 153.4°.

### Değişmeyenler (bilerek)

Malzeme tablosu, RPM/besleme, geri pas eşiği, sac çapı, takım seçimi, uyarılar.

### AÇIK KALAN — ankraj (kullanıcıya soruldu, cevap BEKLENİYOR)

Paso sayısı hâlâ SADECE bükülme açısından geliyor (63.4/25 = 3) ve o 3 paso tüm
100 mm duvara yayılıyor → ankrajlar 0.5 / 50.25 / 100.0, yani 50 mm sıçrama; son
paso mandrel BURNUNDA. İki gerçek dosya çelişiyor: geliştirme dosyası tırmanıyor
(0→30, sonra 30→60), operatörün dosyası tek yükseklikte kalıyor (hepsi 13.08).
Hangisinin kopyalanacağı kullanıcı kararı — o gelmeden ankraja DOKUNULMADI.

### Testler

`_test_planner.py` yeni sözleşmeye güncellendi: yelpaze sonu 90+duvar açısı,
dikeyi aşmama, ilk paso 90+adım, yelpaze geri gitmesin, kol/şekil/adım
değerleri, follow-blank açık ve çarpan 1.0. Eski `== 180.0` kontrolü SİLİNDİ —
gerekçesi teste yorum olarak yazıldı. Tüm `_test_*.py` taraması: değişiklik YOK.

**Geri alma:** `process_planner.suggest_operations` içindeki kol/şekil bloğunu ve
`rough_op`/`finish_op` alanlarını eski değerlere döndür, `_test_planner.py`'deki
blok yerine `progressive_angle_end == 180.0` kontrolünü koy, `i18n.py`'de
`sug_note_passangle`'ı eski tek `{first}` sürümüne al, `sug_note_arm` ve
`sug_note_follow`'u sil.

---

## 2026-09-03 (h) — Tahmini sac kenarı halkaları ~100 KAT HIZLI çiziliyor

Kullanıcı sordu: "bu suggest ve tahmini sac kenarı hesapları programı yavaşlatıyor
mu?" Ölçüldü. **Hesap değil, ÇİZİM yavaşmış.**

| Ne | Süre |
|---|---|
| Öneri düğmesi (`suggest_operations`) | 0.2 ms |
| Yol hesabındaki flanş/sac matematiği | 400 ms'in 5 ms'i (%1.2) |
| **Halkaları 3B'ye çizmek (20 pas)** | **88 ms — HER yeniden çizimde** |
| Halkaları 3B'ye çizmek (60 pas) | 237 ms |

Sebep: `main.update_blank_edge` her halkayı `pv.Circle` ile **dolu bir disk** olarak
kuruyor, sonra `extract_feature_edges` VTK filtresiyle dolguyu atıp sadece kenarı
bırakıyordu. Filtre halka başına ~4.4 ms.

**Düzeltme:** halkalar elle, kapalı birer polyline olarak kuruluyor ve TEK mesh'te
birleştiriliyor. Filtre yok, disk yok. Açı tablosu (`_RING_COS` / `_RING_SIN`,
72 nokta) sınıf düzeyinde bir kez hesaplanıyor.

| Halka | Önce | Sonra |
|---|---|---|
| 5 | 16 ms | 0.43 ms |
| 20 | 63 ms | 0.60 ms |
| 60 | 203 ms | 2.37 ms |

**Görüntü BİREBİR AYNI:** halka başına aynı 72 nokta, aynı yarıçap, aynı Z.
`_test_blank_edge.TestRingsAreDrawnCheaply` iki kurulumun nokta bulutlarını
karşılaştırıyor (`test_same_points_as_the_filter_version`), her halkanın KAPALI
olduğunu doğruluyor ve `update_blank_edge` gövdesinde `extract_feature_edges` /
`pv.Circle` yeniden belirirse düşüyor. Docstring'i taramadan HARİÇ tutuyor —
docstring bu isimleri bilerek anıyor.

**Geri alma:** `main.py` `update_blank_edge` içindeki polyline bloğunu eski
`pv.Circle(...).extract_feature_edges(...)` + `merge` döngüsüyle değiştir,
`_RING_COS`/`_RING_SIN` sınıf alanlarını ve `TestRingsAreDrawnCheaply`'yi sil.
Davranış aynı, sadece yavaşlar.

**Doğrulama:** `_test_blank_edge.py` 27/27. Tüm `_test_*.py` taraması HEAD
temeliyle aynı — tek fark daha önce düzelttiğim `_test_reach_follow.py` (1 → 0).

**Yan bulgu (DOKUNULMADI):** `[PARAM_DEBUG]` log satırları her yol hesabının
~%5'ini yiyor (408 ms → 389 ms kapalıyken). Teşhis için değerli; istenirse
`logger.isEnabledFor` ile ucuzlatılabilir.

---

## 2026-09-04 — 3B GÖRÜNÜM ANAHTARLARI: hızlı hareketleri gizle + uç kayması her şeye — v1.030

**Kullanıcı raporu:** "Proses sekmesinde 'rulo ucunda çiz' ayarı var ama turuncu
hızlı hareket çizgileri ve 'Nokta'lar bundan ETKİLENMİYOR, etkilenmeli. Ayrıca
hızlı hareket çizgilerini 3B'de gizleyebilmek istiyorum."

### 1. `show_rapids` YARIM KALMIŞTI

`main.py update_scene` bu anahtarı **okuyordu** (`.get("show_rapids", True)`) ama
hiçbir yer YAZMIYORDU: `load_settings`'te varsayılan yok, UI'da kutu yok. Yani
özellik yıllardır orada duruyor, hep açık kalıyordu. Tamamlandı:
- `load_settings`'e `"show_rapids": True` (davranış birebir korunur).
- Proses ▸ Görsel'e kutu (`cb_show_rapids`), görsel-only → `redraw_paths_cached()`
  (YENİDEN HESAPLAMA YOK).
- **Siyah yaklaşma çizgisi de** (`roller_pos → paths[0][0]`) bu anahtara uyuyor.
  O da bir konumlandırma hareketi; diğerlerini gizleyip onu bırakmak hata gibi
  okunurdu.

### 2. Uç kayması artık HIZLI HAREKETLERİ ve NOKTALARI da kapsıyor

Neden zorunlu: **hızlı hareket bir pasonun bittiği yerden başlar.** Pasoyu
`r_tool` içeri alıp hızlı hareketi almazsan çizgiler BULUŞMAZ — ekranda olmayan
boşluklar görünür. Nokta üçgeni de okunduğu çizgilerden `r_tool` uzakta kalırdı.

**Hangi `r_tool` ile?** Hızlı hareket listesi düz; sahibi op belli değil. Çözüm:
`_rapid_rtools()` `last_calculated_sequence`'i yürür — `("cut", path, r_tool, …)`
ve `("rapid", seg)` girdileri EMİSYON SIRASINDA duruyor, yani geçerli `r_tool` =
en son cut'ınki. İki liste aynı yerlerde aynı sırada append ediliyor; yine de
uzunluk tutmazsa TEK bir fallback `r_tool` döner (yanlış takımla kaydırmaktansa).

Nokta işaretçisi: `marker["op_index"]` → op'un `r_tool`'u. **Bonus:** `surface`
modunda çözülen X zaten `r_tool` içeriyor, uçta çizilince tam SACIN ÜZERİNE
oturuyor — operatör bir bakışta doğrulayabiliyor.

### 3. Yan düzeltme: görünüm tercihleri .ssp'den GERİ YÜKLENMİYOR artık

`save_project` TÜM params'ı yazar → başkasının .ssp'sini açmak senin hızlı
hareket çizgilerini gizleyebiliyor ya da tüm yolları `r_tool` kaydırabiliyordu,
ekranda hiçbir açıklama olmadan. `pass_colors` için zaten çözülmüş olan sorunun
aynısı ([[project_ssp_carries_machine_settings]]'in küçük kuzeni).

`_VIEW_ONLY_PREF_KEYS = ("show_tip_paths", "show_rapids")` — `load_project`
bunları yükleme sonrası geri koyar. **`show_tip_paths` bu kusuru en baştan beri
taşıyordu**; yeni anahtarın da devralmaması için birlikte düzeltildi.
Yeni görsel-only anahtar eklerken bu listeye de ekle.

### Dosyalar

`main.py` (`show_rapids` varsayılanı, `_rapid_rtools()`, rapid+approach render,
`update_point_markers` uç kayması, `_VIEW_ONLY_PREF_KEYS` + `load_project`),
`ui/tabs/process_tab.py` (kutu), `i18n.py` (`cb_show_rapids` EN/TR/ES),
`help_window.py` (EN+TR görünüm bölümü), `version.py`, `changelog.py`.

### Test

`_test_view_toggles.py` (6). En önemlisi: **iki anahtarın 4 kombinasyonu da AYNI
G-code'u üretiyor** — görünüm anahtarı programa ASLA dokunamaz.

**Geri alma:** kutuyu kaldır + `show_rapids` varsayılanını sil → eski (hep açık)
davranış. Uç kayması için rapid/marker bloklarındaki `_tip` dallarını çıkar.

---

## 2026-09-03 (h) — NOKTA op'una REFERANS MODLARI — v1.029

**Kullanıcı gözlemi:** "Nokta konumları mutlak sanırım, ama pasolar Bölge
Başlangıç/Bitiş Z kullanıyor. Nokta konumunu da öyle göreli yapabilir miyiz?"
Doğru tespit — asimetri gerçekti.

**Paso:** Z verirsin, X'i motor parçadan türetir
(`p2_x = center + radius(z) + r_tool + blank + clearance`, `path_generator.py`
`total_off` satırı) → paso parçayı TAKİP EDER.
**Nokta (eskiden):** iki sabit sayı, hiçbir şeyi takip etmez.

### `point_mode` — DÖRT mod (kullanıcı "üçü de olsun" dedi)

| Mod | Alanlar | Ne yapar |
|---|---|---|
| `absolute` (**VARSAYILAN**) | `point_x`, `point_z` | Eski davranış, birebir |
| `surface` | `point_z`, `point_standoff` | X mandrelden türetilir — pasonun AYNI yığını (`point_surface_x`) |
| `relative` | `point_dx`, `point_dz` | Önceki pasın FORMING sonundan ofset |
| `home` | `point_dx`, `point_dz` | Program Başlangıcından ofset |

`absolute` varsayılan + okunamayan değer de `absolute`'a düşer → yerleştirilmiş
her Nokta yerinde kalır. Test bunu kilitliyor (`test_absolute_mode_unchanged`:
anahtar hiç yokken / açıkça verilince / çöp değerle çıktı AYNI).

### ⚠ `side`'ın İKİ AYRI İŞİ VAR — bu bug'ı bir kez yedim

```
side       = RULO tarafı. surface geometrisi bunu ister (HER İKİ çağıranda da).
frame_flip = ÇERÇEVE dönüşüm katsayısı. Çağıranın çerçevesinde ZATEN duran bir
             çıpaya eklenen ofset, yalnızca çerçeve aynalıysa dönmeli
             → emitter'da ASLA. `frame_flip = 1.0 if center_x is None else side`
```

`resolve_tool_change_point` emitter'dan `side` argümanı OLMADAN çağrıldığı için
(varsayılan 1.0) bu ayrım orada kendiliğinden doğruydu. Burada emitter geometri
için gerçek `side`'ı vermek ZORUNDA, o yüzden ayrımı AÇIKÇA yazmak gerekti.
İkisini karıştırınca `relative`/`home` negatif taraflı makinede ofseti TERS
yönde uyguluyordu; `test_modes_agree_between_sim_and_gcode` yakaladı.

### ΔX işareti: HARFİ (retract'ın TERSİ)

`+20` her iki rulo tarafında da X'i ARTIRIR — `resolve_tool_change_point` ile
aynı kural. Geri çekilmede işaret YOK SAYILIR ([[project_retract_sign_rule]])
çünkü o "uzaklaş" demektir; Nokta ise nişan alınan bir KONUMDUR. İki kural
bilerek farklı; help'te (EN+TR) yan yana açıklandı.

### `relative` çıpası = önceki pasın FORMING sonu, `current_pt` DEĞİL

`current_pt` geri çekilmeyi içerir ve emitter'da karşılığı YOKTUR. Her iki site
de `toolpaths[-1][-1]` / `paths_to_use[idx-1][-1]` okur — AYNI dizi, ayrışamaz.
Tool-change `relative` modu da aynı gerekçeyle aynı çıpayı kullanıyor.
İlk op ise Nokta ve önceki pas yoksa → `absolute` alanlarına düşer.

### `surface` modu uyarısı

Mandrel profili dışına düşen `point_z` → `last_point_warnings`, amber durum notu
(`refresh_point_status`, MODAL YOK), log `[POINT]`. Sebep: profil dışında
`get_radius_fast` KIRPILMIŞ yarıçap döndürür, yani X kastedilen sayı olmaz.
Engellemez. Ayrıca editörde hesaplanan X alanın altında YAZILI
(`_point_surface_preview`) — türetilmiş bir sayıyı operatör göremezse
doğrulayamaz.

### Dosyalar

`path_generator.py` (`POINT_MODES`, `resolve_point_mode`, `point_surface_x`,
`resolve_point_target` yeniden yazıldı, iki çağrı yeri), `program_tab.py`
(mod dropdown + moda göre alan, `_point_surface_preview`), `main_window.py`
(`refresh_point_status`), `pass_compare.py`, `i18n.py` (17 anahtar × EN/TR/ES),
`help_window.py` (EN+TR), `version.py`, `changelog.py`.

### Test

`_test_point_op.py` 15 → **22**, `_test_point_op_gui.py` 6 → **8**.

**Geri alma:** `point_mode` dropdown'ını editörden kaldır — motor okunamayan/
eksik modu `absolute` sayar, eski davranışa döner.

---

## 2026-09-03 (g) — PAS GERİ ÇEKİLMESİNE EKSEN SIRASI — v1.028

`PROPOSAL_point_op_and_axis_order.md` §4 — Nokta op'unun ikinci yarısı.

**Yeni op alanı `retract_motion`:** `synchronized` (VARSAYILAN) / `x_first` /
`z_first`. Geri çekilmesi olan HER tipte var (roughing, finishing, cutting,
bending — Nokta'da YOK, orada geri çekilme kavramı yok).

### Regresyon kilidi

Varsayılan `synchronized` TEK segment üretir → eski tek çapraz `G0` BİREBİR aynı.
`_test_retract_motion.test_default_is_byte_identical` bunu iki rulo tarafında da,
hem alan hiç yokken hem de diskte OKUNAMAYAN bir değer varken doğrular.

### Tek doğruluk kaynağı: `retract_segments(end_pt, dx, dz, motion)`

BEŞ çağrı yeri bunu kullanır — `generate_gcode`'da 2 (ileri pas, geri pas),
`calculate_paths`'te 3 (ileri pas, geri pas, kesme/kıvırma). Ayrışırlarsa 3B
görünüm makinenin sürmediği bir yolu gösterir (retract İŞARETİ ile aylarca olan
hatanın aynı sınıfı — `_test_retract_sign.py`).

`dx` fonksiyona gelmeden ÖNCE yönünü almış olmalı (`retract_x_offset_real`
emitter'da, `abs()` kanonik sim çerçevesinde). Bu fonksiyon sadece ŞEKLE karar
verir, yöne asla. Sıfır uzunluklu bacak DÜŞÜRÜLÜR → `retract_z=0` iken mod ne
derse desin ikinci satır yazılmaz.

### `z_first` = parçayı çizme riski (UYARI, ENGEL DEĞİL)

Geri çekilme rulo daha İŞ PARÇASININ ÜZERİNDEYKEN başlar. Önce Z, tüm Z ofseti
boyunca yüzeyi sürterek gider, SONRA kalkar. `x_first` önce kaldırır.

> **Takım değişimi bloğu önce Z gider ve SORUN DEĞİLDİR** — oraya gelindiğinde pas
> geri çekilmesi ruloyu zaten kaldırmıştır. Aynı sıra, tamamen farklı başlangıç
> koşulu. Bu yüzden uyarı orada değil BURADA.

Uyarı İKİ yerde (kullanıcı kararı: uyar, engelleme):
- **Düzenleme anı:** `_add_retract_motion_field` dropdown'ın ALTINA amber satır
  basar (`lbl_retract_zfirst_warn`). `_on_rm` `on_op_select`'i çağırır → seçer
  seçmez görünür, tekrar tıklamaya gerek yok.
- **Hesap sonrası:** `last_retract_motion_warnings` → `main_window.
  refresh_retract_motion_status()`. **SAKİN durum notu, MODAL YOK** — clamp/
  tool-change'den bilerek farklı: onlar istenmeyen bir geometrik sürprizi anlatır,
  bu ise operatörün BİLEREK seçtiği bir ayarı. Her hesapta modal dırdır olurdu.
  Asıl işi: ayarı açılan bir .ssp'den DEVRALMIŞ ve dropdown'a hiç bakmamış
  operatöre ulaşmak. Log `[RETRACT]`.

### Emitter: her bacakta İKİ eksen kelimesi

`G0 X.. Z..` — hareket etmeyen eksen de yazılır. Reçete satırı zaten mutlak X ve
Z taşır (CAM_INTERFACE_SPEC §4), yani bedava; karşılığında .nc'yi doğru okumak
için modal duruma bağımlı olmaktan çıkıyoruz. `synchronized`'da çıktı zaten
eskisiyle aynı.

### ⚠ SATIR MALİYETİ

Bölünmüş geri çekilme geri-çekilme satırlarını İKİYE KATLAR. 250 paslık program:
250 → 500 satır, **1000 satır sert PLC tavanına** karşı
([[project_scl_loadmem_format]]). Help'te (EN+TR) ve changelog'da yazılı; SCL
kapasite önizlemesi zaten gerçek satır sayısını gösteriyor.

### Ortak söz dağarcığı (Nokta ile paylaşılıyor)

`POINT_MOTION_MODES` → `AXIS_MOTION_MODES`, `point_motion_waypoints` →
`motion_waypoints`, ortak `_norm_motion`. UI'da aynı `opt_point_*` etiketleri
kullanılıyor → operatör kelimeleri BİR KEZ öğreniyor, iki özellik aynı şekli
farklı anlatamıyor.

### Dosyalar

`path_generator.py`, `ui/tabs/program_tab.py` (`_add_retract_motion_field`, iki
editör dalından çağrılır), `ui/main_window.py`, `pass_compare.py`, `i18n.py`
(4 anahtar × EN/TR/ES), `help_window.py` (EN+TR), `version.py`, `changelog.py`.

### Test

`_test_retract_motion.py` (10) + `_test_retract_motion_gui.py` (4).

**Geri alma:** `_add_retract_motion_field` çağrılarını kaldır — alan UI'dan
kaybolur, motor varsayılan `synchronized` ile eski davranışa döner.

---

## 2026-09-03 (f) — YENİ OPERASYON TİPİ: "Nokta" (Point) — v1.027

**Kullanıcı isteği:** "Bazen operatör iki eksende senkron hareket istemiyor, önce X
sonra Z. Ayrıca her hareket sadece paslarla oluyor; bazen ekseni TEK bir noktaya
götürmek istiyorsun. Yeni bir operasyon tipi ekleyebilir miyiz?"

**Kapsam:** SADECE Point operasyonu. Pas geri-çekilmesine eksen sırası eklenmedi
(`PROPOSAL_point_op_and_axis_order.md` §4 — onaylandı ama YAPILMADI).

### Temel tasarım kararı: Point SIFIR takım yolu üretir

`calculate_paths` ve `generate_gcode` `paths_to_use` üzerinde ORTAK bir indeksle
yürür. Bir tarafta bir şey ekleyip diğerinde eklemeyen op, sonraki TÜM pasları
yanlış operasyona kaydırır — `emit_count` guard'ı tam bu yüzden var (kesme/kıvırma
bir kez bunu yapmıştı). Point her İKİ tarafta da aynı şekilde atlanır → indeks
kayamaz.

**Bunun zinciri (hepsi güncellendi):** `pass_colors.path_categories`,
`pass_table.compute_pass_rows` + `_op_start_pass_idx`, `pass_compare._NO_PASS_TYPES`,
`program_tab._op_logical_count` (0 döner). Biri unutulursa liste ile resim çelişir.

### Alanlar

| Anahtar | Anlam |
|---|---|
| `point_x`, `point_z` | Hedef. **MAKİNE/DRO X'i** — kesme/kıvırma `plunge_*` ile aynı konvansiyon, parça yarıçapı DEĞİL |
| `point_motion` | `synchronized` (varsayılan) / `x_first` / `z_first` |
| `point_rapid` | Varsayılan `True` (G0). Kapalıysa op'un kendi Feed'i ile G1 |
| takım değişimi | Paylaşılan `_add_tool_change_fields` — Point'e farklı `tool_id` vermek "takımı BURADA değiştir" demektir |

**Geri çekilme alanı YOK, bilerek** (kullanıcı kararı): geri çekilme hareketten
SONRA çalışır, yani operasyonun ulaşmak için var olduğu konumu hemen bozardı.

### Kanonik/makine X tuzağı

`resolve_point_target(op, center_x=, side=)` — `resolve_tool_change_point` ile
BİREBİR aynı numara: sim kanonik +X'te kurar ve sonda aynalar, emitter zaten
gerçek çerçevededir. Yanlış yapılsaydı pozitif taraflı makinede TAMAMEN sessiz,
negatif taraflıda `2*(x-center)` kadar yanlış olurdu. Test bunu iki tarafta da
kilitliyor.

### Yan düzeltme (Point'in ortaya çıkardığı)

`generate_gcode` başındaki `if not self.last_calculated_paths: return ""` artık
Point op'larını da sayıyor. Eskiden "hesaplanmış yol yok" = "söyleyecek bir şey
yok" demekti; Point bu eşitliği bozdu — sadece Point'lerden oluşan bir program
(jog/kurulum rutini) SESSİZCE boş dosya üretirdi.

### Dosyalar

`path_generator.py` (4 saf yardımcı + sim dalı + emitter dalı + marker aynalama),
`pass_colors.py`, `pass_table.py`, `pass_compare.py`, `view_customizer.py`,
`machine_adapter.py`, `program_tab.py` (evren/etiket/bölüm/editör/fabrika/menü +
`_NO_PASS_OP_TYPES` ile 6 guard), `main.py` (`update_point_markers` — gri üçgen),
`i18n.py` (15 anahtar × EN/TR/ES), `help_window.py` (EN + TR).

### Test

`_test_point_op.py` (15) + `_test_point_op_gui.py` (6). En önemlisi:
**Point'siz program byte-aynı** (regresyon kilidi) ve **çevresindeki pasların
kesme hareketleri değişmiyor**.

`_test_program_tab_toolbar.py`'daki sabit "9 menü girdisi" beklentisi adapter'dan
TÜRETİLİR hale getirildi — 5. op tipi eklendiği için kırılmıştı, araç çubuğunda
bir regresyon yoktu. (O test HEAD'de zaten `btn_batch` yüzünden kırık.)

**Geri alma:** `machine_adapter.get_available_op_types()`'tan `"point"` çıkar —
tip UI'dan kaybolur, mevcut programlar etkilenmez.

---

## 2026-09-03 (e) — SÜRÜM 1.026

`version.py` 1.025 → **1.026**, `changelog.py` operatör girdisi eklendi.

Bu sürümün kapsadığı iş (hepsi bugünkü a–d girdileri + `1351c34` commit'i):

| Ne | Nerede | Görünürlük |
|---|---|---|
| Tahmini sac kenarı halkaları (3B) | commit `1351c34` | GÖRSEL — tek bir koordinat değişmez |
| follow-blank eğik strok uzunluğu | 2026-09-03 (c) | MOTOR — çarpan 1.0 artık gerçekten sac kenarı |
| Önerici sacı ~%20 büyüdü | 2026-09-03 (d) | **SAYI DEĞİŞTİ** — aşağıdaki uyarıya bak |
| Flanşı tükenmiş pas halka çizmiyor | 2026-09-03 (d) | GÖRSEL |

**⚠ Sürümü yükseltirken bilinmesi gereken:** Öner ✨ artık ~%20 daha büyük sac
öneriyor ve β oranı büyüdüğü için spinnability uyarısı DAHA SIK çıkacak. Bu
regresyon değil, düzeltmenin beklenen sonucu. Mevcut programlar etkilenmez —
`params["blank_radius"]` .ssp'de saklı, önerici sadece yeni bir sayı teklif eder.

**Bu sürümde OLMAYAN (sadece doküman):** `PROPOSAL_point_op_and_axis_order.md`
("Point" operasyonu + eksen sırası) yazıldı, HİÇBİR kod değişmedi. Onay bekliyor.

**Geri alma:** `version.py`'de `APP_VERSION = "1.025"`, `changelog.py`'den
`"1.026"` bloğunu sil. Motor düzeltmeleri için (c) ve (d) girdilerine bak.

---

## 2026-09-03 (d) — ÖNERİCİ sacı ~%20 KÜÇÜK öneriyordu (iki alan modeli birbirini tutmuyordu)

**Kullanıcı raporu:** "öneri düğmesini denedim, operasyonlar doğru görünmüyor; tahmini
sac halkaları da bu operasyonlarda tuhaf ama kendi programımda normaldi."

**Kök neden:** `process_planner.py` içindeki İKİ fonksiyon da "sabit kalınlık alan
eşitliği" iddiasında ama KAPALI DİSK olarak farklı uçları alıyordu:

| Fonksiyon | Kullandığı disk | Varsayılan koni sonucu |
|---|---|---|
| `analyze_profile` (öneri sacı) | `r_min` = profildeki EN KÜÇÜK yarıçap (10) | **89.03** |
| `estimate_flange_reach` (halkalar + follow-blank) | tabandaki (min-Z) yarıçap (60) | **106.89** |

Kullanıcı doğruladı (2026-09-03): **kapalı dip program SIFIRINDA**, yani min-Z'de.
Dolayısıyla `estimate_flange_reach` DOĞRU, `analyze_profile` YANLIŞTI.

**Sonucu:** önerilen sac yarıçapta ~%17, alanda ~%30 küçüktü. Flanş modeli o sacın
mandrelin YARISINDA tükendiğini söylüyordu:

| sac R | z=0.5 | 25 | 50 | 75 | 99.5 |
|---|---|---|---|---|---|
| 89.03 (önerilen) | 28.74 | 12.42 | **0.00** | 0.00 | 0.00 |
| 106.89 (doğru) | 46.69 | 36.71 | 26.32 | 15.36 | 1.06 |

Bu yüzden önerilen operasyonlarda halkalar kayboluyor / mandrele yapışıyordu. Kullanıcının
kendi programında sac çapı ELLE girildiği için sorun görünmüyordu.

**Düzeltme:** `analyze_profile` artık tabandaki yarıçapı kullanıyor (`z` artan sıraya
getirilerek). Doğru sac TAM TEPEDE tükenir — testi bunu doğruluyor.

**⚠ Önerilen sac çapı ~%20 BÜYÜDÜ.** β = D_sac / D_mandrel oranı da büyüyor, yani
spinnability uyarısı artık daha sık çıkabilir — bu DOĞRU davranış, sac gerçekten o kadar
büyük. Eski (küçük) sacla üretilmiş programlar etkilenmez; `params["blank_radius"]`
programda saklı, öneri sadece yeni bir sayı teklif eder.

**Test kilidi:** `_test_flange_reach.py` artık iki modelin AYNI sacı vermesini ve önerilen
sacın yarı yolda değil TEPEDE tükenmesini zorunlu kılıyor. Bir daha ayrışamazlar.

**Ayrıca (görsel):** flanşı tükenmiş pas artık halka ÇİZMİYOR. Eskiden mandrel yüzeyine
oturan bir halka çiziliyordu — "sac kenarı burada" diye okunuyordu, oysa serbest sac YOK.
Eşik: kaydedicide `_fr_e > 0.5`.

**ÖNERİCİDE HÂLÂ AÇIK (bu oturumda DEĞİŞTİRİLMEDİ):**
- 100 mm duvar için sadece 3 kaba paso; pas ankrajları 50 mm atlıyor (0.5 → 50.25 → 100).
- Son paso mandrel burnunda (`end_z = z_max`), şekillendirilecek malzeme yok.
- `reach_follow_blank` açılmıyor → reach sabit |p3| ≈ 44.7 mm, kalan saca bakmıyor.
- Paso sayısı bükülme açısından geliyor (63°/25° = 3), sonra o 3 paso TÜM yüksekliğe
  yayılıyor — bunlar iki ayrı şey.

---

## 2026-09-03 (c) — MOTOR DÜZELTMESİ: follow-blank artık gerçekten sac kenarına ulaşıyor

**Kullanıcı raporu:** "sac çarpanını 1 yaptım; ilk paslar halkaları azıcık geçiyor ama
son paslar halkalara ULAŞAMIYOR."

**İki ayrı sebep vardı:**

1. **İlk pasların azıcık taşması NORMAL.** 3B'de görünen çizgi makara MERKEZİ, halka ise
   sac KENARI. Aradaki fark sabit: `r_tool + sac kalınlığı + clearance`. Hata değil.

2. **Son pasların kısa kalması GERÇEK HATA.** `estimate_flange_reach` sacın YANA ne kadar
   taştığını verir (düz disk varsayımı), ama strok yana değil ÇIKIŞ YÖNÜNDE gider ve aynı
   malzeme eğik dururken DAHA UZUNDUR. Eksik uzunluk hiç eklenmiyordu:

   | çıkış açısı | verilen | gereken | eksik |
   |---|---|---|---|
   | 0° | 61.25 | 61.25 | %0.0 |
   | 40° | 61.25 | 64.82 | %5.8 |
   | 60° | 61.25 | 69.98 | %14.2 |
   | 90° | 61.25 | 86.37 | %41.0 |

**Düzeltme:** `_follow_reach` artık `process_planner.flange_slant_length()` üzerinden
geçiyor — halkaların kullandığı AYNI koni matematiği. `Sac çarpanı = 1.0` nihayet
"sacın ucuna değ" anlamına geliyor.

**⚠ DAVRANIŞ DEĞİŞİKLİĞİ — sadece follow-blank AÇIK operasyonlarda.** Düz çıkışlı paslar
bit-bit aynı kalır (test ediyor). Eğik paslar UZAR. Meksika operatörünün 1.2/1.5 çarpanları
tam olarak bu eksiği elle kapatıyordu; o programlarda çarpan 1.0'a geri çekilmeli.
**Kaçış kapağı:** operasyona `reach_blank_flat_legacy: true` → eski kısa strok. (UI yok,
kasıtlı: makinede kanıtlanmış bir programı dondurmak için acil valf.)

**AYNA DA GÜNCELLENDİ.** `ui/dialogs/pass_table.py` motoru birebir yansıtır; sadece motoru
düzeltmek tabloyu makineden ayırıyordu (`_test_recipe_explain` bunu anında yakaladı:
tablo 28.34, motor 28.93). İkisinde de çıkış yönü artık reach'ten ÖNCE çözülüyor.

**Yan fayda — tekrar eden kod silindi:** θ_A/θ_B hem motorda hem aynada iki kez
hesaplanıyordu; artık tek yerde, follow-blank bloğunun üstünde.

**HÂLÂ AÇIK (bu düzeltmenin parçası DEĞİL):** follow-blank flanşı hâlâ `target_z`'de
ölçüyor, `contact_z` olmalı — [[project_follow_blank_wrong_height]]. Motor ve ayna bu
konuda birbiriyle TUTARLI, o yüzden sürüklenme yok; ama Extend kullanan programlarda
tahmin hâlâ donuyor. Halkalar `contact_z` kullandığı için orada hâlâ ayrışıklar.

**Doğrulama:** TÜM `_test_*.py` dosyaları HEAD ile karşılaştırıldı (ekransız,
`pv.OFF_SCREEN=True` ile — bu olmadan 127 ile çöküyorlar). Tek fark:
`_test_reach_follow.py` HEAD'de 3 HATA ile düşüyordu (2026-07-22'de eklenen
`reach_follow_min` tabanını modellemiyordu), şimdi 17/17 geçiyor. Diğer 11 düşen dosya
HEAD'de de düşüyor, bu çalışmayla ilgisiz. Uygulama içinde HENÜZ GÖRSEL DOĞRULANMADI.

---

## 2026-09-03 (b) — Tahmini sac kenarı artık DÜZ yatmıyor: P2→P3 çıkış yönünü izliyor

**Kullanıcı geri bildirimi:** "halkalar temas noktasına göre çizilmiş görünüyor ama
gerçekte sac P2 ile P3 arasındaki eğriyle de şekilleniyor." Doğru — ilk kaplama flanşı
temas noktasından DÜZ (yatay) uzanan bir daire varsayıyordu. Makara sacı P2→P3 çıkış
çizgisi boyunca sürüklüyor, bu yüzden flanş pas açısıyla birlikte YÜKSELİR.

**Yeni fonksiyon:** `process_planner.flange_edge_along_exit(r_contact, contact_z,
flange_reach, exit_dx, exit_dz) → (edge_radius, edge_z)`.
Aynı sabit-kalınlık alan eşitliği, düz halka yerine KONİK KUŞAK için çözüldü:
`exit_dx*L² + 2*r1*L − A/π = 0`. Düz çıkışta (`exit_dx = 1`) sonuç tam olarak eski
`fr` değeridir → mevcut (Extend kullanmayan, düz çıkışlı) programlarda görsel DEĞİŞMEZ.

**BOUND (önemli):** 90°'nin üstündeki pas açılarında çıkış vektörü İÇERİ bakar. Sınırsız
bırakılınca model flanşı parçanın üstüne katlıyordu — 128°'lik bir pasta 97 mm'lik flanş
r=15 mm'ye iniyordu, gerçek dışı. Artık YÖN dikeyde kırpılıyor (`dx = max(dx, 0)`);
uzunluk kırpılmadığı için malzeme korunumu bozulmuyor (test ediyor).

**YÖN NEREDEN GELİYOR — operatör kuralı (2026-09-03):** "pas DÜZ ÇİZGİ ise sac genelde
makara yolunu izler; pasta EĞRİ varsa sac kenarlarda bükülür — ki bu rijitlik için
zaten İSTENEN şeydir; pas 90°'ye yakınsa şekil de dikey olur."
Bu yüzden yön P2→P3 kirişinden değil, **üretilmiş yolun UÇ TEĞETİNDEN** okunuyor:
YENİ `path_generator.exit_end_direction(path_pts, span=5.0)`. Düz pasta teğet = kiriş
(fark yok), eğri çıkışta teğet daha dik → serbest kenar daha çok kıvrılıyor. Yolu okumak
auto-align dönmesini ve elle çizilen çıkış kuyruğunu da bedavaya kapsıyor.
Uç teğeti son noktadan 5 mm geri yürüyerek ölçülür (yan yana iki ayrıklaştırma
noktasından teğet okumamak için).

**BİLİNEN SINIR:** flanşın gerçek açısı bir GEÇMİŞ — onu önceki pasların büktüğü açı.
Model her pasa kendi çıkışını uyguluyor, bu yüzden hâlâ düz duran taze sacta ilk paslar
en az güvenilir olanlar.

Dokunulan yerler:
- `process_planner.py` — YENİ `flange_edge_along_exit` (saf fonksiyon, yan etkisiz)
- `path_generator.py` — YENİ `exit_end_direction` (modül düzeyi, saf); kaydedici ikiye
  bölündü: NE KADAR sac kaldığı `contact_z`'de (eskisi gibi), NEREYE baktığı ise pas
  üretildikten SONRA uç teğetinden. Kaydedici `(edge_z, edge_r)` yazıyor.
- `main.py`, `ui/dialogs/help_window.py` — açıklama metinleri
- `_test_blank_edge.py` — 8 → 21 test (alan korunumu, dikey kırpma, katlanma sınırı,
  düz-vs-eğri uç teğeti)

**Motor davranışı yine DEĞİŞMEDİ.** Kaydedici hâlâ YALNIZCA YAZAR; `last_blank_edge`
kaynak taraması testi geçiyor. `main.py` demeti hâlâ `(z, r)` — çizim tarafı değişmedi.

**Geri alma:** pas sonrası append bloğunu kaldır ve kaydediciyi eski tek satırına döndür:
`self.last_blank_edge.append((float(contact_z), float(r_contact + _edge_fr)))`
(`_edge_pending` ile `exit_end_direction` çağrısı da gider).

**Doğrulama:** `_test_blank_edge` 21/21, `_test_blank_edge_gui` 3/3,
`_test_flange_reach` / `_test_planner` / `_test_reach` / `_test_progressive_reach` /
`_test_planner_e2e` hepsi geçiyor. Uygulama içinde HENÜZ GÖRSEL OLARAK DOĞRULANMADI.

---

## 2026-09-03 — Tahmini sac kenarı 3B kaplaması (+ follow-blank yükseklik BUG'ı tespit edildi)

**BULGU (henüz DÜZELTİLMEDİ):** follow-blank flanş tahminini `target_z` (ankraj)
yüksekliğinde yapıyor; olması gereken `contact_z = target_z + p2_z_extend` (rulonun
gerçekten şekillendirdiği yer). `p2_z_extend = 0` iken ikisi AYNI → normal programlar
etkilenmez. Extend kullanan programlarda tahmin DONUYOR.

Saha kanıtı (`020926.ssp`, Meksika): ankraj 74 pasta sabit `target_z = 10`, Extend
5 → 136 rampalanıyor. Ölçüm ankrajda yapıldığı için **77 pasın 74'ü aynı 69.49 mm**
cevabını alıyor; doğru yükseklikte ölçülünce 69.49 → 0 arasında düzgün azalıyor.
Operatörün `reach_blank_factor`'ı elle 0.3–1.5 arasında oynatmasının bir kısmı bu.
İlgili satırlar: `path_generator.py:884`, `ui/dialogs/pass_table.py:202` ve `:330`.
Detay: hafıza notu `project_follow_blank_wrong_height`.

**BU OTURUMDA YAPILAN — sadece GÖRSEL katman, motor davranışı DEĞİŞMEDİ:**

| # | Ne | Dosya |
|---|----|-------|
| 1 | Pas başına tahmini sac kenarı KAYDEDİCİ (yalnızca yazar, motor OKUMAZ) | `path_generator.py` `last_blank_edge` |
| 2 | 3B halka kaplaması — TÜM paslar birden | `main.py` `update_blank_edge()` |
| 3 | Aç/kapat kutusu + araç ipucu | `ui/tabs/process_tab.py` `_be_var` |
| 4 | i18n `cb_show_blank_edge` (EN/TR/ES) | `i18n.py` |
| 5 | Yardım penceresi "Tahmini Sac Kenarı" bölümü | `ui/dialogs/help_window.py` |
| 6 | Testler: 8 birim + 3 GUI | `_test_blank_edge.py`, `_test_blank_edge_gui.py` |

Kaydedici `contact_z`'de ölçer (DOĞRU yükseklik) → **kaplama doğruyu, motor hâlâ
donmuş değeri kullanıyor.** Bilerek: kullanıcı motor düzeltmesini onaylamadan önce
farkı GÖRMEK istedi. Motor düzeltilince ikisi örtüşecek.

`show_blank_edge` varsayılan **True**. Bükülmüş Sac Kaplamasından AYRI katman
(`update_deformed_blank` HİÇ değişmedi — kullanıcı isteği). Halkalar tüm pasları
gösterdiği için pas değiştirince yeniden çizilmez; sadece yol yeniden hesaplanınca.

**TAHMİNDİR:** `estimate_flange_reach` sabit kalınlık + düz flanş varsayar. İncelme
ve kenarın geri kıvrılması YOK → kenarın geri çekilme BİÇİMİ doğru, kesin yarıçap
değil. Sac çapı tanımsızsa hiçbir şey çizilmez.

**Geri alma:** `process_tab.py`'deki kutuyu kaldır + `main.py:1366`'daki
`update_blank_edge` çağrısını sil. Kaydedici zararsız (kimse okumaz).

**MAKİNEDE DOĞRULANMADI. GUI'DE DE ELLE AÇILMADI** — kaplama fonksiyonu ekransız
(off-screen) plotter ile doğrulandı (halkalar doğru merkez/yarıçapta, aç/kapat ve
veri yokluğu çalışıyor); tam `calculate_paths` ekransız koşuda ÇÖKÜYOR ama bu
DEĞİŞİKLİKTEN ÖNCE DE çöküyordu (kaydedici kapatılıp doğrulandı).
Test durumu: eklenen 11 test geçiyor; `_test_pass_edits` düşüyor ama HEAD'de de
düşüyor (stash ile doğrulandı) — bkz. `project_known_failing_tests`.

---

## v1.025 — 2026-09-02 sürümü

`version.py` **1.024 → 1.025**, `changelog.py`'ye operatöre dönük 4 madde eklendi.
Bu sürümdeki işler:

| # | Ne | Blok |
|---|----|------|
| 1 | #104 — iki pası yan yana karşılaştır (+ tablodan düzenle) | 2026-09-02 |
| 2 | #105 — kopya adları NUMARALANIYOR, "(kopya)" yığılmıyor | 2026-09-02b |

Oturum sonu test durumu: **72/78 dosya temiz** — kalan 6'sı HEAD'de zaten kırık
(bkz. `project_known_failing_tests`). `_test_gcode_not_plc.py` toplu koşuda bir kez
düştü, tek tek üç kez geçti → flaky, bu işle ilgisiz.

**MAKİNEDE DOĞRULANMADI.** Özellik salt-ek: motor, `compute_pass_rows` ve op şeması
değişmedi, dolayısıyla üretilen takım yolu/reçete bit-aynı.

---

## 2026-09-02b — #105 KOPYA ADLARI NUMARALANIYOR

**Kullanıcı bulgusu:** *"because copying so many operations, their name has so many
copy on it"* — kopyanın kopyası `Rough (kopya) (kopya) (kopya)` oluyordu. Tek bir
ayarlanmış operasyondan program kurmanın normal yolu tam olarak bu, yani birkaç
çoğaltmada ad okunmaz hâle geliyordu.

**Artık:** `Rough` → `Rough 2` → `Rough 3`. Adı zaten sayıyla biten op SAYIYI
SÜRDÜRÜR (`Rough 1` → `Rough 2`, asla `Rough 1 2`). Sayı KULLANILMAYAN ilk boşluğu
alır (`Rough`, `Rough 2`, `Rough 3`, `Rough 5` varken → `Rough 4`). Karşılaştırma
büyük/küçük harf ve boşluk duyarsız.

| Ne | Dosya | Fonksiyon |
|----|-------|-----------|
| Ad üretici (SAF) | `ui/tabs/program_tab.py` | `next_copy_name(name, existing)`, `strip_copy_suffixes()`, `_NAME_TAIL_NUM` |
| Çağrı yeri | `ui/tabs/program_tab.py` | `copy_ops()` — `used` seti döngü İÇİNDE büyür |
| Test | `_test_copy_naming.py` | 30 kontrol (saf + gerçek widget) |

**ESKİ ADLAR TEMİZLENİR ama YALNIZ YENİ KOPYADA:** `Rough (kopya) (kopya)`
kopyalanınca yeni ad `Rough 2` olur — marker üstüne SAYI eklenmez. Diskteki mevcut
op adlarına DOKUNULMAZ (veri yeniden yazımı olmaz); eski adlar kopyalanana kadar
oldukları gibi kalır. Toplu bir ad temizliği İSTENMEDİ, yapılmadı.

**`used` seti neden döngü içinde büyüyor:** üç op'u birden kopyalarken üçü de
`Rough 2` olurdu. Şimdi `Rough 2`, `Rough 3`, `Rough 4`.

**`lbl_copy_suffix` i18n anahtarı SİLİNMEDİ:** artık YAZILMIYOR ama eski dosyalardaki
markerı ayıklamak için ÜÇ dilde de OKUNUYOR (EN'de yapılmış ad TR oturumda da
temizlenebilsin). `_copy_suffix_variants()` üçünü birden alır.

**GERİ ALMA:** `copy_ops` içindeki üç satırı
`cl["name"] = f"{cl['name']} ({t('lbl_copy_suffix')})"` ile değiştirmek yeter.

---

## 2026-09-02 — #104 PASLARI KARŞILAŞTIR (Compare ⇄)

**Kullanıcı isteği:** *"bazen bazı pasların neden diğerlerinden farklı davrandığını
anlamak zor"* — herhangi İKİ pası yan yana koyup parametrelerini tablo hâlinde
karşılaştırmak, farkları vurgulamak. Paslar **farklı operasyonlardan** seçilebilmeli,
**ileri pas ile ters pas** da karşılaştırılabilmeli.

**Yeni dosyalar:**
- `pass_compare.py` — SAF model (Tk yok): pas listeleme, iki tarafın satırlarını
  üretme, düzenlemenin nereye yazılacağını çözme, uygulama, metin raporu.
- `ui/dialogs/pass_compare_dialog.py` — pencere (iki seçici + tablo + düzenleme).

**Giriş noktaları:** Program sekmesi araç çubuğu **Karşılaştır ⇄** ve operasyon
sağ-tık menüsü. Araç çubuğu düğmesi seçime BAĞLI DEĞİL (iki pas pencerenin kendi
seçicilerinden gelir); sağ-tıkta seçili op A tarafını tohumlar.

**SEÇİM İKİ ADIMLI (kullanıcı düzeltmesi 2026-09-02):** ilk sürümde TEK açılır
kutuda programdaki BÜTÜN paslar listeleniyordu — üç operasyonla okunur, yirmiyle
kullanılamaz (*"selecting a pass in a drop box where all the passes in the program
are visible can be hard later"*). Artık her taraf için önce **OPERASYON**, sonra o
operasyonun **PASI**. Operasyon etiketi pas sayısını taşır ve ters/kapalı op'ları
işaretler. Operasyon değişince pas numarası SIĞDIĞI SÜRECE KORUNUR (op'lar arasında
gezip hepsinin 3. pasına bakmak yaygın hareket; her seferinde 1'e dönmek onu bozardı),
sığmıyorsa kırpılır. Tek paslı op'ta pas kutusu `disabled` — tıklanabilir ama hiçbir
şey yapmayan kutu olmuyor. Model: `list_operations()` + `pass_choices()`;
`list_passes()` (düz liste) korundu.

**Tablo İKİ bölüm** — cevap ikisinden birinde olabilir:
1. **GEÇERLİ (yalnız bu pas)** — `compute_pass_rows`'un çözdüğü değerler
   (P1_Z, Uzatma, P2_Z, Klerens, Açı, Reach, uç noktası, çıkış noktası ve kırılma
   sayısı, uyarılar). Her sayının yanında ÖNCELİK ZİNCİRİNDEKİ kaynağı yazar
   (`op` / `fan` / `follow` / `⭑pin` / `✎staged`) — iki pas aynı sayıyı FARKLI
   sebeplerle gösterebilir ve aranan şey çoğu zaman budur.
2. **OPERASYON (tüm pasları)** — `OP_PARAM_UNIVERSE`'ün iki tipin birleşimi.
   "Tuhaf" pasın sebebi genelde burada (`pass_shape`, `exit_bow`, feed…).

**DÜZENLEME (kullanıcı kararı):** tablo düzenlenebilir. GEÇERLİ satırı → her zaman
pas-başına pin. OPERASYON satırı → pinlenebilir beş alanda (`target_z`,
`p2_z_extend`, `clearance`, `pass_angle`, `reach`; yalnız kaba op) **HER SEFERİNDE
SORULUR**: "sadece bu pas" mı "tüm operasyon" mu. Diğer alanlarda tek cevap
operasyon-genelidir ve operasyon adı + pas sayısı gösterilerek ONAYLATILIR —
operatörün 3. ile 7. pası karşılaştırırken farkında olmadan 12 pası değiştirmesi
bu yüzden mümkün değil. Düzenlemeler beklemede (✎), canlı önizlenir, [Uygula]
hepsini TEK geri-al adımı yazar.

**İKİ AYRI BEKLEME SÖZLÜĞÜ — sebebi:** `staged_pins` {(op, pas): {...}} ve
`staged_ops` {op: {...}}. Tek sözlük olsaydı AYNI operasyonun iki pasını
karşılaştırırken iki taraf aynı op düzenlemesi üzerinde çakışırdı; ayrı tutunca
op-seviyesi bir bekleme İKİ tarafta da doğru şekilde önizleniyor.

**GÜRÜLTÜ AZALTMA (ajan kararı, sorulmadı):**
- Boş bir alan, motorun GERÇEKTE kullanacağı değerle `(varsayılan)` işaretiyle
  gösterilir ve aynı sayının elle yazılmış hâline EŞİT sayılır. Sayılar
  `OP_PARAM_DEFAULTS`'tan; mod/boolean'lar `pass_compare._IMPLIED_DEFAULTS`'tan.
  ⚠ `exit_bow_trim` ve `exit_mid_trim` varsayılanı **True** (path_generator.py:2341,
  :2455) — False sayılsaydı ikisi de kırpan iki op FARKLI raporlanırdı.
  `conformal_clearance_operation_specific` GLOBAL ayara düşer.
- Grup anahtarı KAPALI olan bağımlı alan `(kullanılmıyor)` işaretlenir ve fark
  sayılmaz (`GROUP_DEPS` tersi) — ikisinde de Kademeli kapalıyken yelpaze-bitiş
  açıları fark diye listelenmiyor.
- O op tipinin evreninde OLMAYAN parametre `—` gösterilir, o tipin varsayılanı
  DEĞİL (o değeri hiç kullanmayacak).

**GERİ ALMA:** özelliği tamamen kaldırmak için araç çubuğu düğmesi + sağ-tık
satırı + iki yeni dosya + `packaging_manifest` girdileri yeter; motorda,
`compute_pass_rows`'ta veya op şemasında HİÇBİR değişiklik yok.

**Test:** `_test_pass_compare.py` (45 kontrol), `_test_pass_compare_gui.py`
(gerçek widget). Oturum sonu tam tarama: **72/78 dosya temiz**; kalan 6 HEAD'de
zaten kırık (bkz. `project_known_failing_tests`). `_test_gcode_not_plc.py` toplu
koşuda bir kez düştü, tek tek üç kez GEÇTİ → flaky, bu işle ilgisiz.

---

## v1.024 — 2026-08-31 sürümü

`version.py` **1.023 → 1.024**, `changelog.py`'ye operatöre dönük 5 madde
eklendi. Bu sürümdeki işler (detaylar aşağıdaki bloklarda):

| # | Ne | Blok |
|---|----|------|
| 1 | CSS (G96) kapatıldı — Hız Modu sadece RPM | 2026-08-31c |
| 2 | Takım değişimi mili durdurmuyor; `M1` çöp satırı gitti | 2026-08-31d |
| 3 | Hız komutu `M6`'dan ÖNCE | 2026-08-31d |
| 4 | Aynı mil hızı tekrar komutlanmıyor (recipe1: 28 → 3 ON) | 2026-08-31e |
| 5 | Pas renkleri: ters pas ayrı renkte + operatör seçiyor + listede | 2026-08-31f |
| 6 | Sıfır mil hızı uyarısı (export) | 2026-08-31g |

Oturum sonu test durumu: **69 geçti, 6 kaldı** — altısı da HEAD'de zaten kırık
(bkz. `project_known_failing_tests`). Devir handover'ı:
`backup/HANDOVER_2026-08-31.md`.

**AÇIK KALAN** (handover §3): özel M-kodlarının CMD opcode'larıyla çakışması,
program sonundaki çift `SPINDLE_OFF`, `_encode_spindle_speed`'in yuvarlama
yerine kırpması (1595 → 1590) ve 100 RPM altını sessiz geçirmesi.

---

## 2026-08-31g — SIFIR mil hızı UYARISI (export'ta)

**Saha bulgusu:** `DB_RecipeProgram2.scl` başlığında **dört** operasyon
`RPM=0.0` taşıyordu (iki KESME, bir kaba, bir KIVIRMA). Reçetede karşılığı
`CMD=20 Param=0`. `CMD=20` hız HEDEFİNİ yazar ve `Param = rpm // 10` — yani
`Param=0` "hız verilmemiş" DEĞİL, **"0 devirde çalış"** demektir: mil durur ve o
operasyon boyunca durmuş kalır. Sıvama makinesinde kesme/kıvırma parça DÖNERKEN
yapılır; bu bozuk bir program.

Hiçbir yerde bunu söyleyen bir şey yoktu — kullanıcı bunu "kesme bir şekilde mili
kapatıyor" diye fark etmişti; gözlem DOĞRUYDU, mekanizma farklıydı.

**Karar (kullanıcı): UYARI, engel DEĞİL.** Operatöre hangi operasyonlar olduğu
söylenir, kararı o verir.

### Uygulama

- `path_generator.zero_spindle_ops(params)` — saf, salt-okunur. Aktif op'lardan
  devri **< 10** olanları döndürür.
  **Eşik neden 0 değil 10:** tam sayı bölmesi yüzünden 9 RPM de `Param=0` üretir;
  sadece sıfırı aramak aynı hatanın sinsi yarısını kaçırırdı. Test, eşiği
  dönüştürücünün `_encode_spindle_speed`'i ile çapraz doğruluyor.
- `main_window._confirm_zero_spindle()` — Evet/Hayır uyarısı, **dosya
  YAZILMADAN ÖNCE** (sonradan gelen uyarı sadece bir makbuzdur).
  Hem `.nc` hem `.scl` yolunda; `_confirm_waypoint_warnings` kalıbının aynısı.
  Raporlama hatası export'u ASLA engellemez (`except` → devam).
- i18n: `msg_zero_rpm_title/row/body` (EN/TR/ES).

### Sıfır NEREDEN geliyor — CAM'in kendi varsayılanlarından DEĞİL

Üçü de kontrol edildi: **hız kutusunu boşaltmak anahtarı SİLER** (global 200'e
düşer, 0 değil), yeni op **300 RPM** ile başlar, Öneri motoru **60**'a kırpar.
Yani 0 her zaman elle girilmiş ya da bir preset'le gelmiş bir değerdir — program
onu "kasıtlı" ile "unutulmuş" arasında ayıramaz, bu yüzden SORMASI gerekir.

### İlgili: 2026-08-31d'nin yan etkisi

Hız komutu artık `M6`'dan ÖNCE geldiği için (bkz. 2026-08-31d), sıfır hızlı bir
op'ta `CMD=20 Param=0` **takım değişiminden önce** görünür. Sıfırı o değişiklik
YARATMADI — sadece öne aldı ve görünür kıldı. Kullanıcı zaten böyle fark etti.

Test: `_test_zero_spindle_warning.py` (28 kontrol; §6 gerçek recipe2 senaryosunu
yeniden üretiyor).

---

## 2026-08-31f — Pas renkleri: TERS pas artık ayrı renkte + operatör seçebiliyor

**İstek (kullanıcı):** farklı operasyonlar farklı renkte olsun; örneğin ters pas
ileri paslardan farklı görünsün. Operatör rengi kendisi atayabilsin. Renkler
operasyon listesinde de görünsün.

**Karar:** SADECE KATEGORİ renkleri (op başına renk YOK) + listede **soluk satır
arka planı, siyah yazı**.

### Neden gerekliydi

Ters bir op hâlâ tip olarak "roughing"/"finishing" — ve `main.py` rengi tipe
bakarak seçiyordu, yani **ters pas ileri pasla BİREBİR aynı renkte çiziliyordu.**
3B görünümde en çok görülmesi gereken şey görünmüyordu. Ayrıca kesme ve kıvırma
varsayılan maviye düşüyordu: yardım dosyası "yeşil=kesme, mor=kıvırma" diyordu
ama kod öyle yapmıyordu — **yardım YALAN SÖYLÜYORDU**, artık doğru.

### `pass_colors.py` (yeni) — TEK doğruluk kaynağı

İki tüketici (3B görünüm + operasyon listesi) aynı fonksiyonları okur; ayrılırsa
liste ile resim aynı pas hakkında farklı şey söyler.

- `op_category(op)` — öncelik: **kesme/kıvırma → TERS → op tipi.** Ters, tipi
  EZER; özelliğin varlık sebebi bu.
- `path_categories(ops)` — toolpath başına kategori, `calculate_paths` sırasını
  aynalar (pasif op yok, kesme/kıvırma 1 yol, geri pas `op_builds_back_pass`
  kuralıyla). Bu mantık `main.py`'den BURAYA taşındı → artık test edilebilir.
- `resolve_palette(params)` — varsayılanlar + operatör seçimleri. Bozuk hex ve
  bilinmeyen kategori **sessizce düşer**: bu her yeniden çizimde koşuyor, bir
  yazım hatası 3B görünümü patlatmamalı.
- `tint(hex)` — beyaza doğru %82 karıştırma; satır arka planı için. Yazı SİYAH
  kalır (doygun yol renkleri yazının altında okunmuyor).
- `ACTIVE_COLOR` = macenta; kategori DEĞİL, seçim göstergesi, her zaman kazanır.

### Varsayılanlar

kaba `#1f6fd0` · bitirme `#e08000` · **ters `#7b52d3`** · geri `#00968f` ·
kesme `#2e9e4f` · kıvırma `#b03060` — hepsi birbirinden VE macentadan farklı
(test bunu doğruluyor).

### UI

- **Proses ▸ Pas Renkleri**: kategori başına bir kare düğme → renk seçici,
  + "Renkleri sıfırla". `tk.Button` kullanıldı, `ttk` DEĞİL: ttk arka planı
  temadan alır ve `bg=`'yi yok sayar → bütün kareler aynı görünürdü.
- Renk değişince `redraw_paths_cached()` — **yeniden HESAP YOK.**
- Operasyon listesi: `_op_color_tag()` satır arka planını boyar. **Pasif op
  boyanmaz** (3B'de karşılığı olan renkli bir pas yok; gri dürüst sinyal).

### `pass_colors` .ssp'den UYGULANMAZ

`save_project` tüm params'ı yazar. Süzülmeseydi eski bir program açmak ekranı o
günün renklerine boyardı — 2026-08-14 makine-ayarı olayının küçük kuzeni.
`op_view_show_advanced` ile aynı şekilde korunuyor (`load_project`).

### İKİNCİ ÇİZİM YOLU — saha hatası, aynı gün düzeltildi

İlk sürümde **`main.recolor_paths()` atlanmıştı.** O fonksiyon, operatör
listede gezerken aktörleri yerinde yeniden boyar (hesap yapmadan, anlık) ve
kategori kuralının + renk tablosunun KENDİ KOPYASINI taşıyordu — sabit
kodlanmış RGB, fallback mavi. Sonuç: Hesapla'dan sonra renkler doğru, ama
listede bir satıra tıklayınca ters paslar **tekrar maviye dönüyordu.**

`pass_colors.py`'nin varlık sebebi tam olarak buydu ve tüketicilerden biri
gözden kaçtı. `recolor_paths` artık `path_categories` + `resolve_palette`
okuyor; VTK float istediği için `rgb_floats()` eklendi ve `ACTIVE_COLOR`
`"magenta"` yerine `"#ff00ff"` oldu.

**Regresyon testi:** `_test_pass_colors.py` §7 GERÇEK `recolor_paths`'i sahte
VTK aktörleriyle sürüyor (tautolojik "aynı fonksiyonu kendisiyle karşılaştır"
testi DEĞİL): her kategori doğru renge boyanıyor mu, ters ≠ kaba, override
uygulanıyor mu, seçili pas macentaya geçip kategoriyi eziyor mu, fazla aktör
patlatmıyor mu.

### Garanti

Renk hiçbir şeyi etkilemez: aynı programın G-code'u paletli ve paletsiz
**BİT-AYNI** (`_test_pass_colors.py` §8 bunu doğruluyor).

Testler: `_test_pass_colors.py` (40 kontrol), `_test_pass_colors_gui.py`
(gerçek Tk, 15 kontrol). `packaging_manifest.CRITICAL_MODULES`'e eklendi.

---

## 2026-08-31e — Aynı mil hızını tekrar komutlamak YOK

**Hata:** her operasyon başında koşulsuz bir `S..M3` yayılıyordu — hız değişmese
bile. `CMD=20` hız HEDEFİNİ yazar (CAM_INTERFACE_SPEC §5), yani zaten 800 dönen
mile "800" demek PLC'de hiçbir şey yapmaz; ama **1000 satırlık bütçeden bir satır
yer.** Sahadaki ölçüm: `DB_RecipeProgram1.scl` 205 satırın **25'ini**,
`DB_RecipeProgram3.scl` ise **15'ini** böyle harcıyordu — üstelik recipe3
**999/1000** ile tavanın bir satır altında.

### Kural

`_last_spindle` = en son YAZILAN `(hız kodu, tam sayı devir)`. Aynı çiftse satır
yazılmaz.

- **Çift, sadece sayı değil:** CSS geri açılırsa `G96 S200` ile `G97 S200` farklı
  komutlardır.
- **Tam sayı, float değil:** `800.0` ve `800.4` ikisi de `S800` yazar; float
  karşılaştırmak hiçbir değişiklik olmadan iki satır üretirdi.

### İki muafiyet (güvenliğin tamamı bunlar)

1. **Takım değişimi HER ZAMAN yeniden komutlar**, sayı aynı olsa bile.
   `CMD=10`'un PLC'de mil durumunu bozup bozmadığı belgelenmemiş; sigortanın
   bedeli değişim başına bir satır (recipe1'in tamamında iki).
2. **Özel `M3`/`M5` komutu izlemeyi SIFIRLAR.** Özel komutlar serbest metin —
   operatör `M5` ya da `M3 S900` yazabilir. Bayat bir `_last_spindle` sonraki
   op'un GERÇEKTEN gereken komutu atlamasına yol açardı. Tüm özel komutlar artık
   `_emit_custom()` üzerinden geçiyor. `M30`/`M35`/`M53` eşleşmez (kelime sınırı).

### Sonuç (gerçek programlar, ölçüldü)

| Program | SPINDLE_ON önce | sonra | satır |
|---|---|---|---|
| `13.07.26.ssp` (14 op, tek takım) | 14 | **3** | 307 → 296 |
| `ProjectReviewForAgent.ssp` | 3 | 3 (hepsi gerçekti) | 291 → 287 |
| `DB_RecipeProgram1.scl` (tahmin) | 28 | **3** | 205 → 176 |

`13.07.26`'da kalan 3: başlangıç 600, op7'nin 1000'i, op8'in 600'e dönüşü —
yani GERÇEK olan her değişiklik korunuyor.

### Bilinen ve DEĞİŞMEYEN davranış

Operatörün kendi op'unun pasına koyduğu `M5`, o op'un başlığından SONRA ateşlenir
→ op mil durmuşken çalışır. Bu ÖNCEDEN DE BÖYLEYDİ (eskiden `M3` yazılıyor, aynı
`M5` onu hemen iptal ediyordu). Dedup bunu ne yaratır ne düzeltir; teste
yazıldı ki makinede keşfedilmesin.

### AÇIK RİSK — PLC'ye sorulmalı

Bu optimizasyon `CMD=20`'nin **saf setpoint yazımı** olmasına dayanıyor. PLC onu
aynı zamanda bir senkron noktası olarak kullanıyorsa (hıza ulaşana kadar bekleme,
sürücü yeniden yetkilendirme), tekrarları silmek op'lar arası zamanlamayı
değiştirir. Metal üzerinde çalıştırmadan önce PLC tarafına sorulmalı.

Test: `_test_spindle_dedup.py` (20 kontrol).

---

## 2026-08-31d — Takım değişimi mili ARTIK DURDURMUYOR (+ `M1` çöp satırı gitti)

**Karar (kullanıcı, 2026-08-31): "Takım değişirken mili durdurmak istemiyorum."**
Taret TAM OTOMATİK — kimse makineye elini sokmuyor.

**Ne vardı:** takım değişim bloğu `M5` + `M1` yayıyordu. İkisi de **ilk commit'ten**
(`0591568`, 2026-03-16) gelen genel torna kalıbıydı: "mili durdur, isteğe bağlı
duraklama, ucu değiştir". Sıvama makinesi o makine değil — parça mandrel üzerinde
dönen bir sactır; taret zaten geri çekilmiş rulo ile dönerken mili durdurmak
boşuna bir yavaşlama + hızlanma demek. Asıl güvenlik olan geri çekilme hareketi
(`G0`) DEĞİŞMEDİ.

**`M1` ayrıca ZARARLIYDI:** reçete protokolünde M1 diye bir komut yok, bu yüzden
`recipe_to_scl`'in genel geçiş yolu onu **`CMD = 1`** (yani LINEAR opcode'u) olarak
yazıyordu — `F=0`'lı sıfır uzunlukta bir besleme satırı. Sahadaki
`DB_RecipeProgram1.scl` dosyasında bunlardan **İKİ TANE** var (`Lines2[5]`,
`Lines2[15]`). Amaçlanan operatör duraklaması PLC'de HİÇ VAR OLMADI.

### Değişiklik

- `path_generator.py` takım değişim bloğundan `gcode.extend(["M5", "M1"])` SİLİNDİ.
  Altındaki blok `M6` + yeni op'un `S..M3`'ünü yaymaya devam ediyor → mil, taret
  dönerken ÖNCEKİ op'un hızını korur, rulo yerine oturunca yeni hıza geçer
  (kullanıcı tercihi: "mevcut hız devam etsin").
- `_test_tool_change_position.py:218` — `== "M5"` iddiası `M5`'i "hareket bloğu
  bitti" nişanı olarak kullanıyordu. Test edilen asıl değişmez "TEK birleşik
  diyagonal G0" olduğu için iddia doğrudan ona bağlandı (`G0 ile başlamamalı`).
  Test ZAYIFLATILMADI, doğru şeye demirlendi.

### Hız komutu artık takım değişiminden ÖNCE

`M6`'dan SONRA değil. Takım değişiminden sonra gelen şey işe dalış rapid'i ve
ardından ilk kesme — hız `M6`'dan sonra komutlanırsa mil HÂLÂ rampada iken
kesme başlayabilir. recipe1'in Op17'si tam bu durum: 800 → 500'e düşen bir
KESME pası, besleme 5 mm/dak. Hızı önce vermek, mile tüm taret dönüşü + yaklaşma
süresini kazandırır; taret de eski takımın hızıyla değil, yeni takımın istediği
hızla döner.

İlk operasyon istisna: takım değişim bloğu çalışmaz (mil zaten duruyor), bu
yüzden `S..M3` orada hâlâ `M6`'dan sonra gelir.

### Sahadaki etki (`DB_RecipeProgram1.scl`, 205 satır)

| | Önce | Sonra |
|---|---|---|
| `CMD=21` SPINDLE_OFF | 4 (2 takım değişimi + 2 program sonu) | **2** (sadece program sonu) |
| `CMD=1` `F=0` çöp satırı | 2 | **0** |
| Toplam satır | 205 | **201** |

Silinen tam satırlar: `Lines2[4]`, `Lines2[5]`, `Lines2[14]`, `Lines2[15]`.

### Geri alma

Tek satır: takım değişim bloğunun sonuna `gcode.extend(["M5"])` geri koy.
**Elle takım değiştirilen bir taretli makine çıkarsa bunu YAP** — bu değişikliğin
tek dayanağı taretin otomatik olması.

### DOKUNULMADI

- Gereksiz `SPINDLE_ON` tekrarları (recipe1'de 28'in 25'i aynı 800 RPM'i yeniden
  komutluyor) — ayrı iş, PLC tarafına `CMD=20`'nin saf setpoint yazımı mı yoksa
  senkron noktası mı olduğu sorulmadan yapılmamalı.
- Program sonundaki çift `SPINDLE_OFF`.
- Hız=0 olan op'ların `CMD=20 Param=0` yayması (`DB_RecipeProgram2.scl`'de 4 kez —
  bükme ve iki kesme op'u DURMUŞ mille çalışıyor). Bkz. `REPORT_spindle_commands.md`.

---

## 2026-08-31c — CSS (G96) KAPATILDI: mil hızı artık sadece RPM

**Hata:** PLC reçetesinde sabit yüzey hızı diye bir şey YOK — `CMD=20` sabit bir
devir hedefi taşır (`Param = RPM / 10`, CAM_INTERFACE_SPEC §5). `recipe_to_scl`
satırdaki sadece `S` kelimesini okur, `G96`/`G97`'ye HİÇ bakmaz. Sonuç: CSS
modundaki bir operasyonun **m/dak cinsinden yüzey hızı, devirmiş gibi** makineye
gidiyordu. `G96 S200 M3` → `Param=20` → **200 RPM**. Operatör 200 m/dak istemişti
ve ekranda bunu söyleyen hiçbir şey yoktu. `speed_mode` varsayılanı "CSS" olduğu
için bu VARSAYILAN yoldu; `spinning_output.nc` tam olarak bunu yapıyor.

**Karar (kullanıcı, 2026-08-31): "CSS'i şimdilik kapatalım, kullanmıyoruz."**

### Değişiklik

- **`path_generator.CSS_SPEED_MODE_ENABLED = False`** — TEK anahtar. `True`
  yapmak CSS'i olduğu gibi geri getirir; başka hiçbir yere dokunmak gerekmez.
- **`path_generator.resolve_speed_mode(op)`** — TEK DOĞRULUK KAYNAĞI. Artık
  `op["speed_mode"]`'u doğrudan okuyan kod KALMADI: emitter, simülasyon
  (`representative_feed_mm_min`), süre tahmini (`calculate_estimated_time`),
  canlı monitör, SCL başlığı ve editör kutusu hepsi bunu çağırıyor. Aksi hâlde
  anahtar bazı yerlerde uygulanır bazılarında uygulanmaz — dosya `G96` derken
  reçete sabit devir koşardı.
- **`speed_mode_choices()`** → Program sekmesindeki kutu artık sadece `["RPM"]`.
- **`_add_prop_combo(..., current=)`** (yeni, opsiyonel): kutuda gösterilecek
  değeri çağıran belirleyebiliyor. Şart, çünkü diskteki eski bir op hâlâ "CSS"
  taşıyor olabilir ve kutu ÇALIŞACAK modu göstermeli, bayat kelimeyi değil.

### Korunan davranışlar (kritik)

- **REÇETEDE HİÇBİR SAYI DEĞİŞMEDİ.** CSS=200 olan eski bir op, zaten 200 RPM
  koşuyordu; şimdi de 200 RPM koşuyor (`Param=20`). Değişen tek şey: arayüz,
  `.nc` (`G96`→`G97`) ve süre tahmini artık makinenin yaptığını söylüyor.
- Eski `.ssp` dosyalarına YAZILMIYOR — `speed_mode:"CSS"` diskte kalır, her
  okumada normalize edilir. Göç (migration) yok, geri dönüş kaybı yok.
- Diğer combobox'lar (`feed_mode`, `direction`, …) etkilenmedi — `current=`
  verilmediğinde `_add_prop_combo` eskisi gibi davranıyor.

### Bilinmesi gereken

- CSS'i gerçekten desteklemek isteniyorsa iş, anahtarı açmak DEĞİL: emitter'ın
  CSS'i temsilî bir devre çevirmesi gerekir (çap gerekir — `path_generator.py:100-111`
  ve `process_planner.py:327` aynı ilişkiyi zaten kuruyor). Anahtarı öylece
  açmak hatayı geri getirir.
- Test: `_test_speed_mode_css_off.py` (17 kontrol; gerçek Tk kutusu dâhil).
- Aynı incelemenin diğer bulguları (`M1` → `CMD=1` LINEAR, sessiz devir
  kırpması, çift `SPINDLE_OFF`) `REPORT_spindle_commands.md`'de — DOKUNULMADI.

---

## 2026-08-31b — Eski `exit_mid` kırılma noktası SİLİNEBİLİYOR (check-up #5)

**Hata:** Kırılması eski `exit_mid_rotation`'dan gelen bir operasyonda kırılma
düzenleyicisini aç, tüm satırları sil, Tamam'a bas → **kırılma geri geliyordu.**
İstediğin kadar tekrarla, hiçbir şey olmuyordu.

**Kök neden — iki yorum birbirinin tersini söylüyordu.** `exit_breaks.stored()`
"anahtar yok" ile "anahtar var ama liste boş" durumlarını ayırt edemiyor (ikisi de
`[]`). `get_breaks` de `own if own else legacy_break(op)` diyordu. Düzenleyici
tabloyu boşaltınca anahtarı SİLİYOR, geri dönüş bunu "bu pas hiç düzenlenmemiş"
sanıp eski kırılmayı geri veriyordu.

- `exit_breaks.get_breaks` docstring'i "boş liste geri dönüşü BASTIRIR" diyordu.
- `pass_table._apply` docstring'i tam tersini: "boş liste anahtarı SİLER, böylece
  pas eski kırılmaya geri döner".

İkisi de doğru olamazdı; kod ikincisini yapıyordu, kullanıcının beklediği
birincisiydi.

### Düzeltme

- **`exit_breaks.has_own_list(op, i)`** (yeni): pasın kendi `exit_breaks`
  anahtarı var mı — boş olsa bile. `get_breaks` artık geri dönüşe bunu soruyor.
  `stored()` imzası DEĞİŞMEDİ (çağıranları var).
- **Düzenleyici boş listeyi YAZIYOR** — ama sadece bastıracak bir şey varsa
  (`legacy_break(op)` doluysa). Eski kırılması olmayan bir op'u boşaltmak yine
  anahtarı siliyor → `.ssp`'de çöp kalmıyor (mevcut test bunu zaten koruyordu).
- `break_points_dialog._seeded_legacy` artık `stored()` doğruluk değeri yerine
  `has_own_list` kullanıyor — eskisi sadece tesadüfen doğru sonuç veriyordu.

### Korunan davranışlar

- **Hiç dokunulmamış eski program BİT-AYNI:** anahtar yok → eski kırılma. #102'nin
  "göç ettirmeden değiştir" sözü bozulmadı.
- Bir pası boşaltmak DİĞER pasları etkilemiyor; onlar eski kırılmayı almaya
  devam ediyor (op'taki `exit_mid_rotation` bilerek silinmiyor).
- **Geri alınabilir:** pasın `pass_edits` girdisini silmek eski kırılmayı geri
  getiriyor.
- `exit_mid_t`'ye DOKUNULMADI — #92 kıvrımı da onu okuyor.
- Elle düzenlenmiş dosyalar: `exit_breaks: null` = "kırılma yok" sayılıyor;
  `pass_edits`'te alakasız bir pin (`reach` vb.) kırılma listesi SAYILMIYOR.

**Test:** `_test_break_points_ui.py` yeni `[4]` bölümü — **35/35** (önceden 21).
Mevcut testlerin hiçbiri değişmedi; başsız ayna (`apply_to_op`) motorla senkron
tutuldu.

**Geri alma:** `get_breaks`'i `own if own else legacy_break(op)`'a döndür.

---

## 2026-08-31 — Reçete DB düzeni artık her export'ta SORMUYOR (Makine sekmesinden açılıyor)

**İstek (kullanıcı):** "SCL export'ta reçete database düzeni çıkıyor; bunu başka
bir yerden elle açalım, her seferinde otomatik açılmasın."

Pencere karşıdaki **PLC'nin data block'unu** tarif ediyor, programı değil — yani
cevabı her seferinde aynı. Buna rağmen her dışa aktarımda soruyordu.

### Ne değişti

- **Yeni giriş noktası:** `Makine ▸ PLC ▸ "Reçete DB düzeni…"` düğmesi. Yanında
  geçerli düzen yazıyor (`Düzen: 10 x 100 = 1000`).
- **Program GEREKTİRMEZ:** elle açıldığında `line_count=None` geçiliyor; makineyi
  kuran operatör daha hiçbir şey çizmemiş olabilir. Reçete yoksa pencere dizi
  bildirimlerini yine gösteriyor ama **END işaretinin yerini göstermiyor**
  (olmayan bir reçetedeki konum olurdu).
- **`scl_capacity` artık makine profilinde** (`MACHINE_PROFILE_KEYS`, varsayılan
  1000). Önceden her export'ta yeniden türetiliyordu — sormasının yarısı buydu.
  `scl_chunk_size` zaten oradaydı.
- **Export sadece kayıtlı düzen BU reçeteyi alamazsa** açıyor; pencerede neden
  açıldığı da yazıyor (`dlg_layout_why_small` / `dlg_layout_why_unset`).

### Sessizliğin tehlikeli tarafı — kapı bu yüzden var

`chunk_geometry` küçük kapasiteyi **otomatik büyütür**; büyütmek **dizi sayısını**
değiştirir; PLC yükleyicisinin tanımadığı dizi sayısı ya TIA'da derlenmez ya da
**reçetenin kuyruğunu sessizce düşürür**. Ölçüm: 1200 satır / kayıtlı 1000 →
kapasite 1200'e büyür, dizi sayısı **10 → 12**. Kullanıcı kararı (2026-08-31):
*"kayıtlı düzen yetmiyorsa sor, yoksa sorma."* Yanlış parça BOYUTU sorunsuz
derlenip reçeteyi karışık birleştirdiği için bu kapı korunuyor.

| Durum | Davranış |
|---|---|
| kayıtlı 1000, reçete 299 | sessiz |
| kayıtlı 1000, reçete tam 1000 | sessiz |
| kayıtlı 1000, reçete 1200 | **SORAR** (küçük) |
| hiç ayarlanmamış | **SORAR** (ayarsız) |
| oto-ayar kendi hedefini sabitliyor | sessiz |

### Dosyalar

- `machine_loader.py` — `scl_capacity` eklendi; `main.py` — varsayılan 1000.
- `ui/dialogs/scl_layout.py` — `line_count=None` modu + `reason` satırı.
- `ui/main_window.py` — `open_scl_layout()`, ortak `_remember_scl_layout()`
  (export ve Makine sekmesi AYNI yazma yolunu kullanıyor), export'ta `_why` kapısı.
- `ui/tabs/machine_tab.py` — PLC bölümüne düğme + canlı etiket
  (`refresh_scl_layout`, yerinde günceller; `refresh_ui` scroll'u kaybederdi).
- `i18n.py` — 8 yeni anahtar, EN/TR/ES üçü de.
- `ui/dialogs/help_window.py` — EN ve TR bölümleri güncellendi.

**Test:** yeni `_test_scl_layout_manual.py` — **37/37** (profil anahtarları,
sor/sorma kapısı tablosu, `line_count=0` geometrisi, i18n bütünlüğü, gerçek Tk ile
Makine sekmesinin kurulup düzeni yazması).

**Geri alma:** `export_scl_action`'daki `if _why:` koşulunu kaldır — pencere yine
her export'ta açılır.

---

## 2026-08-30b — SÜRÜM 1.023: CHECK-UP düzeltmeleri (boş op listesi, ters pas sayımı, export donması)

**Sürüm:** `version.py` 1.022 → **1.023**, `changelog.py`'ye 3 maddelik operatör
girdisi (silinen program artık gerçekten boş / ters op'ta pas numaraları düzeldi,
üretilen G-code'un HER ZAMAN doğru olduğu vurgusuyla / SCL export donması bitti).

> Dört madde de AYNI sürüme girdi: 1.023 henüz commit edilmedi, tek bir yayın.
> Ayrı bir 1.024 açmak aynı oturumun işini yapay olarak ikiye bölerdi.

Kullanıcı isteğiyle yapılan **salt-okunur sağlık taraması** iki sessiz hata
buldu; ikisi de aynı kalıptan: motorun sahibi olduğu bir kuralı motor DIŞINDA
bir yerde yeniden yazmak, sonra motorun değişmesi.

### 1. `operations: []` → motor bir kesme programı UYDURUYORDU

`path_generator.py` `_ensure_ops_dict` boş listeyi "eski dosya, göç ettir" diye
okuyordu. Değil: **operatör tüm operasyonları sildi** demek. Göç, bugünün
arayüzünde gösterilmeyen `num_sweeping_passes`'ten bir kaba operasyon kuruyordu.

**Ölçüm (düzeltme öncesi, gerçek reçete):** `operations = []` → **12 pas,
1036 satır hareket**. `del_op`'ta son-operasyon koruması yok → bir Delete tuşu
uzaklıkta.

- **Düzeltme:** anahtar YOKSA (eski dosya, headless çağıranlar) göç DEVAM ediyor;
  anahtar VARSA ve listeyse — boş olsa bile — aynen kullanılıyor. Liste olmayan
  bozuk değer yine göç eder.
- `test_path_generator.py::test_empty_operations_list` en az 2026-08-03'ten beri
  bunu yakalıyordu ve "bayat test" diye kayda geçmişti. **Bayat değildi**, hatanın
  ta kendisiydi. Artık geçiyor.

### 2. Ters pas + "geri pas" kutusu → arayüzün pas indeksi kayıyordu

v1.022'de ters pas geri pas üretmeyi bıraktı (#49 — zaten dönüş stroku). Altı yer
bunu hâlâ **sadece** `back_pass_enabled`'dan sayıyordu: 3D çizim, pas renkleri,
pas başına takım yarıçapı, aktif-pas eşlemesi ve PDF.

**Ölçüm:** motor **4** yol üretiyor, arayüz **6** sanıyor → ilk pastan sonraki her
girdi YANLIŞ pası gösteriyor (2. ters pas "geri pas" diye, finishing pasları
"roughing" diye).

- **G-code / SCL ETKİLENMEDİ** — emisyon `last_back_pass_meta` + `_path_op_map`
  üzerinden gider, ikisi de motor gerçeği. Hatanın fark edilmemesinin sebebi de bu.
- **Düzeltme:** `path_generator.py`'ye **TEK doğruluk kaynağı** iki fonksiyon:
  `op_builds_back_pass(op)` ve `op_toolpath_entries(op)`. Motorun kendi dalı da
  bunu çağırıyor, yani artık ayna değil paylaşılan kural.
- Güncellenen çağıranlar: `main.py` (`_rtool_for_pass`, `update_scene` op_types,
  `recolor_paths`, `pass_index_from_toolpath_index`), `export_manager.py` (PDF pas
  sayıları + yol renkleri), `ui/tabs/program_tab.py` (`_op_toolpath_stride`).
- **Yan fayda:** `_rtool_for_pass` kesme/kıvırma op'larında `count`'u da fazla
  sayıyordu (motor her zaman 1 yol üretir); `op_toolpath_entries` bunu da düzeltti.
- **Yan fayda 2:** ters op'ta pas navigatörü artık 5 pas için 10 girdi göstermiyor.

**Test:** yeni `_test_toolpath_layout.py` — **27/27**. Boş/eksik/bozuk operasyon
listesi, kural doğruluk tablosu, kuralın motorun ürettiğiyle birebir tutması ve
Program sekmesinin aynı sayıya inmesi.

**Geri alma:** `_ensure_ops_dict` eski koşuluna dönmek 1'i, `op_builds_back_pass`
içindeki `direction == "reverse"` satırını silmek 2'yi geri getirir.

### 3+4. SCL export'undaki donma: 4.88 s → 0.47 s (10.4×), SONUÇ AYNI

Aynı taramanın performans maddeleri. `auto_fit_plc_tolerance` **Tk ana iş
parçacığında**, iki modal pencere arasında, ilerleme çubuğu olmadan koşuyor —
yani her gereksiz hesap doğrudan donma demek.

**#4 — `_rdp_decimate` vektörleştirildi.** Programın en sıcak fonksiyonuydu: bir
uydurma değil, ölçüm — otomatik ayar başına **409.217** skaler `np.linalg.norm`
çağrısı, toplam sürenin **%87**'si. Segment başına tek bir numpy ifadesi oldu.

- **BİT-AYNI DEĞİL, ve bu ölçüldü.** Satır-bazlı `@` ve `norm(axis=1)`, nokta
  başına `np.dot`/`norm`'dan farklı sırada toplar → mesafeler son bitlerde ~1e-14
  mm oynar. Bu SADECE iki nokta "en uzak" için TAM eşitken görünür ve o zaman
  hangisinin kaldığı değişir. **294 gerçek yol/tolerans kombinasyonunda:**
  indeks listesi 9 kez (%3.1) farklı, **NOKTA SAYISI 0 kez farklı**, sadeleştirme
  hatası farkı **0.000e+00 mm**. Yani PLC satır bütçesi ve otomatik ayar bu farkı
  GÖREMEZ; sadece birbirinin yerine geçebilen bir noktanın kimliği değişir.
- Eski skaler sürüm `_rdp_decimate_scalar` olarak **modülde duruyor** — silinmedi,
  çünkü testin karşılaştırdığı referans o.
- Ölçüm: 3000 noktalı tek yol **225 ms → 20 ms (11.3×)**, çıktı aynı 118 nokta.

**#3 — otomatik ayar okumadığı cevaplara para ödemeyi bıraktı.**

- Klerens artık her sondada değil, **sadece sonuçta** ölçülüyor (21 → 3). Zaten
  docstring 2026-07-11'den beri "sonuçta bir kez" diyordu; kod uymuyordu, döngü
  `_cl`'i atıyordu.
- Bütçe TAM dolduğunda (`n_hi == target_lines`) arama duruyor — tanım gereği
  optimal, aranacak bir şey kalmıyor.
- **DENENDİ VE GERİ ALINDI:** "braket 1 µm'nin altına inince bırak" kısayolu.
  Yanlış çıktı — cevap 0.067 mm civarındayken 1 µm braket toleransın %1.5'i ve fit
  **115 yerine 109 satır** döndürdü. Bütçeyi doldurmak bu fonksiyonun tüm vaadi;
  kalan yarılamalar DURUYOR. (Testi bu yüzden önce kırmızı yandı.)

**Ölçüm (gerçek reçete, 15 pas / 5269 nokta, hedef 300 satır):**

| | önce | sonra |
|---|---|---|
| süre | **4.88 s** | **0.47 s** |
| `_rdp_decimate` tottime | 2.35 s | 0.13 s |
| `np.linalg.norm` çağrısı | 409.217 | 13.804 |
| klerens ölçümü | 21 | 3 |

**Sonuç birebir aynı:** tolerance `0.009757450103759766`, lines `299`,
min_clearance `1.4830381876342358` — düzeltme öncesiyle aynı sayılar.

**Test:** yeni `_test_decimation.py` — **56/56**. RDP'yi skaler sürüme karşı
(nokta sayısı + sadeleştirme hatası + eşitlik durumları), otomatik ayarı ise
BURADA uzun uzun yazılmış ESKİ arama algoritmasına karşı pinliyor (status,
tolerance, lines, clearance dördü de birebir).

**Geri alma:** `_rdp_decimate` gövdesini `_rdp_decimate_scalar` ile değiştir;
`_eval`'i her zaman `with_clearance=True` çağır ve `n_hi == target_lines`
kırılmasını sil.

> **Tarama notu — DÜZELTİLMEDİ, bilinsin diye:** `.git` 1.5 GB — geçmişe girmiş
> exe/rar/Miniconda yüzünden (çalışma ağacı temiz, `.gitignore` doğru).

---

## 2026-08-30 — SÜRÜM 1.022: TERS PAS = İLERİ PASIN TERSİ (tek kural); #82 SİLİNDİ, #49 kapandı

**Sürüm:** `version.py` 1.021 → **1.022**, `changelog.py`'ye 4 maddelik
operatör girdisi (ters pasta kırılma noktaları / tek kural + DEĞİŞEN davranış
uyarısı / geri pas yok / 3D çizim düzeltmesi).

**İstek:** "kırılma noktaları sadece ileri paslarda çalışıyor, aynısı ters paslarda
da olabilir mi?" Cevap, tek bir kuralı geri getirmek oldu.

### #82 BACAK TAKASI SİLİNDİ — ters pas artık ileri pasın tersten sürülmüş hâli

Motorda `_swap_legs` ve iki dalı tamamen kaldırıldı. Artık **tek kural** var:
çıkış yayı, çıkış bombesi, kıvrım, kırılma noktaları, eski `exit_mid` — hepsi
iki yönde de aynı işi yapar. Seçilecek mod, açılacak bayrak YOK.

**#82 ne yapıyordu:** ters pasta serbest sac üzerindeki bacağı DÜZ zorluyor,
eğriyi çıkış koluna taşıyordu. Düzleştirme çalışıyordu; **taşıma HİÇ
çalışmadı** — `:2514` kolu iki uç noktasına indiriyor, yani eğri kuruluyor sonra
siliniyor (ölçüm: kol sapması `exit_arc_angle` 0° iken de 25° iken de 0.000 mm).
Sonuç: ters pas HER ZAMAN düz girip düz çıkmış, tüm çıkış-şekli alanları orada
sessizce hiçbir şey yapmamış.

**Neden onarmak yerine silmek:** bombe, yay ve kırılma noktaları AYNI bacağı —
serbest sacı — şekillendirmenin alternatif yollarıdır. #82'yi onarmak bombeyi
konumlama koluna, kırılmaları saca koyardı; bu kimseye anlatılamaz. Ayrıca
#82'nin koruması yalnızca operatör AÇIKÇA bir şekil yazdığında devreye giriyordu:
şekil yoksa ileri geometrinin tersi zaten mandrele dümdüz girer — varsayılan bu
ve DEĞİŞMEDİ.

> **Ara adımlar (aynı gün, ikisi de yetersiz çıktı ve kaldırıldı):** önce
> `reverse_legacy_flip` "Şekil Girişte" onay kutusu olarak açıldı — ama Kırılma
> Noktaları düğmesi kapalı olduğu için operatör kırılmayı hiç çizemiyordu
> (tavuk-yumurta). Sonra "kırılma çizmek takası kapatır" kuralı eklendi — bu
> kırılmaları çözdü ama bombe/yay hâlâ sessizce ölüydü ve kutucuk kaldı.
> Kullanıcı: *"kimse o kutucuğu kullanmaz, bana ters modda exit bow neden
> çalışmıyor diye sorarlar ve ben sebebini çoktan unutmuş olurum. Programda başka
> hiçbir özellikte böyle bir şey yok."* Haklı — kutucuk silindi.

**⚠ METALİ DEĞİŞTİREN TEK YER:** v1.022 öncesinde kaydedilmiş, `exit_bow` /
`exit_arc_angle` / `exit_mid_rotation` dolu bir TERS operasyon artık o şekli
KESER (önceden yok sayılıyordu). Yeni denetim bulgusu **`rx_f_rev_shape`**
(`warn`) etkilenen operasyonları adıyla listeler — "Pasım neden tuhaf?"
penceresinde. Şekil girilmemiş ters paslar bit-aynı.

- `path_generator.py` — `_swap_legs` + `elif _swap_legs:` dalı + kol bombesi dalı SİLİNDİ.
- `exit_breaks.py` — `excluded_reason` artık `"reverse"` döndürmez (düğme AKTİF);
  `swaps_legs` kaldırıldı; modül yönü hiç okumuyor.
- `ui/tabs/program_tab.py` — "Şekil Girişte" kutucuğu + universe + label SİLİNDİ.
- `i18n.py` — `lbl_reverse_legacy` ve `pt_breaks_excl_reverse` SİLİNDİ,
  `rx_f_rev_shape` eklendi (EN/TR/ES).
- `ui/dialogs/help_window.py` — EN + TR "Pas Yönü" yeniden yazıldı; Kırılma
  Noktaları bölümüne ileri/ters FARKLARI (4 madde) eklendi.

### Ters operasyonda GERİ PAS artık ÜRETİLMİYOR (#49 kapandı)

Kullanıcı (2026-08-29): *"ters pasın geri pası diye bir şey olmamalı. Geri pas,
bir ileri pasa DURMADAN bağlanan bir tür ters pastır. Yani ters pasın geri pasına
ihtiyacımız yok."* Bu, **#49'un açık bıraktığı** soruyu kapatıyor ("Reverse ↔ back
pass etkileşimi — kabul edilebilir mi yoksa kapatılsın mı").

Sadece gereksiz değil, YANLIŞTI: split indeksi düştüğü için geri pas, spline
şekiller için olan "tüm yolu aynala" dalına düşüyor ve P1→P2 **konumlama kolunu**
de geri sürüyordu; konik mandrelde bu tüm dönüşü **15 mm dışarı** itiyordu — yani
parçaya hiç değmeyen, iş yapmayan bir hamle. Ölçüm (varsayılan koni, filetosuz):

| | ana pas | geri pas |
|---|---|---|
| ileri | X 70→100, Z −20→55 | X 100→70, Z 55→**30** (P2'de durur) |
| ters | X 100→70, Z 55→−20 | X **85**→**115**, Z −20→**55** (kolu da sürer) |

- `path_generator.py` — ters op'ta geri pas dalı ATLANIR; istek
  `last_back_pass_ignored`'a yazılır + `logger.info`. Sessiz düşürme YOK.
- `recipe_explain.py` — yeni bulgu `rx_f_bp_reverse` (`warn`): dosyada işaretli
  kalan ama hiçbir şey üretmeyen kutucuk "Pasım neden tuhaf?" penceresinde görünür.
- `i18n.py` — `rx_f_bp_reverse` EN/TR/ES.
- Yan fayda: ters op'ta artık hiçbir şey dizileri yeniden kurmadığı için
  `last_reverse_split_idx` geri-pas işaretliyken de güvenle kaydedilir
  (önceki "geri pas varsa kaydetme" istisnası kalktı).

**⚠ MEVCUT PROGRAMI DEĞİŞTİRİR:** ters + geri pas içeren eski bir dosya bir
hamle KAYBEDER. O hamle zaten parçadan 15 mm uzaktaydı ve iş yapmıyordu, ama
eski dosyayı tekrar çalıştıran kişiye söylenmeli.

### Test süiti artık EKRANA PENCERE ATMIYOR

`_test_changelog_window.py` gerçek "Yenilikler" diyaloğunu açıp `mainloop()`'ta
kullanıcı kapatana kadar BEKLİYORDU. Yani test süitini çalıştırmak geliştiricinin
ekranına pencere fırlatıyor ve orada bloke oluyordu — toplu koşuda "takıldı",
zaman sınırlı koşuda "başarısız" olarak okunuyor (bu oturumda tam olarak öyle
oldu: bir süpürmede 300 sn'de FAIL, diğerinde pencere kapatıldığı için PASS).

**Varsayılan artık başsız:** kontroller çalışır, çıkar. Pencereyi görmek isteyen
`--preview` verir; `--check` eski alışkanlık için kabul edilmeye devam eder.
**Kural: hiçbir test bir insanı BEKLEYEMEZ.** Bakılıp bakılmayacağı terminaldeki
kişinin kararıdır.

> Not: uygulamanın KENDİ "Yenilikler" penceresi (`_maybe_show_changelog`)
> dokunulmadı — sürüm yükseldiğinde bir kez açılması ve "bir daha gösterme"
> denene kadar açılmaya devam etmesi bilinçli tasarımdır.

### TESTLER
- **YENİ `_test_break_points_reverse.py` — 32/32**: tek kural her şekil için
  (bombe/yay/kıvrım/kırılma/legacy/fileto), varsayılanın kımıldamadığı, DEĞİŞEN
  davranışın bilerek sabitlendiği, geri pas, render, editör kolu.
- **YENİ `_test_break_points_reverse_gui.py` — 12/12** (gerçek Tk): `_current_leg`
  ileri/ters aynı kolu bulur (geri pas işaretliyken de); **Kırılma Noktaları
  düğmesi ters op'ta AKTİF** (şikâyetin ta kendisi), spline/kıvrımda kapalı.
- `_test_exit_breaks.py` **49/49**.
- **ESKİ SÖZLEŞMEYİ TUTAN İKİ TEST GÜNCELLENDİ:** `_test_reverse_linear.py`
  baştan yazıldı (sahte geçen "outgoing arm bowed" kontrolü dâhil — bkz. #82),
  `_test_exit_mid_curve.py`'de "reverse pass ignores the curl (Q6)" ve
  "HEAD-identical: reverse pass + bow" artık DEĞİŞTİ olarak sabitleniyor.
  İleri pasların HEAD-aynılığı bozulmadı.
- **Regresyon:** tüm `_test_*.py` süpürüldü. `_test_pass_edits`,
  `_test_program_tab_toolbar`, `_test_reach_follow`, `_test_real_end_z` HEAD'de
  zaten kırık. `_test_tool_io` yerel veri (`tool_geometry/T006` yok), koda bağlı
  değil. Diğer her şey GEÇİYOR.

### `exit_max_points` / `p2_radius_max_points` artık TERS PASLARDA da çalışıyor

Ters pasın split indeksi düştüğü için `decimate_all_paths`'e yapısız geliyordu:
tüm yol TEK RDP bölgesi ve `_cap_of` split yokken 0 döndüğü için HER İKİ nokta
sınırı da ÖLÜ. Yani `exit_max_points` ters pasta hiçbir şey yapmıyordu.

Artık `last_reverse_split_idx` ile dizi TERSTEN, İLERİ indekslerle seyreltilip
sonuç geri çevriliyor. **Aynalanmış çifti doğrudan vermek YANLIŞ olurdu** —
bölücü `pts[:approach_end+1]`'i kol, `pts[arc_end:]`'i çıkış sayar; ters dizide
bu tam tersidir. RDP ve `_thin_evenly` simetrik (uçlar sabit, seçim sapma/yay
uzunluğuna göre), o yüzden girdiyi ters çevirmek yalnızca çıktıyı ters çevirir.

Ölçüm (3 kırılma, p2_radius=10): sınırsız 8 nokta; `exit_max_points=2` → 5
(ileri de 5); + fileto sınırı 2 → 4 (ileri de 4). Seyreltilmiş ters yol,
seyreltilmiş ileri yolun TERSİ (1e-12). Kırılma düzleşme uyarısı da artık ters
pasta tetikleniyor. `generate_gcode` aynı fonksiyonu kullanır → reçeteye ulaşır.

**⚠ Ters pasların PLC satır sayısı değişir** (sınır konmamış olsa bile): artık
3 bölgeli RDP uygulanıyor — kol birebir 2 nokta, fileto ve çıkış kendi
toleranslarıyla. İleri paslarla aynı davranış; eski tek bölgeli seyreltme
fileto sapmalarını sulandırıyordu.

### 3D GÖRÜNÜM ters pası OLMAYAN bir bombeyle çiziyordu (SALT GÖRSEL)

Kullanıcı: "SCL İnceleyici'de ters pas P2–P1 arası düz görünüyor ama 3D'de eğri
var." **SCL İnceleyici HAKLIYDI.** Ters pasın split indeksi düştüğü için
`main.py` köşe-tespiti fallback'ine düşüyor; o fallback yalnızca **90°'den
KESKİN** dönüşte tetikleniyor, tipik pas P2'de ~50° dönüyor (`min cos = +0.640`)
→ TÜM yol tek `pv.Spline` → düz kol bombeleniyor. Veri 0.000 mm iken ÇİZİLEN
5.284 mm. Artık `last_reverse_split_idx` kullanılıp dizi TERSTEN, İLERİ
indekslerle çiziliyor (aynalanmış çifti doğrudan vermek kol ile kuyruğun
rollerini takas ederdi). Takım yolu/G-code/SCL/simülasyon DEĞİŞMEDİ.

---

## 2026-08-28 — SÜRÜM 1.020 + "Kırılma Noktaları" tasarımı (kod YOK)

**Sürüm:** `version.py` 1.019 → **1.020**, `changelog.py`'ye 4 maddelik operatör
girdisi eklendi. Kapsam: `feature/point-control` dalındaki BİTMİŞ iş — #99 (P2
fileto nokta sınırı), #100 (elle çizilen çıkış yolu + düz varsayılan + çalışmayan
yolu bildirme), #101 (çıkış kolu nokta sınırı). Dal hâlâ **PUSH/MERGE EDİLMEDİ**;
#100 için FİZİKSEL doğrulama hâlâ bekliyor.

**Yeni tasarım dokümanı:** `PROPOSAL_break_points.md` — çok-kırılmalı çıkış
şekillendirme, mevcut TEK kırılmalı `exit_mid`'in halefi. Kullanıcıyla kararlaştırıldı,
**henüz UYGULANMADI**:
- Veri: pas başına `pass_edits[i]["exit_breaks"] = [{"t": 0.40, "angle": -12.0}, …]`;
  yeni saf modül `exit_breaks.py` (`exit_waypoints.py` deseni).
- Motor: `path_generator.py:2236` tek rotasyon bloğu → DÖNGÜ. Liste yoksa op
  seviyesindeki `exit_mid_t`/`exit_mid_rotation`'dan tek elemanlı liste kurulur →
  **eski programlar birebir aynı geometri**, dosya göçü YOK.
- Açılar GÖRELİ büküm (bugünkü tek kırılmayla aynı davranış); yüzdeler ORİJİNAL
  kol dizisine göre, rotasyon sadece kendi indeksinden SONRASINI etkilediği için sıra kararlı.
- Öncelik kuralları AYNEN: #100 waypoint'ler > kıvrım (curl) > kırılmalar; ters/
  back-pass/spline'da atlanır.
- UI: pas tablosunda "Exit tail…" → **Waypoints**, yanına **Break Points**;
  yeni `ui/dialogs/break_points_dialog.py` (% / açı tablosu, 3D önizleme YOK,
  "tüm paslara uygula", boş asla değil — eski tek kırılmadan tohumlanır).
- Eski op seviyesi alanları panelden KALKAR (sessiz geri-dönüş korunur).

### UYGULANDI (motor katmanı) — UI HENÜZ YOK
- **YENİ `exit_breaks.py`** (saf, OCC/Tk yok): `normalize` / `legacy_break` /
  `stored` / `get_breaks` / `excluded_reason` / `index_at` / `rotate_about` / `apply`.
- **`path_generator.py`**: `import exit_breaks`; `calculate_paths`'te pas başına
  `_brk = exit_breaks.get_breaks(op, i)` → `_create_and_store_pass(..., breaks=_brk)`;
  eski TEK rotasyon bloğu (17 satır) → `exit_breaks.apply(exit_portion, breaks)`;
  waypoint'lerin "IGNORED" log satırı artık `exit_breaks(N)` de yazıyor
  (per-pass liste op anahtarlarından GÖRÜNMEZ, o yüzden çözülmüş listeden raporlanıyor).
- **`_test_exit_breaks.py` — 47/47 GEÇTİ.** En önemlisi: eski `exit_mid` geometrisi
  BİREBİR aynı (float düzeyinde), hem birim hem uçtan uca; `rotate_about` OCC
  `_apply_rotation` ile karşılaştırılıp sabitlendi (kayma imkânsız).
- **Regresyon:** `_test_exit_mid_curve.py`, `_test_exit_waypoints_engine.py`,
  `_test_p2_point_cap.py` → hepsi ALL PASS.

**ARAŞTIRMADA ÇIKAN ÖNEMLİ AYRINTI:** `linear_full` çıkış kolunu DAHA ERKEN bir
`elif` dalında kuruyor (`path_generator.py:2177`) ve rotasyon bloğuna HİÇ ulaşmıyor
→ eski tek kırılma `linear_full`'da ZATEN çalışmıyordu. Bu yüzden
`SHAPES_WITH_BREAKS = ("linear_approach",)` — `exit_waypoints.SHAPES_WITH_TAIL`
ile BİLEREK farklı. Sessizce "düzeltmedim": #92 döneminden gelen davranış, yeni
özelliğin altına gizlenerek değiştirilmemeli.

### UI KATMANI DA UYGULANDI (aynı gün)
- **YENİ `ui/dialogs/break_points_dialog.py`**: № / Konum % / Açı ° / Son pastaki açı °
  tablosu, Ekle-Sil-Temizle, **Uygula: bu pas | tüm paslar** + **rampa** onay kutusu.
  3D önizleme YOK (kırılma bir konum değil, orana bağlı bir dönüş).
- **`pass_table.py`**: `pt_btn_tail` artık **"Ara noktalar…"**, yanına
  **"Kırılma noktaları…"** düğmesi (`_edit_break_points`); dışlanan op'ta kendi
  gerekçesiyle disabled.
- **`program_tab.py`**: `exit_mid_rotation` panelden, `OP_PARAM_UNIVERSE`'ten,
  `SECTION_KEYS`'ten, `_BATCH_ELIGIBLE`'dan ve `OP_PARAM_LABELS`'tan ÇIKARILDI.
  Anahtar SİLİNMİYOR — motor eski dosyalarda okumaya devam ediyor.
- **`help_window.py`** EN+TR + `i18n.py` 36 anahtar (EN/TR/ES tam).
- **`_test_break_points_ui.py` 21/21** + gerçek Tk smoke (pencere açıldı, eski tek
  kırılmadan tohumlandı, 4 pasa 0→12° rampa doğru yazıldı).

**RAMPA (kullanıcı 2026-08-28, "kolaysa evet"):** kolaydı, çünkü YAZMA eylemi —
saklama biçimi değişmiyor, N tane somut liste yazılıyor. Aritmetik pas tablosundaki
Progressive ile AYNI (`a + (b-a)*i/(n-1)`), operatörün bildiği deyim.
**ÖNCEKİ İDDİAM YANLIŞTI:** `_BATCH_ELIGIBLE` **operasyonlar arasında** toplu
düzenlemedir (add/set/scale), paslar boyunca rampa DEĞİL → `exit_mid_rotation`
zaten hiç rampalanamıyordu; korunacak bir davranış yoktu, rampa TAMAMEN YENİ.

### YOL ÜSTÜNDE BULUNAN İKİ GERÇEK KUSUR
1. **`exit_mid_t` SİLİNEMEZ** — #92 kıvrımı (curl) M noktasını ondan okuyor
   (`_make_curl_leg`). İlk taslakta OK'ta `exit_mid_rotation` ile birlikte
   siliniyordu → operatör sonradan kıvrım verirse M sessizce 0.5'e düşerdi.
   Artık SADECE `exit_mid_rotation` siliniyor.
2. **#100 çıkış yolu editöründe undo BOZUKTU** (`pass_table._edit_exit_tail._apply`):
   `_push_undo` mutasyondan SONRA çağrılıyordu, oysa sözleşme "mutasyondan ÖNCE
   anlık görüntü al" (`program_tab.py:1438`) → tek geri-al eski yolu getiremezdi.
   Tek satırlık sıra düzeltmesi yapıldı (yeni düğmede zaten doğru).

### KULLANICININ 3 SORUSU — HEPSİ ÖLÇÜLDÜ VE DÜZELTİLDİ (aynı gün)

**S1 — "Kırılma noktaları `exit_max_points` ile sınırlanıyor mu?" → EVET, hem de SESSİZCE.**
3×10° kırılmalı pasta ÖLÇÜLDÜ: sınır 4 → kayıp yok; **sınır 3 → 5.03° kayıp;
sınır 2 → 15.0° kayıp**, `last_point_cap_warnings` BOŞ. İki neden: `_thin_evenly`
noktaları YAY UZUNLUĞUNA göre seçer, köşe kavramı yoktur; ve sınırı koruyan kapı
sadece CLEARANCE'a bakar — düzleşen kırılma takımı parçadan UZAKLAŞTIRDIĞI için
kapıdan sorunsuz geçer. **KARAR (kullanıcı): davranış AYNI KALSIN, sadece UYARSIN.**
→ `last_exit_break_counts` (path→kırılma sayısı), `_total_turn_deg` (nokta
sayısından bağımsız şekil parmak izi), `last_break_flatten_warnings`,
`_confirm_break_flatten_warnings` (SCL export'ta, .nc'de değil — seyreltme orada yok).

**S2 — "Pas tablosu neden güncellenmiyor?" → Önizleme kırılmaları HİÇ BİLMİYORDU.**
`compute_pass_rows` her şeyi op parametrelerinden YENİDEN TÜRETİR, hesaplanmış
yola BAKMAZ; kırılmalar ise parametrik P3'ten SONRA uygulanır → şematik çizgi
kıpırdayamazdı. Satırlara `break_leg` + `n_breaks` eklendi, `end_x/end_z` artık
bükülmüş uca göre. **YAKLAŞIKTIR ve bilerek:** motor `t`'yi T2'den başlayan GERÇEK
kol dizisinde ölçer, şematik ise P2→uç düz çizgi; büyük `p2_radius`'ta kırılma
biraz ileri düşer. Kesinlikle yanlış düz çizgi yerine yaklaşık doğru büküm.

**S3 — kamera açısı: ÜÇ FARKLI YÖN varmış (asıl bulgu).**
Pas tablosu **Z yatay / büyük X yukarı** + makine-tarafı aynası; çıkış yolu editörü
**X yatay / Z yukarı** + ayna YOK — aynı pas, eksenler TAKAS. Üstüne operatörün
istediği yere çevirdiği 3D. → **YENİ `ui/preview_orient.py`**: canlı 3D kameradan
`right`/`up` vektörlerini okuyup 4 yönden birine OTURTUR; ayna da artık burada.
Pencere AÇILIRKEN bir kez çözülür (elin altında dönmesin — kullanıcı kararı).
Kamera okunamazsa eski pas-tablosu düzenine döner → 3D yokken davranış aynı.
Eksen etiketi artık sabit değil, gerçekten çizileni söylüyor.

**Testler:** `_test_preview_orient.py` 17/17 (YENİ) + önceki 11 paketin tamamı OK.
Gerçek Tk smoke: pas tablosu 9 öğe, çıkış yolu 101 öğe çizdi; kırılmalı pasın ucu
(104.00, 55.00) → **(100.77, 62.10)** olarak tabloda göründü.

### SCL İNCELEME PENCERESİ de aynı yöne bağlandı (kullanıcı hatırlattı)
DÖRDÜNCÜ önizlemeydi, aynı sabit düzenle. **TUZAK:** çizdiği yollar
`last_calculated_paths`'ten geliyor = **MAKİNE X** (motor sonda aynalamış), diğer
ikisi KANONİK. Olduğu gibi kullansaydım İKİNCİ KEZ aynalanacaktı — pozitif taraflı
makinede TAMAMEN görünmez, negatifte saçma. → `resolve(app, frame=MACHINE)`
eklendi; `MACHINE`'de ayna kapalı, eksen düzeni iki çerçevede de aynı.
Eksen etiketi (`scl_axis_hint`) sabit cümleden `{h}/{v}` şablonuna çevrildi.
`roller_preview.py` (5. görünüm) KASTEN dokunulmadı — konusu takım kesiti,
kendi zoom/pan'i var (kullanıcı: "leave roller preview alone").

## 2026-08-28 (2) — #103: OPERATÖR PC'sinde DÜĞMELER GÖRÜNMÜYORDU

**ŞİKÂYET:** "benim PC'mde pop-up'lar yeterince büyük açılıyor, operatörün
PC'sinde bazı düğmeler altta gizli kalıyor; pencereyi büyütmek gerekiyor ama
unutuyorlar ve 'Tamam düğmesi nerede' diye soruyorlar."

**KÖK NEDEN — ÖLÇÜLDÜ.** Ana pencere DPI'dan Tk ölçeğini kuruyor
(`main_window.py:55`, `tk scaling = dpi/72`) → yazı tipi/dolgu/düğme BÜYÜYOR;
ama her dialog SABİT piksel istiyordu (`self.geometry("820x600")`) → pencere
büyümüyor. Çıkış yolu editöründe ölçüm:

| DPI | İçeriğin ihtiyacı | Açılan | Sonuç |
|-----|-------------------|--------|-------|
| 96 (%100)  | 781x594 | 820x600 | 6 px payla sığıyor (SENİN PC) |
| 120 (%125) | 786x**654** | 820x600 | **54 px KESİK = OK/İptal satırı** |
| 144 (%150) | 785x**626** | 820x600 | **26 px kesik** |

**ÇÖZÜM İKİ PARÇA:**
1. **YENİ `ui/dialog_sizing.py` → `fit(win, w, h)`**: sabit sayı artık CEVAP
   değil, EN AZ İSTEK. Pencere, Tk'nin kendi ölçtüğü içerik boyutuna (idle'da,
   widget'lar var olduktan sonra) veya isteğe — hangisi büyükse — açılıyor;
   ekranın %95/%90'ına kırpılıyor; `minsize` = İÇERİK ihtiyacı, yani düğmeler
   sonradan da sürüklenerek yok edilemiyor. Ebeveyne ortalanıp ekrana sabitleniyor.
   **17 dialog + program_tab'daki 2 pencere** tek satırlık değişiklikle geçirildi
   (`self.geometry("WxH")` → `dialog_sizing.fit(self, W, H)`).
2. **Düğme çubuğu artık `side="bottom"` ile İLK paketleniyor** (pas tablosu,
   çıkış yolu, kırılma noktaları). Tk yeri PAKETLEME SIRASINA göre dağıtır; yer
   yetmediğinde EN SON paketleneni kırpar — yukarıdan aşağı kurulan bir dialogda
   bu HER ZAMAN düğme satırıdır. Ekran gerçekten küçükse pencereyi büyütmek
   çözmez; bu çözer (tablo kısalır, düğmeler kalır).

**SONUÇ (ölçüldü):** %125'te çıkış yolu editörü artık **820x654** açılıyor,
minsize (786, 654). `_test_dialog_sizing.py` **17/17** — içinde pencereyi
içeriğinden çok daha küçüğe (500x150) ZORLAYIP OK düğmesinin hâlâ ekranda
olduğunu doğrulayan test de var. 12 paketin tamamı OK.

**KALAN:** gerçek uygulamada GUI smoke (pas tablosundan açılış), FİZİKSEL doğrulama.

---

## 2026-08-27 (6) — #101: çıkış kolu için nokta sınırı (#99'un ikizi)

**İstek (kullanıcı):** "P2 yarıçapının nokta sayısı için bir parametre eklemiştik,
kavis için de benzerini ekleyebilir miyiz?"

**Ölçüm (araştırma):** tek pasta PLC seyreltmesinden SONRA çıkış kolunun maliyeti —
düz çıkış **1 nokta**, `exit_arc_angle` 30° **4**, `exit_mid` kıvrım **5**,
`exit_bow` 6 mm **4**, `exit_bow` 14 mm **8**. Yani fileto'dan sonraki en büyük
kalem. Makine her noktada DURUYOR + 1000 satır sert tavan.

**KARARLAR (D21–D23, kullanıcıya SORULDU):**
- **D21** — sınır TÜM ÇIKIŞ KOLUNU kapsar, kolu hangi şekil oluşturduysa
  (bow / arc / curl). #99 "fileto bölümünü" sınırlıyor, bu "çıkış bölümünü".
- **D22** — **#100 elle çizilen yola ASLA uygulanmaz** (orada noktalar operatörün).
- **D23** — iki ayrı sınır (tek toplam bütçe DEĞİL); `p2_radius_max_points` aynen kalır.

**YENİ:** per-op `exit_max_points` (boş/0 = sınır yok = birebir eski davranış).
`_thin_evenly` RDP'den SONRA uygulanır, `exit_verbatim` ise atlanır.

### 🔴 YOL ÜSTÜNDE BULUNAN GERÇEK KUSUR (#99'da da vardı): güvenlik kapısı YANLIŞ TABANLA ölçüyordu
Kapı, sınırlanmış yolu **TAM ÇÖZÜNÜRLÜKLÜ** yolla karşılaştırıyordu. Ama metrik
**TÜM YOLU** tarıyor → RDP'nin filetoda kendi başına kaybettiği boşluk, ÇIKIŞ
kolundaki sınıra fatura ediliyordu. Ölçüldü: sınırlı=**1.9955**, sınırsız=**1.9955**
(yani sınırın maliyeti **SIFIR**) ama tam çözünürlük 2.0000 olduğu için **REDDEDİLDİ**
— üstelik operatöre "sınır uygulanamadı" uyarısı gösterilerek.
Bu, istenen özelliği ASIL İŞE YARAYACAĞI yerde (parçayı takip eden bir kavis)
yapısal olarak ölü doğurtuyordu.
→ **Fix:** taban artık **sınırsız seyreltme** (`_plain`) — yani "sınır, sınırsız
haline göre programı asla kötüleştirmez" (docstring'in ZATEN iddia ettiği kural).
✅ **#99'un mevcut iki testinin verdiktini DEĞİŞTİRMİYOR** (ölçüldü: gerçek gouge
vakası her iki tabanla da reddediliyor, güvenli vaka her ikisinde de kabul).

**Ayrıca:** iki sınır **BAĞIMSIZ** kapılanıyor — reddedilen bir fileto sınırı,
güvenli bir çıkış sınırını da çöpe atmıyordu; artık atmıyor. Uyarı dict'ine
`section` alanı eklendi ve mesaj HANGİ sınırın uygulanamadığını söylüyor
(yoksa "sınırı yükseltin" tavsiyesi belirsiz kalıyordu).

**Test:** `_test_p2_point_cap.py` 12/12 (6 yeni: sınırsız birebir aynı, güvenliyken
uygulanıyor, gouge'da reddediliyor + 'exit' diye raporlanıyor, bağımsız kapılama,
taban regresyonu, elle çizilen yola dokunmuyor). 9 paket regresyon geçti.

**Geri alma:** `exit_max_points`'i boş bırak (özellik kapalı). Taban değişikliğini
geri almak için `_floor = self._path_min_clearance(_p, ...)` (ama o zaman #99 de
eski, aşırı-reddeden haline döner).

---

## 2026-08-27 (5) — #100 ARAŞTIRMA SONUCU: motorun bildiği ama SÖYLEMEDİĞİ şeyler

**Bu bir araştırma görevinin çıktısı** (kullanıcı: "hangi parametreler grileşmeli,
çarpışma riski var mı"). Ölçümle bulunanlar ve yapılanlar:

### 🔴 EN ÖNEMLİ: motor kuyruğun parçanın İÇİNDE olduğunu biliyordu, kimseye söylemiyordu
`last_waypoint_warnings` (`path_generator.py`) her hesapta yazılıyordu ama
**`ui/` ve `main.py` içinde TEK BİR OKUYUCUSU YOKTU** — sadece testler.
Omuzlu bir mandrelde ölçüldü: z=10'da çizilip doğrulanan kuyruk (3.00 mm),
pas z=30'a taşınınca **−14.00 mm** (63 örnek ihlalli) — ve ekranda HİÇBİR ŞEY yok.
→ **Fix:** `_confirm_waypoint_warnings()` (`ui/main_window.py`), **HEM SCL HEM .nc**
dışa aktarımından önce. #99 kap diyaloğu gibi bilinçli olarak "bir daha gösterme"
İÇERMİYOR: sadece dışa aktarımda ve sadece gerçekten olduğunda çıkar.

### ⚠️ Güvenlik tabanı çoğu zaman kurtarıyor — ama pası işten KOPARARAK
`min_safety_gap` ≥ op clearance ise kuyruk tam olarak toparlanıyor. AMA P2
**68.00 → 85.00** itiliyor; kuyruksuz aynı pasta bu 68.00 → 70.99. Yani rulo
yüzeyden ~20 mm uzakta kalıyor: pas çalışıyor, hiçbir iş yapmıyor, sessizce.
⚠️ **`min_safety_gap` VARSAYILANI 0.0** (`main.py:95`, `config_schema.py:58`) →
o değerde kuyruk tam **0.000 mm** boşlukta, yani payı SIFIR.
→ **Fix:** taban bir kuyruk pasını `TAIL_SHIFT_REPORT_MM` (1.0 mm) üzerinde
kaydırdıysa `last_waypoint_shifted`'a yazılıyor ve aynı diyalogda gösteriliyor.

### 🐛 GERÇEK HATA: `pass_shape="spline"` kuyruğu atıyordu ama BESLEMELERİNİ uyguluyordu
Spline dalı `exit_points`'e hiç bakmıyor (yol kuyruklu/kuyruksuz BİREBİR AYNI), ama
`last_waypoint_abs` yine saklanıyor ve `_waypoint_feed_map` **mesafe sınırı olmadan**
`argmin` ile eşleştiriyordu. Ölçüldü: waypoint'ler yoldan **6.34 / 10.84 / 13.96 mm**
uzakta, ve 321/123 beslemeleri yine de basılıyordu → alakasız noktalara yanlış hız.
→ **Fix:** `excluded_reason`'a `pass_shape` eklendi. Tek noktadan çözüldü: nokta yok,
besleme yok, çalışmayan bir kuyruk hakkında sahte clearance uyarısı yok, ve Pas
Tablosundaki düğme kendini açıklıyor.
⚠️ **SEMANTİK NOT:** `pass_shape` anahtarı OLMAYAN op = "spline" (motor her yerde
`op.get("pass_shape","spline")` okuyor) → böyle bir op'ta kuyruk artık dışlanır.
Bu DOĞRU (spline zaten kuyruğu yok sayıyordu); iki test fixture'ı bu yüzden
güncellendi — testler gerçeğe uygun HALE GELDİ, davranış bozulmadı.

### Grileme sorusuna cevap
Sadece **kuyruğu sessizce ATAN** üçlü hak ediyordu ve üçü de artık raporlanıyor:
`pass_shape` (spline), `direction=reverse`, `back_pass_enabled`.
Diğerleri (clearance, `r_tool`, `start_z/end_z/count`, `p2_z_extend`, conformal,
sac/kabuk kalınlığı) kuyruğu BOZMUYOR, P2 ile birlikte RİJİT taşıyor — bunları
grilemek yanlış olurdu; eksik olan kilit değil, UYARIYDI.

**Test:** motor §9 (11 assertion: spline artık besleme basmıyor, yol birebir aynı,
sahte uyarı yok, ignored/reason raporlanıyor) + §10 (4 assertion: taban kaydırması),
widget §12 (11 assertion: 3 dilde mesaj + reason token'ları). **Ayrıca 11 paket
regresyon geçti.** (`_test_program_tab_toolbar.py` HEAD'de zaten kırık — `btn_batch`
2026-07-10'da sağ-tık menüsüne taşındı; bu değişiklikle ilgisi yok, `program_tab.py`
bu commit'te HİÇ değişmedi.)

**Geri alma:** `excluded_reason`'dan `pass_shape` bloğunu çıkar + iki export'taki
`_confirm_waypoint_warnings()` çağrısını sil.

---

## 2026-08-27 (4) — #100: 3B görünüm ve Pas Tablosu artık GERÇEK pası gösteriyor

**Belirti (kullanıcı):** SCL denetleyicide ve Çıkış yolu penceresinde doğru görünüyor,
**ama** (a) Pas Tablosunda kuyruk HİÇ görünmüyor — pas sıradan bir linear pas gibi
duruyor, (b) 3B'de "düz çizgi" seçiliyken bile **EĞRİ** çiziliyor, mod değiştirince
"birazcık" değişiyor.

**İki AYRI kök neden — ikisi de GÖSTERİM katmanında, geometri doğruydu:**

1. **3B: sahte eğri.** `main.py:1121` çıkış bölümünü `pv.Spline(...)` ile çiziyordu —
   yani bir **görüntü yumuşatma filtresi**, gerçek geometriden bağımsız. Eski
   parametrik çıkışlarda zararsızdı (noktalar zaten sık, fit birebir); ama 4 noktalı
   elle çizilmiş kuyrukta operatörün köşelerinden geçen bir EĞRİ uyduruyordu →
   makinenin ASLA koşmayacağı bir yol gösteriliyordu. Mod değiştirince noktalar biraz
   kaydığı için "birazcık" fark ediyordu.
   **Fix (D18):** `last_exit_verbatim` ile düz kuyruk `straight=True` çiziliyor +
   her waypoint **küre nokta** olarak işaretleniyor. Noktalar **path'ten** alınıyor
   (`last_waypoint_abs`'tan DEĞİL) → path zaten makine çerçevesinde, yani
   [[project_canonical_x_frame]] tuzağına düşmek imkânsız.
2. **Pas Tablosu: kuyruğu hiç bilmiyordu.** `compute_pass_rows` P3'ü hâlâ
   reach/pass_angle'dan üretiyordu. Sonuç: önizleme P1→P2→parametrik-P3 çiziyor,
   **Reach / P3 / Bitiş Z sütunları koşmayan bir pası anlatıyordu** — testte fark
   Bitiş Z'de **36 mm** çıktı (91.00,33.00 yerine 76.95,69.39). Dahası "öncekiyle
   ~aynı" ve "sac ucu aşımı" uyarıları da yanlış uç noktadan hesaplanıyordu.
   **Fix (D19/D20):** satır kuyruğu kendisi çözüyor (`p2x_exact` üzerinden):
   Bitiş = SON waypoint; önizleme P1→P2→her waypoint (son nokta büyük daire);
   **Reach ve Açı sütunları "—"** (D20 — artık girdi değiller, sayı yazmak
   düzenlenebilir sanılmasına yol açardı); Kaynak sütunu `yol (4 nk)`;
   parametrik çıkışa ait uyarılar (reach≈0, klerens koruması) kuyruk varken
   ÜRETİLMİYOR. Sac-ucu uyarısı KALIYOR ama gerçek P2→son-nokta mesafesinden.

**Test:** `_test_exit_tail_gui.py` §11 (8 assertion) + headless render kontrolü
(çıkış 4 noktaya çiziliyor = T2 + 3 waypoint, 3 küre, yumuşatma YOK; spline modu
işaretlenMİYOR). Regresyon: `_test_pass_table`, `_test_pass_pins`,
`_test_recipe_explain`, `_test_anchored_sweep` **hepsi GEÇİYOR**.

**Geri alma:** `main.py`'de `straight=_verbatim` → `straight=False`;
`compute_pass_rows`'da `_tail` bloklarını kaldır.

**BİLİNEN KALAN (küçük):** `prov` (provenance) kaydı kuyruk varken hâlâ parametrik
reach/açı kaynağını tutuyor → `explain.py` bir kuyruk pası için "reach pin'den geliyor"
diyebilir. Sütunlar "—" gösterdiği için yanıltıcılığı sınırlı; ayrıca ele alınacak.

---

## 2026-08-27 (3) — #100: noktalar YOLUN KENDİSİ oldu (spline artık opsiyonel)

**Neden (kullanıcı, sahada denedikten sonra):** *"4-5 waypoint'im varsa pas da sadece
onlardan oluşsun."* Spline her aralığı ~24 noktaya açıyordu → 5 nokta ≈ 100 satır.
PLC her noktada **duruyor** ve **1000 satır sert tavanı** var; yani özellik güzel
çalışıyordu ama bu makinede kullanılamazdı.

**KARARLAR (D15–D17, kullanıcıya SORULDU):**
- **D15** — seçim **PAS BAŞINA**, Çıkış yolu penceresinin üstünde (`exit_shape`).
- **D16** — **varsayılan HER YERDE düz**, daha önce kaydedilmiş yollar dâhil.
- **D17** — P2 filetosuna **DOKUNULMADI**; kuyruk yine T2'den başlıyor (#99 sınırı geçerli).

**Ne değişti:**
- `exit_waypoints.build_curve(..., shape=)`: `"straight"` (VARSAYILAN) kontrol
  poligonunu OLDUĞU GİBİ döndürür → **N waypoint = N nokta**. `"spline"` eski
  centripetal Catmull-Rom (korundu — harmanlayabilen bir kontrolcü için).
- `check_clearance` artık **`densify()` ile yoğunlaştırıp** tarıyor. ŞART: düz modda
  iki temiz waypoint arasındaki **kiriş parçanın içinden geçebilir**; sadece köşeleri
  kontrol etmek tam da operatörün çizeceği gouge'u kaçırırdı.
- Motor: `_wp_verbatim` → waypoint indeksleri `gcode_resolution` seyreltmesinden
  **zorla korunuyor** (yoksa 2 mm'den yakın noktalar sessizce düşerdi) ve
  `last_exit_verbatim` ile **PLC RDP'si kuyruğa hiç dokunmuyor** (RDP eşdoğrusal bir
  waypoint'i atardı — şekil değişmez ama üstündeki **besleme adımı kaybolurdu**).
- Diyalog: üstte Şekil radyoları; şekil değiştirmek de bir düzenlemedir → clearance
  ihlal ederse **reddedilip geri alınır**. Durum satırı artık **maliyeti** söylüyor:
  *"4 nokta → reçetede 4 satır."*
- Kayıt: `exit_shape` SADECE varsayılan-dışı (`spline`) ise dosyaya yazılır → düz
  yollar hiçbir anahtar bırakmaz, eski dosyalar aynen okunur.

**Test:** 2 yeni saf test (düz = N nokta + bilinmeyen token → düz; kirişin parçadan
geçmesi YAKALANIYOR), 7 yeni motor testi (kuyruk = tam olarak waypoint'ler;
`gcode_resolution` düşürmüyor; PLC seyreltmesi eşdoğrusalları koruyor; spline
işaretlenmiyor), 11 yeni widget testi. **Toplam: 9/9 saf + 33/33 motor + 40/40 widget
+ 6/6 #99.**

**Geri alma:** `exit_waypoints.DEFAULT_SHAPE = SHAPE_SPLINE` (eski davranış).

---

## 2026-08-27 (2) — DÜZELTME: çıkış yolu editörü HER noktayı reddediyordu (#100)

**Belirti (kullanıcı, saha):** ΔX düzeldikten sonra bile *hiçbir* değer kabul
edilmiyordu; bir pasın 4 noktasının hepsi AYNI hatayı veriyordu:
*"rulonun parçaya 1.70 mm kalmasına yol açardı; bu operasyon en az 1.70 mm istiyor."*
**Aynı sayı iki kez** — ve bildirilen konum (X122.3 **Z12.0**) pasın kendi P2_Z'siydi.

Yani reddedilen şey operatörün düzenlemesi değil, **kuyruğun BAŞLANGICI = P2'nin
kendisiydi.** Operatör P2'yi kıpırdatamaz; bu yüzden hangi noktayı düzenlerse
düzenlesin aynı hatayı alıyordu (`_try` her zaman EN KÖTÜ ihlali yazar).

**Üç ayrı sorun, üçü de düzeltildi:**

1. **KÖK NEDEN — yuvarlanmış P2.** `compute_pass_rows` satıra `round(p2_x_abs, 2)`
   koyuyor ve diyaloga o veriliyordu. P2 tanım gereği **TAM OLARAK** op clearance'ında
   durur; 2 ondalığa yuvarlamak onu 5 µm'ye kadar İÇERİ itiyor → clearance
   `1.695 < 1.700` → ihlal, ama ikisi de "1.70" diye yazılıyor.
   **Fix:** satıra `p2x_exact` / `z_exact` (yuvarlanmamış) eklendi; `_edit_exit_tail`
   bunları kullanıyor. *Geometri yapan bir çağırana ASLA yuvarlanmış değer verme.*
2. **Bıçak sırtı karşılaştırma.** Clearance kontürünün TAM ÜSTÜNDE durmak yasal ve
   olağandır (P2 hep öyledir; yüzeyi takip eden bir kuyruğun her noktası öyledir).
   Kesin karşılaştırma bunu kıl payı hataya çeviriyordu.
   **Fix:** `exit_waypoints.CLEARANCE_EPS = 1e-3` (**1 µm**) — makinenin
   konumlayabileceğinin çok altında, float gürültüsünün çok üstünde. Gerçek gouge
   onda birler mertebesindedir, mikron değil.
   ⚠️ **Tolerans TEK BAŞINA yetmez:** yuvarlama sapması 5 µm = 5×EPS. İki fix
   birbirinin yerine geçmez; ikisi de gerekli (test bunu açıkça karakterize ediyor).
3. **GÜVENLİK AÇIĞI (yan bulgu).** `_clearance()` op'ta `clearance` yoksa **0.0**
   dönüyordu → diyalog, motorun gouge saydığı bir kuyruğu KABUL edebilirdi.
   **Fix:** motorun/pas tablosunun zinciri birebir kopyalandı (bitirme →
   `finish_allowance + safety_clearance_roller_to_part`, aksi hâlde
   `params.target_clearance`).

**Ayrıca — hata mesajı okunabilir yapıldı** (`et_refused`, EN/TR/ES): artık **EKSİK
MİKTARI** söylüyor, 2 yerine **3 ondalık** basıyor ("1.70 mm ... 1.70 mm istiyor"
hatayı hataya benzetiyordu) ve *"dar yer düzenlediğinizden BAŞKA bir nokta olabilir"*
uyarısını ekliyor — kullanıcıyı asıl yanıltan buydu.

**Test:** `_test_exit_tail_gui.py` §9 — clearance kontürüne YAPIŞIK kuyruk kabul
ediliyor; 5 µm içeri itilmiş P2 reddediliyor (yuvarlamanın yaptığı şey — yani exact
P2 ŞART); 0.5 mm dalma hâlâ reddediliyor; clearance'sız op makine varsayılanını
miras alıyor. **29/29** widget + 7/7 saf + 26/26 motor + 6/6 #99.

**Geri alma:** `p2x_exact` yerine `p2x` geç + `CLEARANCE_EPS`'i `1e-9` yap (eski
davranış) — ama o zaman özellik yine kullanılamaz olur.

---

## 2026-08-27 — DÜZELTME: çıkış yolu editörü NEGATİF taraflı makinede saçmalıyordu (#100)

**Belirti (kullanıcı, gerçek pencerede):** Pas Tablosu ▸ "Çıkış yolu…" açılınca ΔX
kocaman negatif sayılar gösteriyordu (−270.15 / −292.99 / −315.58 / −338.17), ΔZ ise
küçük ve DOĞRU (sonuncusu tam olarak `P3_Z − P2_Z`). Üstelik **elle girilen her makul
değer reddediliyordu.** Ekran görüntüsü: `images/ExitTailCalculationError.JPG`.

**Kök neden — TEK bir yerde, çerçeve karışıklığı.** Motor her pası KANONİK (+X)
çerçevede üretir ve X'i mandrel merkezine göre ancak `calculate_paths`'in EN SONUNDA
aynalar (`path_generator.py:1141`). Yani `last_calculated_paths` MAKİNE çerçevesinde;
`exit_points`, `p2`, `last_waypoint_abs` ve basılan feed'ler ise KANONİK.
`_seed_from_current_path` aynalanmış path'ten örnekleyip kanonik `self.p2x`'i çıkarıyordu
→ negatif taraflı makinede `dx ≈ −2·P2ₓ`.

*Reddetmenin sebebi de aynı kök:* tohum kendi içinde tutarlıydı (aynı P2 geri eklenince
mutlak konumlar doğru çıkıyor), ama operatörün yazdığı makul bir sayı ~2·P2ₓ uzaktaki bir
tabana göre çözülüp parçanın İÇİNE düşüyordu → haklı olarak reddediliyordu.

⚠️ **Bir önceki oturumun sonunda yazılan ilk teşhis YANLIŞTI** — `compute_pass_rows`
suçlanmıştı. Oradaki `p2_x_abs = center_x + r_contact + total_off`
(`ui/dialogs/pass_table.py:282`) motorun kanonik `p2_x`'i ile BİREBİR AYNI
(`path_generator.py:861`); doğru formül, doğru çerçeve. O not uygulansaydı ÇALIŞAN bir
çağrı yeri bozulacak, tohum yine bozuk kalacaktı.

**Değişen (tek dosya):** `ui/dialogs/exit_tail_dialog.py`
- YENİ `_to_canonical(x)` — `roller_positive_x_side` / `mandrel_pos_x_offset` ile
  makine X'ini kanonik X'e geri çevirir. **Pozitif taraflı makinede birebir kimlik
  (identity) → orada HİÇBİR ŞEY değişmez.**
- `_seed_from_current_path` her örneği bu fonksiyondan geçirir (tek satır).
- Modül docstring'ine FRAME bölümü eklendi: diyalog baştan sona KANONİK çalışır — bu
  zaten saklanan `dx`'in op'un kendi `p3_x`'i ile paylaştığı anlam, yani **+dx = eksenden
  UZAĞA**, roller hangi tarafta olursa olsun.

**Test:** `_test_exit_tail_gui.py` §8 (negatif taraflı makine + aynalanmış path):
tohum kanonik path'e geri oturuyor (hata 0.0), normal bir dışa itme KABUL EDİLİYOR,
gerçek gouge hâlâ REDDEDİLİYOR, saklanan sayılar iki tarafta da AYNI. **22/22 geçiyor.**
Testin gerçekten ısırdığı kanıtlandı: `_to_canonical` kimliğe sabitlenince tohum
−161…−179 dönüyor ve itme reddediliyor — ekran görüntüsü aynen tekrar üretiliyor.
Diğer paketler: 7/7 saf + 26/26 motor + 6/6 #99 — hepsi yeşil.

**Geri alma:** `_to_canonical`'ı `return float(x)` yap (eski davranış) — ama o zaman
negatif taraflı makinede özellik yine kullanılamaz olur.

**NOT:** #100'ün o güne dek yazılmış 26 motor + 16 widget testinin HEPSİ varsayılan
POZİTİF tarafta koşuyordu; bug tam da bu yüzden kaçtı. Aynalanan bir şeye dokunan yeni
testler iki tarafta da koşturulmalı.

---

## 2026-08-27 — Elle çizilen çıkış yolu (TODO #100) — pas başına waypoint'ler

**Neden (kullanıcı, 2026-08-26):** "exit_mid_t'nin gelişmiş hâli" — operatör P2'den
sonraki noktaları ADIM ADIM kendisi koymak istiyor. Çıkış kuyruğunda zaten 8 parametre
birikmişti (arc/bow/curl/rotation, gizli öncelik zinciri); 9. bir knob eklemek yerine bu
onların yerine geçen tek bir katman.

**Motor (commit `81dc6ac` + `a416b6d`):**
- YENİ `exit_waypoints.py` — SAF (Tk/OCC/generator state YOK). Veri modeli:
  `pass_edits[i]["exit_points"] = [{anchor, dx, dz, feed}]`. Konumlar GÖRELİ; çapa
  NOKTA BAŞINA seçilir (`p2` = P2'den, sadece o noktayı taşır / `prev` = öncekinden,
  sonrakileri de sürükler). **P3 YOK — son waypoint pası bitirir**, bu yüzden P2 fileto-
  sunun ikinci bacağı İLK waypoint'e nişan alıyor. Eğri: **centripetal Catmull-Rom** —
  her noktanın ÜZERİNDEN geçer, uniform varyantın aksine cusp/ilmek yapamaz.
- `_waypoint_feed_map` — nokta başına ilerleme, **BASAMAK**: bir waypoint'in feed'i o
  noktaya GELEN bölümü yönetir; boş = önceki bölüm sürer. GEOMETRİ üzerinden çalışır
  (her waypoint en yakın emit edilen noktayla eşlenir), çünkü kuyruk yolda iki kez
  yeniden örnekleniyor (PLC decimation + G-code downsampler). Açık waypoint feed'i
  otomatik contact-zone yavaşlatmasını YENER.
- Güvenlik: `check_clearance` ÜRETİLEN EĞRİYİ tarar, yazılan sayıları değil — tek tek
  yasal iki nokta arasında eğri parçaya dalabiliyor (testte iki 2 mm'lik nokta arası
  −5.67 mm). Op clearance'ından yakın kuyruklar `last_waypoint_warnings`'a yazılıyor.
  **Mevcut güvenlik tabanına DOKUNULMADI** — hâlâ son savunma hattı.
- D10: ters pas ve geri pas KAPSAM DIŞI; `get_points` bunu kendi uyguluyor, yani elle
  düzenlenmiş .ssp bile bu op'larda waypoint üretemiyor.

**Arayüz (bu commit):**
- YENİ `ui/dialogs/exit_tail_dialog.py` — Pas Tablosundaki **"Çıkış yolu…"** düğmesinden
  SEÇİLİ pas için açılır. Tablo (№ / referans / ΔX / ΔZ / ilerleme) + 2B önizleme
  (P2, noktalar, eğri, **kırmızı kesikli clearance sınırı**) + Ekle/Sil/Sıfırla/Kaldır.
- **TOHUMLU AÇILIR:** pasın MEVCUT yolunu (gerçek hesaplanmış path'ten, T2 sonrası,
  yay uzunluğuna göre eşit) örnekleyip doldurur → boş sayfa yok. Hesaplanmış yol yoksa
  op'un kendi p3 yönünde kısa düz bir kuyruk.
- **KÖTÜ DÜZENLEME ANINDA REDDEDİLİR (D14):** tablo asla yasadışı değer tutmaz; eski
  değer korunur ve nedeni yazılır. Tek nokta değil TÜM kuyruk yeniden kontrol edilir.
- Ekle/Sil/çapa değiştir işlemleri diğer noktaları YERİNDE BIRAKIR (mutlak konumlarına
  yeniden çapalanıyorlar) — tıklamayla şekil zıplamıyor.
- **D3 grileme:** op'un HERHANGİ bir pasında waypoint varsa `reach`, `pass_angle`,
  `p3_x/p3_z` salt-okunur + çıkış modu satırı bunu söylüyor. Silinmiyor: yol kalkınca
  geri geliyorlar.
- **D12:** waypoint'le biten bir op'tan "Devam ⤵" ENGELLENDİ (nedeni yazılı).
- D10 dışı op'larda "Çıkış yolu…" düğmesi devre dışı + gerekçe gösteriliyor.
- i18n 37 yeni anahtar (EN/TR/ES) — toplam 906 anahtarın hepsi üç dilde çözülüyor.
- help_window EN + TR.

**Doğrulama:** `_test_exit_waypoints.py` 7/7 (saf geometri), `_test_exit_waypoints_engine.py`
26/26 (**waypoint YOKKEN çıktı BİREBİR AYNI** — exit_bow/exit_arc_angle/exit_mid_rotation/
p2_radius kullanan programlar dahil; boş liste ve bozuk veri de no-op), `_test_exit_tail_gui.py`
16/16 (gerçek widget: tohumlama, kabul, RED + değer korunuyor, ekle/sil yerinde bırakma,
çapa değişimi taşımıyor, OK/kaldır, i18n). 10 mevcut paket geçiyor.

**GERİ ALMA:** özellik tamamen veri-güdümlü — `pass_edits[i]["exit_points"]` yoksa hiçbir
kod yolu değişmiyor ("Yolu kaldır" düğmesi bunu yapıyor). Tümüyle geri almak için:
`exit_waypoints.py` + `ui/dialogs/exit_tail_dialog.py` sil, `path_generator`'daki
`if exit_points:` dallarını ve `_waypoint_feed_map` çağrısını kaldır, `pass_table`'daki
düğmeyi ve `program_tab`'daki `_tail_owned`/`_has_exit_waypoints` kullanımlarını çıkar.

**BEKLİYOR:** gerçek pencerede GUI smoke (Pas Tablosu ▸ Çıkış yolu…) + FİZİKSEL doğrulama.
⚠️ Fiziksel denemeden önce: bu, operatörün ham geometri yazabildiği İLK özellik.

---

## 2026-08-26 — P2 fileto nokta sınırı (TODO #99) — `p2_radius_max_points`

**Neden (kullanıcı + operatör, 2026-08-26):** tezgah her noktada duruyor ve yeniden
hızlanıyor (PLC ekibi doğruladı: *"axis decelerates to a stop at every point"* — hız
harmanlama YOK, yay komutu da GELMEYECEK). Sık noktalı P2 filetosu bu yüzden yavaş ve
kesik kesik çalışıyor. Bugüne kadar nokta azaltmanın TEK yolu daha çok pas ekleyip
auto-tune bütçesini paslara bölmekti — dolaylı ve çarpıtıcı.

**Eklenen — opsiyonel, per-op, VARSAYILAN KAPALI:**
- `path_generator.py`
  - `_thin_evenly(pts, n_max)` — YENİ. Nokta dizisini YAY UZUNLUĞUNA göre eşit aralıklı
    seyreltir, iki uç noktayı DAİMA korur. (İndekse göre seyreltmek RDP'nin bıraktığı
    kümelenmeyi taşırdı.)
  - `_decimate_path_for_plc(..., max_fillet_points=None)` — yeni parametre; SADECE
    üç-bölümlü ayrımda (approach / fileto / çıkış) anlamlı, `dec_fillet`'e RDP'DEN SONRA
    uygulanır. RDP hangi noktaların önemli olduğuna, sınır kaç tane olacağına karar verir.
  - `_path_min_clearance(path, op, params)` — YENİ; `measure_min_clearance` içinden
    ÇIKARILDI ve o da artık buna delege ediyor. Metrik TEK yerde — auto-tune guard'ı ile
    #99 kontrolü asla ayrışamaz. Davranış değişmedi (regresyon testi var).
  - `decimate_all_paths(..., params=None)` — `params` verilmezse sınır HİÇ uygulanmaz,
    yani eski çağıranlar birebir aynı. Sınır varsa: sınırlı yolu üret, clearance'ı
    TAM ÇÖZÜNÜRLÜKLÜ yolunkiyle karşılaştır; kötüleşiyorsa sınırı AT ve sınırsız
    seyreltmeyi koru, `last_point_cap_warnings`'a kaydet + log'a yaz.
- `ui/tabs/program_tab.py` — `p2_radius_max_points` defaults/universe(roughing)/labels/
  path_shape bölümü/_BATCH_ELIGIBLE + `p2_radius` altına editör alanı (is_int).
- `i18n.py` — `lbl_p2_max_pts` (EN/TR/ES). 865 anahtarın tamamı üç dilde çözülüyor.
- `ui/dialogs/scl_inspector.py` + `generate_gcode` PLC dalı — `params=` geçiriyor ki
  sınır önizlemede de görünsün.
- `ui/dialogs/help_window.py` — EN + TR bölümleri.

**GÜVENLİK (bu maddenin tek gerçek riski):** az nokta = uzun kiriş; konveks bir filetoda
iki ucu temiz olan bir kiriş köşeyi kesip parçaya dalabilir. Bu yüzden sınır, clearance'ı
düşürüyorsa UYGULANMAZ — clearance değişmezi her zaman kazanır. Kullanıcı kararı: nokta
"reddedilir", sessizce güvenli konuma itilmez.

**KAPSAM:** SADECE PLC/SCL çıktısı. RDP zaten yalnızca `plc_mode` altında çalışıyor
(`path_generator.py:2523`), 3B görünüm ve `.nc` tam çözünürlükte kalıyor → alan
doldurulunca EKRANDA DEĞİŞİKLİK GÖRÜNMEZ. Tooltip ve yardım bunu açıkça söylüyor.

**Doğrulama:** `_test_p2_point_cap.py` 5/5 GEÇTİ — `_thin_evenly` (sayı/uçlar/yay-eşit
aralık), **sınır boşken çıktı BİREBİR AYNI**, güvenliyken uygulanıyor (23→6 nokta,
clearance 2.00→2.00), gouge edecekken reddediliyor (1.98→0.32 yakalandı), ve
`measure_min_clearance` regresyonu. Ayrıca `_test_plc_autotune.py`,
`_test_gcode_not_plc.py`, `_test_exit_mid_curve.py` GEÇTİ.

**GERİ ALMA:** alanı boş bırakmak özelliği tamamen devre dışı bırakır (kod yolu
`_cap <= 0` ile erken çıkar). Tümüyle geri almak için: `decimate_all_paths`'teki sınır
bloğunu kaldır ve `_decimate_path_for_plc`'deki `max_fillet_points` dalını sil;
`_path_min_clearance` ayrıştırması davranış-nötr olduğu için kalabilir.

**✅ GUI SMOKE GEÇTİ (kullanıcı, 2026-08-26).**

### Aynı gün eklendi — güvenlik diyaloğu (kullanıcı isteği)

Motor sınırı reddettiğini `last_point_cap_warnings`'a yazıyordu ama operatöre HİÇBİR
şey söylemiyordu; kullanıcı "güvenlik için bir diyalog gerekli" dedi.

- `ui/main_window.py` `_confirm_point_cap_warnings()` — YENİ. Dışa aktarımda sınır
  reddedilen pasları listeler (op adı, istenen sınır, korunan nokta, clearance
  ne olacaktı). **Dosya adı sorulmadan ÖNCE** çıkar (`asksaveasfilename`'in hemen
  öncesi) — iptal etmek operatöre hiçbir şeye mal olmasın diye. Yes/No: Yine de
  aktar / vazgeç. Hata olursa `True` döner — raporlama hatası dışa aktarımı ASLA
  bloklamaz.
  ⚠️ **BİLEREK "tekrar gösterme" YOK** (clamp/tool-change advisory'lerinden farkı):
  onlar her hesapta tekrarlayan sürekli bir durumu anlatıyor; bu SADECE dışa
  aktarımda ve SADECE gerçekten bir sınır reddedildiğinde çıkıyor. Susturulabilir
  olsa, tam da var olma sebebini ("6 nokta yazdım ama tezgah hâlâ takılıyor")
  gizlerdi.
- `ui/dialogs/scl_inspector.py` — rapora `cap_warnings` eklendi + alt satırda
  `scl_cap_warn` uyarısı. Sınırın etkisinin görülebildiği tek pencere burası,
  dolayısıyla etkisizliğinin açıklanacağı yer de burası.
- `i18n.py` — `msg_cap_warn_title` / `msg_cap_warn_op` / `msg_cap_warn_body` /
  `scl_cap_warn` (EN/TR/ES). 869 anahtarın tamamı üç dilde çözülüyor.

**NOT — diyalog GÜVENLİK KARARI SORMUYOR:** sınır zaten düşürüldü, clearance korundu,
yani aktarılacak program GÜVENLİ. Sorulan şey "istediğiniz akıcılığı vermeyen bir
programı göndereyim mi, yoksa önce geometriyi mi düzelteceksiniz".

**Doğrulama:** `_test_p2_point_cap.py` 6/6 (yeni: uyarı sözlükleri EN/TR/ES'te
eksiksiz formatlanıyor — diyalog i18n'i doğrudan bu dict'lerden besliyor).
Düzenlenen 6 dosya `py_compile` ile derleniyor; uyarı yokken `True` dönüyor
(dışa aktarım engellenmiyor).

**BEKLİYOR:** diyaloğun gerçek pencerede GUI smoke'u (reddedilen bir sınır kurup
SCL export) + fiziksel tezgah denemesi (asıl amaç akıcı hareket).

---

## 2026-08-24 — "Özel Komutlar" → "M kodu ekleme" (TODO #93) + kaçan 3 EMS metni (v1.019 içinde)

**Neden (#93, kullanıcı 2026-07-30):** operatörler "Custom Commands" başlığını
"M kodlarımı buraya ekliyorum" diye okumuyor. Tablo pratikte M-code giriş noktası,
başlık da onu söylemeli.

**Değişen — SADECE GÖRÜNÜM KATMANI:**
- `i18n.py` `frm_custom_cmds` → EN "Adding M code" / TR "M kodu ekleme" /
  ES "Añadir código M". Tabloyu ADIYLA işaret eden 3 metin de güncellendi:
  `orc_footer` (export uyarısı), `lbl_cyl_visual_info` (arka destek silindiri notu),
  `lbl_mcode_info` (M-code tanımları açıklaması).
- `ui/dialogs/help_window.py` EN+TR: "M-CODES (custom commands)" → "M-CODES",
  bölüm etiketi "Custom Commands" → "Adding M code" / "Özel Komutlar" →
  "M kodu ekleme" (yardım penceresi güncelleme kuralı).

**DOKUNULMADI (bilerek):** `custom_commands` params/settings ANAHTARI aynı kaldı →
şema, `.ssp`, makine profili, G-code/SCL çıktısı BİREBİR aynı. `changelog.py`'daki
eski sürüm girdileri de aynı bırakıldı — geçmiş sürümleri anlatıyorlar, o sürümlerde
başlık gerçekten "Özel Komutlar"dı.

**Aynı oturumda: rebrand'de KAÇAN 3 kullanıcı-görünür "EMS SoftSpinner" metni.**
Kullanıcı üstteki siyah şeriti fark etti; arayınca 3 yer çıktı:
- `ui/main_window.py:629` — üstteki siyah başlık şeridi (sürüm etiketi sağda).
- `ui/dialogs/machine_selector.py:34` + `:66` — açılıştaki makine/lisans penceresi;
  bu MÜŞTERİNİN GÖRDÜĞÜ İLK EKRAN, en kötü kaçak buydu.
- `make_admin_license.py:2` — docstring (iç araç).
`machine_loader.py:161` "EMS Spinning Lathe #1" (EMS'in gerçek makine adı),
`build_machine_info.py` `EMS_MachineInfo.exe` ve `main_window.py:1111`
`EMS_Spinning.nc` varsayılan dosya adı BİLEREK bırakıldı — bunlar ürün adı değil.

**Doğrulama:** 864 i18n anahtarının üçü de EN/TR/ES'te çözülüyor (eksik yok);
dokunulan 5 dosya `py_compile` temiz. **✅ GERÇEK PENCEREDE GUI SMOKE GEÇTİ
(kullanıcı, 2026-08-24)** — yeni "M kodu ekleme" başlığı, siyah şeridin gitmiş
olması ve açılış penceresindeki "SoftSpinner" adı birlikte doğrulandı.

**Geri alma:** `i18n.py` `frm_custom_cmds` değerini "Custom Commands"/"Özel Komutlar"/
"Comandos Personalizados" yap; diğer 3 metni ve help_window etiketlerini geri çevir.
Kod mantığı değişmediği için başka bir şey gerekmez.

**Devamı — üstteki SİYAH ŞERİT KALDIRILDI (kullanıcı kararı):** ad + sürüm zaten
pencere başlığında, sürüm ayrıca kenar çubuğunda (`main_window.py:803`) var idi →
aynı iki bilgi ÜÇ yerde, her ekranda 26px dikey yer götürüyordu. `_setup_layout`
başındaki `frame_header` bloğu (5 satır) silindi, yerine neden-açıklaması yorum
kondu. `frame_header` başka HİÇBİR yerde geçmiyordu (grep ile doğrulandı) →
temiz silme; `APP_VERSION` importu hâlâ 81/281/803'te kullanılıyor.
Doğrulama: `py_compile` temiz + AST kontrolü (`frame_header` kaynakta yok,
`_setup_layout` durum çubuğunu ve panelleri hâlâ pack ediyor).
**Geri alma:** `ui/main_window.py:625` civarındaki yorumu şu 5 satırla değiştir:
`frame_header = tk.Frame(self, bg="#222222", height=26)` / `.pack(side="top", fill="x")` /
`.pack_propagate(False)` / iki `tk.Label` (sol: "SoftSpinner", sağ: `f"v{APP_VERSION}"`).

---

## 2026-08-24 — EXE ADI SpinningCam → SoftSpinner (v1.019 içinde)

**Neden:** Ürün adı SoftSpinner oldu; derlenen exe hâlâ SpinningCam.exe idi.
EMS'i ETKİLEMEZ: `run.bat` KAYNAKTAN çalıştırıyor (`python main_tk.py`), exe adına
hiç dokunmuyor. Bugün exe'yi çalıştıran kimse yok → en ucuz an.

**TUZAK — `.spec` DOSYASI KULLANILMIYOR:** `build_exe.py` PyInstaller'ı KENDİ
argüman listesiyle çağırıyor (`--name=...`), `SpinningCam.spec`'i hiç okumuyor.
Sadece spec'i düzenlemek HİÇBİR ŞEY yapmazdı. Spec yine de senkronlandı +
başına "KULLANILMIYOR" notu eklendi (silinebilir, ayrı karar).

**Değişiklik:** ad artık TEK yerde — `packaging_manifest.APP_NAME = "SoftSpinner"`
(zaten build'in tek doğruluk kaynağı, hem `build_exe.py` hem `check_packaging.py`
onu `M` olarak import ediyor). Önceden literal bu iki dosyada 8 ayrı yerde geçiyordu.
- `build_exe.py`: taskkill, dist_dir, `--name`, 3 çıktı satırı → `M.APP_NAME`
- `check_packaging.py`: exe yolu, varsayılan dist_dir, başlık → `M.APP_NAME`
- `SpinningCam.spec`: iki `name=` alanı
Ayrıca marka süpürmesinde atlanan iki kullanıcı-görünür metin:
- `export_manager.py:73` PDF başlığı "SpinningCam - Operation Sheet" → SoftSpinner
  (bu PDF operatöre basılıp veriliyor)
- `explain.py:30` hata mesajı

**PROJE KLASÖRÜ DEĞİŞMEDİ** — hâlâ `SpinningCam/`. Repo/klasör adını değiştirmek
git remote, klonlar ve `build_exe.bat` yolunu kırar; ayrı ve gereksiz bir iş.

**BİLEREK DOKUNULMADI — `export_manager.py:211`
`program_title: str = "SpinningCam Program"`:** bu metin PLC REÇETE BAŞLIĞINA
gidiyor (`recipe_to_scl.py:754`, 20 karaktere kırpılıyor) ve makine HMI'ında
görünüyor. Normal akışta operatör başlığı zaten soruluyor
(`ui/main_window.py:1326`), yani bu sadece yedek varsayılan. Reçeteye giden bir
şeyi marka temizliği için sessizce değiştirmek DOĞRU DEĞİL — KULLANICI KARARI.

**Doğrulama:** `check_packaging.py` statik GEÇTİ ("=== SoftSpinner packaging
check ==="); derleme temiz. **GERÇEK BİR `build_exe.bat` ÇALIŞTIRMASI BEKLİYOR** —
exe adı ancak derlenince kanıtlanır.

**Geri alma:** `packaging_manifest.APP_NAME` → `"SpinningCam"` (tek satır).

---

## 2026-08-24 — ÜRÜN ADI "EMS SoftSpinner" → "SoftSpinner" (v1.019 içinde)

**Neden:** Ürün küresel olarak satılacaksa EMS'in adıyla satılamaz. Ad KULLANICININ
kendi buluşu (EMS sadece kullandı), TMview'da (sınıf 9) kayıt YOK → "SoftSpinner"
tek başına serbest. Karar: TEK program herkese; sürüm/edition bayrağı YOK.

**Değişiklik (sadece metin — davranış değişmedi):**
- `ui/main_window.py:81` pencere başlığı
- `i18n.py`: `help_win_title`, `about_text` (EN/TR/ES)
- `i18n.py`: 3 lisans mesajı "EMS ile iletişime geçin" → "tedarikçinizle iletişime
  geçin" (`msg_lic_unsigned_body`, `msg_lic_tampered_body`, `msg_mac_mismatch_body`)
- `ui/dialogs/help_window.py`: EN + TR giriş paragrafı
- `machine_info.py`: başlık, etiket ve "değerleri EMS'e gönderin" → "tedarikçinize
  gönderin" (bu araç MÜŞTERİDE çalışıyor, o yüzden kapsamda)

**BİLEREK DEĞİŞTİRİLMEDİ:** `license_manager.py` / `packaging_manifest.py` /
`license_generator.py` içindeki EMS geçen satırlar KOD YORUMU (özel anahtarı kimin
tuttuğunu anlatıyor); `make_admin_license.py` shiplenmeyen geliştirici aracı;
`machine_loader.py:161` "EMS Spinning Lathe #1" GERÇEKTEN EMS'in makinesinin adı.

**Exe adı (`SpinningCam.spec`) DEĞİŞTİRİLMEDİ** — ayrı karar. EMS `run.bat` ile
KAYNAKTAN çalıştırıyor (`python main_tk.py`), exe adı onları etkilemiyor.

**Doğrulama:** üç dilde render edildi; `i18n.STRINGS` taramasında kullanıcıya görünen
"EMS" KALMADI; derleme temiz.

**Geri alma:** yukarıdaki dosyalarda "SoftSpinner" → "EMS SoftSpinner",
"tedarikçiniz/your supplier" → "EMS".

---

## 2026-08-24 — HAKKINDA KUTUSU CANLI SÜRÜMÜ GÖSTERİYOR (v1.019 içinde)

**Neden:** `about_text` sürümü metnin İÇİNE gömülüydü ("V1.002") — 17 sürüm boyunca
bayat kaldı. Başlık çubuğu, kenar çubuğu ve başlık etiketi zaten `APP_VERSION`
kullanıyordu (`ui/main_window.py:81, 631, 805`); sadece Hakkında kutusu literaldi.

**Değişiklik:** `i18n.py` `about_text` → `V{v}` (EN/TR/ES) + çağrı yerinde
`.format(v=APP_VERSION)` (`ui/main_window.py:281`). `APP_VERSION` zaten satır
18'de import ediliyordu.

**Doğrulama:** üç dilde de V1.019 basıyor; `i18n.STRINGS` taraması sonrası başka
gömülü sürüm literali YOK. Sürüm artırılmadı — 1.019 henüz exe olarak dağıtılmadı.

**Geri alma:** `{v}`'yi sabit metne çevir ve `.format(...)` çağrısını sil.

---

## 2026-08-23 — TAKIM LİSTESİNDE Rr SÜTUNU + KALİBRESİZ İŞARETİ (v1.019)

**Neden:** Kalibresiz bir takım (`r_tool: null`) sessizce ham disk `radius`'una
düşüyor (`main.py:385`) VE hemen altındaki dalma (gouge) kontrolü sadece `r_cal is
not None` iken çalıştığı için tamamen atlanıyor (`main.py:398`). İkisi de görünmez.
Tespit: bu makinedeki AKTİF programın 5 operasyonunun tamamı (T004/T005/T006/T007)
kalibresiz takım kullanıyor — sayılar `radius`'tan geliyor. Bu YANLIŞ olmayabilir
(2026-07-02 saha kanıtı: T0103 için doğru r_tool ≈ STEP radius'a EŞİTTİ), ama
uygulama "kalibre edildi ve radius'a eşit" ile "hiç kalibre edilmedi" arasını
ayırt edemiyor, operatör de ayırt edemiyor.

**Değişiklik (SADECE GÖRÜNÜRLÜK — davranış değişmedi):**
- `ui/dialogs/tool_manager.py`: ağaca salt-okunur `Rr` sütunu + `_rr_text()`.
  Kalibre ise `74.31`, değilse `⚠ 44.56 (kalibresiz)` — gösterilen sayı yolun
  gerçekten kullanacağı `radius`.
- `i18n.py`: `tm_rr_uncal` (EN/TR/ES).
- `ui/dialogs/help_window.py`: "RADIUS vs Rr" bölümü (EN + TR).

**DİKKAT — `cols` tuple'ına EKLENMEDİ, bilerek:** `cols` hem ağacı hem alttaki
editör girdilerini kuruyor ve `on_select` ona göre zip'liyor. Yeni sütun ayrı bir
`tree_cols = cols + ("Rr",)` ile eklendi; sona eklendiği için `vals[0]`=ID ve
5-elemanlı zip bozulmuyor (2026-07-07'deki "Sel sütunu values kayması" tuzağı).

**`r_tool = 0.0` KALİBRESİZ SAYILMAZ:** açık `is not None` testi — `or` deyimi
kullanılmadı; 0.0 geçerli bir kalibre değeri (kod tabanının mevcut kuralı).

**Engellemez:** ne export ne hesap durur. Kullanıcı "sadece görünür olsun,
export'a dokunma" seçeneğini seçti; uyarı/blok seçenekleri REDDEDİLDİ çünkü aktif
programın 5 operasyonu da bloklanırdı.

**Test:** `_rr_text` gerçek `tools.json` ile EN/TR + 5 sınır durumu doğrulandı;
`_test_missing_tools.py` 16/16. `_test_tool_io.py` KIRIK ama ÖNCEDEN kırık —
T006/T007 kesme takımlarının `step_file`'ı yok, test her takımın STEP çözmesini
şart koşuyor; bu değişiklikle ilgisiz. GUI smoke testi kullanıcı tarafından GEÇTİ.

**Geri alma:** `tree_cols` → `cols` ve `refresh()` içindeki `self._rr_text(tool)`
argümanını sil.

---

## 2026-08-17 — REÇETE ARTIK SIFIRA GİTMEKLE BAŞLAMIYOR (v1.019 ile sürümlendi)

**Neden:** Kullanıcı sordu — dışa aktarılan reçete AYNI iki satırla başlıyor, ikisi de
sıfır konumuna rapid. Makine her çalıştırmadan ÖNCE home yaptığı için bu iki satır en
iyi durumda no-op; operatör içeri jog etmişse veya başlangıç silindiri rulonu
oynatmışsa iş başlamadan rulonu GERİ sıfıra çekiyor.

**Kök neden:** `generate_gcode` program başında kademeli `G0 Z<home>` + `G0 X<home>`
yazıyor (G-code home geleneği — pasa giriş hareketi çapraz olduğu için kontrolün
bilinen bir başlangıç noktasına ihtiyacı var). Profillerde `origin_use_home` açık
olduğu için ikili tam olarak `X0 Z0`'a dönüşüyor, PLC reçetesinde her satır mutlak
X+Z taşıdığından tek eksenli iki hareket İKİ AYNI `CMD=0` satırına çöküyor.

**Değişiklik:** `generate_gcode(..., for_recipe=False)` yeni parametresi. `True` ise
o iki satır YAZILMAZ. `.nc` çıktısı BİREBİR AYNI kalır (`main.py` zaten oradan geçer).
`for_recipe=True` geçen 4 çağrı: `ui/main_window.py:1272` + `:1386` (SCL export),
`export_manager.py` `auto_fit_plc_tolerance._eval` (satır bütçesi gerçek export ile
aynı sayıyı görmek ZORUNDA), `ui/dialogs/scl_inspector.py`.

**DİKKAT — `plc_mode`'a bağlanmadı, bilerek:** `plc_mode` sadece "seyreltme yap"
demek, "çıktı PLC'ye gidiyor" demek DEĞİL. `machines/ID112-1.default.json` `plc_mode:
0.0` ile geliyor (tolerans 0.01) ama SCL export ediyor → `plc_mode`'a bağlamak tam
olarak o makineyi düzeltmeden bırakırdı. Test bunu pinliyor.

**Etki:** Reçete 2 satır kısaldı → tüm global indeksler 2 kaydı, `CMD=99` END
işaretçisi geriye kaydı, başlık sağlaması DEĞİŞTİ (10×100 parça sabitleri aynı;
ikisi de hesaplanıyor, sabit değil). Makinede doğrulanan 1383 örneği ve PLC'de
duran eski reçeteler kendi eski sağlamalarını taşımaya devam eder.
**Program Sonu park hareketi (path_generator ~2958) DOKUNULMADI** — o ikili gerçek
hareket (son pasın bittiği yerden kademeli Z-sonra-X), çift değil.
M40/program_start özel komutları bu bloktan SONRA yazılıyor, yani reçetede artık
silindir dizisi ilk çalışan şey.

**Test:** `_test_program_start_recipe.py` (14/14). Regresyon 14/16 yeşil; kırık ikisi
(`test_path_generator.py::test_empty_operations_list`, `_test_real_end_z.py`) HEAD'de
zaten kırık, bu değişiklikle ilgisiz. **MAKİNEDE FİZİKSEL DOĞRULAMA BEKLİYOR.**

**Geri alma:** `path_generator.py` içinde `if not for_recipe:` → `if True:` yeterli
(çağrı yerleri zararsız kalır).

---

## 2026-08-14 — SCL BAŞLIK SAĞLAMASI (checksum)

**Neden:** PLC ekibinin ikinci mektubu (`letter_spinningcam_recipe_checksum.md`).
Parça doğrulaması her satırın YAZILDIĞINI kanıtlıyor (staging satırlarının `CMD`'si
`16#FF` ile zehirleniyor, üzerine yazılmak ZORUNDA) ama DOĞRU verinin geldiğini
kanıtlayamıyor. Üç hata tipi bu kontrolden geçiyor: eksiksiz ama BAYAT bir parça
(eski flash imajı), yanlış sırayla/adımla birleştirilmiş parçalar (yani geçen
mektubun "tehlikeli" satırı), ve `CMD`'si gelip `X`/`Z`/`F`'i gelmeyen satır
(12 bayttan sadece 1'i doğrulanıyordu).

**Değişiklik:**
1. `recipe_to_scl.py` `recipe_checksum()`: iki 32-bit akümülatör, 2³²'de doğal
   taşma (modulo YOK — bu CPU'da bölme en pahalı işlem), float YOK.
   `sumB` her satırı KONUMUYLA ağırlıklandırır → permütasyon sonucu değiştirir;
   `LineCount` XOR'a katılır → kesilmiş reçete tesadüfen tutmaz.
   **Mutabakat: mektubun örneği 1383 döndü** (ara akümülatörler de birebir).
2. Emisyon: `Header.ProvidesChecksum := TRUE;` + `Header.Checksum := <n>;`,
   `ToolAngle_List`'ten SONRA (mektup: yeni alanlar struct'ın SONUNA).
3. `check_scl_geometry()` sağlamayı dosyadan yeniden hesaplayıp karşılaştırıyor —
   `--check` artık tek bir bozuk `F` değerini bile yakalıyor (geometri kusursuz
   olsa bile). Sağlama yoksa UYARI verir, hata değil.
4. Kaçış kapağı: `emit_checksum=False` / CLI `--no-checksum`. **Gerekli olabilir:**
   PLC'nin `RecipeHeader` UDT'si iki alanı almadan bu dosyalar TIA'ya IMPORT
   EDİLEMEZ. PLC tarafı `ProvidesChecksum=FALSE`'ı kabul edip kontrolü atlıyor.
5. Sağlama değeri export bitiş mesajında gösteriliyor (`msg_scl_checksum_line`) —
   `16#0316` ile reddedilen bir yüklemede bildirilecek sayı budur.

**X ve Z BİLEREK dışarıda:** IEEE-754 `Real`; CAM float64, PLC float32 hesaplar.
Değer tabanlı her şema (`ROUND(X*1000)` dahil) er geç GEÇERLİ bir reçetede
uyuşmazlık verir; boşuna öten alarm, gerçek olduğu gün de yok sayılır. Mektup
ayrı bir `ChecksumXZ` (ham bit deseni) öneriyor — İSTENİRSE ayrı alan olarak,
asla `Checksum`'a katılmadan. ŞU AN UYGULANMADI.

**SÜRÜM:** Kullanıcı kararıyla **1.018'de KALDI** — ayrı bump YOK. 1.018 henüz
müşteriye çıkmadığı için sağlama da onun içeriğine dahil; `changelog.py`'deki
1.018 girdisine bir madde eklendi ki sürümün anlattığı şey gerçekle örtüşsün.

**Geri almak için:** `--no-checksum` (CLI) veya `emit_checksum=False`.

**Test:** `_test_recipe_checksum.py` — 29/29 GEÇTİ (mektubun örneği + ara
akümülatörler; sıra-duyarlılık, parça permütasyonu, kesilme, tek `F`/`Param`
değişimi; padding kapsam DIŞI; 2³² taşması; X/Z farklı ama CMD/Param/F aynı →
AYNI sağlama; doğrulayıcının yanlış/eksik sağlamayı reddetmesi; `--no-checksum`
ve legacy yolları). **DOĞRULANDI (2026-08-14):** PLC UDT'ye alanları ekledi,
TIA import + makinede çevrim sorunsuz — 16#0316 YOK.

---

## 2026-08-14 — SÜRÜM 1.018

`version.py` → `1.018` + `changelog.py` 1.018 girdisi (5 operatör-dilinde madde:
parçalı reçete + yeni düzen penceresi + .ssp makine ayarı sorusu + kütüphanede
olmayan takım engeli + reçete başına ayrı isim/slot uyarısı). Bu oturumun üç
değişikliğini kapsıyor (aşağıdaki üç girdi).

**NOT:** Sürüm önce bilerek ertelenmişti (PLC teyidi bekleniyordu), kullanıcı
kararıyla commit öncesi artırıldı. **TIA import 2026-08-14'te DOĞRULANDI**;
geometri 10 x 100'de kaldı, yani bu sürüm makinenin çalıştırdığı formatı
anlatıyor. Sağlama (checksum) da bilerek 1.018'in içinde — ayrı bump YOK.

---

## 2026-08-14 — KÜTÜPHANEDE OLMAYAN TAKIM DIŞA AKTARMAYI ENGELLİYOR

**Neden:** Makine ayarları soruşturmasında çıkan kör nokta. `sync_operation_r_tools`
bulamadığı takımı ATLIYOR (`tl is None: continue`) — yani o operasyon .ssp'nin
içinde kayıtlı `r_tool`'u, yani BAŞKA bir makinede kalibre edilmiş merdane
erişimini kullanmaya devam ediyor. Erişim = clearance olduğu için sonuç sessiz
bir dalma (gouge) ya da çarpışma. Takımla ilgili diğer her şey kütüphaneden
kendini düzeltiyor; bu tek durum düzeltemiyor, çünkü düzeltilecek kaynak yok.

**Değişiklik:**
1. `main.py` `missing_library_tools()`: AKTİF operasyonlardan `tool_id`'si
   kütüphanede olmayanlar → `[{tool_id, ops, r_tool}]`, ilk görülme sırasında.
   Pasif op'lar atlanır (zaten yola çıkmıyorlar). Kütüphane HİÇ yüklenmemişse
   boş döner — kimseyi kilitlemez.
2. `ui/main_window.py` `_blocked_by_missing_tools()`: takımı, dosyada kayıtlı
   erişimi ve onu kullanan operasyonları adıyla sayan bir hata penceresi; taret
   kontrolüyle aynı üslup. Hem `save_gcode_logic` hem `export_scl_action`
   başında çağrılıyor — dosya oluşmadan, isim/düzen pencerelerinden ÖNCE.
   .nc de engelleniyor çünkü bayat erişim takım YOLUNU bozar, sadece reçeteyi değil.
3. i18n: `mt_title` / `mt_body` / `mt_row` / `mt_no_reach` (EN+TR+ES).
4. `help_window` EN+TR yeni bölüm.

**Geri almak için:** iki export fonksiyonundaki `_blocked_by_missing_tools()`
çağrısını kaldırın (kontrol kalır, engelleme kalkar).

**Test:** `_test_missing_tools.py` — 16/16 GEÇTİ (tespit + gruplama + op adı /
tip-numara yedeği; pasif op, `tool_id`'siz op, BOŞ kütüphane ve op'suz program
ENGELLEMEZ; mesaj 3 dilde takım+erişim+op adlarıyla render oluyor).
**BEKLİYOR:** gerçek pencerede GUI smoke.

---

## 2026-08-14 — .ssp AÇARKEN MAKİNE AYARLARI ARTIK SORULUYOR (saha olayı)

**Neden:** Operatör eski bir programı açtı ve PLC satır limiti (ve onunla birlikte
her makine ayarı) o programın kaydedildiği güne geri döndü. Kök neden:
`save_project` (`main.py`) TÜM `params` sözlüğünü dosyaya yazıyor — 50 makine
anahtarının 43'ü dahil — ve `load_project` bunu SÜZMEDEN `params.update()` ile
geri uyguluyordu. Dahası, sonrasında Makine sekmesinde herhangi bir alana
dokunulunca `on_param_change` → `autosave_machine_profile` bayat değerleri
`machines/<id>.json`'a KALICI olarak yazıyordu. Yeniden başlatınca düzelmiş
görünmesinin sebebi: açılışta makine profili `params`'ın üzerine uygulanıyor —
yani autosave tetiklenmediyse kendi kendini onarıyordu.

**Değişiklik (kullanıcı kararı: sadece makine ayarları sorulsun, varsayılan
"benimki"):**
1. `machine_loader.py`: `diff_machine_params()` (yalnızca `MACHINE_PROFILE_KEYS`,
   dosyada BULUNAN anahtarlar; sayısal/bool/liste farkları `_same_value` ile
   normalize edilir → JSON gidiş-dönüşü fark SAYILMAZ) + `strip_machine_params()`.
2. `main.py` `load_project(filepath, on_machine_conflict=None)`: makine anahtarları
   dosyadan ARTIK UYGULANMIYOR; sadece operatörün açıkça kabul ettiği satırlar
   geri yazılıyor. Geri çağırma verilmezse (headless, eski PyVista düğmeleri)
   sessizce "hepsi benimki" — güvenli taraf. Geri çağırma `None` dönerse yükleme
   iptal edilir.
3. `ui/dialogs/project_params_diff.py` (YENİ): Ayar | Sizinki | Programdaki |
   Kullanılacak tablosu. Her satır "Benimki"de başlar (okumadan Tamam = hiçbir şey
   değişmez); satıra tıklama/Boşluk ile değişir; "Hepsi benimki" / "Hepsi
   programdaki" toplu düğmeleri; "Açma" = yüklemeyi iptal. Etiketler Makine
   sekmesindeki mevcut i18n etiketlerinden gelir; liste/sözlük değerler "n kayıt"
   olarak özetlenir.
4. `ui/main_window.py` `open_project_action` pencereyi geri çağırma olarak veriyor.
5. NOT: `save_project` makine anahtarlarını yazmaya DEVAM ediyor — bilerek.
   Karşılaştırmanın "programdaki değer" tarafı oradan geliyor; artık sessizce
   uygulanmadığı için zararsız.

**Geri almak için:** `ui/main_window.py`'de `on_machine_conflict=` argümanını
kaldırın (pencere hiç açılmaz, makine ayarları yine korunur). Eski "program
kazanır" davranışına dönmek için `load_project`'teki `strip_machine_params`
çağrısını kaldırın — ÖNERİLMEZ, saha olayının kökeni budur.

**Test:** `_test_project_machine_params.py` — 21/21 GEÇTİ (fark tespiti, JSON
gidiş-dönüşü, `True` ≠ `1.0`, eski programda makine anahtarı yoksa hiç sormama,
varsayılan/hepsini-al/tek-satır/iptal yolları, program geometrisinin HER ZAMAN
uygulanması, eski davranışın regresyon nöbeti). Pencere EN+TR headless sürüldü.
**BEKLİYOR:** gerçek pencerede GUI smoke.

---

## 2026-08-14 — SCL EXPORT: parçalı reçete dizileri (`Lines1..LinesN`)

**Neden:** PLC ekibinin mektubu (`letter_spinningcam_chunked_recipes.md`,
2026-08-14). `READ_DBL` bu CPU'da ~12 KB'lık bloğu GÜVENİLİR ŞEKİLDE
getirmiyor: `RET_VAL = 0` + `BUSY = FALSE` (yani "başarılı") dönerken hedefte
delikler kalıyor — 2026-08-13'te sahada iki kez gözlendi (bir kez sadece ~850.
satırdan sonrası, bir kez ~200 civarı + gerisi sıfır). 38 satırlık programda
eksik END markerı PLC'yi durdurdu; 999 satırlıkta END marker gelen bölgeye
denk geldiği için makine ÇALIŞTI ve ~900 sıfır-uzunluklu hareketi X0/Z0'da
yaptı. Artık reçete parça parça çekiliyor; `READ_DBL`'in `VARIANT` kaynağı
DERLEME zamanında çözüldüğü için dilim/değişken indeks kabul etmiyor — bir
alt-aralık ancak KENDİ bildirimi ise aktarılabilir. Bölme bunun için.

**Değişiklik:**
1. `recipe_to_scl.py`:
   - `chunk_geometry()` (saf, test edilebilir): global satır g →
     `Lines[(g // m) + 1][g % m]`; kapasite tam sayıda diziye YUKARI yuvarlanır
     (yarım dizi = diğerlerinden farklı uzunlukta bir parça demek olurdu).
   - `generate_scl(..., chunk_size=100)` → `Lines1..LinesN` bildirimleri +
     `// CHUNKS: n x m` başlık satırı (PLC tarafı bunu parse ediyor) + parça
     başına bölüm yorumu. `chunk_size=0` eski tek `Lines` dizisini üretir.
     `Header.LineCount` GLOBAL saymaya devam eder; `CMD := 99` END markerı yine
     global `LineCount-1`'de, sadece kendi parçasının adı altında.
   - `check_scl_geometry()` + `generate_scl`'in KENDİ çıktısını doğrulaması:
     tutmazsa `ValueError('GEOMETRY:...')` ve dosya HİÇ YAZILMAZ. Sebep: doğru
     dizi sayısı + YANLIŞ parça boyutu TIA'da sorunsuz derlenir ve reçeteyi
     karışık birleştirir; derleyici de, sonraki hiçbir adım da yakalamaz.
   - CLI: `--chunk-size`, `--array-size`, `--check dosya.scl` (doğrulayıcı).
2. `ui/dialogs/scl_layout.py` (YENİ): dışa aktarımda tek pencere — toplam
   kapasite + parça boyutu, CANLI önizleme ("Lines1..Lines10 : Array[0..99] —
   10 x 100 = 1000 eleman / END → Lines3[53]") ve PLC'nin beklediği düzenden
   (10 × 100) sapınca uyarı. Eski "dizi boyutu" askstring'inin yerini aldı.
3. `ui/main_window.py` `export_scl_action`: yeni pencere; `chunk_size` export'a
   geçiriliyor ve `params["scl_chunk_size"]` olarak hatırlanıyor (makine
   profiline yazılır — geometri PLC'nin özelliği, tek bir programın değil).
   Ayrıca mektubun 4. ve 5. maddeleri: DB adındaki slot numarası dosya adıyla
   uyuşmazsa UYARIR (import yanlış programın üzerine yazardı) ve program
   başlığı varsayılanı artık slot'tan türer ("Program 5") — her reçete için
   aynı 'SpinningCam Program' değil.
4. `main.py` varsayılan `scl_chunk_size: 100`; `machine_loader.MACHINE_PROFILE_KEYS`
   + `packaging_manifest.CRITICAL_MODULES` güncellendi.
5. Doküman: `CAM_INTERFACE_SPEC.md` §3.1 güncellendi (eski şablon hâlâ
   `'TRUE'`/`VERSION 0.1`/UNLINKED'siz idi) + yeni §3.2 (parça geometrisi,
   uyuşmazlık tablosu); `help_window` EN+TR; `CODE_NAVIGATION.md`.

**Geri almak için:** Dışa aktarım penceresinde parça boyutuna `0` girin (tek
`Lines` dizisi, eski davranış). Kalıcı için `main.py`'de `"scl_chunk_size": 0`.

**Test:** `_test_scl_chunks.py` — 40/40 GEÇTİ. Mektuptaki eşleme örnekleri
(0→Lines1[0], 100→Lines2[0], 207→Lines3[7], 998→Lines10[98]), 50 × 20'ye
küçültme, eski tek-dizi yolu, 1000 satırı aşan zorlanmış program; ve
doğrulayıcının bozuk dosyaları REDDETMESİ (yanlış parça boyutu, eksik dizi,
satır boşluğu, kayıp END markerı, yanlış LineCount). Mevcut paketler de geçiyor:
`_test_tool_table.py`, `_test_scl_inspector.py`, `_test_gcode_not_plc.py`,
`check_packaging.py`. Pencere headless sürüldü (canlı önizleme + kilitli
kapasite + geçersiz girdi → OK devre dışı).

**DOĞRULANDI (2026-08-14):** TIA import + makinede çevrim sorunsuz; geometri
varsayılan 10 x 100'de kaldı. Test dosyası `DB_RecipeProgram9_checksum_test.scl`
gönderildi. KALAN: gerçek pencerede GUI smoke (kullanıcı doğrulaması bekliyor).

---

## 2026-08-07 — SÜRÜM 1.017 + "sürüm artırmayı unutma" kancası

**Neden:** Aşağıdaki 2026-08-06 SCL değişikliği commit+push edildi ama
`version.py` 1.016'da kaldı — yani müşteri açısından format değişikliği
sürümsüz gitti (eski .scl'ler geçersizken kullanıcı bunu changelog'da göremezdi).

**Değişiklik:**
1. `version.py` → `APP_VERSION = "1.017"`; `changelog.py`'ye 1.017 girdisi
   (yeni DB formatı + "online izlenemez normaldir" + dizi boyutu uyarısı).
2. Yeni Stop kancası `.claude/hooks/version_bump_check.py` +
   `.claude/settings.json` `hooks.Stop`: son `version.py` commit'inden BU YANA
   sevk edilebilir kod (.py/.json; docs, `backup/`, `tool_geometry/`, `_diag*`,
   `_test*`, `settings.json` HARİÇ) değiştiyse oturum başına BİR KEZ sorar.
   Sessiz geçer: değişiklik yoksa, sadece dokümansa, ya da o oturumda zaten
   bump yapıldıysa çıktı üretmez.

**Geri almak için:** `.claude/settings.json` içindeki `hooks` bloğunu sil
(kanca dosyası kalabilir, tek başına çalışmaz).

**Test:** kanca pipe-test edildi — mevcut ağaçta doğru 3 dosyayı yakaladı
(`i18n.py`, `recipe_to_scl.py`, `ui/dialogs/help_window.py`); marker (aynı
oturum tekrar), `stop_hook_active` döngü koruması ve boş stdin yolları sessiz
çıkış verdi.

---

## 2026-08-06 — SCL EXPORT: yük-belleği (load memory) reçete DB formatı

**Neden:** Saha devreye alma (2026-08-04) PLC tarafını değiştirdi — reçete DB'leri
artık SADECE yük belleğinde duruyor, FB_Process seçileni `READ_DBL` ile
`DB_SelectedRecipe`'e kopyalıyor. Yeni beklenen blok formatı projedeki
`02b_RecipePrograms.scl` başlığında belgeli. CAM export'u eski formatı
(`S7_Optimized_Access := 'TRUE'`, UNLINKED yok, değişken dizi boyu) üretiyordu —
optimize DB `READ_DBL` tarafından REDDEDİLİR, UNLINKED eksikliği ise SESSİZCE
iş belleği tüketir.

**Değişiklik (`recipe_to_scl.py` `generate_scl`):**
1. `{ S7_Optimized_Access := 'FALSE' }` (READ_DBL aynı erişim tipi ister;
   optimize DB STRUCT içeremez)
2. `UNLINKED` eklendi — `NON_RETAIN`'den ÖNCE (sıra kritik: ters sıra TIA V17'de
   blok üretmez; satır eksikse sessiz)
3. `VERSION : 0.2`

**Dizi boyutu (2026-08-07 KULLANICI KARARI — dinamik KALDI):** İlk uygulamada
dizi sabit `Array[0..999]` yapılmıştı (02b: "Must match DB_SelectedRecipe
exactly"); kullanıcı esnekliği geri istedi → `custom_array_size` + export'taki
"Reçete Database Boyutu" sorusu + auto-tune hedef boyutlandırması GERİ GELDİ,
eski davranışla birebir (varsayılan/minimum 1000). Soru metnine ve help'e uyarı
eklendi: 1000 dışı bir boyut PLC tarafında da eşleştirilmezse READ_DBL kopyası
STATE_RECIPE_LOAD'da başarısız olur.

**UI/i18n:** `dlg_array_prompt` (EN/TR/ES) artık DB_SelectedRecipe uyarısı
içeriyor. Help (EN+TR SCL bölümü): yük-belleği bloğu + "online izlenemez
normaldir" + dizi boyutu uyarısı.

**Geri almak için:** `generate_scl`'de attribute bloğunu eski haline döndür
(`'TRUE'`, `VERSION : 0.1`, UNLINKED'i sil) — ama 2026-08-04 sonrası PLC
projesiyle ESKİ format çalışmaz.

**Test:** `_test_tool_table.py` 7/7 PASS; attribute-sırası + dinamik dizi
doğrulaması scratchpad'de headless PASS. GUI smoke + gerçek TIA import
DOĞRULAMASI BEKLİYOR.

---

## 2026-08-03b — KALİBRASYON "Apply" DÜĞMELERİ: değer kutuya ULAŞMIYORDU (+ sessiz geri alma) (v1.016)

**Kullanıcı raporu:** "Kalibrasyon penceresindeki düğmeler, özellikle önerilen X/Z
değerini ilgili girdiye yazması gereken düğmeler" kontrol edilsin.

**BULGU 1 — bayat Tk değişkeni (5 düğmenin HEPSİ).** `_apply_home_x/_apply_home_z/
_apply_offset/_apply_blank/_apply_off_z` `app.on_param_change(...)` çağırıyor → params
GÜNCELLENİYOR. Ama Makine/Proses sekmesindeki her girdi kutusu, widget kurulurken BİR KEZ
`app.params`'tan tohumlanan bir `tk.DoubleVar/StringVar` tutuyor ve `<FocusOut>`'ta o
değişkeni params'a GERİ YAZIYOR. Hiçbir yerde yeniden senkron yoktu (`refresh_ui` sadece
dil değişiminde ve proje açmada çağrılıyor). Sonuç:

1. Apply'a basınca kutu ESKİ sayıyı göstermeye devam ediyor → düğme çalışmamış gibi
   görünüyor (kullanıcının fark ettiği semptom bu).
2. **Daha kötüsü:** kullanıcı sonra o alana tıklayıp başka yere geçince `<FocusOut>`
   bayat değeri params'ın ÜZERİNE yazıyor → **kalibrasyon sessizce geri alınıyor.**

Gerçek widget'larla üretildi (`-396 → apply -400.5 → kutu -396 → focus-out → params -396`).

**Düzeltme (merkezî):** `UIHelper` artık kurduğu her param-bağlı Tk değişkenini kaydediyor
(`register_param_var`) ve `refresh_from_params(app)` ile hepsini params'tan yeniden
tohumluyor (ölü widget'ları eleyerek). `add_spinbox`/`add_scale` + makine sekmesinin kendi
kapanışları (`add_home_spinbox`, `add_offset_spinbox`, `add_end_spinbox`) kayıt yapıyor.
`TouchCalibrationDialog(..., on_applied=)` yeni geri çağrısı **`_show_applied` içinden**
tetikleniyor — TÜM Apply yolları oradan geçtiği için hatırlanması gereken tek yer orası.
Makine sekmesi dialogu açarken `on_applied=lambda: self.helper.refresh_from_params(self.app)`
veriyor. Program Sonu alanları `getter=` ile kayıtlı: **kilitliyken** Program Başlangıcı'nı
takip eder, **açıkken** girilen park noktası yerinde kalır.

**BULGU 2 — `_apply_blank` yanlış moddaydı.** Diğer dördü `mode="all"` kullanırken bu
`mode="paths"` kullanıyordu. `on_param_change`, "sadece bu pasa uygula" açıkken
`mode=="paths"` düzenlemelerini `gui_pass_overrides`'a SAPTIRIYOR (main.py:1575) →
kalibrasyon düzeltmesi TEK BİR PASA yazılır, gerçek `final_part_thickness_on_mandrel`
değişmezdi. `"all"` yapıldı. (`final_part_thickness_on_mandrel` makine profili anahtarı
DEĞİL, yani `_is_machine_key` muafiyeti onu korumuyordu.)

**Sorunsuz bulunanlar:** "Use ▸" (challenger Rr) yalnızca diyaloğun KENDİ `entry_rt`
kutusuna yazar — çapraz pencere sorunu yok, `tools.json`'a dokunmaz. "Check Consistency"
salt-okunur. Apply sonrası `_kill_x`/`_kill_z` düğmeleri devre dışı bırakıyor → aynı
ölçümün iki kez uygulanması (delta'nın iki katına çıkması) zaten engelli, doğru davranış.

**Test:** `_test_calibration_apply.py` (7 kontrol, gerçek Tk) — beş hedefin de kayıtlı
girdisi var, Apply sonrası kutu güncel, focus-out artık geri almıyor, Program Sonu
takibi/bağımsızlığı, ölü widget elemesi, ve beş çağrının da `mode="all"` olduğu.
Tüm paket çalıştırıldı: HEAD'de zaten kırık 5 test dışında regresyon YOK.
**GERÇEK PENCEREDE GUI SMOKE BEKLİYOR.**

---

## 2026-08-03 — PROGRAM SONU park noktası + Program Başlangıcı/Sonu altında TEMAS KALİBRASYONU hatırlatması (v1.016)

**Soru neydi:** "Program başlangıç konumum var ama bitiş konumum yok — Makine
ayarlarındaki G-Code Alt Bilgi (footer) bölümünü mü kullanmalıyım?"

**Cevap: hayır.** Bitiş konumu ZATEN vardı, ayrı bir alan olarak yoktu: son hareket
her zaman Program Başlangıcı'na dönüyordu (`path_generator.py` `generate_gcode` sonu +
`calculate_paths` "Final Return to Home"). Eksik olan tek şey BAŞKA bir yere park
edebilmekti. Footer bunun için YANLIŞ yer çünkü footer metni makineye **aynen** gider:
post-processor dönüşümünü (eksen çevirme, G54 ofseti, çap modu) atlar, sonradan makine
profili değişirse takip etmez ve 3B simülasyon onu HİÇ görmez (sim/.nc ayrışması —
2026-07-31'de retract işaretinde tam olarak bu ısırmıştı).

**(1) `resolve_program_end(params)` — YENİ, `path_generator.py`, `resolve_pass_retract`
yanında.** `end_use_home` (vars. **True**) → `(home_x, home_z)`. Yani anahtarları
taşımayan her reçete/profil için **hareket birebir eskisi gibi**. False ise `end_x`/`end_z`
kullanılır; alan boş/bozuksa o EKSEN home'a düşer (eksen bazında fallback).

İki tüketici de aynı çözücüyü çağırır → sim ile .nc asla ayrışamaz:
- Emitter: `generate_gcode` sonu, `_xf_pt` ile dönüştürülür (diğer tüm koordinatlar gibi).
- Sim: `calculate_paths` sonu; kanonik +X çerçevesinde `end_x_can` kurulur, negatif
  taraflı makinede yolların geri kalanıyla birlikte aynalanır.

**(2) Makine sekmesi "Program Sonu" bölümü** (`machine_tab.py`, Program Başlangıcı'ndan
hemen sonra): "Program Başlangıcı ile aynı" onay kutusu (varsayılan İŞARETLİ) + Sonu Z/X
alanları. İşaretliyken alanlar KİLİTLİ ve Program Başlangıcı değerleriyle DOLU gösterilir
(boş = "başlangıcı takip et" demek, operatöre düzeltmesi gereken bayat bir fabrika sayısı
gösterilmez).

**(3) Temas kalibrasyonu hatırlatması** — Program Başlangıcı VE Program Sonu alanlarının
altında, gri italik tek satır:
`Son temas kalibrasyonu: DRO X 270  Z 190   (T0102, 2026-08-01 09:12)`
`params["calibration_last_session"]`'dan **HAM, DÖNÜŞTÜRÜLMEDEN** okunur (`entry_x`/
`entry_z`), takım (`tool_var`) + tarih (`saved_at`) etiketiyle. **Neden dönüşüm YOK
(kullanıcı kararı):** Program Başlangıcı bir CAM koordinatıdır (-396), DRO okuması ise
başka bir çerçevede başka bir noktadır (270); ikisini birbirine çevirmek sessizce
kalibrasyon diyaloğuyla çelişebilecek İKİNCİ bir matematik yolu yaratırdı. Birebir yankı
yalan söyleyemez. Etiket, bayat bir oturumu bir bakışta görünür kılar.
Kalibrasyon diyaloğu kapanınca `<Destroy>` ile `_refresh_cal_notes()` tetiklenir (etiket
yerinde güncellenir; `refresh_ui()` DEĞİL — o tüm sekmeyi kurup kaydırma konumunu atardı).

**Anahtarlar:** `end_use_home` / `end_x` / `end_z` → `MACHINE_PROFILE_KEYS` (aktif makine
profiline otomatik kaydolur, settings.json'a değil) + `config_schema.py` iki şemada da.

**.nc'de TEK görünür fark (varsayılanda):** başlığa bir YORUM satırı eklendi —
`(Program End: X=300, Z=150)`. Hareket satırları değişmedi; SCL/PLC yolu yorumları
atladığı için (`recipe_to_scl.parse_gcode`) PLC çıktısı da etkilenmez.

**Test:** `_test_program_end.py` (15 kontrol — çözücü/emitter/sim, dönüşüm, negatif-taraf
aynalama, sim↔.nc uyumu) + `_test_program_end_gui.py` (gerçek Tk, 7 kontrol). Tüm headless
paket çalıştırıldı: HEAD'de zaten kırık olanlar dışında regresyon YOK.
**GERÇEK PENCEREDE GUI SMOKE + FİZİKSEL park doğrulaması BEKLİYOR.**

---

## 2026-07-31b — GERİ ÇEKİLME İŞARET ASİMETRİSİ DÜZELTİLDİ (TÜM op tipleri)

**Sorun:** 3D sim yolları kanonik (+X) çerçevede `abs(retract_x)` ile kurar ve sonunda
aynalar → gerçek çerçevede geri çekilme `bitiş + side*|retract_x|` olur. G-code emitter
ise doğrudan gerçek çerçevede çalışıp İŞARETİ HARFİYEN kullanıyordu → `bitiş + retract_x`.
`roller_positive_x_side = 0` olan makinelerde (ID111-1 ve ID112-1, yani SAHADAKİ İKİ
MAKİNE DE) bu ikisi ancak kullanıcı negatif sayı yazarsa örtüşüyordu: **POZİTİF bir
retract_x .nc'de takımı parçaya DOĞRU sürüyor, simülasyon ise uzaklaştığını gösteriyordu.**
Aynı reçete, zıt yönler, uyarı yok.

**Düzeltme:** yeni `retract_x_offset_real(retract_x, side)` (path_generator.py,
`resolve_pass_retract` yanında) → `abs(retract_x) * sign(side)`. Emitter'ın İKİ geri
çekilme noktası da (ileri pas + geri pas) bunu kullanıyor. Geri çekilme = "işten uzaklaş"
demek olduğu için BÜYÜKLÜK kullanıcının, YÖN makinenin.

**KAPSAM DIŞI (bilerek):** per-op TAKIM DEĞİŞİM ofsetleri (`resolve_tool_change_point`)
harfi işaretini KORUR — orası operatörün nişan aldığı bir KONUM, "uzaklaş" hareketi değil;
ayrıca her iki çağrı yeri zaten doğru çerçeveye çeviriyor. `_test_retract_sign.py`
bunu ayrıca kilitliyor. `retract_z` de dokunulmadı (Z'de ayna yok, sim ve emitter zaten
aynı işaretli değeri kullanıyor).

**GERÇEK REÇETE ÜZERİNDE ÖNCE/SONRA (kanıt):** `analyze/13. uzun pasolu.ssp` (21 op,
negatif taraf, `retract_x = -10`) HEAD worktree'si ile çalışan ağaçta aynı stub mandrel'e
karşı üretildi → **.nc byte-aynı** (tek fark üretim zaman damgası). Harness'ın duyarlı
olduğunu kanıtlamak için aynı reçete `+10` ile tekrar çalıştırıldı: eski kod `X217.612`,
yeni kod `X197.612` — yani yeni kodda `+10` ile `-10` AYNI yere gidiyor, eski kodda `+10`
20 mm parçaya doğru gidiyordu.

**Test:** `_test_retract_sign.py` (6 paket) — saf yardımcı, sim↔G-code uyumu (iki taraf ×
iki işaret), sahadaki tam senaryo, mevcut reçetelerin değişmediği, geri pas, ve takım
değişim işaretinin KORUNDUĞU. Tam suite: yine aynı 5 eski kırık test, yeni kırık YOK.

**DURUM:** headless doğrulandı. **FİZİKSEL DOĞRULAMA BEKLİYOR** — ilk çalıştırmada
geri çekilme yönünü kuru çalıştırmayla teyit et.

---

## 2026-07-31 — KIVIRMA/KESME: GERÇEK BAŞLANGIÇ + BİTİŞ NOKTASI (v1.015)

**Kullanıcı raporu:** "Kıvırma op'unda Z pozisyonu ve dalma X soruyor. Bitiş noktası
YOK. Garip olan, retract X değeri kıvırma mesafesi gibi davranıyor."

**Teşhis (headless, `path_generator.py:431-465` eski hali):** rapor birebir doğruydu.
Kıvırma ve kesme AYNI dalda; op tek bir 2-noktalı yol üretiyordu:

```
başlangıç = (plunge_x + |retract_x|, z_pos)   ← GİZLİ, türetilmiş
bitiş     = (plunge_x,               z_pos)   ← "Dalma X"
```

Yani `plunge_x` hareketin BİTİŞİ (başlangıcı değil), başlangıç ise hiç gösterilmiyordu
ve **geri çekilme alanı besleme mesafesini sessizce belirliyordu**. Kanıt (aynı op,
sadece retract değişti): retract_x=50 → `G0 X110 / G1 X60` (50 mm besleme);
retract_x=10 → `G0 X70 / G1 X60` (10 mm besleme). `plunge_x` her ikisinde de 60.

**Yapılan (kullanıcı onaylı tasarım):** her iki tip de artık kullanıcının yazdığı
BAŞLANGIÇ ve BİTİŞ noktası taşır — `plunge_start_x/z` → `plunge_end_x/z`. Hareket sıradan
bir besleme çizgisi: START'a G0, END'e G1 (op'un kendi Feed'i). Başlangıç Z ≠ Bitiş Z
verilirse hareket **eğik/eksenel** olur (flanş kıvırma için gereken şey). Geri çekilme
artık roughing ile birebir aynı: sadece hareket BİTTİKTEN sonra uzaklaştırır, kat edilen
mesafeyi ETKİLEMEZ.

| Ne | Dosya |
|----|-------|
| Çözücü + eski-alan geri düşüşü | `path_generator.py` `resolve_bend_points()` (`resolve_pass_retract` yanında) |
| Motor dalı | `path_generator.py` cutting/bending bloğu (~satır 470) |
| Migrasyon (eski `z_pos`/`plunge_x` → 4 alan, eski anahtarları SİLER) | `config_schema.py` `migrate_bend_points()`; çağrı `main.py` `load_project` |
| UI alanları + evren/sütun/batch | `ui/tabs/program_tab.py` `_CUT_BEND_POINTS`, `on_op_select` cutting/bending dalı, `_factory_op` |
| Etiketler (EN/TR/ES) | `i18n.py` `hdr_bend_move`, `lbl_bend_start_x/z`, `lbl_bend_end_x/z` |
| Yardım (EN+TR) | `ui/dialogs/help_window.py` "CUTTING / BENDING GEOMETRY" bölümü |
| Test | `_test_bend_points.py` (6 paket) |

**GERİ UYUMLULUK:** migrasyondan geçmemiş bir op (kayıtlı preset, `ops_library.json`
girdisi — bu depolar migrasyon görmez) hâlâ `z_pos`/`plunge_x` ile ÇALIŞIR ve eski
başlangıcı (`plunge_x + |retract_x|`) birebir üretir. Test bunu doğruluyor.

**YAN DÜZELTME (aynı dalda bulundu):** `generate_gcode` `for i in range(count)`
döngüsü kesme/kıvırma için de dönüyordu, ama `calculate_paths` bu tipler için `count`'u
YOK SAYIP tek yol üretiyor. `count=2` olan bir kıvırma op'u **SONRAKİ op'un yolunu
yutup onu kıvırma takımı ve beslemesiyle çalıştırıyordu**. Emitter artık bu tiplerde 1'e
kilitli (`emit_count`). UI'dan `count` bu tiplere girilemiyor (evrende yok, batch atlıyor)
— yani elle düzenlenmiş `.ssp`/preset senaryosu içindi.

**RAPOR EDİLDİ, DEĞİŞTİRİLMEDİ (onay bekliyor):**
- ~~Geri çekilme işaret asimetrisi~~ → **DÜZELTİLDİ, aşağıdaki 2026-07-31b girdisine bak.**
- **`plunge_*` X'leri makine/DRO X'idir**, parça yarıçapı değil — temas noktası r_tool
  kadar içeride (`measure_min_clearance` da böyle varsayar). Eski tooltip "mandrel
  merkezinden radyal mesafe" diyordu (yanlış, gouge riski) → düzeltildi.
- Bu dalda **hiçbir clearance/gouge kontrolü yok**.

**EK DÜZELTME (aynı gün, kullanıcı sorusu üzerine): kesme/kıvırmada Takım Değişim
konumu alanları YOKTU.** `OP_PARAM_UNIVERSE` bu tipler için `_TOOL_CHANGE_KEYS`
listeliyordu (Görünümü Özelleştir'de sütun olarak seçilebiliyordu), ama
`on_op_select`'in cutting/bending dalı ortak takım-değişim bloğundan ÖNCE `return`
ediyordu → alan görünür-ama-düzenlenemez. Dosyanın kendi yorumundaki "OP_PARAM_UNIVERSE
`on_op_select` ile ELLE senkron tutulur" sözleşmesi kaymıştı (2026-07-21'den beri).

MOTOR ZATEN DESTEKLİYORDU — `resolve_tool_change_point` hem `calculate_paths` hem
`generate_gcode` içinde tip kontrolünden ÖNCE çalışır; dört mod da doğru G-code
üretiyordu (headless doğrulandı). Sadece UI eksikti. Üstelik bu tipler genelde kendi
takımını getirdiği için **değişimi TETİKLEYEN op** onlar oluyor.

Düzeltme: blok `_add_tool_change_fields(idx, op)` metoduna çıkarıldı (kopyalanmadı) ve
hem ortak yoldan hem cutting/bending dalından çağrılıyor. Roughing/finishing çıktısı
DEĞİŞMEDİ (widget smoke: TC bloğu hâlâ render oluyor, absolute modu hâlâ X/Z açıyor).

**DURUM:** headless doğrulandı (`_test_bend_points.py` 7 paket — takım değişim dört
modu dâhil — + widget smoke: 4 geometri alanı + TC alanları render oluyor, mod
değişimi X/Z ↔ dX/dZ takas ediyor, düzenleme op'a yazıyor, eski op editörü açıyor).
Tam suite'te 5 test kırık — **5'i de HEAD'de de kırık** (temiz worktree ile
doğrulandı), bu değişiklikle ilgisiz. **GERÇEK PENCEREDE GUI SMOKE + FİZİKSEL
DOĞRULAMA BEKLİYOR.**

---

## 2026-07-30 — M-CODE'LAR GÖRÜNÜR OLDU + "ÖNİZLE VE ANALİZ ET" (yeniden adlandırma)

**Tetikleyici vaka (saha):** `machines/ID111-1.json` içinde `cylinder_enabled: 0.0` idi →
`path_generator.py:2557` guard'ı (`enabled AND pos > 0`) yüzünden **M40 hiç yazılmadı**,
ama `custom_commands` M41 P1/P2'yi yazmaya devam etti. Silindir hiç çıkmadığı için valf
komutları anlamsız davrandı; kullanıcı bunu hortum hatası sanıp **fiziksel hortumları
yer değiştirdi**. Yazılım sessizce eksik komut üretti, teşhis yanlış yere gitti.

**Kök neden:** reçeteye enjekte edilen M-code'ları gösteren HİÇBİR yer yoktu. Operasyon
listesinde, ops tablosunda, PDF'te, denetimde yok; sadece Makine sekmesindeki iki ayrı
bölümde. Operatörler Makine sekmesine bakmıyor.

**Yapılanlar (hepsi EK — G-code çıktısı BAYT-AYNI):**
1. **`recipe_explain.list_mcodes(params)` (YENİ, saf):** programın yazacağı TÜM M-code'ları
   çalışma sırasıyla döndürür → `(komut, ne zaman, açıklama)`. `generate_gcode`'u aynalar:
   önce silindir bloğu (aynı çift guard), sonra pas-tetikli komutlar pas sırasına göre,
   sonra Z-tetikli. **KURAL KOYMAZ** — hiçbir şeyi doğru/yanlış diye yargılamaz, sadece
   ne yazılacağını gösterir (her makine bunları farklı kablolar; makineye özgü hiçbir şey
   kodda sabit DEĞİL). Eksik M40 listede satırın YOKLUĞU olarak kendini belli eder.
2. **`audit_operations`'a bağlandı** — `info` bulgusu olarak. Diyalog, "Raporu kopyala"
   ve `explain.py` CLI üçü de bedavaya aldı.
3. **Makine sekmesi — Özel Komutlar'a "Not" sütunu (satır-başına, YENİ opsiyonel alan
   `custom_commands[i]["note"]`):** İLK deneme "Anlamı" sütunuydu (tanımdan kopyalanan)
   ama kullanıcı haklı olarak reddetti: bir kodun açıklaması TÜM parametre değerlerini
   kapsar, dolayısıyla M41 P1 ile M41 P2 satırlarına AYNI cümleyi basıyordu ve hangisinin
   hangisi olduğunu söyleyemiyordu. Not O SATIRA ait ("gevşet" / "geri çek").
   Açıklamayı görmek için **"?" düğmesi** (seçili satırın kodunu M-Code Tanımları'ndan
   okur). Satır seçince alanlara dolar + yeni **Güncelle** düğmesi (notu düzenlemenin
   tek yolu; Ekle her zaman YENİ satır ekler).
   - `note` boşsa dict'e HİÇ yazılmaz → eski profiller kaydedilince bayt-aynı kalır.
   - `list_mcodes` önceliği: **not > açıklama** (boş/whitespace not açıklamaya düşer).
   - **G-code yorumu DEĞİŞMEDİ** — `_annotate_mcode` hâlâ açıklamayı kullanıyor, not
     sadece UI + analizde. Çıktı bayt-aynı (kullanıcı kararı).
3b. **Silindir bölümü TAŞINDI:** Taret ↔ Özel Komutlar arasına (önce Çalışma Alanı'ndan
   sonraydı). M40 ile M41/M42 AYNI fiziksel aktüatörü sürüyor; ayrı durmaları M40'ın
   kapalı olduğunun fark edilmemesine yol açtı. "Etkinleştir" tooltip'i artık kapalıyken
   valf komutlarının yine de yazıldığını söylüyor.
4. **M-Code Tanımları kullanılabilir hale geldi:** açıklama sütunu 230→460 px, giriş
   alanı 22→48 karakter (açıklamalar artık cümle: *"Arka destek silindiri: 1 gevşetme,
   2 geri çekme"*), satır seçince alanlara dolar → Ekle yerinde günceller.
5. **Yeniden adlandırma:** *Pasım neden tuhaf?* → **Önizle ve Analiz Et** (EN *Preview &
   Analyze*, ES *Vista Previa y Análisis*). Yardım menüsünde KALDI (2026-07-28 kararı).
   Artık sadece pasları değil M-code'ları da kapsıyor.
6. **Yardım penceresi:** yeni "M-CODE'LAR (özel komutlar)" bölümü (EN+TR) — iki bölümün
   iş bölümü (Tanımlar = NE ANLAMA gelir, Özel Komutlar = NE ZAMAN), M40'ın ayrı olduğu,
   ve **pas numarasına sabitlenmiş tetikleyicinin pas ekleyince kayacağı** uyarısı.

7. **Özel Komutlar satırı CÜMLE gibi okunuyor:** `Şu anda: [pas] = [3] şunu yap:
   [M41 P2] not: [geri çek]`. Bağlaç kelimeleri eski `Trigger:/Value:/Cmd:`
   etiketlerinin YERİNE geçti (yanına değil) — yoksa daha da uzun olurdu.
8. **YENİ `program_start` tetikleyicisi (#TODO M-code Faz B):** komutu programın en
   başına, **takım değişiminden ve `S.. M3`'ten ÖNCE** yazar (`path_generator.py`,
   silindir bloğunun hemen ardında). Sebebi ölçüldü: `pass 1` tetikleyicisi pas
   döngüsünün İÇİNDE (satır ~2655), yani **mil çoktan dönüyorken** ateşler — arka
   destek gibi parça dururken kurulması gereken bir aktüatör için yanlış an.
   Bu sayede M40 artık istenirse Silindir bölümü yerine tabloya yazılabilir
   (ikisini birden açarsanız İKİ M40 satırı olur — dikkat).
   - `value` alanı bu tetikleyicide **kullanılmaz** → UI'da gri/kilitli, tabloda boş.
   - `if start_cmds:` guard'ı → **program_start satırı yoksa G-code BAYT-AYNI.**

9. **BUG DÜZELTİLDİ — Özel Komutlar / M-Code Tanımları KAYDEDİLMİYORDU.** Kök neden:
   `autosave_machine_profile()` SADECE `on_param_change` içinden çağrılıyor
   (`main.py:1598`, `_is_machine_key` dalı). Bu iki editör `self.app.params[...]`'ı
   DOĞRUDAN mutasyona uğratıyor, `on_param_change`'den geçmiyor → autosave hiç
   tetiklenmiyordu. `custom_commands`/`mcode_descriptions` MACHINE_PROFILE_KEYS
   olduğu için `settings.json` de onları hariç tutuyor → **tek yaşadıkları yer profil
   dosyası**, ve oraya yalnızca "Makine Profilini Kaydet" düğmesiyle yazılıyorlardı.
   Sonuç: girilen notlar/açıklamalar yeniden başlatınca kayboluyordu.
   Fix: `_persist_cc()` yardımcısı (yeniden çiz + autosave) tüm mutasyon
   noktalarında (ekle/güncelle/sil/taşı) + M-code ekle/sil'de doğrudan autosave.
10. **Özel Komutlar'a ▲/▼ SIRALAMA düğmeleri:** aynı pas numarasına birden fazla
   komut konabilir, hepsi çalışır ve **liste sırasıyla** yazılır (motor `pass_cmds`'i
   olduğu gibi geziyor) → sıra kozmetik değil, GERÇEK makine davranışı. Taşıma
   sonrası satır seçili kalır. Sıra da profile autosave edilir.

11. **YENİ "Dışa Aktar" menüsü (Dosya ile Araçlar arasında):** beş dışa aktarma tek
   yerde — G-code (.nc), SCL, Reçete CSV, PDF operasyon kartı, STL. Önceden İKİYE
   bölünmüştü: SCL/CSV Dosya menüsünde, G-code/PDF/STL ise Process sekmesinin
   dibindeki düğmelerde → hangi formatı nerede arayacağın belli değildi.
   Adapter kapıları AYNEN korundu (`"scl" in formats` / `"recipe_csv" in formats`).
   Handler'lar değişmedi, sadece çağrıldıkları yer değişti.
12. **Hesapla düğmesi 3D görünümün ÜSTÜNE taşındı (global):** tek Hesapla düğmesi
   Process sekmesinin içindeydi → **Makine sekmesinde** (M-code, offset, PLC)
   hesaplamanın yolu yoktu, önce sekme değiştirmek gerekiyordu.
   ⚠ **KRİTİK YAPI NOTU:** `plot_frame` artık `view_pane` adlı bir sarmalayıcının
   İÇİNDE. `plot_frame`'in İÇİNE ASLA widget koymayın — `embed_plotter` PyVista
   HWND'sini oraya reparent edip `MoveWindow(0,0,w,h)` ile tüm çerçeveyi
   kaplatıyor, kardeş widget'lar 3D görünümün ALTINDA kalır. Araç çubuğu bu
   yüzden `view_pane` altında ayrı bir kardeş. `pack_propagate(False)` ile
   yüksekliği 36px'e kilitli (durum çubuğuyla aynı desen).
   Buton `lambda: self.ui_program._start_async_calc()` — GEÇ bağlama şart,
   `rebuild_all_tabs()` `ui_program`'ı yeniden yaratıyor.
   Process sekmesindeki "Eylemler" bölümü tamamen kaldırıldı (içi boşaldı).
   Artık ölü i18n anahtarları (zararsız, bırakıldı): `section_actions`,
   `btn_save_gcode`, `btn_export_pdf`, `btn_export_stl`.

13. **SİLİNDİR BÖLÜMÜ KALDIRILDI — M40 artık sıradan bir özel komut.**
   Makine sekmesindeki "Silindir (CMD=40)" bölümü tamamen gitti. Beş alanı ikiye
   ayrıldı:
   - **G-code olanlar** (`cylinder_enabled`, `cylinder_position_mm`) → **emekli**.
     Yerine Özel Komutlar tablosunda `program_start` + `M40 P<mm>`. Böylece
     extend/relax/retract TEK listede; ayrı durmaları M40'ın kapalı olduğunun
     fark edilmemesine yol açmıştı.
   - **Görsel olanlar** (`cylinder_show`, `cylinder_x_pos`, `cylinder_z_base`) →
     **Process & Visual** sekmesine, diğer 3D ayarlarının yanına.
   - `path_generator.py`'deki adanmış M40 bloğu SİLİNDİ.
   - **3D uzama artık M40 KOMUTUNDAN okunuyor** (`recipe_explain.
     commanded_cylinder_position`, `main.py` render'ında). Ayrı bir alan
     olmadığı için resim programla ÇELİŞEMEZ. M40 yoksa uzama 0 (çekik çizilir).
   - **GEÇİŞ (`config_schema.migrate_cylinder_mcode`):** `cylinder_enabled=True`
     ve `pos>0` olan kurulumlar otomatik olarak listenin BAŞINA bir
     `program_start M40 P<pos>` ekler → **kimse extend'ini sessizce kaybetmez**
     (bu rework'ün var olma sebebi olan hatanın ta kendisi). Idempotent: zaten
     M40 varsa dokunmaz, dönüşümden sonra bayrağı `False` yapar. Çağrı yerleri:
     `load_project` (main.py) + `_load_machine_profile` (main_window.py — bayrak
     PROFİLDEN geldiği için `params.update(profile)` SONRASINDA, ve dönüşüm
     profile geri yazılıp autosave ediliyor ki kalıcı olsun).
   - ⚠ `cylinder_enabled` / `cylinder_position_mm` anahtarları
     MACHINE_PROFILE_KEYS'te BIRAKILDI (eski profiller sorunsuz açılsın) ama
     **artık hiçbir yerde OKUNMUYOR** — atıl (inert) veri.
   - Doğrulama: 20 kontrol GEÇTİ (`M400` yanlışlıkla `M40` sayılmıyor, çift
     ekleme yok, pos=0 eski guard'la aynı davranıyor, kullanıcının kendi M40'ı
     korunuyor).

14. **OLMAYAN PASA İŞARET EDEN KOMUT artık sessizce yutulmuyor — dışa aktarımda
   SORULUYOR.** Önceden `trigger=pass, value=9` ama programda 5 pas varsa komut
   HİÇ çalışmıyor ve hiçbir şey söylenmiyordu. Bir aktüatör komutu için (geri
   çekilmeyen arka destek) tehlikeli olan tam da bu sessizlik.
   - `recipe_explain.orphan_pass_commands(params, total)` → menzil dışı satırlar
     (pas < 1 veya > toplam). `program_start` ve `z` tetikleyicileri kapsam DIŞI.
   - `recipe_explain.apply_orphan_action(params, total, action)` → params'ın
     KOPYASI; `ORPHAN_LAST` = son pasa kırp, `ORPHAN_SKIP` = bu çıktıdan çıkar.
     **Girdiyi ASLA değiştirmez** → kullanıcının komut tablosu olduğu gibi kalır
     (kullanıcı isteği: "dont need to also delete it from the custom command table").
   - `ui/dialogs/orphan_commands.py` (YENİ): üç seçenek — Son pasa taşı / Bu
     dosyada atla / Dışa aktarmayı iptal et (Esc = iptal). Hangi komutların
     hangi pası istediğini notlarıyla listeler.
   - `SpinningCamWindow.resolve_export_params()` ortak kanca: params döner ya da
     iptalde **None** (çağıran None'ı "hiçbir şey yazma" olarak İŞLEMELİ).
     Toplam pas = `len(path_gen.last_calculated_paths)` (geri paslar DÂHİL —
     motorun `pass_num = global_path_idx + 1` sayımıyla aynı).
     Kancanın kendisi hata verirse loglayıp ESKİ davranışla devam eder.
   - Bağlandığı yerler: `save_gcode_logic` (+ `save_gcode(params=)` yeni
     opsiyonel argüman) ve `export_scl_action`. SCL'de `_xp` fonksiyon boyunca
     `self.app.params`'ın YERİNE geçiyor (9 yer) — yoksa satır sayısı/auto-tune
     yazılandan BAŞKA bir programdan hesaplanırdı.
   - `packaging_manifest.CRITICAL_MODULES`'a eklendi (lazy import).
   - Doğrulama: 20 kontrol GEÇTİ (girdi mutasyonu yok, orphan yokken AYNI nesne
     dönüyor, pas 0/negatif de yakalanıyor, bozuk/boş değerler patlatmıyor).
   - ⚠ Analiz penceresine EKLENMEDİ: `audit_operations` toplam pas sayısını
     bilmiyor (geri paslar yüzünden op'lardan güvenilir türetilemez), yanlış
     sayı göstermektense sadece dışa aktarımda soruyoruz.

**Dokunulmayanlar:** `recipe_to_scl.py` (M40 zaten açık branch'te, M41/M42 generic
fallback'te — değişiklik gerekmedi), `machines/*.json`,
`custom_commands`/`mcode_descriptions` veri şeması (aynı düz `{kod: metin}` sözlüğü —
yeni şema YOK, cihaz/rol/sıra modeli YOK; kullanıcı bilinçli olarak reddetti: *"I dont
like hard codded parts... I just want a simple, easy to understand and has enough
description for m codes. in single place"*).

**Doğrulama:** `_test_recipe_explain.py` 24/24 GEÇTİ (yeni bulgular `info` seviyesinde →
"temiz reçete info üstünde bir şey üretmez" testi hâlâ geçiyor). Gerçek `ID111-1.json`
üzerinde headless doğrulandı; uç durumlar (boş params, bozuk value, boş komut, M içermeyen
komut, Z tetikleyici, silindir açık ama pos=0, sırasız pas numaraları) hata vermiyor.
`explain.py 13.07.26.ssp` CLI çalışıyor. **GUI SMOKE BEKLİYOR** (Makine sekmesi Tk
değişiklikleri gözle görülmedi). Commit EDİLMEDİ.

**⚠ AYRI BULGU — DÜZELTİLMEDİ (bkz. oturum notu):** `load_project` (`main.py:1934`)
`params.update(loaded_params)` ile .ssp'deki TÜM anahtarları yazıyor, `MACHINE_PROFILE_KEYS`
dâhil. Eski bir .ssp açmak `cylinder_enabled`, **`home_x`/`home_z`**, PLC ayarları,
`custom_commands` vb. eski değerlerini SESSİZCE geri getiriyor. settings.json yolu bu
anahtarları zaten hariç tutuyor (`main_window.py:562-564`) — .ssp yolu tutmuyor.
Blanket hariç tutma `turret_slots` için YANLIŞ olur (reçete-taşımalı, "recipe always wins",
CAM_TOOL_TABLE_HANDOVER). Karar kullanıcıya bırakıldı.

---

## 2026-07-28 — YENİ: KENDİNİ AÇIKLAYAN SAYILAR + "PASIM NEDEN TUHAF?" DENETİMİ (v1.013)

**İstek (kullanıcı):** *"sometimes other users stuck some operations and couldnt find the
reason why any pass acts weird"* — tetikleyici vaka: `analyze/13. uzun pasolu.ssp` op #8'in
1. pasında reach = 118, operasyon paneli 95.26 diyor. Bulmak ~10 araç çağrısı sürdü.

**Kök neden (teşhis):** köken bilgisi SATIR bazındaydı, ALAN bazında değil.
`pass_table.py` Kaynak sütunu `bool(pe)` bakıyor → op #8'in üç pasında da pin var
(target_z/p2_z_extend/clearance/pass_angle), dolayısıyla ÜÇ satır da "⭑ pin" diyordu.
Sütun "burada elle bir şey var" diyor ama HANGİ ALAN olduğunu söyleyemiyordu.

**Yapılanlar:**
1. **`compute_pass_rows` → `row["prov"]`** (`pass_table.py`): her alan için
   `{source, value, losers}`. **Tamamen ek** — hiçbir hesaplanan sayı değişmedi
   (motorla çapraz doğrulandı).
2. **`recipe_explain.py` (YENİ, saf/Tk'siz):** `explain_field()` düz-dil cümle,
   `find_overrides()` anomali seçici, `audit_operations()` tüm reçete denetimi,
   `format_report()`.
3. **Pas tablosunda açıklama çubuğu:** hücreye tıkla → *"Reach mm = 118 ← bu pasta elle
   ayarlandı. Şunları geçersiz kıldı: sac kenarını takip 128.39 · operasyon ayarı 95.26"*.
   Salt-okunur, tıklama düzenleme YAPMAZ.
4. **`ui/dialogs/recipe_audit.py` (YENİ):** Araçlar ▸ *Pasım neden tuhaf?* — makine tipinden
   BAĞIMSIZ (her makinede gizli pas durumu olabilir). Çift tık → operasyona git,
   "Raporu kopyala" → panoya (destek akışı için).
5. **`explain.py` (YENİ, CLI):** `python explain.py dosya.ssp [--op N] [--pass N] [--step X]`.
   Mandrel STEP yoksa dosya-seviyesi kontroller yine çalışır (müşteri .ssp gönderdiğinde
   STEP elde olmuyor).
6. **Gürültü kontrolü — kritik tasarım kararı:** denetim ALAN bazında gruplar.
   TÜM paslarda pinli alan = bilinçli rampa (info); YALNIZCA BAZI paslarda pinli =
   **anomali (warn)**. Gerçek dosyada bu, 60+ uyarıyı tek satıra indirdi:
   *"op #8 pas 1: Reach mm sadece 3 pasın 1 tanesinde elle ayarlı (pas 1: 118) —
   diğer paslar sac kenarını takip 128.39 kullanıyor."* Ayrıca dosya-seviyesi
   tekrarlar tek satıra toplanır (artık veri / kapalı op / aynı ad).

**YAN FAYDA — ÖNCEDEN BOZUK TESTİ DÜZELTTİ (gerçek hata):**
`_test_pass_table.py` #2 HEAD'de de FAIL veriyordu (git stash ile doğrulandı):
tablo 9.82, motor 39.05. Sebep: motora 2026-07-22'de eklenen dejenere-flanş koruması
(`reach_follow_min` 10mm + `target_z <= min_z`) **aynaya işlenmemişti**. Takip modundaki
op'larda tablo makinenin koşmadığı bir reach gösteriyordu. `pass_table.py`'ye taşındı
→ `_test_pass_table.py` ALL PASS.

**Doğrulama:** `_test_recipe_explain.py` 24/24; `_test_pass_table.py` / `_test_scl_inspector.py`
/ `_test_gcode_not_plc.py` ALL PASS; headless GUI smoke (denetim penceresi 28 bulgu,
şiddet etiketleri, refresh idempotent, pas tablosu hücre tıklamaları). Gerçek dosya
`13. uzun pasolu.ssp` üzerinde uçtan uca doğrulandı.
**BEKLEYEN:** gerçek pencerede elle GUI smoke; commit EDİLMEDİ.

**Not:** `_test_program_tab_toolbar.py` `btn_batch` AttributeError ile ÖNCEDEN bozuk
(2026-07-10'da araç çubuğu sadeleştirilince düğme sağ-tık menüsüne taşındı, test
güncellenmedi) — bu oturumla ilgisi yok.

### 2026-07-28b — aynı oturum, kullanıcı geri bildirimi sonrası

*"can we make it more noticible, the ones that can be more critical, in red… also can we
place the why my passes are weird button in help section"*

1. **YENİ ŞİDDET KATMANI `hidden`** (`SEV_ORDER`: error > **hidden** > warn > info).
   Düzene uymayan elle ayarlı değer artık amber tavsiyelerle aynı kefede DEĞİL:
   kırmızı (#c01000) + **kalın** + `◆` işareti, listenin en üstünde, açılışta
   **otomatik seçili**. Alt bilgi de kırmızıya döner: *"◆ 1 bulgu dikkat istiyor
   (28 içinden)"*. Gerçek dosyada 28 bulgunun **1 tanesi** kırmızı — tam da aranan
   op #8 reach'i.
2. **Pas tablosunda aykırı vurgusu:** satır kırmızı (`odd` etiketi) + `◆` doğrudan
   O HÜCREDE (`◆ 118.0`), çünkü satır rengi HANGİ sayı olduğunu söyleyemez.
   Açıklama çubuğu da kırmızıya döner ve `rx_odd_prefix` ile başlar.
   ⚠ Tek satır-etiketi kullanılıyor (ttk çoklu etiket önceliği kırılgan) — `odd`
   her zaman kazanır.
3. **`group_overrides()` / `outlier_fields()`** ortak yardımcıya çıkarıldı → denetim
   penceresi ile pas tablosu vurgusu AYNI kaynaktan besleniyor, çelişemezler.
4. **MENÜ TAŞINDI: Araçlar → Yardım** (kullanıcı: *"that would be more correct place
   to take a look first"*). Araçlar'da yalnızca yönlendirici yorum bırakıldı.
   Yardım menüsünde EN ÜSTTE, kılavuzun üzerinde.
5. Renk tek başına yeterli değil (renk körlüğü + kopyalanan düz-metin rapor) →
   `SEV_MARK` (‼ ◆ !) + rapor öneki `=>`.

**Doğrulama:** `_test_recipe_explain.py` 30/30 (yeni: katman, gruplama, aykırı haritası);
GUI smoke: kırmızı etiket/font, ön-seçim, kırmızı alt bilgi, `◆` sadece reach hücresinde,
rampa hücreleri işaretsiz, rampa tıklaması alarm vermiyor.
**Test fixture düzeltmesi:** ilk fixture gerçek dosyaya sadık değildi (clearance
sadece 1 pasta pinliydi) → kod HAKLI olarak 2 aykırı buluyordu; fixture gerçek op #8'e
uyduruldu.

**Geri alma:** `recipe_explain.py`, `ui/dialogs/recipe_audit.py`, `explain.py`,
`_test_recipe_explain.py` sil; `pass_table.py`'de `prov`/`_rec`/`_on_cell_click`/
`lbl_explain` ve dejenere-flanş korumasını, `main_window.py`'de menü+`open_recipe_audit`,
i18n `rx_*`/`menu_recipe_audit` bloğunu geri al.

---

## 2026-07-26d — YENİ: SCL İNCELEYİCİ (Araçlar ▸ SCL İnceleyici) — PLC'ye gerçekte ne gidiyor

**İstek (kullanıcı):** *"we need a separate scl viewer program where we can inspect how the
PLC mode effected the output while PLC mode and auto tune is on. something like ncviewer"*
Kullanıcı kararları: TAM pencere (sadece .nc önizleme değil) + **SCL export'unun GERÇEKTEN
kullanacağı tolerans** (auto-tune açıksa oturmuş değer, kapalıysa elle girilen).

**Neden gerekli:** 2026-07-26c'den sonra `.nc` HER ZAMAN tam çözünürlük — yani G-code
görüntüleyici artık NİYETİ gösteriyor, PLC'nin aldığını değil. Aradaki farkı görmenin
başka yolu yoktu (parça makineden çıkana kadar).

**Yeni dosya `ui/dialogs/scl_inspector.py`:**
- `analyze_plc_output(path_gen, params)` — **Tk'siz saf fonksiyon** (headless test edilebilir):
  toleransı çözer (auto-tune → `auto_fit_plc_tolerance`, değilse `plc_tolerance`), yolları
  `decimate_all_paths` ile seyreltir, gerçek SCL satır sayısını `GCodeToSCLConverter` ile
  sayar, pas başına metrikleri hesaplar. `params`'a ve saklı yollara DOKUNMAZ (test edildi).
- `SclInspectorDialog` — 2B tuval: **niyet yolu gri**, **PLC reçetesi renkli + korunan her
  nokta işaretli**; üstte tolerans/kaynak/satır-bütçe; altta pas tablosu; satır seçince o
  pas vurgulanır. Salt-okunur.

**⚠ METRİK DÜZELTMESİ (ilk deneme yanlıştı, test yakaladı):** başta çıkış bölümünün
TAMAMININ (düz kol + kıvrım) kirişten sapmasını ölçüyordum — bu çoğunlukla DÜZ KOLUN
sapmasını ölçer, kıvrımın hayatta kalıp kalmayacağını DEĞİL. Eklenen `_curved_part()`
başlangıç yönünden ayrılma noktasını bulup yalnızca **kıvrımın kendi kavisini** ölçüyor.

**Durum ölçütü (RDP'nin doğasına göre):** RDP hatası TANIMI GEREĞİ ≤ tolerans, bu yüzden
"hata büyük mü" diye bakmak anlamsızdır. Doğru soru "özellik hayatta kalabilir mi":
- **⚠ düzleşti (flat)** — kıvrımın kavisi ≤ çıkış toleransı → RDP onu TAMAMEN silebilir.
- **kaba (coarse)** — hayatta ama 1–3 kirişle temsil ediliyor (tanınır, hassas değil).
- **tamam (ok)**

**Menü:** Araçlar ▸ SCL İnceleyici — `"scl" in formats` ile kapılı (SCL export'uyla aynı
kural, ID112'de görünmez). i18n EN/TR/ES ×22 anahtar.

**Küçük sağlamlaştırma:** tuval `winfo_width()==1` (henüz map edilmemiş) durumunda artık
istenen boyuta düşüyor — önceden sessizce hiç çizmiyordu.

**Test (`_test_scl_inspector.py`, YENİ, 23/23 GEÇTİ):** kiriş/sapma yardımcıları sagitta
formülüne karşı doğrulandı; yol yokken çökmüyor; kaba toleransta kıvrım "flat" işaretleniyor,
ince toleransta hepsi "ok"; **FLAT bayrağı ≡ (kavis ≤ çıkış toleransı)** her paste;
worst_dev asla toleransı aşmıyor (RDP garantisi); düz çıkışlı paslar asla işaretlenmiyor;
auto-tune açıkken oturmuş tolerans raporlanıyor ve bütçeye sığıyor; **params ve yollar
mutasyona uğramıyor**; + gerçek Tk pencere smoke'u (satırlar, başlık, tuval çizimi,
tekrarlanabilir refresh). Regresyon: 14 paket GEÇTİ.

**BEKLEYENLER:** gerçek pencerede görsel kontrol · commit EDİLMEDİ.

**Geri almak için:** `ui/dialogs/scl_inspector.py` + `_test_scl_inspector.py` sil,
`main_window.py`'deki `open_scl_inspector` ve Araçlar menüsü satırını kaldır, i18n
anahtarlarını sil.

---

## 2026-07-26c — DÜZELTME: G-code (.nc) export'u artık PLC MODUNDAN ETKİLENMİYOR

**Kullanıcı raporu:** *"exporting gcode should NOT be effected by plc mode or auto tune.
this is PLC MODE. and plc gets its file from scl export."* — NCViewer'da PLC modu AÇIKken
mükemmel eğriler 3 noktaya iniyordu; KAPALIyken düzgündü (1971 satır → 128 satır).

**Bu bir tercih değil, BELGELENMİŞ DAVRANIŞ HATASIYDI:** Makine sekmesindeki PLC kutusunun
tooltip'i ta başından beri *"CNC çıktısı (normal G-code kaydetme) bundan etkilenmez"*
diyordu. Ama `SpinningApp.save_gcode` (`main.py`) `self.params`'ı olduğu gibi
`generate_gcode`'a veriyordu; `generate_gcode` ise `plc_mode` True ise yolları RDP ile
seyreltiyor. Sonuç: kutu işaretliyken kaydedilen `.nc`, CNC programı değil PLC reçetesinin
düzleştirilmiş bir ÖNİZLEMESİYDİ. 0.5 mm tolerans çıkış kıvrımlarını (kirişten sapma
R60'ta 0.79 mm) tamamen siliyordu.

**Düzeltme (`main.py`, `save_gcode`):** `.nc` **HER ZAMAN TAM ÇÖZÜNÜRLÜK**. Fonksiyon
artık params'ın bir kopyasını alıp `plc_mode=False` zorluyor. Motor (`generate_gcode`)
DEĞİŞMEDİ — `plc_mode` istendiğinde hâlâ seyreltiyor; sadece `.nc` yolu artık istemiyor.

**SCL yolu DEĞİŞMEDİ:** SCL, G-code'dan üretilir (`export_scl` girdi olarak G-code alır),
bu yüzden seyreltme `generate_gcode` içinde kalmalı. `export_scl_action` kendi G-code'unu
`plc_mode`/`plc_tolerance` (ve auto-tune açıksa oturmuş toleransla, `plc_mode=True`
zorlanarak) üretmeye devam ediyor. **PLC dosyasını SCL export'undan alır — .nc'den değil.**

**AYRICA (auto-tune hakkında not):** `auto_fit_plc_tolerance` SADECE `export_scl_action`
tarafından çağrılır, G-code export'u ona hiç uğramıyordu. Algoritmanın kendisi DOĞRU:
bütçeye sığan EN KÜÇÜK toleransı arar (yani bütçeyi doldurur, fidelity'yi korur) ve tam
çözünürlük zaten sığıyorsa `no_reduction_needed` ile hiç seyreltmez. Yani kullanıcının
gördüğü bozulmada auto-tune'un payı YOKTU; suçlu elle girilen `plc_tolerance` (vars. 0.5).

**Tooltip** (`ui/tabs/machine_tab.py`) artık net: kutu SADECE SCL export'unu etkiler.

**Test (`_test_gcode_not_plc.py`, YENİ, 7/7 GEÇTİ):** `.nc` PLC AÇIK/KAPALI **bit-aynı**
(2.0 mm gibi çok kaba toleransla bile), `.nc` tam çözünürlük (101 satır vs seyreltilmiş
33), kıvrım `.nc`'de yaşıyor (84 G1 hareketi), motor istendiğinde hâlâ seyreltiyor,
SCL auto-tune hâlâ bütçeye oturuyor. Regresyon: 11 paket GEÇTİ.

**BEKLEYENLER:** GUI smoke · commit EDİLMEDİ.

**Geri almak için:** `save_gcode`'daki `_p = dict(self.params); _p["plc_mode"] = False`
satırlarını sil, tekrar `params=self.params` ver.

---

## 2026-07-26b — #92 ARA FAZ: `exit_mid_radius_end` — kuyruk boyunca DEĞİŞEN eğrilik (klotoid)

**İstek (kullanıcı):** *"can we have a mid phase where we have more parameters to control
automaticly the curve but not the full manual point definition like in phase 2"* →
FAZ 2 (elle nokta editörü) RAFTA KALDI; önce bu denenecek (kullanıcı kararı).

**Neden tek bir alan seçildi:** FAZ 1'in yapısal olarak YAPAMADIĞI tek şey eğriliğin
kuyruk boyunca DEĞİŞMESİYDİ. Sabit yarıçaplı yayın düz kolla birleştiği M noktasında
**EĞRİLİK SIÇRAMASI** vardır: yön sürekli (köşe yok) ama eğrilik tek adımda 0 → 1/R
atlar; takım büküme çarparak girer ve sac bükümü tek noktada toplar. Eğriliği kademeli
değiştirmek bu bükümü duvara yayar. Değerlendirilip ELENENLER: kıvrım uzunluğu override'ı
(reach'in "ne kadar gider" yetkisiyle çakışır), düzenlenebilir dönüş sınırı (katlanmayı
mümkün kılan bir düğme verilmemeli), eğrilik tepe konumu (bitiş yarıçapıyla büyük ölçüde
örtüşür — tek etki için iki düğme kafa karıştırır).

**Yeni alan:** `exit_mid_radius_end` (mm) — BOŞ = sabit yarıçap = FAZ 1 birebir.

**Motor (`path_generator.py`):**
- `_spiral_tail()` (YENİ) — eğrilik yay boyunca DOĞRUSAL değişir (κ: k0→k1), yön =
  eğriliğin integrali, konum = yönün integrali (yamuk kuralı). Klotoid/Euler spirali —
  karayolu-demiryolu geçiş eğrisiyle aynı matematik.
- `_curl_tail()` — `radius_end_mm` parametresi eklendi. **k0 == k1 ise ESKİ ANALİTİK yay
  yolu aynen kullanılır** → boş/eşit bitiş yarıçabı BİT-AYNI (sayısal integrasyon hatası
  sızmaz).
- **Yalnız bitiş yarıçapı doluysa** kuyruk M'den eğrilik 0 ile, yani DÜMDÜZ çıkar ve o
  yarıçapa yumuşakça girer (eğrilik sıçraması TAMAMEN yok olur) — önerilen kullanım.
- **YÖN:** işaret dolu olan ilk alandan (başlangıç, yoksa bitiş); bitiş alanının yalnız
  BÜYÜKLÜĞÜ kullanılır → ters işaretle kuyruk ortada S YAPAMAZ.
- 90° dönüş sınırı, düz koşu-çıkışı, KIRP/DÜZLEŞTİR + backstop koruması aynen geçerli.
  DÜZLEŞTİR iki yarıçabı BİRLİKTE ölçekler (spiral şeklini korur, hepsi yayvanlaşır).

**UI/i18n/yardım:** `exit_mid_radius_end` alanı (rebuild=True), `OP_PARAM_UNIVERSE`/
`LABELS`/`SECTION_KEYS`/`_BATCH_ELIGIBLE`, i18n EN/TR/ES, yardım EN+TR bölümleri.
Kıvrım aç/kapa artık İKİ alandan HERHANGİ BİRİ doluysa aktif (rot griye alma dâhil).

**Test:** `_test_exit_mid_curve.py` **73/73 GEÇTİ** — eklenen §3c: boş/eşit bitiş
yarıçapı bit-aynı (+2 HEAD regresyonu), R100→R20 sıkılaşıyor (yerel R 59→21mm),
R20→R100 yayvanlaşıyor, yalnız-bitiş yarıçapı düz başlayıp sıkılaşıyor, spiralde hiç
köşe yok, ters işaret S yapmıyor, agresif spiral kendini kesmiyor, 4 spiral clearance
senaryosu, rot'un yalnız-bitiş halinde de ezilmesi. Komşu 8 paket GEÇTİ.

**BEKLEYENLER:** GUI smoke · FİZİKSEL doğrulama · commit EDİLMEDİ.

**Geri almak için:** `_spiral_tail`'i sil, `_curl_tail`'den `radius_end_mm` dalını
çıkar, UI alanını + i18n anahtarını + yardım paragraflarını kaldır. FAZ 1 aynen kalır.

---

## 2026-07-26 — #92 DÜZELTME: kıvrım yarıçapının BÜYÜKLÜĞÜ etkisizdi (saha raporu)

**Kullanıcı raporu (ilk fiziksel/GUI denemesi):** *"magnitude doesn't make any changes,
sign is changing the curve direction. -1 and -10 looks same. 1 and 10 also looks same."*

**Kök neden:** İlk sürümde 90° sweep sınırı, "yay uzunluğu = kalan \|M→P3\|" değişmezini
korumak için **YARIÇAPI EZİYORDU**: `R_eff = arc_len / (π/2)`. Yani `|R| < arc_len·2/π`
olan HER değer aynı `R_eff`'e düşüyordu → aynı yol. Tipik geometride eşik ~12 mm, yani
kullanıcının yazacağı 1–12 arası tüm değerler birebir aynı eğriyi veriyordu; sadece
işaret etkiliydi. Teşhis çıktısı: R=1,2,5,10,12 → bitiş noktası hepsinde `(86.592, 60.007)`.

**Düzeltme (`path_generator.py`):** yarıçap artık **kullanıcının otoritesi, asla
değiştirilmez**. Sınır DÖNÜŞE uygulanır:
- `_tangent_arc()` — tam `|radius_mm|` yarıçapında, en fazla `CURL_SWEEP_CAP_DEG` dönen
  yay üretir; sığmayan uzunluğu `leftover` olarak ve bitiş teğetini `end_dir` olarak döner.
- `_curl_tail()` (YENİ) — yay + kalan uzunluğu bitiş teğeti yönünde **DÜZ koşan** kuyruk.
  Böylece İKİ söz de tutulur: yazılan yarıçap birebir uygulanır (R1 = sıkı kanca) VE
  toplam kuyruk uzunluğu korunur (reach hâlâ "ne kadar gider"i belirler).
- Yay→düz geçişi teğettir → köşe yok. Büyük yarıçaplar sınıra hiç dayanmaz → şekilleri
  ÖNCEKİ SÜRÜMLE BİREBİR AYNI (R≥15 için bitiş noktaları değişmedi).
- Clearance koruması (KIRP/DÜZLEŞTİR + backstop) kuyruğun TAMAMINA uygulanır.

**Testteki boşluk (dürüst kayıt):** ilk test paketi yarıçap doğruluğunu yalnız
R=40/60/120 ile (eşiğin ÜSTÜ) ölçüyor, R=2'yi de sadece "sınır çalışıyor mu" diye
kullanıyordu — **iki KÜÇÜK yarıçapı birbiriyle hiç karşılaştırmıyordu**. Eklenen §3b:
8 farklı yarıçapın 8 FARKLI bitiş noktası vermesi, (1 vs 10), (−1 vs −10), (2 vs 5)
çiftlerinin ayrışması, R'de monotonluk, sınır altında yarıçapın BİREBİR kalması
(fit 5.000/5.0), toplam uzunluğun korunması ve yay→düz teğetliği.

**Sonuç:** `_test_exit_mid_curve.py` **60/60 GEÇTİ** (10 HEAD-bit-aynı regresyon dâhil).
Yardım (EN+TR), tooltip ve CODE_NAVIGATION'daki "yarıçap büyütülür" ifadeleri düzeltildi.

**BEKLEYENLER:** yeniden GUI/fiziksel deneme · commit EDİLMEDİ.

---

## 2026-07-25c — #92 FAZ 1: ÇIKIŞ KIVRIMI (`exit_mid_radius`) — M'ye kadar düz, sonra teğet yay

**İstek (kullanıcı, kendi sözleriyle):** *"we usually don't need spline in the first part
after p2's radius. making it straight with only 2 points make our machine more smooth and
fast. But we need a spline after some point while approaching to the blank edge. to curve
the sides so it can be more strong."* + *"we are more flexible about the x and z locks of
p3. we are more interested in the curve between M and P3."*

Tasarım + kullanıcı kararları: `PROPOSAL_exit_mid_spline.md` (Q1–Q7 kapalı).
**Bu FAZ 1'dir.** FAZ 2 (kullanıcının serbest çizdiği `exit_mid_points` spline'ı) YAPILMADI.

**Yeni op alanları (sadece roughing + `pass_shape="linear_approach"` + ileri yön):**

| Alan | Varsayılan | Anlamı |
|------|-----------|--------|
| `exit_mid_radius` | boş = KAPALI | Kıvrım yarıçapı (mm, işaretli). + = mandrel tepesine (+Z), − = tabana |
| `exit_mid_trim` | `True` | Clearance davranışı — `exit_bow_trim` ile aynı model |

**Motor (`path_generator.py`):**
- `_tangent_arc()` — M'den başlayan, başlangıç TEĞETİ birebir korunan sabit-yarıçap yay.
  İşaret/el-yönü `_bezier_bow` ile AYNI SABİT kural (`perp = (−d_z, 0, +d_x)`).
  ⚠ "+X'e (eksenden uzağa) bakan dikeyi seç" kuralı BİLEREK KULLANILMADI: o kural çıkış
  yönü radyali geçerken Z-işaretini ters çevirir — yelpazede ilk pasın ters yöne
  kavislenmesi hatası tam olarak budur (bkz. `_bezier_bow` docstring).
- `_make_curl_leg()` — T2→M DÜZ + M'den sonra yay. M, T2→P3 **KİRİŞİ** üzerinde `exit_mid_t`
  oranında (Q3). Yay UZUNLUĞU = kalan |M→P3| → pas boyu değişmez, bitiş noktası SERBEST.
- **Katlanma koruması:** yay 90°'yi (`CURL_SWEEP_CAP_DEG`) aşacaksa UZUNLUK korunur,
  YARIÇAP büyütülür. `exit_arc_angle`'ın ~90° sonrası katlanma hatası imkânsız.
- `_curl_penetration()` — `_bow_penetration`'ın kıvrım sürümü; SON noktayı da kontrol eder
  (kıvrımın ucu serbest çıktı olduğu için). `_bow_penetration` DEĞİŞTİRİLMEDİ.
- **Öncelik:** `exit_mid_radius` doluysa çıkış bacağında `exit_bow`, `exit_arc_angle` ve
  `exit_mid_rotation`'ın YERİNE geçer (hepsi loglanır, sessiz değil).

**⚠ exit_bow'dan BİLEREK AYRILAN NOKTA — DÜZLEŞTİR modunda emniyet ağı:**
`exit_bow_trim=False` (CLAMP) sadece KAVİSİN sebep olduğu ihlali geri alır; bacağın kendi
yönü zaten clearance yüzeyinin içindeyse genlik sıfırlansa bile ihlal SÜRER ve gouge aşağı
devredilir. Kıvrımda bu açık KAPATILDI: yarıçap büyütme yetmezse kalan noktalar kontura
kırpılır ("FLATTEN backstop" log satırı). Yani **kıvrım her iki modda da clearance'ı korur.**
(`exit_bow`'un kendi CLAMP davranışı DEĞİŞTİRİLMEDİ — dokunulmadı.)

**UI (`ui/tabs/program_tab.py`):** iki yeni alan + `exit_mid_rotation` yarıçap doluyken
`readonly` + altında soluk "devre dışı — kıvrım yarıçapı yerine geçti" notu (`rebuild=True`
ile anında). `OP_PARAM_UNIVERSE` / `OP_PARAM_LABELS` / `SECTION_KEYS` / `_BATCH_ELIGIBLE`
güncellendi. i18n EN/TR/ES ×3 anahtar. Yardım penceresi EN + TR bölümü eklendi.

**Test (`_test_exit_mid_curve.py`, 48/48 GEÇTİ):** 1. numaralı test GERÇEK regresyondur —
`git show HEAD:path_generator.py` ile ESKİ motor belleğe yüklenir ve yeni anahtarları
kullanmayan programlarda çıktı **bit-aynı** doğrulanır (düz / bow / arc / rot / bow+rot /
ters pas / linear_full + boş-string ve 0 değerleri). Ayrıca: M'de köşe yok (0.096°),
yarıçap <%1 hata, t kiriş oranı, işaret kuralı, 90° sınırı + kendini kesmeme + uzunluk
korunumu, iki clearance modu + backstop, PLC seyreltme kazancı (kıvrım 8 nokta / tam-bacak
kavis 19), Q2/Q3/Q6/Q7 kapsam testleri.

**Komşu paketler:** `_test_reverse_linear`, `_test_anchored_sweep`, `_test_split`,
`_test_reach`, `_test_plc_autotune`, `_test_straight_line_flatness`, `_test_straighten_fillet`,
`_test_pass_pins` GEÇTİ. `_test_pass_table`, `_test_pass_edits`, `_test_real_end_z`
BAŞARISIZ — ancak **HEAD worktree'de birebir aynı hatayla başarısız** (ÖNCEDEN BOZUK,
bu değişiklikle ilgisi yok; `_test_real_end_z` sütun listesi HEAD ile birebir aynı →
yeni alanlar tablo sütunlarını KAYDIRMADI).

**BEKLEYENLER:** GUI smoke testi YAPILMADI · **FİZİKSEL DOĞRULAMA YAPILMADI** (kıvrım
takımın parçadan ayrıldığı yeri değiştirir) · commit EDİLMEDİ.

**Geri almak için:** `path_generator.py`'de çıkış bacağındaki `if abs(_curl_r) > 1e-4:`
dalını ve `_tangent_arc`/`_make_curl_leg`/`_curl_penetration`/`CURL_SWEEP_CAP_DEG`
yardımcılarını sil, `_emid_rot` satırını eski haline döndür; UI'daki iki alanı, i18n
anahtarlarını ve yardım bölümlerini kaldır. Eski `.ssp`'ler yeni anahtarları taşısa bile
yüklenmeye devam eder (bilinmeyen anahtar yok sayılır).

---

## 2026-07-25b — "YENİLİKLER" PENCERESİ: OKUNABİLİR DEĞİŞİKLİK KAYDI (renk + font hiyerarşisi)

**İstek (kullanıcı):** Değişiklik kaydı daha basit ve anlaşılır olsun; önemli kısımlar
renk/font ile ayrışsın. (Görsel/ekran görüntüsü ve "ok ile gösteren overlay" fikirleri
tartışıldı → BAKIM MALİYETİ nedeniyle ERTELENDİ; bkz. aşağıdaki not.)

**Yapılanlar:**
- `changelog.py` girdileri artık `(title, detail, where)` demeti olabilir; `detail`/`where`
  opsiyonel. **Eski sürümler (1.004–1.009) DÜZ METİN olarak KALDI** — renderer iki biçimi de
  destekler (`isinstance(ln, str)`), yani geçmiş yeniden yazılmadı.
- 1.010 girdileri yeniden yazıldı: 4 uzun paragraf → **5 kısa madde**, her biri tek fikir +
  **"nerede" kırıntısı** (menü yolu). Yollar koddan DOĞRULANDI: "Program List ▸ Retract X/Z"
  (`lbl_op_retract_x`), "right-click ▸ Passes ▦" (`btn_pass_table`, program_tab.py:1692),
  "Passes ▦ ▸ Fill" (`pt_fill_field`), "Process & Visual ▸ Export PDF" (process_tab.py:455).
- `changelog_window.py`: `title` (beyaz kalın) / `detail` (gri) / `where` (soluk gri, 9pt)
  etiketleri. **`lmargin2` = ASILI GİRİNTİ** — satır kaydığında devamı metnin altına hizalanır
  (eskiden 0. sütuna düşüyordu; ESKİ girdiler de bundan faydalandı).
- **Kaydırma çubuğu eklendi + kutu 16→25 satır.** Ekran görüntüsüyle YAKALANDI: 1.010'un 5
  maddesi 16 satıra sığmıyordu, 4. ve 5. maddeye ULAŞILAMIYORDU (çubuk yoktu). Fare tekerleği
  pencereye bağlandı (Text `state="disabled"` olduğu için odak almıyor).

**Doğrulama:** `_test_changelog_window.py` (`--check` = headless: demet geçişi, karışık
eski/yeni geçmiş, alan sayısı, boş başlık, **BMP-dışı karakter yasağı** — Tk 8.6 emoji'yi
bozar, `entries_since` davranışı). GEÇTİ. Ayrıca gerçek pencere ekran görüntüsüyle görsel
doğrulandı (hem 1.009→1.010 hem 1.008→1.010 karışık render).

**Kullanıcı testi:** `python _test_changelog_window.py` → pencereyi AÇAR; `settings.json`
veya `changelog_seen_version` YAZILMAZ (güvenli).
**GUI SMOKE TESTİ GEÇTİ** (kullanıcı, 2026-07-25 — commit `7db176b` sonrası doğruladı).

**ERTELENEN (tartışıldı, yapılmadı):** (a) ekran görüntüleri — her sürümde elle yeniden
çekilmeli + `packaging_manifest.py` girdisi gerekir, bayat görsel yoktan KÖTÜ; (b) "Show me →"
spot ışığı overlay'i — canlı widget'ı gösterdiği için bayatlamaz (#84 `_apply_label_highlights`
halka tekniği yeniden kullanılabilir) ANCAK widget kayıt defteri gerekir ve 3B görünüm (VTK
native pencere) üzerine Tk overlay çizilemez. (c) **Girdi metinleri hâlâ SADECE İNGİLİZCE**
(pencere çerçevesi çevrili) — TR/ES operatör için en büyük anlama açığı, `title`+`where`
çevirisi ucuz olur.

---

## 2026-07-25 — OPERASYON TABLOSU SÜTUN SIRASI (◀ ▶ ile taşıma) — #91

**İstek (kullanıcı):** Program sekmesindeki operasyon listesinde sütunların YERİNİ de
değiştirebilmek (örn. Emniyet Payı sütununu en başa almak). Kullanıcı isteği: yukarı/aşağı
değil, **yan ok düğmeleri**. Ek şart: **seçim (☑) dinamiğini riske atmamak.**

**Yapılanlar:**
- `program_tab._display_order(cols)` (YENİ): kaydedilmiş sırayı ONARARAK uygular — bilinmeyen
  id'ler atılır, sırada olmayan yeni sütunlar sona eklenir. Yalnız `displaycolumns` ayarlanır;
  **veri sütunları ve `refresh_ops_tree`'nin pozisyonel değer yazımı DEĞİŞMEDİ** (görsel-only).
- `rebuild_tree_columns` sonuna tek satır: `configure(displaycolumns=self._display_order(cols))`.
- `program_tab._col_label(cid)` + `_BASE_COL_LABELS` (YENİ): sıra editörü için sütun etiketleri.
- `view_customizer`: YENİ **"Sütun Sırası"** sekmesi (op tipine değil TABLOYA ait olduğu için
  ayrı sekme). Gerçek tablo gibi soldan-sağa okunan yatay etiket şeridi; etikete tıkla + **◀ / ▶**
  ile taşı; "Sırayı Sıfırla". `_apply` → `params["op_view_col_order"]`, `.ssp` ile kaydedilir.
- `main.py`: `.ssp` yüklenirken `op_view_col_order` yoksa bayat bellek temizlenir
  (`op_view_config` ile aynı desen).
- Yardım penceresi (EN+TR) "CUSTOMIZE VIEW" bölümü güncellendi.

**GÜVENLİK — ☑ sütunu SABİTLENDİ (kritik):** `_on_check_click`/`:1137`/`:4614` ☑ hücresini
**görüntü konumuna** göre tanır (`identify_column(...) == "#1"`). Bu yüzden `Sel` her zaman
1. sıradadır: `_display_order` onu zorla başa koyar (elle düzenlenmiş `.ssp` bile taşıyamaz) VE
`_move_col` hem `Sel` seçiliyken hem de 0. yuvaya taşımayı reddeder (çift kilit). Böylece
seçim/işaretleme kodunda **tek satır değişiklik yok**.

**Testler:** `_test_col_order.py` (9 durum: doğal sıra, clearance başa, Sel pinned, bayat id,
yeni id, küme/tekillik korunumu) + `_test_col_order_gui.py` (gerçek Tk: şerit kurulumu, ◀ ile
yürütme, doğrudan handler çağrısıyla bile Sel oynamaz, `displaycolumns` uygulanır, **değerler
hizalı kalır** ve `column("#1","id") == "Sel"`, Sıfırla). HEPSİ GEÇTİ. `_test_batch`,
`_test_reorder`, `_test_pdf_export`, `_test_split`, `_test_op_library` PASS.
ÖNCEDEN BOZUK (bu değişiklikle ilgisiz): `_test_program_tab_toolbar` (`btn_batch` 2026-07-10
araç çubuğu sadeleştirmesinde kaldırıldı, test bayat), `_test_pass_table` (HANDOVER_2026-07-08).

**GUI SMOKE TESTİ GEÇTİ** (kullanıcı, 2026-07-25 — commit `7db176b` sonrası doğruladı).
Geri alma: `rebuild_tree_columns`'daki tek `displaycolumns` satırını sil.

---

## 2026-07-24 — SÜRÜM 1.010

`version.APP_VERSION` 1.009 → **1.010**. `changelog.py`'ye 1.010 girişi eklendi (operatör-odaklı,
4 madde): per-op pas geri çekilmesi (#90), Pas Tablosu per-pass editör + doldurma + 2B önizleme (#89),
kendini belgeleyen PDF + export seçici (#88), sade changelog (#87). Açılış "What's New" penceresi
1.009 kullanıcısına yalnız 1.010'u gösterir (`entries_since` doğrulandı).

---

## 2026-07-24b — PAS TABLOSU: 2B ÖNİZLEME + P1_Z/P2_Z/P3_Z adları + yardım satırı — #89

**İstek (kullanıcı):** Contact Z→P2_Z (yapıldı), Kök Z→**P1_Z**, End Z→**P3_Z**; pencereye
BASİT bir yardım satırı; ve düzenlerken **2B görselleştirme**.

**Yapılanlar:**
- Sütun adları: `pt_col_z`→"P2_Z", `pt_col_anchor`→"P1_Z", `pt_col_endz`→"P3_Z" (EN/TR/ES).
- Yardım satırı (`pt_help`, pencere üstünde soluk mavi): tek-tık düzenle + Doldur (Hepsine ata /
  Kademeli) sade anlatım; "P1_Z = başlangıç, P2_Z = P1_Z + Uzatma (temas), P3_Z = çıkış".
- **2B önizleme** (`PassTableDialog._draw_preview`, alt tk.Canvas): her pas P1→P2→P3 şematik
  polyline (renk, seçili kalın), mandrel profili soluk, Z yatay / X dikey. `compute_pass_rows`
  satırına `p1x/p1z/p2x` eklendi (P1 şematik olarak P1_Z kökünde çizilir → sütunlarla TUTARLI).
  refresh() + satır-seçiminde yeniden çizilir → STAGED düzenlemeler canlı görünür (Apply gerekmez).
  Motor DEĞİŞMEDİ (yalnız görsel; last_calculated_paths/G-code etkilenmez).
- **3D ORYANTASYON EŞLEŞMESİ (kullanıcı):** önizleme, motorun negatif-X rulo tarafında yaptığı
  mandrel-merkezi aynalamasını (`2·cx − x`) uygular — `roller_positive_x_side` False ise passes +
  mandrel profili Z ekseni etrafında aynalanır. Böylece 2B önizleme 3D simülasyonla aynı tarafta
  görünür, kolay karşılaştırılır. Yalnız görsel.
- help_window pinning bölümü P1_Z/P2_Z/P3_Z + önizleme notuyla güncellendi (EN+TR).
- Doğrulama: önizleme koordinatları tutarlı (anchored: P1_z sabit 10, P2_z 10→35→60); tüm
  motor+PDF+batch suitleri GEÇTİ. **Canvas'ın kendisi GUI smoke BEKLİYOR** (Tk headless test edilemez).

---

## 2026-07-24 — PAS TABLOSU PER-PASS EDİTÖR YENİDEN TASARIM: Kök Z + Uzatma + doldurma yardımcıları — #89 (checkbox KALDIRILDI)

**İstek (kullanıcı):** Anchored sweep'i checkbox'la değil, Pas Tablosunda "hepsinin başlangıcını
aynı yap + p2 uzatmayı değiştir + progressive gibi otomatik hesap" ile yapabilmek.

**Kararlar:** Kök Z (target_z) + Uzatma (p2_z_extend) düzenlenebilir sütunlar; Contact Z salt-okunur;
Set-all + Progressive doldurma; **`sweep_anchor_start` checkbox'ı KALDIRILDI** (dün eklenip
commit'lenen Faz-1 91a0913 geri alındı — artık el ile pas tablosundan yapılıyor).

**Yapılanlar:**
- Motor (`path_generator.py`): pass_edits YENİ okuma — `target_z` (kök) + `p2_z_extend` (uzatma)
  per-pass override (eski `contact_z` pini bunlarla değiştirildi). Pinler target_z'den ÖNCE okunuyor.
  `contact_z = target_z + p2_z_extend`. `eff_clearance` per-pass korundu. Son pas için `last_op_end_z`
  = gerçek pinli contact. `_anchored_sweep` mantığı silindi.
- Ayna `compute_pass_rows`: per-pass anchor/extend override; satıra `anchor`+`extend` eklendi.
- Diyalog `PassTableDialog`: sütunlar pas·**Kök Z**·**Uzatma**·Contact Z(ro)·Klerens·Açı·Reach·EndZ·src·warn
  (End X düştü). Kök Z/Uzatma/Klerens/Açı/Reach çift-tık düzenlenebilir; Contact Z salt-okunur.
  YENİ **doldurma çubuğu**: alan seçici + **Hepsine ata…** (tek değer tüm paslara) + **Kademeli…**
  (ilk→son lineer rampa). Hepsi staged → Apply (mevcut undo/Cancel/Pin-temizle).
- UI temizlik: `sweep_anchor_start` universe/label/editor checkbox + `lbl_sweep_anchor` i18n KALDIRILDI.
  Yeni i18n `pt_col_anchor`/`pt_col_extend`/`pt_fill_*` EN/TR/ES. Help EN+TR "anchored sweep" paragrafı
  pas-tablosu iş akışına yeniden yazıldı.
- Testler: `_test_anchored_sweep.py` YENİDEN yazıldı (Set-all anchor + progressive extend → kökler sabit
  [-40,-40,-40], contact 10→35→60; normal kökler adımlar). `_test_pass_pins.py` target_z/p2_z_extend'e
  güncellendi (pas1 anchor=45 extend=10 → contact=55, izole). GEÇTİ. Tüm suitler REGRESYON YOK.

**GUI smoke + FİZİKSEL doğrulama + commit BEKLİYOR.**

---

## 2026-07-23 — PAS-BAŞINA EDİTÖR: Z TEMAS + KLERENS PİNLERİ (Pas Tablosu) — #89 Faz 2 çekirdek (2026-07-24'te KÖK Z+UZATMA'ya dönüştürüldü)

**İstek:** #89 nihai hedef = seçili op için her pasın parametrelerini serbest düzenleyebilen
pencere. Mevcut Pas Tablosu bunun için kullanıldı (staged edit + undo + 3B vurgu zaten vardı).

**Yapılanlar:**
- Motor (`path_generator.py`): iki YENİ `pass_edits` anahtarı okunuyor — `clearance` (pas-başına
  klerens) ve `contact_z` (pas-başına Z temas / erişim). `eff_clearance` = pin varsa o, yoksa
  `op_clearance`; roughing'in HER klerens yerinde kullanılıyor (P2 total_off ~743, P3 anchoring
  ~775-781, `_create_and_store_pass` ~849, geri pas ~913/927). `_edit_contact_z` contact_z'yi
  override ediyor (~732). Yalnız roughing (`not is_finish`); pin yoksa AYNEN eski.
- Ayna `compute_pass_rows` (pass_table.py): pas-başına `eff_clr`/`edit_cz`, per-pass `total_off`,
  anchoring `eff_clr` ile; satıra `clr` eklendi.
- Diyalog `PassTableDialog`: YENİ **Clear.** sütunu; **Z temas (#2) ve Klerens (#3) artık çift-tık
  düzenlenebilir** (roughing; finishing'te bilgi mesajı) ✎ staged işaretiyle → Apply `pass_edits`e
  yazar (mevcut undo/Cancel/Pin-temizle akışı). Sütun sırası: pas·z·clr·açı·reach·endx·endz·src·warn.
- i18n `pt_col_clr`/`pt_edit_rough_only` EN/TR/ES; help EN+TR pinning bölümü güncellendi (Böl/Birleştir
  özet uyarısı dahil).
- Test `_test_pass_pins.py`: ayna pinleri yansıtır (pas1 z=45 clr=10); motor SADECE pinli pası
  değiştirir (pas0/pas2 aynen); pin yok = bit-aynı. GEÇTİ. Tüm suitler REGRESYON YOK.

**Kalan:** Faz 1 opsiyonel clearance rampası (`sweep_clearance_end`) hâlâ ertelenmiş (artık per-pass
clearance altyapısı var → kolaylaştı). Finishing per-pass clearance kapsam dışı. **GUI smoke +
FİZİKSEL doğrulama + commit BEKLİYOR.**

---

## 2026-07-23 — SABİT BAŞLANGIÇ SÜPÜRME (anchored sweep) — #89 Faz 1 çekirdek

**İstek:** Kaba operasyonda paslar normalde temas noktasını Z'de yukarı adımlar. Kullanıcı,
her pasın AYNI başlangıçtan köklenip her pasta daha ileri gitmesini istedi (sabit başlangıç,
büyüyen bitiş). Kararlar: opt-in bayrak (Faz 1), nihai hedef pas-tablosu editörü (Faz 2).

**Yapılanlar (Faz 1 çekirdek):**
- Opt-in per-op `sweep_anchor_start` (yalnız roughing). AÇIKken: `target_z = start_h` sabitlenir
  ve `p2_z_extend` pas başına lineer rampalanır (`+ i/(count-1)·(end_h−start_h)`) →
  temas start_h'ten end_h'e büyür, yaklaşım kolu HEP start_h'te köklenir. Mevcut
  p2_z_extend/effective_p1_z mekanizmasını KULLANIR (`path_generator.py` target_z ~558 +
  p2_z_extend ~722). Tam parametrik → Böl/Birleştir/Devam güvenli; `last_op_end_z` DEĞİŞMEZ
  (formül aynı: end_h + base p2_z_extend).
- Pas tablosu aynası `compute_pass_rows` (pass_table.py) eşitlendi.
- UI: roughing editöründe onay kutusu (p2_z_extend altı), `OP_PARAM_UNIVERSE`+`OP_PARAM_LABELS`,
  i18n `lbl_sweep_anchor` EN/TR/ES, help EN+TR ("HOW MULTIPLE PASSES WORK" / "ÇOKLU PASOLAR").
- VARSAYILAN KAPALI = bit-bazında eski davranış (test kanıtladı).
- Test `_test_anchored_sweep.py`: normal yaklaşım-kökleri adımlar [-40,-15,10]; anchored kökler
  sabit [-40,-40,-40]; temas iki modda da 10→35→60 tırmanır; bayrak yok == False. GEÇTİ.
  Mevcut motor+PDF+batch+retract suitleri REGRESYON YOK.

**Faz 1 kalan ( opt.):** lineer clearance rampası (`sweep_clearance_end`) — anchored sweep
FİZİKSEL doğrulanana kadar ertelendi (clearance ~6 yerde; ilk kesit minimal tutuldu).
**GUI smoke + FİZİKSEL doğrulama + commit BEKLİYOR.**

---

## 2026-07-23 — KENDİNİ BELGELEYEN PDF (tam parametre dökümü) — #88

**İstek:** PDF export'una (yolları aynı perspektiften gösteriyor) TAM parametreler de
eklensin ki farklı program parametre setleri karşılaştırılabilsin.

**Bulgu:** 2D yol diyagramı PDF'te ZATEN vardı (`SpinningCamPDF.add_path_diagram` — vektör
XZ, genel + yakın görünüm, mandrel profili, op-başına renk). Eksik olan tam parametre dökümüydü.

**Yapılanlar (`export_manager.py`):**
- `SpinningCamPDF.add_op_parameters(params)` — HER operasyonun HER anahtar/değerini (sıralı →
  iki PDF yan yana diff'lenebilir) 2 sütunlu tabloda döker. `_fmt_val` latin-1 güvenli
  (çekirdek PDF fontları latin-1; bool→yes/no, float→%g, list/dict→`<tip:n>`, 24 kırpma).
- "Geometry" bölümü "Geometry & Process" oldu: shell, min safety gap, safety standoff,
  mandrel X/Z offset, clamp zone, conformal (all ops), straighten start fillet eklendi.
- `export_pdf` akışına `add_op_parameters(params)` çağrısı (operasyon özetinden sonra).
- Test: `_test_pdf_export.py` — geçerli PDF üretir (4895 B); sıkıştırılmış stream'ler
  çözülünce "Operation Parameters", param anahtarları, op adı, "2D Path Diagram" İÇERİR. GEÇTİ.

**Risk:** düşük (yalnızca export; yol/G-code etkilenmez). **GUI smoke + commit BEKLİYOR.**

**Ek (kullanıcı isteği, aynı gün):**
- PDF param seçimi — DIŞA AKTARIM ANINDA pencere (kullanıcı kararı: Özelleştir sütunu DEĞİL).
  Yeni `ui/dialogs/pdf_param_dialog.py` `PdfParamDialog` — programın operasyonlarında geçen
  TÜM param'ların düz onay listesi (union), Tümünü Seç/Hiçbiri, son seçim GLOBAL hatırlanır
  (`params["pdf_param_selection"]` → settings.json). `main_window.export_pdf_action` dosya
  seçildikten sonra pencereyi açar (İptal = export iptal), seçimi kaydeder ve
  `export_pdf(..., param_selection=...)` geçirir. `add_op_parameters(params, param_selection)`
  düz sete göre filtreler (boş/None = hepsi → ilk çalıştırma davranışı). i18n `pdfsel_*` EN/TR/ES.
  (İlk denenen Görünümü Özelleştir "PDF" sütunu bu karar üzerine GERİ ALINDI.)
- 2D yol diyagramı "General View" KALDIRILDI (kullanıcı isteği) — sadece "Passes (XZ)"
  yakın görünüm kaldı, boşalan yer ona verildi (draw_h 85→110).
- PDF SADELEŞTİRME (kullanıcı isteği): "Geometry & Process" yalnız Blank Radius + Part
  Thickness'e indirildi (önceki genişletme geri alındı); "Machine Settings" (retract artık
  op-başına → yanıltıcıydı), "Calibration" ve "G-Code Templates" bölümleri TAMAMEN kaldırıldı.
  Doğrulama: bölümler PDF'te yok, Blank Radius/Part Thickness/Operation Parameters/diyagram var.
- Test: `_test_pdf_export.py` — düz seçim filtresi (param_selection=["start_z","end_z"] →
  start_z var, p1_x/pass_shape yok) + geçerli PDF. GEÇTİ. (genel retract kaldırıldı) + BAŞLANGIÇ CHANGELOG SADELEŞTİRME

**İstek:** (#87) Açılıştaki changelog metni çok uzun/teknik — birkaç sade cümleye indir.
(#90) Makine sekmesindeki genel pas geri-çekilme değerleri (retract_x/retract_z) artık
operasyon başına ayrı ayrı tanımlanabilsin.

**#87 — changelog sadeleştirme (`changelog.py`):** her sürüm 2–4 kısa, operatör-odaklı
maddeye indirildi (1.009: 8→3). Özellik atılmadı, sadece kısaltıldı. Yalnızca İngilizce
(changelog hiç çevrilmemişti). Commit `f4f6693`.

**#90 — SAF OPERASYON-BAŞINA pas geri çekilmesi (genel değer KALDIRILDI — kullanıcı kararı):**
Kullanıcı "genel bir pas geri çekilmesi olmasın, her operasyon kendi değerini taşısın" dedi.
Önce override modeli (genel + op override) yapıldı, sonra SAF per-op'a çevrildi:
- Çözücü `resolve_pass_retract(op, params)` (`path_generator.py`) — op'ın `retract_x`/`retract_z`'sini
  döndürür; yoksa eski genel / 50 mm'ye düşer (HAM döner; sim abs() uygular, G-code olduğu gibi).
- Sim (`calculate_paths`): `op_retract_x_can`/`op_retract_z` op döngüsünün BAŞINDA hesaplanır →
  HER tip (kaba, bitirme, KESME, BÜKME) kendi değerini kullanır. Kesme/bükme yaklaşım (~438) +
  geri çekilme (~456); şekillendirme (~991) + geri pas (~985). Eski genel `retract_x_can`/
  `retract_z_offset` değişkenleri KALDIRILDI (artık ölü).
- G-code (`generate_gcode`): ileri (~2386) + geri pas (~2434) geri-çekilmesi çözücüyü çağırır;
  başlık notu "(Retract: per operation)" oldu.
- Taşıma: `config_schema.migrate_pass_retract(params)` (migrate_clearance yanında) — her op'a
  eski GENEL değerden `retract_x`/`retract_z` damgalar (idempotent); `main.py load_project`'te
  çağrılır → mevcut programlar AYNEN eski geri çekilmesini korur.
- UI: `retract_x`/`retract_z` DÖRT tipin de universe'üne eklendi; editörde kaba/bitirme (proj sonrası)
  ve kesme/bükme (plunge sonrası) alanları; varsayılan ipucu 50; `_factory_op` iki sözlüğüne 50/50
  eklendi (yeni op'lar açıkça taşır). Makine sekmesindeki GENEL retract spinbox'ları KALDIRILDI.
- i18n `lbl_op_retract_x`/`lbl_op_retract_z` EN/TR/ES; help_window EN+TR notu per-op olarak yeniden yazıldı.
- Test: `_test_pass_retract.py` — çözücü + taşıma + uçtan uca sim/G-code (override yok=50 → 169;
  retract_x=15 → 134). GEÇTİ. Mevcut motor testleri (_test_reverse_linear/reach/progressive_reach/
  straight_line_flatness/batch) REGRESYON YOK. (`_test_program_tab_toolbar.py` ÖNCEDEN bozuk:
  `btn_batch` toolbar sadeleştirmesinde kaldırılmıştı — bu değişiklikle ilgisiz.)

**Geriye uyumluluk:** `migrate_pass_retract` + çözücü fallback → mevcut programlar eski davranışı
bit-bazında korur. `retract_x`/`retract_z` hâlâ MACHINE_PROFILE_KEYS'te (taşıma tohumu olarak;
UI'sı yok, zararsız kalıntı). **GUI smoke + FİZİKSEL doğrulama BEKLİYOR; commit BEKLİYOR.**

---

## 2026-07-22 — OPERASYON SÜRÜKLE-BIRAK SIRALAMA + "# KONUMUNA TAŞI" + SEÇİM PERF DÜZELTMESİ (~10×) + BÜKÜLMÜŞ SAC KAPLAMA AÇ/KAPAT

**İstek:** (1) Program sekmesinde operasyonları Yukarı/Aşağı ile tek tek taşımak yavaş —
20.'yi 2.'ye almak ~36 tıklama. Sürükle-bırak istendi; sürükleme sırasında FARE TEKERİYLE
kaydırma (ekran dışı hedefe ulaşmak için). (2) "Bir op'a tıklamak bazen saniyelerce donuyor,
özellikle çok op varken" — önce SEBEBİ ÖLÇELİM, sonra düzeltelim.

**Yapılanlar (Item 1 — sıralama, `ui/tabs/program_tab.py`):**
- `move_op`'un çekirdeği `_reorder_to(targets, new_start)` helper'ına ayrıldı (remaining-index
  uzayında new_start). ▲▼ düğmeleri/menü davranışı BİREBİR aynı — sadece ortak çekirdeğe delege.
- Sürükle-bırak: `<ButtonPress-1>`/`<B1-Motion>`/`<ButtonRelease-1>` `add="+"` ile bağlandı.
  Press, Tk seçimi daraltmadan ÖNCE çalışır (instance binding class'tan önce) → çoklu-satır bloğu
  yakalar. Küçük eşik (6 px) geçilmeden gerçek sürükleme başlamaz (düz tık hâlâ seçer). Mavi
  ekleme çizgisi (`_drop_line`, tree'ye place). ☑ hücresinde sürükleme YOK (tık = işaret).
- Sürükleme sırasında `<MouseWheel>` listeyi kaydırır (`yview_scroll`) + çizgiyi günceller;
  sürükleme dışında `None` döner → Tk varsayılan kaydırma. 20.→2. senaryosu: tut, tekerle kaydır, bırak.
- Sağ-tık menüsüne "# konumuna taşı…" (`move_op_to_position`, `simpledialog.askinteger`, 1-tabanlı
  satır → new_start=ans-1). Aynı `_reorder_to` çekirdeği; tek Ctrl+Z ile geri alınır.
- i18n: `ctx_move_to`/`dlg_move_to_title`/`dlg_move_to_prompt` (EN/TR/ES). help_window EN+TR güncellendi.

**Yapılanlar (Item 2 — ölçüm + KÖK-NEDEN DÜZELTMESİ, `ui/tabs/program_tab.py`):**
- Teşhis için geçici opt-in perf enstrümantasyonu (`SPINCAM_PERF=1` → `[PERF]` logları) kullanıldı;
  ölçüm bitince KALDIRILDI (kod tabanında iz bırakmadı — sadece düzeltme kaldı).
- ÖLÇÜM (9 op ile): tık başına ~1000–1200 ms. Kök neden = `_flush_entries` önceki op'un HER
  alan-saver'ını çalıştırıyor, her saver `refresh_ops_tree` (+ süre tahmini) çağırıyor → tık başına
  **27 tam tablo yeniden-kurulumu** (~490 ms) + saverlerin re-entrant `on_op_select`'i → ~5× tekrar render.
- DÜZELTME (davranış-koruyan, merkezî): `_flush_entries` artık BULK — savers sırasında
  `refresh_ops_tree`/`_schedule_auto_calc`/`_schedule_forced_calc`/`on_op_select` DEFER edilir
  (`_in_bulk_flush` bayrağı + `_bulk_needs_*`), flush SONUNDA TEK refresh + en fazla bir recalc.
  Ayrıca `_add_prop_entry` saver'ı DEĞİŞMEYEN değeri erken-döner (düz tık = sıfır iş). Re-entrant
  `on_op_select` bulk sırasında atlanır → gereksiz render'lar gitti.
- SONUÇ (ölçülü): tık ~1000–1200 ms → **~110–170 ms** (kaplama açık), `_flush_entries` ~1000 ms →
  **~0.1 ms**, tablo yeniden-kurulumu 27 → **0**. Op sayısıyla artık ÖLÇEKLENMİYOR.

**Yapılanlar (Item 3 — Bükülmüş Sac Kaplaması aç/kapat, `ui/tabs/process_tab.py`):**
- Zaten var olan `show_deformed_blank` param'ı (varsayılan açık) için Process sekmesine onay kutusu
  ("Bükülmüş Sac Kaplamasını Göster", i18n `cb_show_deformed_blank`). Toggle HAFİF redraw
  (`update_deformed_blank(render=True)`) + `save_settings_json()` — TAM sahne yeniden kurmaz, takım
  yolu HESAPLAMAZ. `on_op_select` kaplama KAPALIYKEN `update_deformed_blank`'ı tümden atlar.
- SONUÇ: kaplama kapalıyken tık **~35–90 ms** (kaplama = tık başına en büyük tekil maliyet, #63
  revolve yüzeyi). Tercih settings.json'da kalıcı. SADECE görsel — G-code/sim etkilenmez.

**Doğrulama:** `_test_reorder.py` (saf sıralama matematiği, ▲▼/sürükle/taşı-# hepsi) 17/17 PASS;
tüm dosyalar derleniyor; i18n anahtarları çözülüyor. **GUI SMOKE GEÇTİ** (kullanıcı doğruladı:
sürükle-bırak + mavi çizgi + tekerle kaydırma + taşı-# + Ctrl+Z + kaplama aç/kapat hepsi çalışıyor;
perf before/after ölçüldü). help_window EN+TR güncellendi.

---

## 2026-07-22 — GIT & TAKIM-KÜTÜPHANESİ POLİTİKASI (tek kaynak) + TEMİZ-KURULUM TUTARLILIK KONTROLÜ

**İstek:** "Ne push edilir / ne göz ardı edilir" kuralları tek bir yerde yazılı olsun (benim
oturum-hafızama bağlı DEĞİL) + takım kütüphanesi sürüklenmesini yakalayan bir tutarlılık kontrolü.
Şu anki takım kütüphanem baseline'a TERFİ ETTİRİLMEYECEK (T01xx baseline'ı shiplenmeye devam).

**Bulgu (grounding):** git `tool_geometry/T0101-T0103.STEP` + `tools.default.json`'u izliyor (seed bu
3'ü referanslıyor) → temiz klon TUTARLI (kırılmaz), ama ESKİ takım setini kuruyor. Kullanıcı diskte
T001-T005 kullanıyor (izlenmiyor). Landmine: seed ileride T001-T005'e işaret edip STEP'ler
commit edilmezse temiz kurulum KIRILIR — bunu hiçbir şey engellemiyordu.

**Yapılanlar:**
- **Politika (tek kaynak):** `AGENT_MAINTENANCE_GUIDE.md` yeni **§8 "Git & tool-library policy"** —
  temiz-kurulum invariant'ı (shipped `*.default.json` seed'in referansladığı her STEP git'te
  İZLENMELİ), "her zaman commit / asla commit etme (varsayılan) / 'include my tools' opt-in"
  listeleri. §5 commit-discipline maddesi §8'e işaret ediyor. Hafıza notu (feedback_push_hygiene)
  artık §8'e yönlendiriyor (repo = kaynak, oturum-bağımsız).
- **Tutarlılık kontrolü:** `check_packaging.py` → `check_seed_step_consistency()` (git ls-files ile
  izlenen dosya seti; her seed'in `step_file`/`.STEP` referansları izleniyor mu?). `check_static`'e
  4. adım olarak bağlandı (`python check_packaging.py` artık bunu zorluyor). Git yoksa exists-fallback.
- **Test:** yeni izlenen `_test_seed_consistency.py`. BUGÜN GEÇER (T0101-3 izleniyor & referanslı).
  Negatif doğrulama (throwaway, silindi): T0103'ü izlenmeyen taklit et → 1 problem yakalanıyor.

**Doğrulama:** `_test_seed_consistency.py` PASS; `check_packaging.py` PASSED (static); negatif kontrol
sürüklenmeyi yakaladı. Takım kütüphanesine/seed'e DOKUNULMADI (baseline aynı). Sadece dev/CI aracı,
runtime davranışı DEĞİŞMEDİ.

---

## 2026-07-22 — SİM HIZI SERBEST GİRİŞ ALANI + İŞLEM SÜRESİ GÖSTERİMİ

**İstek:** Sim hız kaydırıcısı yerine istenildiği kadar artırıp azaltılabilen bir GİRİŞ ALANI;
ayrıca "process time" gösterimi — 1× gerçek işlem süresi, 2× yaparsam yarısı vb.

**Çözüm:**
- **Sim hızı:** `process_tab.py` içindeki `tk.Scale` (0.01–2.0 kaydırıcı) → `ttk.Spinbox`
  (from_=0.01, to=1000, increment=0.25, serbest yazım). `_apply_sim_speed` Return/FocusOut/ok
  ile `speed_multiplier`'ı ayarlar; artık 2× ile sınırlı DEĞİL. Eski `_sim_speed_lbl` kaldırıldı.
- **İşlem süresi:** yeni `estimate_process_seconds(sequence, params)` (simulation_controller.py)
  diziyi yürür — kesim segmentleri her pasın feed'iyle (`item[4]`), rapid'ler makine rapid
  rate'iyle; takım-değişim dwell'i (sim-özel) HARİÇ. Bu, sim'in 1×'te oynadığı GERÇEK süre.
  `process_tab.refresh_process_time()` gerçek süreyi (1×) ve ölçekli oynatma süresini (gerçek ÷
  çarpan) `H:MM:SS`/`M:SS` formatında gösterir (`lbl_proc_time` / `lbl_proc_time_none`).
- **Zamanlama sadeleşti:** `RAPID_SIM_MAX_S` cap ve `CUT_SIM_MIN_MM_PER_SEC` floor KALDIRILDI —
  artık serbest çarpan yavaş/uzun işleri hallediyor; yalnızca div-by-zero için 0.001 epsilon.
  Böylece 1× oynatma = gerçek işlem süresi (etiketle tutarlı).
- Refresh tetikleyicileri: hesaplama bitince (`program_tab` post-calc), sim başlarken
  (`main_window.run_sim`), ve hız değişiminde. i18n "slider"→"field" güncellendi.

**Doğrulama:** `estimate_process_seconds` birim testi (100mm@600 + 200mm rapid@6000 = 12.0s;
feed'siz cut→300 fallback=60s; boş=0). `_test_tool_change_position.py` 17/17 PASS. **GUI SMOKE
BEKLİYOR** — Spinbox yazım/ok davranışı + process-time etiketinin çarpanla güncellenmesi.

---

## 2026-07-22 — SİMÜLASYON GERÇEK-HIZ ZAMANLAMASI (kesim = op feed, rapid = makine rapid rate)

**İstek:** Simülasyon hareketleri "temsili gerçek hızlarda" oynasın. Önceki durum: kesim (`cut`)
NOKTA SAYISINA göre zamanlanıyordu (2 noktalı düz-çizgi finish anında bitiyor); rapid ise sabit
görsel hıza (90 mm/s) sabitlenmişti — ikisi de gerçek feed/rapid değerlerinden bağımsızdı.

**Çözüm — ikisi de GERÇEK değerden:**
- **Kesim:** her pas o operasyonun kendi feed'iyle oynar. `path_generator.py` içinde yeni modül
  fonksiyonu `representative_feed_mm_min(op, path, params, center_x)` feed'i mm/min'e çözer
  (`mm_rev` → temsili rpm ile; RPM doğrudan, CSS ise pasın ortalama çapından, spindle limitiyle
  sınırlı — `generate_gcode`'un kullandığı bağıntının aynısı). Değer `("cut", …)` dizi öğesine
  5. alan olarak eklenir (3 append yeri: ileri/geri/tek-pas). Geri pas `back_pass_feed` shim'iyle.
- **Rapid:** makine profilinden `rapid_rate_mm_min` (yeni alan) → mm/s. Programa YAZILMAZ, sadece
  sim zamanlaması. `MACHINE_PROFILE_KEYS`'e eklendi; Machine sekmesi "Program Start / Retract"
  altında "Rapid Rate (mm/min)" alanı (render="none", geometri recalc yok), varsayılan 5000.
- `simulation_controller.py`: `RAPID_SIM_MM_PER_SEC`/`CUT_SIM_MM_PER_SEC` sabitleri kaldırıldı;
  yerine `DEFAULT_RAPID_RATE_MM_MIN=5000`, `DEFAULT_CUT_FEED_MM_MIN=300`, `CUT_SIM_MIN_MM_PER_SEC=3`
  (çok yavaş feed sim'i dondurmasın diye taban), `RAPID_SIM_MAX_S=2.5` (uzun traverse takılmasın).
  Kesim per-pas `item[4]` feed'inden, rapid `params["rapid_rate_mm_min"]`'den hızlanır. Sim hız
  kaydırıcısı yine hepsini ölçekler (`dt / spd`). 1 mm alt-adım + tilt lineer interp korundu.

**Etki:** artık pas-pas hız oranları GERÇEK (yavaş contact-feed finish, hızlı rough'un yanında
yavaş görünür); rapid'ler kesimlerden belirgin hızlı; 2-noktalı düz finish artık akıp geçmiyor.
Yoğun paslar önceki hissini korur (segment < 1 mm → subs==1). `_test_tool_change_position.py`
17/17 PASS (5-alanlı cut öğesi toolchange regresyonunu bozmadı). **GUI SMOKE BEKLİYOR** —
Rapid Rate alanının görünürlüğü/kalıcılığı + hız hissi (feed'ler yavaşsa slider'la hızlandır).

---

## 2026-07-22 — İLK-PAS "ÇOK KISA REACH" BUG'I (follow-blank dejenerasyon koruması)

**Belirti:** Roughing'de `reach_follow_blank` (sactan flanş reach tahmini) AÇIKKEN, taslak
(blank) taban yarıçapına çok yakınsa YALNIZCA ilk pas çok kısa bir reach ile çıkıyordu
(gerçek reçetede 5.85 mm), diğer tüm paslar tam op reach'i (~93.5) kullanıyordu. Kullanıcı
"ilk pasın reach'i çok kısa, spline gibi; gerisi linear sharp exit" dedi. Ayrıca ilk pasın
"daha büyük P2 radius'u var" gözlemi ARAŞTIRILDI ve ÇÜRÜTÜLDÜ — `[PARAM_DEBUG2]` ile P2 radius
tüm paslar için ~aynı (122.27–122.38); tek gerçek aykırı değer REACH. Pass angle da doğru
(91° = progressive fan başlangıcı). **Straighten feature'dan BAĞIMSIZ, önceden var olan bug
(flag KAPALIYKEN de oluyor).**

**Kök neden (`path_generator.py`):** `estimate_flange_reach` tam tabanda ~`(blank - r_base)`
değerine çöküyor (reçetede blank 77.8, taban ~70.25 → 7.55), tabanın hemen üstünde 0 dönüyor.
Motor mantığı: flanş reach > 0 ise onu KULLAN, 0 ise op/progressive reach'e DÖN. Bu yüzden
sadece ilk pas (tek nonzero) o küçük artığı alıyor; gerisi 0 → tam reach'e düşüyor.

**Çözüm (tek noktalı, minimal):** `_follow_reach` hesabından hemen sonra dejenerasyon koruması
— artık bir tabandan (`reach_follow_min`, varsayılan **10 mm**) küçükse `None` yapılır → o pas
diğerleri gibi progressive/op reach'e döner. Follow-blank ZATEN opt-in; sağlıklı flanşlar
(onlarca mm, düzgün azalan) tabanın çok üstünde → ETKİLENMEZ. Dışa doğru fazla-reach güvenli
yön (parçadan uzağa; clearance yine gerçek mandrel üzerinde kontrol edilir). Hem pass-angle
hem raw-exit modu tek kaynaktan otomatik düzelir.

**Taban-altı uzantısı (2026-07-22, aynı gün):** `start_z < 0` (parça alt yüzeyinin, `min_z`,
altında) sorulunca ortaya çıktı: flanş tahmini taban-altında BÜYÜYOR (z=−5→10.8, −10→17.7,
−20→66), 10 mm tabanı aşıp ilk-pası tekrar kısaltıyordu. Ek koşul: `target_z <= min_z` olan
pas için de fallback (parça-altında flanş YOK → tam reach). Sağlıklı reçeteler taban-altına
pas koymaz → onlar için DEĞİŞİKLİK yok. Doğrulandı: `start_z=−5` ilk-pas reach 9.07→93.56.
NOT: bu SADECE reach'i düzeltir — straighten KAPALIYKEN taban-altı `get_radius_fast`
ekstrapolasyonu hâlâ yarıçapı çökertir (z=−20'de −24.8, eksenin altı); straighten AÇIK bunu
da düzeltir (75.2'de kalır). Ayrıca taban-altı fiziksel olarak kıskaç bölgesi → uyarı yine çıkar.

**Ek:** `[PARAM_DEBUG2]` — pas-başına FİNAL geometri log satırı (contact_z, r_contact, P2
radius, eff_angle, final P3, reach) eklendi; ilk-pası gerisiyle kıyaslamak için (zararsız,
mevcut PARAM_DEBUG kalıbıyla aynı).

- **Test:** `_test_straighten_fillet.py` — yeni bölüm 5, iki koruma ayrı ayrı: (a) FLOOR (taban
  ÜSTÜ z=0.5, küçük artık) — `fixed[0]≈88.5` vs `reach_follow_min=0` ile `no-floor[0]≈1.8`;
  (b) BELOW-BASE (z=−5, floor KAPALI) — `below[0]≈88.5` (min_z dalı bağımsız yakaladı). Tüm
  eski testler + byte-identical regresyonu GEÇTİ.
- **Geri alma:** koruma bloğunu sil. (Tek başına `reach_follow_min=0` artık taban-altını geri
  getirmez — min_z dalı ayrı; ikisini de istersen bloğu tümüyle kaldır.)
- **BEKLİYOR:** GUI smoke + gerçek reçetede fiziksel doğrulama. Commit kullanıcıya bırakıldı.

---

## 2026-07-21 — OPERASYON-BAŞINA TAKIM DEĞİŞİM KONUMU (v1.009, opt-in) — global/mutlak/göreli

**İstek:** Şimdiye kadar takım değişimi SABİT bir konumda (global home) oluyordu. Kullanıcı,
her operasyonun kendi takım-değişim konumunu seçebilmesini istedi: ya son pasa **göreli** bir
konum ya da **mutlak** bir konum — ama global DEĞİL, operasyon bazlı. Karar: konumu **gelen
(incoming) operasyon** taşır; güvenlik koruması **yalnızca-uyarı** (sert blok değil).

**Çözüm (varsayılan `global` → eski davranış BİREBİR; iki emisyon yeri tek yardımcıdan):**
- `path_generator.py`: yeni modül-seviye `resolve_tool_change_point(op, prev_end, home_pt,
  mirror_center=None)` — hedefi girdilerin ÇERÇEVESİNDE döndürür (calculate_paths kanonik,
  generate_gcode global/dönüşüm-öncesi). Böylece 3D-sim ile NC/SCL aynı noktayı kullanır.
  Modlar: `global` (home), `absolute` (`tool_change_x/z`), `relative` (`tool_change_dx/dz`,
  önceki pas sonuna göre). Sabitler: `TOOL_CHANGE_MODES`, `TOOL_CHANGE_SWING_MARGIN_MM=5.0`.
- İki senkron yer güncellendi: (1) `calculate_paths` tool-change bloğu (~L251) split retract
  artık hedefi çözer; (2) `generate_gcode` bloğu (~L2026) yeni `_xf_pt` post-processor
  yardımcısıyla hedefi makine koordinatına çevirir. **`global` modda G-code BİREBİR aynı**
  (aynı `(Home Z)`/`(Retract X)` etiketleri, aynı sayılar); custom modda `(Tool Change Z/X, <mode>)`.
- **Yalnızca-uyarı salınım (swing) koruması:** custom bir nokta parça/taslak salınım zarfına
  yakınsa `last_tool_change_warnings`'a eklenir (`_tool_change_swing_check` radyal boşluk ölçer).
  Yol ASLA kırpılmaz. Log `[TOOLCHG]`.
- UI (`ui/tabs/program_tab.py`): `_TOOL_CHANGE_KEYS` her op tipinin `OP_PARAM_UNIVERSE`'üne
  eklendi; op editöründe tilt bloğundan sonra `tool_change_mode` dropdown'ı (global/mutlak/göreli)
  + moda göre X/Z veya ΔX/ΔZ alanları; `OP_PARAM_DEFAULTS` + `OP_PARAM_LABELS` güncel.
- Uyarı yüzeyi (`ui/main_window.py`): `refresh_tool_change_status()` + `_show_tool_change_popup()`
  (clamp/flatness kalıbının aynısı, oturum-susturmalı); `program_tab` calc sonrası çağırıyor.
- i18n (EN/TR/ES): `lbl_tc_*`, `opt_tc_*`, `tip_tc_*`, `status_tc_warn`, `msg_tc_warn_*`.
- Help `_C` (ops EN+TR), `version.py` 1.008→1.009, `changelog.py` 1.009, bu dosya.
- **Test:** `_test_tool_change_position.py` (resolver birim + global birebir + absolute/relative
  G-code + swing uyarı fires/silent) GEÇTİ; clamp/tool_table/pass_table regresyonları GEÇTİ.
- **Geri alma:** operasyonlarda `tool_change_mode` alanını sil (veya `global` yap) → eski davranış.
- **BEKLİYOR:** GUI smoke (dropdown reveal/hide, popup) + custom noktalı bir programın FİZİKSEL
  doğrulaması (salınım güvenliği yalnızca-uyarı, sert-blok değil — operatör sorumluluğu).

**Aynı gün takip (kullanıcı geri bildirimi):**
- **Eksen açıklığı:** X = RADYAL (büyük X = dışarı, parçadan uzağa), Z = EKSENEL (büyük Z = +Z
  makine yönü, mandrel üstüne — tek başına parçadan uzaklaşmaz). i18n `tip_tc_x/z/dx/dz` netleştirildi,
  yeni `lbl_tc_axis_hint` editörde sarı ipucu satırı; help EN+TR "eksen yönleri" paragrafı.
- **Eşzamanlı XZ (opt-in, VARSAYILAN KAPALI):** yeni op alanı `tool_change_simultaneous`. Kapalı =
  Z-sonra-X bölünmüş (güvenli, eski). Açık = tek çapraz `G0 X.. Z..` (hızlı). UI checkbox (mode≠global'de),
  `_TOOL_CHANGE_KEYS`+defaults+labels güncel. Emisyon: `generate_gcode` simultaneous'ta tek satır
  `(Tool Change XZ, <mode>)`; `calculate_paths` tek diagonal rapid.
- **Çarpışma kontrolü GÜÇLENDİRİLDİ (çapraz için şart):** `_tool_change_swing_check` artık TÜM retract
  polyline'ını (2 nokta diagonal / 3 nokta split) alıp `(dest_gap, path_min_gap)` döndürür. `_tc_radial_gap`
  ayrıştırıldı. Uyarı koşulu: `dest_gap < SWING_MARGIN` (M6 taret salınımı) VEYA `path_min_gap < 0`
  (traverse parçaya dalıyor — retract parçadan başladığı için sadece NEGATİF önemli). NOT: diğer taret
  takımlarının şeklini modellemez — geometrik radyal yardımcı, garanti değil. i18n `msg_tc_warn_op/body`
  iki-kontrol açıklamasıyla güncellendi (`pgap` alanı).
- **Test:** `_test_tool_change_position.py`'e `_FakeMgr` (z=50 bulge) traverse-penetrasyon unit testi +
  simultaneous tek-satır G-code testi eklendi; hepsi GEÇTİ. clamp/pass_table regresyon GEÇTİ.
- changelog 1.009 + help `_C` (EN+TR) genişletildi. **BEKLEYEN doğrulamalar hâlâ geçerli.**

**Sim takım-değişim ipucu (kullanıcı isteği — hızlı simülasyonda takım değişimi görünmüyor):**
- `path_generator.py` tool-change bloğu artık `sequence`'e `("toolchange", nokta, giden, gelen)` MARKER
  ekliyor (her değişimde, her mod; G-code bunu KULLANMAZ — paths okur). Negatif-taraf ayna döngüsüne
  `toolchange` X-ayna case'i eklendi.
- `simulation_controller.py`: worker "toolchange" öğesinde ruloyu değişim noktasına park edip GERÇEK-ZAMANLI
  ~0.9s duraklıyor (hıza bölünmez → yüksek hızda bile görünür; stop/pause ile kesilebilir) ve
  `tool_change_active/pos/from/to` bayraklarını set ediyor. `__init__`+finally reset.
- `main.py` yeni `update_tool_change_cue(active,pos,from,to)` (ANA thread): değişim noktasında yarı-saydam
  SARI nabız-marker (SetScale sin ile) + üst-kenar banner (`sim_tool_change` i18n, giden→gelen). `import time`
  eklendi. `ui/main_window.py check_sim_loop` her karede çağırıyor; sim bitince `else` dalında temizliyor.
- i18n `sim_tool_change` (EN/TR/ES). Test: sequence'te tam 1 marker + doğru from/to + nokta doğrulaması eklendi;
  hepsi GEÇTİ. **GUI smoke BEKLİYOR** (banner/marker görünürlüğü, dwell hissi).
- **Rapid hızı (kullanıcı isteği — pas-arası/retract çok hızlı, takip edilemiyor):** `simulation_controller.py`
  rapid artık 5mm-adım+sabit-uyku yerine ~1mm ince adım + SABİT GÖRSEL HIZ (`RAPID_SIM_MM_PER_SEC=90` mm/gerçek-sn,
  `RAPID_SIM_MAX_S=2.5` cap) ile ilerliyor → pas kesme temposuna benziyor. Sim-hız kaydırıcısı (`speed_multiplier`)
  hâlâ ölçekliyor. SADECE simülasyon; G-code/toolpath değişmez. (İnce ayar: sabitleri değiştir.)

**BUGFIX (kullanıcı raporu — relative modda sim≠gcode):** `relative` referansı iki yerde FARKLIYDI:
`generate_gcode` prev_end = `paths_to_use[idx-1][-1]` (pasın ŞEKİLLENDİRME bitişi, per-pass retract'tan
ÖNCE) iken `calculate_paths` `current_pt` = retract SONRASI konum → sim ile NC farklı takım-değişim noktası
hesaplıyordu. Fix: sim artık `toolpaths[-1][-1]` (şekillendirme bitişi) referans alıyor (retract HAREKETİ
hâlâ current_pt'ten başlar). ΔX/ΔZ = son kesme noktasına göre, HER İKİSİNDE aynı. Regresyon testi eklendi
(2-pas op1 + retract≠0: gcode hedefi==forming_end+offset VE sim sequence'inde o hedefte biten rapid var).
Tooltip/help: "relative = FORMING end, otomatik retract'tan ÖNCE" netleştirildi.

**BUGFIX 2 (kullanıcı raporu — negatif-taraf ruloda X yönü/işaret):** Kök neden = motor negatif-taraf
rulo için X'i mandrel merkezinde AYNALIYOR (`side==-1`, ~L876 `2*center_x - x`). `dx` kanonik çerçevede
eklenip sonra aynalanınca sim'de işaret TERSİNE dönüyordu → sim `real_prev - dx`, gcode `real_prev + dx`
(ZIT yönler). Ayrıca absolute modda `mirror_center + abs(...)` işareti eziyordu. Fix: `resolve_tool_change_point`
imzası `mirror_center` yerine `center_x` + `side` aldı; gerçek-çerçeve X kanonik'e `center + side*(x-center)`
ile çevriliyor, relative offset `prev + side*dx`. Böylece kullanıcının GİRDİĞİ İŞARET birebir korunuyor
(abs YOK) ve sim==gcode HER İKİ tarafta. Sim çağrısı `center_x=center_x, side=side`; gcode çağrısı gerçek
çerçevede (varsayılan center_x=None, side=1) — DEĞİŞMEDİ. UI: sarı ipucu artık makineye-özel
(`lbl_tc_axis_hint_pos`/`_neg`, `roller_positive_x_side`'a göre) — "parçadan uzaklaşmak için X'i artır/azalt"
doğru yönü söylüyor. Tooltip `tip_tc_x`/`tip_tc_dx`: "işaret birebir, abs yok; uzak yönü rulo tarafına bağlı".
Test `_test_tool_change_position.py`'e HER İKİ taraf (positive/negative) + ±ΔX simetri (abs değil) + sim==gcode
regresyonu eklendi; hepsi GEÇTİ. **Kullanıcının negatif-taraf makinesinde: parçadan uzak = NEGATİF ΔX.**

---

## 2026-07-22 — Fileto düzleştirme TAKİP: roughing tam izleme + clearance yumuşatma

Kullanıcı geri bildirimi: (a) straight-line finishing beklendiği gibi çalışıyor; (b) roughing'de
ilk pas hâlâ P1'de filetodan etkileniyordu (P2-only düzeltme yetmiyordu); (c) düşük başlangıç
kıskaç-bölgesi uyarısını tetikliyor.

- **Roughing tam izleme:** `_create_and_store_pass`'e `_place_normal(z)` yardımcısı — bayrak açıkken
  YERLEŞTİRME normalleri (yaklaşım yönü `approach_follow_surface` + `auto_align` rotasyon hizası)
  düz duvar normalini (`get_straightened_normal`) kullanır. Böylece P1/yaklaşım ve pas eğimi de
  duvarı izler, filetoya sapmaz. **GÜVENLİK:** clearance/gouge kontrolü BİLEREK gerçek mandrel'i
  (`get_radius_fast`) örneklemeye devam eder → dışbükey dudakta takım yine dışarı itilir, asla
  mandrel'e gömülmez. Fileto şekli (içbükey/dışbükey) sorusu bu yüzden gereksiz.
- **Kıskaç uyarısı yumuşatma:** düzleştirme AÇIK + op straightening kapsamındaysa (roughing veya
  straight-line finishing) kıskaç uyarı dict'ine `"softened": True` eklenir. `refresh_clamp_status`
  (`ui/main_window.py`) uyarıları hard/soft ayırır: soft = sakin durum-çubuğu notu (`status_clamp_soft`,
  mavi-gri), MODAL YOK; hard = eski amber + modal. Sweeping/adaptive finishing düzleştirilmediği için
  hard kalır. i18n `status_clamp_soft` (EN/TR/ES).
- Test genişletildi (`_test_straighten_fillet.py`): roughing temas noktası dışa (min-X), auto-align
  yaklaşım ucu duvara hizalı, kıskaç soft/hard ayrımı, bayrak-kapalı byte-birebir. Regresyon:
  clamp_zone/flatness/pass_table/reach/surface_angle/tool_table GEÇTİ.
- Help `_C` güncellendi. **BEKLEYEN:** GUI smoke + FİZİKSEL doğrulama.

## 2026-07-21 — BAŞLANGIÇ FİLETO DÜZLEŞTİRME (opt-in, auto-detect) — silindir/koni mandrel

**Sorun:** Silindir benzeri mandrel'in duvarı ile alın yüzü arasında küçük bir yuvarlatma
(fileto) radiusu var. Yol üretimi yüzeyi noktasal izlediği için ilk paslar bu küçük radiusu
"tırmanıyor" — oysa o bölge küçük ve ihmal edilebilir; kullanıcı düz duvar açısını izlemek
istiyor. Eski geçici çözüm: Start Z'yi ≥10 verip Machine-tab Program-Start-Z ile global kaydırmak.

**Çözüm (opt-in, varsayılan KAPALI → eski davranış birebir):**
- `mandrel_analyzer.py`: `get_straightened_radius(z)` + `get_straightened_normal(z)` +
  yardımcı `_flat_start_params()`. Fileto→duvar geçişini MEVCUT `get_flat_start_z()` ile
  otomatik bulur (yellow "flat start" ipucunu besleyen aynı dedektör). Geçişin ALTINDA
  gerçek fileto radiusu yerine EKSTRAPOLE edilmiş düz duvar çizgisini döndürür; geçişin
  üstünde ve düz-bölümü olmayan (tamamen eğri) mandrel'de `get_radius_fast`/`get_normal_at_z`
  ile BİREBİR aynı. Fileto içbükey olduğu için ekstrapole çizgi mandrel'in DIŞINDA kalır →
  takım mandrel'e gömülemez (gouge-güvenli).
- `main.py`: yeni param `straighten_start_fillet` (varsayılan `False`; MACHINE_PROFILE_KEY DEĞİL).
- `path_generator.py` iki çağrı yeri, bayrağa GATE'li: (1) roughing temas noktası
  (`r_contact`/`nx,nz` @ contact_z ~473), (2) straight-line finishing 2-nokta çizgisi
  (start_h/end_h ~530). Bayrak kapalıyken tam eski kod yolu.
- **KAPSAM DIŞI (bilerek):** sweeping/adaptive (trace-mandrel-profile) finishing — yüzeyi
  nokta-nokta huglamalı, ekstrapolasyon amacını bozar. `path_generator.py`'de adaptive+sweeping
  dallarına AÇIKLAMA NOTU eklendi ki ileride "neden burada çalışmıyor" hemen görülsün.
- **UI:** Process sekmesi → "Conformal Path Settings" bölümüne "Straighten Start Fillet
  (opt-in)" onay kutusu (`ui/tabs/process_tab.py`); i18n `cb_straighten_fillet` (EN/TR/ES,
  `i18n.py`). `add_checkbox` varsayılan mode="all" → toggle'da yeniden hesap.
- Help (`ui/dialogs/help_window.py` `_C`) + bu dosya güncellendi.
- Test: `_test_straighten_fillet.py` (geometri yardımcıları + straight-line finish + roughing
  entegrasyonu + bayrak-kapalı byte-birebir regresyon) → HEPSİ GEÇTİ (headless).

**BEKLEYEN:** GUI smoke + FİZİKSEL doğrulama.
**Sınır:** geçiş noktası bir sezgisel (slope_threshold=0.08); tuhaf profilde yanlış nokta
seçebilir → gerekirse ileride op-başına manuel override.

## 2026-07-21 — Reçete-taşımalı TARET / TAKIM TABLOSU (SCL post-processor) + takım rengi simülasyonda

**PLC handover (`CAM_TOOL_TABLE_HANDOVER.md`):** PLC artık taret eşlemesini HMI'dan değil
REÇETEDEN alıyor ("recipe always wins"). Tool table taşımayan reçete Start'ta `16#0311` ile
reddediliyor. CAM tarafı = SCL başlığına 5 yeni alan yaz.

**Yapılanlar (4 parça):**
1. **Post-processor** (`recipe_to_scl.py`): `tool_code_from_id` (T0103→103, parser `T(\d+)` ile
   aynı), `normalize_turret` (4 yuva, kod 0=boş, ToolCount=en yüksek dolu yuva, auto açı = eşit
   aralık), `_tool_table_scl` (5 alanı `Header.MaxZ`'den SONRA emit eder + DOĞRULAR). Emisyon
   `generate_scl` içinde MaxZ satırından sonra.
2. **Doğrulama (GÜVENLİK — sert-hata):** Programda kullanılan her `CMD=10 Param` bir yuvaya
   eşlenmiş OLMALI; değilse `ValueError('TOOL_TABLE:...')` → dışa aktarma ENGELLENİR (yanlış
   takıma dönme = çarpışma). Kod 0-255 (byte) aralığı da zorlanır. `export_manager.export_scl`
   hatayı `{'tool_table_error', 'message'}` olarak döndürür; `main_window.export_scl_action`
   dialoglardan ÖNCE `_pre_converter` ile ön-kontrol yapıp mesajı gösterir (+ son blokta backstop).
3. **UI** (`ui/tabs/machine_tab.py`): "Taret / Takım Tablosu" bölümü — 4 yuva (kod+açı), "Açıları
   otomatik" kutusu (işaretliyse açı alanları kilitli + canlı önizleme), "Takım kütüphanesinden
   doldur" düğmesi. `section_frames["turret"]` + adapter 111 `get_ui_sections`'a "turret" (112 SCL
   aktarmaz → yok). Değişiklikler `on_param_change("turret_slots"/"turret_auto_angles")` ile
   `autosave_machine_profile`'a yazılır.
4. **Veri modeli:** `turret_slots` + `turret_auto_angles` → `MACHINE_PROFILE_KEYS`
   (`machine_loader.py`), `main.py load_settings` varsayılan (boş, hepsi 0), `machines/ID111-1.default.json`
   tohumu (101/102/103 — handover örneği; taze kurulum hazır gelir). i18n EN/TR/ES (`frm_turret`,
   `lbl_turret_info`, `turret_*`, `cb_turret_auto`, `btn_turret_populate`).

**Takım kodu doğrulaması (aynı gün, ek):** Takım penceresinde Ekle/Güncelle artık ID'nin PLC
koduna (rakamlar → int; T0201→201, sıfırlar önemsiz) 1-255 dışında veya 0 ise HATA verip kaydı
engeller (`tool_manager._validate_tool_code`, i18n `tm_bad_code_*`). Kök: reçete parser'ı >255'i
SESSİZCE 255'e kırpıyordu. Not: hane sayısı KOZMETİK — T0201 ve T201 ikisi de 201; 3-haneye
geçmek kodu değiştirmez, gereksiz yeniden-adlandırma (STEP dosyaları + kayıtlı programlar).

**Ayrıca:** Takım rengi artık simülasyon ruloUNU boyuyor (`main.py update_roller_visual` — eskiden
sabit 'orange'; geçersiz renkte orange'a düşer). Takım penceresinde renk = dropdown + "…" seçici
(`tool_manager.py`, i18n `tm_color_pick`). STATİK sahne rulosu (update_scene) DEĞİŞMEDİ — orada renk
çarpışma göstergesi (kırmızı=gouge).

**Test:** `_test_tool_table.py` 7/7 GEÇTİ (worked example handover §3 ile birebir eşleşiyor). Tüm
dosyalar byte-compile OK. **GUI smoke BEKLİYOR** (taret bölümü, doldur düğmesi, auto-kilit, eksik-takım
export bloğu) + PLC ekibinin çıktı reçetesini gerçek makinede doğrulaması (handover §7 checklist).
Eski reçeteler geçersiz → yeniden üret.

---

## 2026-07-13 — PLC Auto-tune artık satır BÜTÇESİNİ DOLDURUYOR (tol_min 0.05 → 0.001)

**Operatör gözlemi (haklıydı):** Tolerance 0.01 (elle) → 0.05 (uygulandı), Satır 309 → 213,
hedef 350. Yani zaten bütçe altındaki 309 satır, gereksiz yere 213'e düşürüldü.

**Kök neden:** `auto_fit_plc_tolerance` en ince tolerans tabanı `tol_min=0.05` idi. Bu, elle
girilebilen 0.01'den DAHA KABA. Algoritma 0.05'te 213 satır görüp `no_reduction_needed` ile
erkenden duruyordu (bütçeyi DOLDURMUYOR, sadece "aşma"). Sonuç: elle ayardan bile daha az
satır + daha az clearance.

**Fix:** `export_manager.py` `auto_fit_plc_tolerance` → `tol_min=0.05` **→ `0.001` mm** (≈ tam
çözünürlük, "çok büyük program"). Bisection ZATEN doğruydu: satır sayısı toleransta monoton
azaldığından, bütçeye sığan en KÜÇÜK tolerans = hedefe ALTTAN en yakın satır sayısı (+ en fazla
clearance). Artık elle girilen `plc_tolerance` tamamen yok sayılıp tam çözünürlükten başlar,
bütçe zorladığı kadar kabalaşır → ~349/350. Çekirdek algoritma değişmedi, sadece taban.

**Not:** Satır sayısı kuantize → sonuç hedefin ALTINA/üstüne değil, tam altına oturur (tam 350
garanti değil; aşmak PLC limitini patlatır). Daha ince tolerans = daha fazla satır = DAHA GÜVENLİ
(clearance guard yine de doğrular). `_test_plc_autotune.py` yorum+beklenti güncellendi, 7/7 GEÇTİ.
**GUI smoke BEKLİYOR** (preview "309 → ~349 (hedef 350)" göstermeli).

---

## 2026-07-11 — PLC Otomatik Ayar (satır bütçesine tolerans oturtma) + clearance guard (#86)

PLC belleği çok kısıtlı (tek program/çalışma, sadece doğrusal, 1000 satır sert duvar —
kullanıcı doğruladı: çoklu-DB ve yay YOK). RDP toleransını elle deneme-yanılma yerine,
SCL dışa aktarımında toleransı **hedef satır sayısının altına** oturtan opt-in otomatik
ayar eklendi. Kritik güvenlik: sadeleştirilmiş yol clearance'ı, tam çözünürlüklü (normal
G-code) yolun altına DÜŞÜRÜLMEZ — düşerse uyarır.

**Neden guard şart (kullanıcı sorusu):** RDP toleransı = yolun mandrel'e olan max sapması.
Konveks köşelerde iki korunan nokta arası DÜZ kiriş, köşeyi keserek mandrel'e yaklaşır →
tolerans ≥ clearance ise GOUGE. Kritik-temas noktası korunuyor ama komşu kirişler değil.
Bu yüzden clearance kirişler boyunca örneklenip ölçülür (sadece köşe noktaları değil).

**Yapılan (uygulandı + headless test GEÇTİ; GUI smoke + commit BEKLİYOR):**
- **`main.py`** `load_settings`: `plc_auto_tune` (bool, False), `plc_target_lines` (int, 1000).
- **`machine_loader.py`** `MACHINE_PROFILE_KEYS`: iki yeni anahtar eklendi (profile taşınır).
- **`path_generator.py`:**
  - `__init__`: `last_plc_paths` (son PLC-modu decimate edilmiş yollar).
  - `generate_gcode` PLC dalı → yeni `decimate_all_paths()` helper'ına delege + `last_plc_paths` set.
  - `measure_min_clearance(paths, params)` (YENİ) — DÜZ segmentler boyunca örnekler
    (kiriş köşe-kesmesini yakalar); `clearance = |x−cx| − (R + blank + shell + r_tool)`.
- **`export_manager.py`** `ExportManager.auto_fit_plc_tolerance(...)` (YENİ, saf/read-only) —
  bütçe üzerinde bisection (satır sayısı toleransta monoton azalır; bütçeye sığan en KÜÇÜK
  tolerans aynı zamanda en fazla clearance'ı korur). Durumlar: `no_reduction_needed` / `ok`
  / `clearance_limited` / `infeasible_budget`.
- **`ui/tabs/machine_tab.py`** PLC bölümü: "Auto-tune" onay kutusu + "Target Max Lines"
  girişi; `_sync_plc_states()` merkezi etkin/pasif mantığı (auto açıkken tolerans alanları
  read-only, target aktif; PLC kapalıyken hepsi pasif).
- **`ui/main_window.py`** `export_scl_action`: auto açıkken dizi-boyu sorusunu ATLAR,
  auto-fit çalıştırır. Dosya YAZILMADAN ÖNCE her durumda ÖNİZLEME diyaloğu gösterir
  (`msg_autotune_preview`): tolerans elle→uygulanan, satır before→after (hedef), min
  clearance vs normal — güvenli/uygun durumda `askokcancel`, riskli durumda uyarı+önizleme
  `askyesno`. Başarı penceresine ayrıca "Auto-tune: tol … → … satır, min clearance …" notu.
- **`i18n.py`**: `cb_plc_autotune`, `lbl_plc_target`, `msg_autotune_title/clearance/infeasible/preview/note` (EN/TR/ES).
- **`changelog.py`** `"1.007"`: 3 kullanıcı-yönelik madde eklendi (auto-tune + güvenlik guard + önizleme).
- **`_test_plc_autotune.py`** (YENİ): kiriş-örnekleme gouge yakalama (full=2.00 / chord=−6.00),
  decimation, 4 auto-fit durumu + monotonluk — HEPSİ GEÇTİ.

**Geri alma:** `plc_auto_tune` varsayılan False → checkbox kapalıyken davranış birebir eski
(dizi-boyu sorusu + elle tolerans). Sadece opt-in. Auto açıkken tolerans/exit alanları
otomatik hesaplanır (elle değer yok sayılmaz — read-only yapılır).

**GOTCHA:** floor = tam çözünürlüklü yolun min kiriş-clearance'ı (`last_calculated_paths`).
Auto-fit her denemede `generate_gcode`+`parse_gcode` çağırır (~18 iter, export anında ucuz).
Exit toleransı auto'da ana toleransla EŞİTLENİR (tek dial). `min_safety_gap` DEĞİL, normal
G-code'un kendi clearance'ı taban — yani "PLC modu normal moddan daha az güvenli olamaz".

---

## 2026-07-10 — Operasyon "Birleştir" (Unite) — Böl'ün tersi (#85)

Program sekmesinde `Böl` (Split) bir çok-paslı operasyonu bitişik parça-operasyonlara
ayırıyordu; kullanıcı bunun tersini istedi: seçili operasyonları TEK operasyonda
birleştirmek. `_split_op`'un matematiksel tersi — hiçbir motor değişikliği yok, sadece
op-dict manipülasyonu; `_start_async_calc()` yolları yeni listeden yeniden üretir.

**Yapılan (uygulandı, GUI smoke + commit bekliyor):**
- **`ui/tabs/program_tab.py`:**
  - `_pass_series(op, end_z_fallback)` (YENİ) — pas başına `{z, angle, reach, tilt}`,
    `_split_op` ile AYNI lerp formülleri. `_pass_previews` artık buna delege ediyor
    (tek doğruluk kaynağı — sürüklenme yok).
  - `_merge_ops(ops, end_z_fallback)` (YENİ) — `_split_op`'un tersi. count toplanır,
    start_z=ilk, end_z=son; açı/reach uçları çocuklar farklıysa/yelpaze varsa
    progressive'e set edilir; interp tilt uçları; `pass_edits` chunk-local→global
    yeniden haritalanır.
  - `_merge_is_exact(...)` (YENİ) — (a) tüm çocuklar aynı YAPISAL alanlara sahip
    (`_MERGE_VARYING_KEYS` dışı) + (b) çocukların birleşik pas serisi ≈ merged pas
    serisi (tol 1e-4). False → UI yaklaşık uyarısı gösterir.
  - `_unite_targets()` — seçim ≥2 ise sıralı liste döner (BİTİŞİK ŞARTI YOK —
    non-adjacent destekli).
  - `_op_start_angle/_op_end_angle/_op_reach_base/_op_reach_start/_op_reach_end`
    (YENİ statik) — endpoint yardımcıları, `_merge_ops` içinden ÇIKARILDI; `_merge_ops`
    + `_unite_conflicts` paylaşır.
  - `_unite_conflicts(children, merged, end_z_fallback)` (YENİ) — çakışan alanları ve
    her biri için çözüm SEÇENEKLERİNİ üretir: `{key,label,options:[{label,patch}]}`,
    `options[0]`=varsayılan (merge default; uygulaması no-op). Ramp alanları
    (pass_angle/reach/tilt): Yelpaze(ilk→son) / İlk / Son / Ortalama. Z: SADECE
    seçimler Z-sırasında değilse (liste-sıralı span ≠ min→max) → start_z/end_z
    İlk/Son/Min/Maks. Diğer skalerler (clearance, rot…): İlk/Son/(Ortalama sayısalsa).
  - `_apply_unite_choices(merged, conflicts, choices)` (YENİ) — seçilen option
    patch'lerini merged kopyasına uygular.
  - `unite_ops()` — tip/takım aynı + kesme/kıvırma değil kontrolü; `exact AND between==0`
    ise SESSİZ (temiz split re-join); aksi halde `UniteResolveDialog` açar → iptal=return,
    değilse `final=_apply_unite_choices(...)`. `ops[:]=remaining` +
    `remaining.insert(targets[0], final)`; undo/refresh/select/async-calc.
  - Sağ-tık menüsüne `Birleştir` (Böl'ün hemen ardından), `unite_ok` ile gated
    (seçim ≥2).
- **`ui/dialogs/unite_resolve_dialog.py` (YENİ):** `UniteResolveDialog` — reorder banner
  (k adet op taşınacak) + Z-span satırı + çakışma başına readonly Combobox; OK →
  `result={key: seçili index}`, Cancel → None. Split dialog stiliyle (canvas+scrollbar).
  Çakışma yoksa ama yaklaşıksa uyarı notu.
- **`i18n.py`:** `btn_unite`, `msg_unite_title/badsel/incompat/done`; resolver anahtarları
  `unite_resolve_help/reorder/span/noconf_approx`, `unite_col_field/resolution`,
  `unite_opt_ramp/first/last/avg/min/max` (hepsi EN/TR/ES). ESKİ `msg_unite_approx_warn` +
  `msg_unite_reorder_warn` KALDIRILDI (resolver dialog yerini aldı).
- **`ui/dialogs/help_window.py`:** EN+TR bloklarında Split yanına Unite/Birleştir; Unite
  paragrafı resolver dialog'u açıklıyor (Z/açı/reach/tilt/clearance seçenekleri).
- **`changelog.py` + `version.py`:** 1.007 (2 madde: unite + resolver) + APP_VERSION bump.
- **`_test_unite.py` (YENİ):** split→merge round-trip `calculate_paths` ile BİREBİR;
  yaklaşık tespiti; non-adjacent; pass_edits hayatta kalması; resolver çakışma tespiti
  (clearance+açı, reach/Z değil), default=no-op, operatör override (clearance→Son,
  açı→sabit), Z-sırasız→Min/Maks, temiz split→sıfır çakışma.

**Geri alma:** yukarıdaki eklemeleri kaldır — hiçbiri mevcut davranışı değiştirmez;
`_pass_previews` delegasyonu ve `_merge_ops` endpoint-helper çıkarımı geri alınırsa eski
gövdeleri restore et. Op-dict şeması değişmedi.

**Bekleyen:** GUI smoke (exact birleşim SESSİZ + yollar birebir; farklı op'lar resolver
penceresi açar, seçimler uygulanır; Cancel listeye dokunmaz; non-adjacent'ta aradaki
op'lar arkaya kayar; Undo geri alır); commit.

---

## 2026-07-10 — tools.json + machines/*.json tohum/canlı ayrımı (pull fix) — FAZ 2

FAZ 1'in devamı. `tools.json` (takım düzenleme) ve `machines/*.json` (kalibrasyon)
uygulama tarafından çalışırken YAZILIYOR → izlendikleri için düzenleme/kalibrasyon
sonrası her `git pull` çakışıyordu. FAZ 1 gibi "koddan yeniden kur" burada YETMEZ
(veri kodda yok) → izlenen TOHUM dosyası şart.

**Yapılan (uygulandı, commit bekliyor):**
- **`first_run_seed.py` (YENİ):** `seed_all(base_dir)` — `tools.default.json` →
  `tools.json`, ve her `machines/<id>.default.json` → `machines/<id>.json` (SADECE
  canlı dosya yoksa; MEVCUT dosyanın ÜZERİNE ASLA yazmaz; idempotent).
- **`ui/main_window.py`:** `SpinningApp` oluşturulduktan HEMEN sonra, hem
  `_load_machine_profile` (satır 88) hem `load_tools` (satır 108) ÖNCESİNDE
  `first_run_seed.seed_all(get_base_path())` çağrısı (try/except sarmalı).
- **Tohum dosyaları (izlenen):** `tools.default.json`, `machines/ID111-1.default.json`,
  `machines/ID112-1.default.json` — mevcut canlı dosyaların anlık kopyası (tools tüm
  takımlar r_tool==radius, gouge yok).
- **`.gitignore`:** `tools.json` + `machines/*.json` ignore, `!machines/*.default.json`
  negasyonu ile tohumlar izlenir. `git rm --cached` ile 3 canlı dosya izlemeden çıktı
  (git bunları .default'a RENAME olarak kaydetti — içerik aynı).
- **`packaging_manifest.py`:** SHIP'te `tools.json` → `tools.default.json`; `tools.json`
  NOT_SHIPPED'e; `machines` dizini tohumlarla birlikte gönderiliyor; `first_run_seed`
  CRITICAL_MODULES'e.
- **`_test_seed.py` (YENİ):** 3 test GEÇTİ (tohumdan yaratma dâhil ID112-1, mevcut
  dosyayı ezmeme, idempotentlik). `check_packaging` statik GEÇTİ.
- **Neden ID112-1 kritik:** `migrate_from_settings` sadece ID111-1 yaratır; ID112-1
  kendini YARATMAZ → tohum olmadan temiz klonda o makine KAYBOLURDU.
- `PULL_MIGRATION_settings.md` tools/machines için de tek-seferlik adımla güncellendi.
- **`migrate_before_pull.bat` (YENİ):** müşterinin çift-tıkla çalıştıracağı script —
  zaman damgalı yedek al → izlenen kopyaları sıfırla → `git pull` → yedekten geri yükle.
  Yedek her zaman ÖNCE alınır (güvenli). Müşteri bu .bat'ı pull'dan ÖNCE elden almalı.

**HOTFIX (aynı gün, commit sonrası GUI'de çıktı):** `machines/` artık hem canlı
`ID111-1.json` hem tohum `ID111-1.default.json` içerdiği için `list_machine_profiles`
glob'u `*.json` İKİSİNİ de yüklüyordu → aynı `machine_id` iki kez → makine-seçici
ağacı `TclError: Item ID111-1 already exists` ile ÇÖKÜYORDU. Fix: `machine_loader.py`
`list_machine_profiles` `.default.json` biten dosyaları ATLAR. `_test_seed.py`'ye
regresyon testi eklendi (4/4 GEÇTİ). Sandbox git-testi bunu YAKALAYAMAZDI (sadece git,
uygulama değil) — GUI başlatma bu sınıf hataları için ŞART.

**Bekleyen:** GUI smoke (temiz klon simülasyonu: canlı dosyaları sil → başlat →
tohumlanıyor mu). `.ssp` müşteri programları bu değişiklikten ETKİLENMEZ.

---

## 2026-07-10 — settings.json git'ten çıkarıldı (pull çakışması fix) — FAZ 1

Kullanıcı: biri pull edince değiştirilmiş dosyalar (özellikle settings) yüzünden
git çakışma hatası veriyor. KÖK NEDEN: uygulamanın çalışırken SÜREKLİ yazdığı
dosyalar git'te İZLENİYOR → her kullanıcının kopyası repodan ayrışıyor → `git
pull` yerel değişikliklerin üzerine yazmayı reddediyor.

**Analiz (kod doğrulandı):** SADECE `settings.json` gerçekten çakışıyor
(`save_settings_json` her etkileşimde yazar). `layout.json` yalnızca OKUNUR
(gui_manager, yazma yok) → drift yok. `materials.json` yalnızca YOKSA yazılır
(`save_default_materials` `if exists: return`) → drift yok. Bu ikisi İZLENMEYE
DEVAM (çakışmıyorlar). `tools.json` + `machines/*.json` düzenlenince/kalibre
edilince çakışır → FAZ 2'ye ertelendi.

**Yapılan (FAZ 1, commit b13e502, PUSH'lu):**
- `.gitignore`: `settings.json` eklendi. Uygulama yoksa kod varsayılanlarından
  yeniden kurar (main.py load_settings `if os.path.exists` → yoksa default_params).
- `packaging_manifest.py`: SHIP_NEXT_TO_EXE'den ÇIKARILDI, NOT_SHIPPED'e eklendi.
  YAN FAYDA: exe artık dev'in kamera/`_admin:true`/lisans yolu durumunu tohum
  olarak SHIPLEMİYOR (müşteri temiz kod varsayılanıyla, admin DEĞİL başlıyor).
- `git rm --cached settings.json` (yerel dosya korundu, artık ignore'lu).
- `check_packaging` statik GEÇTİ (kaynak tarayıcı NOT_SHIPPED'de bulunca flag'lemez).
- **Mevcut klonlar için TEK SEFERLİK geçiş adımı** `PULL_MIGRATION_settings.md`'ye
  yazıldı (yedekle → `git checkout -- settings.json` → pull → geri yükle).

**FAZ 2 (GELECEK OTURUM):** `tools.json` + `machines/*.json` → izlenen `.default`
tohum + gitignore'lu canlı dosya + ilk-çalıştırmada tohumlama. Takımlar zaten
Export/Import zip ile paylaşılıyor; makine kalibrasyonu yerel kalır. Not: bazı
dosyalar zaten kendini-yaratıyor (materials, ID111-1); ID112-1 YARATMIYOR →
tohum şart.

---

## 2026-07-10 — Taşınabilir takım kütüphanesi: ID-adlı STEP geometrisi + zip dışa/içe aktarma

Kullanıcı: programı push edip başka biri pull edince (veya exe elden verilince)
her seferinde takımları elle yeniden eklemek gerekiyordu. KÖK NEDEN: her takım
STEP dosyasını MUTLAK yol ile saklıyordu (`C:/Users/PC/Documents/CAD_Files/
meksika/Spinning tool 1.STEP`) ve STEP dosyaları repoda YOKTU → başka makinede
yol ölü, geometri gelmiyor. (r_tool/radius zaten tools.json ile taşınıyordu.)
Kullanıcı fikri: STEP dosyalarını takım ID'siyle adlandır → otomatik bulunsun.

**Yapılan (onaylı A+B: hem git hem exe; ID-adlandırma):**
- **`tool_step_loader.py`:** modül sabiti `TOOL_GEOMETRY_DIR = "tool_geometry"` +
  `_STEP_EXTS`. `_resolve_step_path` yeniden yazıldı — ÖNCE konvansiyon
  (`tool_geometry/<id>.<ext>`, base_dir=get_base_path() yanında, ID'den bulunur,
  makine-bağımsız), SONRA eski `step_file` (relatif→cwd→mutlak) GERİYE-UYUM
  fallback'i. Konvansiyon dosyası varsa bayat mutlak yolu EZER.
- **`tool_library_io.py` (YENİ):** `sync_tool_geometry(base, tool, old_id)` —
  eklenen/düzenlenen takımın harici STEP'ini `tool_geometry/<id>.<ext>`e kopyalar,
  ID değişince yeniden adlandırır, `step_file`i taşınabilir relatif yola normalize
  eder. `export_library`/`import_library` — tools.json + her takımın STEP'ini tek
  `.zip`e paketler / geri okur (git dışı paylaşım). `find_geometry_file`,
  `geometry_dir`. Ağır bağımlılık yok (os/json/shutil/zipfile + tool_step_loader
  sabitleri).
- **`ui/dialogs/tool_manager.py`:** Add/Save artık `_sync_geometry` çağırıyor
  (kopya/rename + normalize, hata SAVE'i bloklamaz). Yeni "Kütüphaneyi Dışa/İçe
  Aktar…" düğmeleri (ağaç altında f_io) + `export_library`/`import_library`
  metotları; içe aktarmada ID çakışması TEK sefer sorulur (Evet=ez / Hayır=atla).
- **MİGRASYON (tek sefer, yapıldı):** `tool_geometry/` oluşturuldu; T0101←Spinning
  tool 1, T0102/T0103←Spinning tool 2 kopyalandı (ID-adlı); tools.json 3 mutlak
  yol → relatif konvansiyon yoluna güncellendi.
- **Paketleme:** `packaging_manifest.SHIP_NEXT_TO_EXE`e `("tool_geometry", True)`
  eklendi (build_exe zaten dizinleri copytree ile kopyalıyor; check_packaging
  _DATA_RE STEP'i flag'lemez; statik kontrol GEÇTİ).
- **`i18n.py`:** 18 yeni `tm_*` anahtarı (EN/TR/ES) — dışa/içe aktar düğme+mesajları,
  geometri-sync notu, çakışma diyaloğu.
- **`ui/dialogs/help_window.py` (EN+TR):** "ops" sekmesine "TOOL LIBRARY — SHARING
  TOOLS BETWEEN PCs" bölümü (r_tool makine-özel uyarısı dâhil). AYRICA yeni
  ADANMIŞ yardım sekmesi **"Tools & Calibration"** (`_C["tools"]` EN+TR;
  sections listesine `("help_tab_tools","tools")` ops↔machine arası; i18n
  `help_tab_tools` EN/TR/ES) — takım ekleme, Radius↔Rr farkı ve **Rr ≥ Radius
  gouge kuralı**, kalibrasyon, STEP değiştirme, dışa/içe aktarma + hızlı kontrol
  listesi tek yerde. (Kullanıcı T0102 STEP'ini değiştirince Radius 77.53 oldu ama
  r_tool 74.31 kaldı → r_tool < radius uyarısı bu sekmeyi tetikledi.)

**Doğrulama:** yeni `_test_tool_io.py` 4/4 GEÇTİ (konvansiyon çözümü, bayat
mutlak yolu ezme, export→import round-trip, sync kopya+ID-rename); tüm modüller
conda env'de import oldu; AST temiz; `check_packaging` statik GEÇTİ.
**GUI SMOKE BEKLİYOR** (Takımlar penceresinde dışa/içe aktar düğmeleri, ekleyince
otomatik kopya, 3B ruloların doğru yüklenmesi). Commit EDİLMEDİ.
**Geri alma:** `tool_geometry/` sil + tools.json'u mutlak yollara döndür +
bu tarihli değişiklikleri geri al; `_resolve_step_path` fallback zaten eski
davranışı koruyor.

---

## 2026-07-10 — Her monitöre sığan çözünürlük + Program araç çubuğu sadeleştirme/kaydırma

Kullanıcı: başka bir dizüstünde pencere ekrandan taşıyordu ve kenar çubuğu en
geniş haline sürüklense bile Program sekmesindeki araç çubuğunun Geri Al/Yinele
düğmeleri görünmüyordu (tek satırda ~19 widget, sağdaki öğeler ekrandan taşıyor).
İstek: (1) çözünürlüğü her monitöre uydur, (2) sağ-tık menüsünde zaten olan
düğmeleri kaldır, (3) araç çubuğu taşmasın (kaydırma emniyeti). Üçü de yapıldı.

**Yapılan:**
- **`ui/main_window.py`:** yeni modül düzeyi `_enable_windows_dpi_awareness()`
  (`super().__init__()` ÖNCESİNDE çağrılır) → per-monitor DPI farkındalığı
  (shcore, yoksa legacy `SetProcessDPIAware`), yüksek-DPI dizüstülerde bulanık
  bitmap-germe yerine yerel çözünürlükte render. `__init__` içinde: (a) Tk
  ölçeği gerçek DPI'ye ayarlanır (`tk scaling = dpi/72`; 96-DPI'de ~1.333 =
  no-op → mevcut makinede değişiklik yok, yüksek-DPI'de yazı okunur kalır);
  (b) sabit `1400x900` yerine ekrana KENETLENMİŞ geometri (restore boyu, küçük
  ekranda taşmaz), sonra `state("zoomed")` çalışma alanını doldurur (görev
  çubuğuna saygılı); (c) `minsize(1000, 640)`. Hepsi try/except ile korumalı.
- **`ui/tabs/program_tab.py` — Program araç çubuğu:** AGRESİF sadeleştirme.
  Sağ-tık menüsünde zaten var olan tüm düğmeler kaldırıldı (Devam ⤵, Böl,
  Reach⟲, Açı⟲, Pas Tablosu, Aç/Kapat, Kopyala, Sil, Toplu, Kütüphane,
  Yukarı/Aşağı ▲▼). Kalan: Geri Al/Yinele (artık EN BAŞTA), + Ekle ▾, Öner,
  Takımlar…, Özelleştir…, Gelişmiş kutusu, süre etiketi. `self.btn_reach` ve
  `self.btn_batch` artık yok → onları güncelleyen `_update_batch_button` (1430)
  ve `on_op_select` reach-grileme (1690) zaten `hasattr` korumalı, sorunsuz
  atlanıyor. `t("btn_...")` i18n anahtarları (sağ-tık menüsü, geri-al etiketleri)
  DOKUNULMADI. Pas Tablosu sağ-tık menüsüne EKLENDİ (eksikti).
- **`ui/tabs/program_tab.py` — yeni `_reflow_toolbar()` (kaydırma emniyeti):**
  araç çubuğu widget'ları artık pack yerine `_toolbar_items` listesinde tutulup
  `place()` ile soldan-sağa yerleştirilir; sonraki widget genişliği taşacaksa
  yeni satıra kaydırılır. `place()` seçildi çünkü grid sütun genişliklerini
  eşler ve dar durumda widget'ı çerçeve kenarından taşırıp yeniden kırpabilirdi.
  `<Configure>`'a bağlı + `after_idle`/`after(200)` ile ilk çizim. Genişlik
  değişmezse erken döner (Configure gürültüsü yok). Frame yüksekliği kullanılan
  satır sayısına kilitlenir (`pack_propagate(False)`). Sonuç: Geri Al/Yinele
  HER çözünürlük/kenar-çubuğu genişliğinde görünür (en solda; en son kaybolacak).
- **`ui/dialogs/help_window.py` (EN+TR):** "BUTON" diyen bölüm başlıkları/gövde
  düzeltildi (Pas Tablosu, Toplu, Kütüphane artık sağ-tık); "OPERASYON EKLEME"
  bölümüne araç çubuğunun sadeleştiği + kaydırdığı notu eklendi; sağ-tık menü
  listesine Pas Tablosu eklendi.

**Kullanıcı geri bildirimi sonrası düzeltmeler (aynı gün):**
- **Maximized açılmıyordu:** `state("zoomed")` erken (plotter.show + Win32
  embed ÖNCESİ) ayarlanıyordu; reparent zoom'u düşürüyordu. `__init__` sonunda
  `after(250)` + `after(900)` ile `_reassert_zoom()` (zaten zoomed değilse tekrar
  zoomla) eklendi.
- **Sash sürükleme yavaştı:** toolbar `<Configure>` artık `_schedule_reflow`
  ile DEBOUNCE'lu (sürükleme dururken ~60ms sonra tek re-layout) — her piksel
  yeniden sarma yok. (Not: sürüklemedeki kalan maliyet PyVista yeniden-render'ı,
  bu değişikliğin dışında.)
- **Undo/Redo öncesi boşluk:** `_reflow_toolbar` başlangıç `x = left_inset (12px)`.

**Doğrulama:** `_test_undo.py` GEÇTİ; her iki modül `spinning_cam` conda env'de
import oldu; AST temiz. **GUI SMOKE TEST BEKLİYOR** (pencere maximized açılıyor
mu, araç çubuğu dar kenar çubuğunda 2. satıra kayıyor mu, Geri Al/Yinele hep
görünür mü, yüksek-DPI dizüstüde ölçek doğru mu). Commit EDİLMEDİ.
**Geri alma:** üç dosyadaki bu tarihli değişiklikleri geri al; davranış eski
tek-satır araç çubuğuna ve sabit `1400x900` pencereye döner.

---

## 2026-07-09 — Parametre etiketi renkli çerçeve vurgusu (#84, GÖRSEL, opt-in)

Kullanıcı: programı devralan başka bir kullanıcıya "şu parametrelere dikkat et"
diyebilmek için bazı parametrelerin ETİKETİNİ (input kutusunu değil) renkli bir
dikdörtgen çerçeveyle işaretlemek istedi. Görünümü Özelleştir (Program sekmesi)
üzerinden yapılandırılabilir.

**Yapılan (hepsi GÖRSEL — değer/yol/G-code'a dokunmaz):**
- **`ui/tabs/program_tab.py`:** modül düzeyinde `BORDER_COLORS` (red/green/blue/
  orange/purple/yellow → hex). `op_view_config[tip]["highlight"] = {key: renk_adı}`
  yeni alan; `_default_cfg` (boş {}) ve `_view_cfg` (stored'dan okur) genişletildi.
  Yeni `_apply_label_highlights(op_type)`: editör kurulduktan sonra `_pkey`'li her
  satırın İLK çocuğunu (metin etiketi; kontrol daima sağda) 1px `highlightthickness`
  renkli çerçeveli bir `tk.Frame` içine `pack(in_=...)` ile sarar → etiketin
  çevresinde İÇİ BOŞ ince renkli dikdörtgen (iç zemin sistem varsayılanı kalır,
  metin okunur; DOLGU DEĞİL). Widget yeniden oluşturulmaz, master değişmez →
  görünürlük/sıralama mantığı etkilenmez. Her iki `_apply_field_visibility`
  çağrısından sonra çağrılır (satır ~1841 cutting/bending erken dönüş + ~2487 ana
  dal). GERÇEK KÖK NEDEN (2 kez kaçırıldı): `pack(in_=border)` etiketin master'ını
  DEĞİŞTİRMEZ (hâlâ row'un çocuğu, border ile KARDEŞ). border sonradan
  oluşturulduğu için istifte etiketin ÜSTÜNDE kalıp metni örtüyordu (önce dolu
  renk = tamamen kapalı, sonra hollow = gri kutu + renkli kenar, metin yine yok)
  → çözüm `lbl.lift(border)` (etiketi border'ın üstüne kaldır; `winfo children`
  istif sırasıyla doğrulandı). Çerçeve 1px `highlightthickness` hollow ring
  (iç zemin sistem varsayılanı, metin okunur).
- **`ui/dialogs/view_customizer.py`:** her parametre satırına "Çerçeve" (Border)
  açılır menüsü (4. sütun, genişlik 96px; diyalog 620→720). Renk adları i18n ile
  çevrili; seçim `highlight` haritasına yazılır. `_vars` tuple 3→4 elemana çıktı
  (`+bdr_var`); `_reset_defaults` çerçeveleri "—"e sıfırlar; `_apply` boş-olmayan
  renkleri toplar. Ayrıca her parametre satırı arasına yatay ayraç (`ttk.Separator`,
  gridde parametre içeriği `2*r`, ayraç `2*r+1`, columnspan=5) eklendi → hangi
  etiketin hangi kutuya ait olduğu bir bakışta görünüyor (kullanıcı isteği).
- **`i18n.py`:** `vc_col_border` + `vc_border_none/red/green/blue/orange/purple/
  yellow` (EN/TR/ES); `vc_info` çerçeve özelliğini anlatacak şekilde güncellendi.
- **`ui/dialogs/help_window.py`:** Customize View bölümüne Border açıklaması eklendi.

**Kalıcılık:** `op_view_config` zaten program başına (.ssp) kaydediliyor →
`highlight` de otomatik rider. `after_view_config_changed` seçili op için
`on_op_select`'i zaten yeniden çağırdığından çerçeve Apply'dan hemen sonra görünür.

**Geri alma:** BORDER_COLORS + `_apply_label_highlights` + iki çağrı satırı
kaldırılır, view_customizer 4. sütun geri alınırsa özellik kalkar; `highlight`
alanı eski configlerde yoksayılır (geriye dönük uyumlu).

**Doğrulama:** py_compile OK; headless Tk testi (etiket renkli çerçeveye taşınıyor,
input kutusu/kontrol dokunulmuyor, ilk çocuk = etiket varsayımı entry+checkbox
satırlarında doğrulandı) GEÇTİ. **GUI smoke test + commit BEKLİYOR.**

---

## 2026-07-09 — Kamera: tam açı kontrolü + adlandırılmış görünümler (GÖRSEL)

Kullanıcı: bazı açılara sadece fareyle ulaşılıyordu (düğmelerle değil) ve tek bir
kayıt yuvası vardı. **Kök neden:** iki ayrı kamera sistemi çakışıyordu —
kanonik olan `cam_azimuth/cam_elevation/cam_roll` paramlarından her tam sahne
çiziminde kamerayı YENİDEN kuruyor (`main.py:1320`); eski düğmeler ise CANLI
kamerayı doğrudan itip paramları güncellemiyordu → bir sonraki `update_scene`'de
geri sıçrıyordu. Ayrıca döndürme düğmeleri SADECE azimuth'u değiştiriyordu; dikey
(elevation) ve roll yalnızca gizli/legacy UI'larda (`gui_manager.py`, `ui_sidebar.py`)
vardı.

**Yapılan (hepsi GÖRSEL — yol/G-code/sim'e dokunmaz):**
- **`main.py`:** yeni param `cam_distance` (vars. 800) + `camera_presets` (liste);
  orbit formülünde sabit `dist=800` → `params["cam_distance"]`.
- **`ui/tabs/process_tab.py`:** kamera bölümü tamamen yeniden yazıldı. Tüm düğmeler
  artık kanonik paramları `on_param_change(..., "camera")` ile sürüyor → görünüm
  KALICI. Yatay (±5/±15), Dikey (±5/±15), Roll (⟲⟳ ±15), Zoom (🔍±, ×0.85),
  6 önayar (paramlara yazacak şekilde düzeltildi → artık sıçramıyor), "Kamerayı
  Sıfırla" (0/0/90, 800). Adlandırılmış görünümler: "＋ Mevcut görünümü kaydet…"
  → ada göre `camera_presets`'e ekler; her satır Git/✕. settings.json'da saklanır.
- **`i18n.py`:** `lbl_cam_azimuth/elevation/roll_zoom`, `lbl_saved_views`,
  `btn_save_view`, `lbl_no_presets`, `btn_preset_go`, `dlg_save_view_title/prompt`
  (EN/TR/ES). **help_window:** "NAVIGATING THE 3D VIEW" / "3D GÖRÜNÜMDE GEZİNME"
  bölümüne kamera düğmeleri bloğu.

Eski tek-yuvalı `params["camera"]` (save_cam/reset_cam) kaldırıldı — zaten
başlangıçta OKUNMUYORDU (startup `cam_azimuth` vb. kullanıyor) yani işlevsizdi.
Elevation ±89°'ye kırpıldı (kutup gimbal'ı önlemek için; "Üst" önayarı 89° kullanır).

**GIMBAL FIX (aynı gün, kullanıcı geri bildirimi):** dikey (elevation) artırımları
belli bir noktadan sonra tepe taklak oluyor / takılıyordu. Kök neden: eski kamera
kurulumu `up=(0,0,1)` sonra `camera.roll=90` uyguluyordu; VTK kötü `up`'ı yeniden
diklemiyor → yüksek elevation'da `up·fwd ≈ -1` (up bakış yönüne neredeyse PARALEL)
→ görünüm çöküp ters dönüyordu. **Fix (`main.py` kamera bloğu):** kamera artık
azimuth/elevation/roll'dan SÜREKLİ ortonormal çerçeve olarak kuruluyor — konum +
analitik dik `up` (kutuplarda bile bozulmayan taban-up, sonra bakış yönü etrafında
Rodrigues roll). `camera.roll` artık HİÇ çağrılmıyor. Headless: tüm taramada
(az −180…180, el −90…90, roll 0…180) `up·fwd`=0 ve |up|=1. el=0'da eski ile birebir
aynı `up=(1,0,0)` → Ön/Arka/Sol/Sağ değişmedi; Üst/İzo artık geometrik doğru.
Üst önayarı tam 90°.

**SÜREKLİ DİKEY DÖNÜŞ (2. geri bildirim):** dikey artırımlar ±90'da DURUYORDU
(kelepçe), yatay/roll ise sürekli dönüyordu → tutarsız. Artık dikey de azimuth/roll
gibi −180…180 sarmalıyor (`nudge_el` → `_wrap180`), yani tepe noktasının üzerinden
geçip sürekli dönüyor (kutbun ötesinde kamera trackball gibi ters dönüyor).
Yeniden-kurulum her elevation için ortonormal kaldığından sıçrama/kilitlenme yok
(headless: el −180…180 taramasında up·fwd=0, 15°'lik adımlar birebir düzgün).

**YATAY/DİKEY TAKAS (3. geri bildirim):** düğmeler "tam tersi" çalışıyordu —
varsayılan `roll=90` parçayı yan yatırdığı için ekranın sağ yönü dünya-Z, yukarı
yönü dünya-X; dolayısıyla AZIMUTH ekranda DİKEY, ELEVATION ekranda YATAY hareket
üretiyor (view matrisinden ölçüldü: az+15 → dy=-2.04 dikey; el+15 → dx=-2.39 yatay).
Fix (`process_tab.py`): ◀/▶ satırı artık `nudge_el`, ▲/▼ satırı `nudge_az` sürüyor;
işaretler "içerik oku takip eder" (fare sürüklemesi gibi): ▶=sahne sağa=-el,
▲=sahne yukarı=-az. Etiketler işaretsiz büyüklük (◀◀ 15 vb.).

**KLAVYE 1-9 KISAYOLU (4. istek):** rakam tuşları kayıtlı görünümlere atlar.
Yeni `main.py` `apply_camera_preset(index)` (0-tabanlı; boş yuvada no-op; cam param'ları
yazıp `update_scene("camera")`). Bağlama `main_window.py` `_bind_camera_preset_keys()`
(plotter.show sonrası bir kez): HEM Tk toplevel (`<Key-1..9>`,`<KP_1..9>`; bir alana
yazarken yoksayılır — Entry/Combobox/Spinbox sınıf filtresi) HEM 3B görünüm (VTK).

**GOTCHA (ilk deneme ÇALIŞMADI):** pyvista `add_key_event` argümanı olan callback'i
REDDEDİYOR (`lambda *a:` → TypeError, try/except yuttu → hiç kaydolmadı) ve yalnız TEK
tam keysym eşliyor (numpad kaçar). Fix: `add_key_event` yerine tek `iren.add_observer
("KeyPressEvent", _on_vtk_key)`; `_on_vtk_key` basılan rakamı doğrudan `GetKeyCode()`'dan
okuyor ('1'..'9' hem üst sıra hem numpad/NumLock), `GetKeySym()` (KP_/rakam) yedeği ile.
Tk tarafı 3B pencere odaktayken olayı ALMIYOR (Win32 VTK penceresi Tk değil) — bu yüzden
VTK observer şart. Numpad NumLock AÇIK ister. Kayıtlı görünüm listesi artık "1. Ad" diye
numaralı; "Git" düğmeleri de `apply_camera_preset(i)` çağırıyor (eski `apply_preset`
kaldırıldı). i18n `lbl_preset_keys_hint` (EN/TR/ES) + help_window notu. Headless:
`add_observer` var, `GetKeyCode()` basınca char döndürüyor (SetKeyCode('3')→'3') doğrulandı.

**Geri alma:** düğme etkisi param'a yazıldığı için `cam_azimuth/elevation/roll/
distance`'ı 0/0/90/800 yap veya "Kamerayı Sıfırla"ya bas. Kayıtlı görünümleri
sil → ✕. **DURUM:** headless (syntax+import+i18n+gimbal sweep) OK; **GUI smoke test BEKLİYOR.**

## 2026-07-09 — Çıkış Kavisi tepe konumu (`exit_bow_bias`, 0–1) (opt-in)
exit_bow kavisinin en dolgun noktasının P2→P3 bacağı üzerinde NEREDE olacağını
ayarlar. Kuadratik Bézier kontrol noktası kiriş boyunca kaydırılır
(`ctrl = A + bias·(B−A) + 2·bow·perp`): tepe YÜKSEKLİĞİ tam `exit_bow` mm kalır,
uç noktalar (P2, P3) sabit kalır — yalnızca tepenin bacak-boyu konumu kayar.
- **`path_generator.py`:** `_bezier_bow` + `_make_bow_leg` `bias=0.5` parametresi
  aldı (0.05–0.95'e kırpılır); linear dal `exit_bow_bias`'ı okuyup 3 çağrı yerine
  `bias=_bow_bias` geçiriyor. Headless: bias 0.2/0.5/0.8 → tepe-konum 0.345/0.495/0.645,
  tepe-yükseklik 8.0 sabit, uçlar sabit; bias=0.5 varsayılanla BAYT-AYNI.
- **UI (`program_tab.py`):** exit_bow altına "Kavis Konumu (0-1)" alanı; OP_PARAM
  universe/labels/section/batch/defaults güncellendi. Pas Diyagramı ASCII cheat-sheet
  bias satırı + canvas `ebow_ctrl` bias'a göre `mx/my` konumlandırıyor.
- **i18n:** `lbl_exit_bow_bias` (EN/TR/ES). **help_window:** "EXIT CURVE SHAPE"
  bölümüne Bow Bias maddesi.

**Geri alma:** alanı 0.5 bırak (veya boş) → tam merkezli kavis, eski davranış.

## 2026-07-08f — 4 hata düzeltmesi (cetvel kamera, kaydırma-düzenleme, hız modu, reach çarpanı)

Kullanıcı 4 hata bildirdi:

**1. Cetvel (ruler) ayarı kamerayı uzaklaştırıyor + hesaplama tetikliyor.**
İKİ kök neden:
(a) `plotter.add_ruler()` içeride `add_actor(..., reset_camera=True)` sabit kodlu
→ cetvel her çizildiğinde (her cetvel ayarında VE cetvel açıkken her sahne
güncellemesinde) kamera tüm aktörlere "fit" olup uzaklaşıyor. Fix: `_update_rulers`
add_ruler çağrılarından önce `camera_position`'ı snapshot alıp sonra geri yükler →
cetveller artık gerçek statik overlay.
(b) cetvel spinbox'ları `on_param_change(..., "all")` → `update_scene("all")`
auto-calc açıksa yolları yeniden hesaplıyordu. Fix: cetvel denetimlerine hafif
`"rulers"` modu (`helpers_ui.add_spinbox/add_checkbox`'a `mode=` parametresi;
`process_tab` cetvel satırları `mode="rulers"`). `on_param_change` bu modda
yalnızca `_render_rulers_only()` çağırır (yeni, `main.py`) — hesaplama yapmaz.

**2. İmleç input kutusundayken kaydırma değeri değiştiriyor.**
Kök neden: ttk.Spinbox/Combobox tekerleği sınıf düzeyinde değeri artırır; sekme
sayfası da tekerlekle kaydırır → ikisi birden. Fix: yeni `helpers_ui.scroll_not_edit()`
widget düzeyinde `<MouseWheel>`'i en yakın Canvas ata yönlendirip `"break"` döner
(değeri asla değiştirmez). Tüm spinbox'lara + operasyon combobox'larına
(hız/besleme modu, takım, yön, şekil, tilt) uygulandı.

**3. "Fabrika temiz" roughing op'unda Hız Modu RPM'e değişmiyor (dropdown açılıyor,
seçim yok sayılıyor).** Kök neden: `_add_prop_combo.save` önce `_flush_entries()`
çağırıyordu; `rebuild=True` alanların (Pas Sayısı, Pass Angle) saver'ı
`on_op_select()` ile tüm paneli — combobox dâhil — YIKIP yeniden kuruyor, sonra
`cb.get()` ölü widget'tan okuyor → seçim kayboluyordu. (Yön combosu çalışıyordu
çünkü StringVar okuyor, flush etmiyor.) Fix: `cb.get()` flush'tan ÖNCE okunuyor.

**4. Follow modda reach çarpanı (reach_blank_factor) simülasyon sac gösterimini
etkilemiyor.** Motor + overlay matematiği çarpanı DOĞRU uyguluyor (headless
doğrulandı: 0.5 çarpanı flanş yarıçap uzanımını yarıya indiriyor). Sorun: overlay
`last_calculated_paths`'ten çiziliyor; manuel-calc modunda çarpanı değiştirmek
yeniden hesap tetiklemiyordu → overlay bayat reach ile kalıyor, çarpan yok
sayılmış gibi görünüyor. Fix: `reach_blank_factor`/`reach_blank_offset` alanları
artık `rebuild=True` ("oto a→b" okuması anında güncellenir) + `force_calc=True`
(yeni `_schedule_forced_calc`/`_fire_forced_calc` — auto-calc kapalı olsa bile
arka planda debounce'lı yeniden hesap → overlay/sim tazelenir).

**Doğrulama:** 4 dosya derlendi; `_test_reach_follow`, `_test_deformed_blank`,
`_test_program_tab_toolbar`, `_test_pass_table` GEÇTİ. GUI smoke testi + commit
BEKLİYOR. Geri alma: değişiklikler `helpers_ui.py`, `main.py`,
`ui/tabs/process_tab.py`, `ui/tabs/program_tab.py`'de izole.

---

## 2026-07-08e — Çıkış Kavisi (exit_bow, mm): kararlı P2→P3 eğri kontrolü (opt-in)

Kullanıcı: "Follow modda P3'ü bozamayız, doğru. Genel açı için progressive'li
pass_angle var, o iyi. `exit_arc_angle` gibi ama onu tatmin etmeyen bir şey
istiyorum — P2 ile P3 arasında ESNEK bir eğri; P3'ü (ve reach-follow / progressive
açıyı) BOZMASIN. `exit_arc_angle`'ı belli bir noktadan sonra artırınca son paslar
bozuluyor, komik hareketler yapıyor." → Seçenek (b): P2 ile P3 yakın Z'de, dışa
kavis yapıp geri dönen eğri.

**Kök neden (exit_arc_angle bozulması):** `_tangent_chord_arc` yayı AÇI ile
parametrize (`sweep = 2·α`), yani ~90°'den sonra yarım daireyi aşıp kendi üstüne
KATLANIYOR — dik/near-vertical son paslardaki "komik hareket" bu. Ayrıca yalnızca
linear şekillerde etkili; `spline` şeklinde hiç uygulanmıyordu.

- **`path_generator.py _bezier_bow(A, B, bow_mm, check_res)`** (yeni): P2→P3 (veya
  T2→P3) arasını AÇI yerine mm KAVİS YÜKSEKLİĞİ ile eğen kuadratik Bézier. Uç
  noktalar A/B birebir korunur (P3 asla oynamaz) ve monoton büyür → ne kadar
  artırılırsa artırılsın ASLA katlanmaz. + = tepe (+Z), − = taban (−Z), 0/boş = kapalı.
- **Bağlama (`_create_and_store_pass` linear dalı):** yeni `exit_bow` op alanı
  okunur; set ise çıkış (ve ters paslarda `_swap_legs` çıkış kolu, ayrıca
  `linear_full` düz çıkış) bow-Bézier ile üretilir; boş/0 ise ESKİ davranış
  (tangent-chord yay / düz) → varsayılan byte-aynı.
- **`exit_bow` reach/açıdan BAĞIMSIZ:** headless doğrulandı — bow=0 vs bow=25 ile
  son nokta (P3) BİREBİR aynı ([130,0,120]); bow sadece eğrinin şeklini değiştiriyor
  (max X 130 → 149.5). Yani follow mode + progressive angle'a dokunmuyor.
- **ÖLÜ ALAN TEMİZLİĞİ:** `exit_curve_tension` (path gen'de zaten OKUNMUYORDU,
  hayalet alan) UI/universe/labels/section/batch listelerinden çıkarıldı; yerine
  `exit_bow` kondu. Op dict'te eski değer kalırsa zararsız (yok sayılır).
- **UI (`program_tab.py`):** `is_linear` bloğunda exit_arc_angle'ın hemen altında
  "Çıkış Kavisi (mm)" alanı (her iki linear şekilde). Pas Diyagramı hem ASCII
  cheat-sheet hem canvas artık exit_bow'u çiziyor (`ebow_ctrl` dik-Bézier ctrl,
  görsel ölçek 3px/mm, ±70px clamp).
- **i18n:** `lbl_exit_bow` (EN/TR/ES). **help_window:** yeni "EXIT CURVE SHAPE"
  bölümü (arc-fold sorununu ve bow farkını açıklıyor).

**2. TUR (kullanıcı geri bildirimi — yön + clearance):**
- **Yön hatası (#2 "ilk pas ters yöne kavisleniyor"):** Kök neden = bow yan-yön
  "global +X'e sabitle" kuralıydı; kademeli açı yelpazesi çıkış kirişini RADYAL
  yönden geçirince (pass_angle<90 → radyalin altı, >90 → üstü) dik bileşenin işareti
  TAM o geçişte dönüyordu → ilk pas ters. Yüzey-normali çapası da silindirde AYNI
  sonucu verir (kanıtlandı). Gerçek fix: `_bezier_bow` artık SABİT el-yönü kullanıyor
  (perp = kiriş +90°, işaret bow'dan), kiriş ile pürüzsüz döner, ASLA dönmez → tüm
  paslar aynı yöne. Doğrulandı: down-out ΔZ=+14, up-out ΔZ=+1.3 (ikisi de +Z).
- **Clearance ihlali (#3 "−20'de bazı paslar clearance'ı aşıyor + kolun clearance'ı
  artıyor"):** Kök neden = içe kavis tabanı deldiğinde mevcut ÜNİFORM shift TÜM pası
  (p1/p2/p3) dışarı ötelıyordu → P3 oynuyor + P1→P2 kolu fazla açılıyor. Fix: yeni
  `_make_bow_leg` + `_bow_penetration`; bow, op'un KENDİ clearance'ında (asla güvenlik
  tabanının altında değil) korunuyor:
  - **`exit_bow_trim` AÇIK (yeni op alanı, varsayılan True) = KIRP:** tam bow üretilir,
    yalnızca ihlal eden noktalar radyal olarak clearance yüzeyine itilir (o bölgede
    kontura biner), gerisi tam bow. Kısa/dik son pasta büyük bow korunur.
  - **KAPALI = KISALT:** bow genliği ihlal bitene kadar %15 adımlarla küçültülür
    (pürüzsüz, kırılmasız). Her iki modda da P3 + kol YERİNDE (üniform shift tetiklenmez).
  - `_create_and_store_pass`'e `op_clearance` parametresi eklendi (çağrı yerinde geçildi).
  Doğrulandı: −20 içe bow → trim & clamp min-clearance = 5.0 (op clr, ihlal yok), P3/kol
  birebir sabit.
- **UI:** exit_bow altına "Kavis Kırp (clr)" onay kutusu (`exit_bow_trim`, is_linear).
  universe/labels/section güncellendi; i18n `lbl_exit_bow_trim` (EN/TR/ES). Pas Diyagramı
  `ebow_ctrl` sabit el-yönüne çevrildi. help_window "EXIT CURVE SHAPE" + trim/clamp yazıldı.

**Geri alma:** exit_bow alanını boş bırak → tam eski davranış. `_bezier_bow`
ve tüm dallanmalar `abs(_exit_bow) > 1e-4` ile korumalı. Regresyon: `_test_reverse_linear`
GEÇTİ (exit_arc/ters-bacak bozulmadı).
**BEKLEYEN:** GUI smoke (alanı gir, kutuyu değiştir, diyagramı gör) + FİZİKSEL doğrulama
(dik son paslarda katlanma + ters-yön gitti mi, trim gouge yok mu). spline şeklinde
henüz YOK (sadece linear).

## 2026-07-08d — Pasları rulo TEMAS NOKTASINDA gösterme (opt-in, görsel)

Kullanıcı: "Yolları rulo merkezine göre çiziyoruz ama asıl işi rulo ucu yapıyor.
Yol üretimini hiç bozmadan, rulo boyutu kadar görsel kaydırma ile temas noktasını
görebilir miyiz? Bir onay kutusuyla."

- **`main.py _shift_path_to_tip(p_arr, r_tool)`** (yeni): bir yolun KOPYASINI
  mandrel ekseni X'ine doğru r_tool kadar radyal içeri çeker (merkez → temas
  noktası; `update_deformed_blank` ile aynı ilişki, eksen geçişine karşı 0.1 mm
  kısıtlı). Yalnızca ÇİZİLEN kopya kayar.
- **Render döngüsü:** ana pas tüpü (`p_arr`) çizilmeden önce `show_tip_paths`
  açıksa `_shift_path_to_tip(..., _rtool_for_pass(i))` uygulanır. Projeksiyon/
  analiz/rapid/approach katmanları DEĞİŞMEZ.
- **Yeniden çizim recalc'SIZ:** `_update_scene_impl` artık son render demetini
  `self._last_render_tuple` içinde tutuyor; yeni `redraw_paths_cached()` bunu
  `_pending_paths`'e koyup `update_scene("all", use_cached_paths=True)` çağırıyor.
  Onay kutusu handler'ı bunu kullanır → auto-calc KAPALI olsa bile (varsayılan)
  anında yeniden çizer, yol hesaplaması ÇALIŞMAZ.
- **UI (`process_tab.py`):** "Yolları Rulo Ucunda Göster (temas noktası)" özel
  onay kutusu (görsel bölümü, Pas Mesafe Çizgileri'nin altında).
- **i18n:** `cb_show_tip_paths` (EN/TR/ES). **help_window:** "Tip paths /
  Uç yolları" (EN+TR). **param:** `show_tip_paths` (varsayılan False).

GERİ ALMA: tamamen görsel — path/G-code/simülasyona DOKUNMAZ (yalnızca çizilen
tüpün X'i kayar). Kapatmak için onay kutusunu kaldır. Radyal yaklaşım (eğik
yüzeylerde normal boyunca küçük sapma). Headless smoke: 200→170 (r_tool=30),
Z korunuyor, aç/kapat cache'ten yeniden çiziyor. GUI smoke BEKLİYOR.

---

## 2026-07-08c — 3D görünüme yerleştirilebilir X/Z cetvelleri (opt-in)

Kullanıcı isteği: "3D görünümde her iki eksen için, yerleştirilebilir ve
mesafeleri doğrudan gösteren bir cetvel." Seçilen tasarım: sabit X ve Z ölçek
çubukları (interaktif tıkla-ölç değil).

- **Yeni param'lar (`main.py load_settings`):** `show_rulers` (bool, varsayılan
  False), `ruler_x_at_z` (yatay X cetvelinin oturduğu Z seviyesi),
  `ruler_z_at_x` (dikey Z cetvelinin oturduğu X seviyesi). Hepsi görsel-only.
- **`main.py _update_rulers()`** (yeni; `_update_scene_impl` sonunda
  `_update_grid_dynamic`'ten hemen sonra çağrılır). PyVista `add_ruler` ile iki
  `vtkAxisActor2D` çizer/kaldırır. Her cetvel koordinat sıfırında sabitlenir →
  taksimat etiketleri GERÇEK makine X/Z değerini (mm) okur. Span görünür
  aktörlerden (mandrel/roller/shell/blank) otomatik, 50 mm'lik temiz uca
  yuvarlanır; her 50 mm'de bir majör, 4 minör (=10 mm) taksimat.
- **UI (`ui/tabs/process_tab.py`):** Görsel Ayarlar'da "Cetvelleri Göster"
  onay kutusu + "X cetveli Z konumu" / "Z cetveli X konumu" spinbox'ları.
- **i18n:** `cb_show_rulers`, `sp_ruler_x_at_z`, `sp_ruler_z_at_x` (EN/TR/ES).
- **help_window.py:** VISUAL/GÖRSEL katmanlar bölümüne "Rulers/Cetveller".

GERİ ALMA: tamamen görsel katman — takım yolu/G-code'a DOKUNMAZ. Kapatmak için
onay kutusunu kaldır (varsayılan zaten kapalı). Headless smoke geçti (aç→2
aktör, kapat→None). GUI smoke BEKLİYOR.

**Ek (aynı gün):** Kullanıcı "cetvellerin yönünü ve başlangıç noktasını nasıl
değiştiririm?" → her cetvele **Başlangıç/Bitiş** kontrolü eklendi. Yeni param'lar
`ruler_x_start/ruler_x_end`, `ruler_z_start/ruler_z_end`. `_update_rulers` artık
`pointa=Başlangıç`, `pointb=Bitiş` çiziyor → etiketler Başlangıç'tan mesafeyi
okur (Başlangıç=sıfır işareti), Başlangıç→Bitiş yönü belirler. Bitiş==Başlangıç
ise ESKİ otomatik-sığdırma davranışı (Başlangıç'tan sahne kenarına, 50 mm'ye
yuvarlı) → varsayılan Başlangıç=0 ile etiketler hâlâ gerçek makine X/Z. UI'de
4 yeni spinbox (process_tab), i18n `sp_ruler_x_start/_end`, `sp_ruler_z_start/_end`
(EN/TR/ES), help_window EN+TR güncellendi.

---

## 2026-07-08b — Pas tablosu düzeltmeleri (GUI smoke geri bildirimi)

Kullanıcının ilk GUI smoke testi sonrası (`ui/dialogs/pass_table.py` +
i18n + help_window + `_test_pass_table.py`):

1. **`p2_z_extend` aynası:** tablo Z'si ve uç Z'si artık motorla aynı
   (`contact_z = target_z + p2_z_extend`; klerens normali de contact_z'den).
   Önceden 2 mm'lik extend tabloda görünmüyordu → uçlar motordan kayıktı.
2. **YENİ uyarı "sac ucu aşımı" (`pt_warn_beyond_blank`):** komut edilen
   reach o Z'deki tahmini flanşı >3 mm aşarsa "boşta hareket" uyarısı
   (flanş>0.5 mm iken; sacın tamamen şekillendiği Z'lerde susar — duvar
   üstünde kaymak normaldir). Kullanıcının "ilk pas çok uzakta ama uyarı
   yok" şikâyetinin cevabı: 93° + reach 40 + küçük sac → ~32 mm boşta.
3. **✎ hücre işareti:** beklemedeki düzenleme artık satır renginin yanında
   HÜCRENİN kendisinde "✎ değer" olarak görünür (çift-tık okuma ✎'yi soyar).
4. **Fabrika-temiz kaçış kapısı (`program_tab.py`):** "+ Ekle ▾" alt bölümü
   "— fabrika temiz" ön ayarı (op_presets) YOK SAYARAK temiz op ekler;
   sağ-tık → "Fabrika varsayılanına sıfırla" mevcut opun TÜM parametrelerini
   `_factory_op()` ile değiştirir (tip/ad/açık-kapalı korunur, onay popup'ı,
   tek undo). Kirlenmiş "Varsayılan Kaydet" ön ayarına dokunulmaz.
GERİ ALMA: 1–3 tablo/görselleştirme katmanında, 4 yeni UI girişleri — motor
değişmedi.

---

## 2026-07-08 — Reach/açı öncelik modeli P1–P4 (onaylı `PROPOSAL_REACH_ANGLE_PRIORITY.md`, TODO #72–#83)

Kullanıcı kararları: pas tablosu = POPUP; tablo düzenlemeleri = BEKLEMELİ
(Uygula/İptal); takip modu değiştiricileri = çarpan × + kaydırma mm (kullanıcıya
ait); ters-pas geometri düzeltmesi = **YENİ VARSAYILAN**.

### MOTOR (path_generator.py) — davranış değişiklikleri
1. **Takip modu (reach_follow_blank) MOTORA taşındı, PAS BAŞINA:** her pasın
   reach'i o pasın Z'sindeki flanştan = `flanş × reach_blank_factor +
   reach_blank_offset` (YENİ anahtar, mm). Op dict'i ASLA otomatik yazılmaz
   (R2) → #74/#75 ping-pong kökten öldü; UI'daki `_refresh_auto_reach`
   SİLİNDİ. ⚠ ESKİ takip-modlu .ssp'lerde yol İYİLEŞİR ama DEĞİŞİR (eskiden
   iki uç arası lineer yelpazeydi). GERİ ALMA: yok — Elle moda dönüp eski
   sayıları elle gir (op'taki değerler aynen duruyor).
2. **`pass_edits` (pas pinleri):** op-yerel `{pas_i: {pass_angle, reach}}` —
   EN YÜKSEK öncelik (pin > takip > yelpaze > reach > |p3|). Böl (#64)
   pinleri parça-yerel indekse yeniden eşler.
3. **#81 `exit_arc_angle` artık OP-BAŞINA** (boş = Process-tab genel değeri →
   eski programlar bit-aynı). Editör Yol Şekli bölümüne alan eklendi.
4. **#82 TERS PAS YENİ VARSAYILAN (lineer şekiller):** mandrele giren bacak
   DÜZ, exit-arc kavisi çıkan kola taşındı (`_tangent_chord_arc` helper; yay
   tanjant-kiriş açısı iki uçta simetrik → flip öncesi kurmak eşdeğer).
   exit_arc=0 → bit-aynı. GERİ ALMA: op'a `reverse_legacy_flip: true`.
   Takas modunda exit_mid ATLANIR (giriş bacağını eğerdi). ⚠ FİZİKSEL
   DOĞRULAMA GEREKLİ (kavisli ters paslar makinede yeniden kontrol).

### UI (program_tab / process_tab / main / helpers)
5. **PAS TABLOSU (`ui/dialogs/pass_table.py`, "Paslar ▦" + sağ-tık):** pas
   başına Z/etkin açı/etkin reach/uç nokta/KAYNAK (elle-yelpaze-takip-⭑pin-
   eski override)/uyarılar (klerens sıçraması, Δ<2.5mm yinelenen pas,
   reach≈0 ham çıkış). Çift-tık → beklemeli düzenleme (✎), [Uygula] = TEK
   undo adımı → `pass_edits`; [Pin temizle] pinleri + ESKİ gizli
   override'ları (gui_pass_overrides) kaldırır. Satır seçimi 3B vurgular.
   `compute_pass_rows` motor formüllerinin birebir aynası — motoru
   değiştirirken senkron tut!
6. **#76/#83 TEK HESAP YOLU:** program_tab'daki tüm senkron
   `update_scene("paths")` toggle çağrıları → `_schedule_auto_calc()`;
   Process-tab Hesapla → `_start_async_calc()`; `update_scene` canlı param
   düzenlemelerinde ağır hesabı arka plana devrediyor (`_delegate_async`,
   main.py) → sac yarıçapı değişince DONMA YOK. Startup/proje-yükleme
   (force_path_calc) senkron kaldı.
7. **#77 takip radyosu undo'lu + #73 korumalı** (flanş hesaplanamıyorsa mod
   açılmaz, `msg_follow_blocked`). **#72:** p3_x/p3_z SADECE açısal+uzunluk
   kaynağı etkinken kilitli (reach boşsa düzenlenebilir — legacy |p3| hâlâ
   uzunluk kaynağı). **#75:** yelpaze checkbox'ı kullanıcının — takip
   modunda gri ama ASLA çevrilmez. **#78:** çıkış-modu satırı `_section`
   etiketi aldı. **#79 undo:** `OpUndoStack` artık `extra` yan-durumu
   (gui_pass_overrides) saklıyor → 4'lü tuple (push/undo/redo İMZA DEĞİŞTİ).
8. Reach alanı takip modunda "oto ilk→son mm" gösterir (saver'sız salt-okunur).

### Testler
- YENİ: `_test_pass_edits.py`, `_test_reverse_linear.py`, `_test_pass_table.py`.
- YENİDEN YAZILDI (motor-taraflı takip): `_test_reach_follow.py`.
- GÜNCELLENDİ: `_test_undo.py` (4'lü tuple + sidecar senaryosu),
  `_test_program_tab_toolbar.py` (R2 + tablo + unpin senaryoları).
- DEĞİŞMEDEN GEÇİYOR: `_test_reach`, `_test_reach_foldback`,
  `_test_progressive_reach`, batch/split/continue/flange/surface/clamp/library.
- ÖNCEDEN BOZUK (bu oturumdan BAĞIMSIZ, commit'li kodda da düşüyor):
  `test_path_generator.py::test_empty_operations_list` (legacy op fallback),
  `_test_real_end_z.py` (bayat sütun-indeks assert'i, #67 Sel kayması),
  `_test_deformed_blank.py` (cp1254 konsol Δ karakteri).

### Paketleme
- `packaging_manifest.py` CRITICAL_MODULES += `ui.dialogs.pass_table`;
  `check_packaging.py` statik GEÇİYOR.

---

## 2026-07-07e — Reach/açı parametre sadeleştirme FAZ A (onaylı öneri) — TODO #68

`PROPOSAL_68_REACH_ANGLE_UX.md` kullanıcı ONAYIYLA uygulandı. **SADECE görünüm
katmanı: path_generator'a DOKUNULMADI (4 reach motor testi değişmeden GEÇİYOR),
hiçbir .ssp anahtarı eklenmedi/değişmedi.**

### Ne değişti (program_tab editörü)
- **Reach kaynağı radyosu** (Elle / Sacı takip et) eski `reach_follow_blank`
  checkbox'ının yerinde — AYNI anahtar, 1:1 eşleme. Yanında **"Doldur ⟲"**
  düğmesi (= toolbar Reach⟲; takip modunda İKİSİ DE gri — Q2 kararı,
  `self.btn_reach` state'i on_op_select'te).
- **Takip modunda Reach alanı salt-okunur gri + CANLI**: `_add_prop_entry`'ye
  `readonly` parametresi (saver YOK, binding YOK → bayat değer asla geri
  yazılamaz = **P1 bug fix'in yapısal yarısı**); `_refresh_auto_reach` artık
  taze değeri `_reach_live_var`'a basıyor (= gösterim yarısı; editör rebuild
  edilmez, odak bozulmaz).
- **GERİ BIRAKILABİLİRLİK GARANTİSİ (kullanıcı şartı):** Elle'ye dönüş her an
  serbest — yenileme durur, alan açılır, son hesaplanan değer düzenlenebilir
  başlangıç olarak kalır. Data-level test kanıtlıyor.
- **Çıkış modu satırı**: "AÇISAL — yön=Pass Angle, boy=Reach (P3 X/Z
  kullanılmaz)" / "HAM X/Z". AÇISAL modda **p3_x/p3_z salt-okunur gri**.
- **Sac çarpanı yalnızca takip modunda görünür** (P3 fix — genel çarpan sanılmasın).
- **Progressive Reach satırları Reach'in altına taşındı** (A4; SECTION_KEYS
  path_shape'e güncellendi; gating aynı: pass_angle + count>1).
- **Dürüst mesajlar (A3):** Reach⟲/Açı⟲ bir yelpaze checkbox'ını AÇTIĞINDA
  popup artık bunu söylüyor (`msg_reach_fan_note`/`msg_angle_fan_note`; Ctrl+Z notu).
- **Pass Diagram formül paneline "reach = |P2→P3|" bloğu (A5):** modu, öncelik
  zincirini, follow×factor'ı, clearance-bağımsızlık notunu ve yelpazeyi seçili
  op'un CANLI değerleriyle anlatır.
- **Etiketler (A6):** lbl_reach "Reach (mm)", lbl_reach_factor "Sac çarpanı (×)",
  lbl_reach_end "Son pas reach (mm)", lbl_progressive_end "Son pas açısı (°)"
  (EN/ES eşdeğer). Yeni anahtarlar: lbl_reach_source, rb_reach_manual/follow,
  btn_fill_reach_now, lbl_exit_mode_polar/raw, msg_*_fan_note.
- Help EN+TR: yeni "REACH KAYNAĞI VE ÇIKIŞ MODU" bölümleri.

### Doğrulama
- Motor DEĞİŞMEDİ: `_test_reach` / `_test_reach_foldback` / `_test_reach_follow` /
  `_test_progressive_reach` aynen GEÇİYOR.
- `_test_program_tab_toolbar.py` +1 bölüm: follow → reach ezilir; Elle'ye dönüş →
  yenileme durur, manuel edit hayatta kalır; `_reach_live_var` taze değeri alır.
- Diğer suite'ler (batch/undo/copy/library) GEÇİYOR.
- **GUI smoke test BEKLİYOR; commit BEKLİYOR.** Faz B (iki-yönlü reach↔p3 bind,
  toolbar sadeleştirme) ayrı onay bekliyor — yapılmadı.

## 2026-07-07d — Kopyala + Yeniden Adlandır + Sağ-tık Menü + Operasyon Kütüphanesi — TODO #69/#70/#71

Üç özellik tek oturumda (commit fad9809 SONRASI, henüz commit EDİLMEDİ):

### #69 Kopyala (çoklu)
- Toolbar "Kopyala" + sağ-tık menüsü. Hedef kuralı = Toplu ile AYNI (`_batch_targets`:
  ☑ işaretler varsa onlar, yoksa çoklu seçim; ≥1 yeter). Kopyalar deep-copy, son hedefin
  hemen altına BLOK halinde eklenir, eklenince seçili gelir. Adlı op'un kopyası
  " (kopya)" son eki alır. Undo-tracked (#66), ☑ işaretler temizlenir (indeks kayar).

### #70 Ad + sağ-tık context menüsü
- Opsiyonel `op["name"]` (motor YOK SAYAR; .ssp geri-uyumlu). Listede Tip sütununda
  ad varsa AD, yoksa tip gösterilir. Editörün üstünde "Ad" alanı (`_add_prop_entry`
  string modu; boş = anahtar silinir → tip görünür). Universe/labels/basic'e "name"
  eklendi (4 tip; Customize'da sütun/gelişmiş işaretlenebilir; Toplu'ya kapalı — string).
- **Sağ-tık menüsü** (`_on_tree_right_click`, `<Button-3>`): Yeniden adlandır…
  (simpledialog; önce `_flush_entries` — editördeki eski ad flush'ta ezmesin), Kopyala,
  Aç/Kapat, Devam ⤵, Böl…, Reach⟲, Açı⟲, Toplu (≥2 hedefte aktif), ▲/▼ taşı, Sil,
  Kütüphane…. Seçim dışı satıra sağ-tık önce o satırı seçer; seçim içine sağ-tık çoklu
  seçimi KORUR. Yeniden adlandırma alan-düzenlemesi sayılır → undo-TAKİPSİZ (#66 kuralı).

### #71 Operasyon Kütüphanesi
- YENİ `ops_library.py` (saf çekirdek, Tk'sız): `ops_library.json` exe'nin yanında
  (tools.json gibi app-level; bozuk dosya → [] asla çökmez). Entry: {name, type,
  params(deep-copy), created, machine}. Aynı ad = yerinde üzerine yazma.
  `make_op` = taze kopya + enabled + name.
- YENİ `ui/dialogs/op_library_dialog.py`: tip filtresi, Ad/Tip/Kayıt listesi,
  "+ Seçili op'u kaydet" (ad sorar, aynı adda onaylı üzerine yazma, kaydetmeden önce
  `_flush_entries`), "Ekle ▸" + çift-tık (pencere açık kalır — art arda ekleme),
  Yeniden adlandır, Sil (onaylı).
- `_insert_from_library`: anchor seçimin altına ekler (yoksa sona), undo-tracked,
  **r_tool takım kütüphanesinden TAZELENİR** (`app.sync_operation_r_tools()` —
  [[feedback-calibration-rtool]] bayat-reach gouge riskine karşı), status mesajı.
- `packaging_manifest`: `ops_library.json` → NOT_SHIPPED (runtime-üretilir);
  `ops_library` + `op_library_dialog` + `batch_edit_dialog` → CRITICAL_MODULES.
- "Varsayılan Kaydet" DURUYOR (+ Ekle şablonu olarak farklı iş görüyor).

### Doğrulama
- `_test_op_library.py` GEÇTİ (7: boş/round-trip/izolasyon/üzerine-yazma/
  find-rename-remove/make_op/bozuk-dosya).
- `_test_program_tab_toolbar.py` +3 bölüm GEÇTİ (çoklu kopya + son ek + undo;
  ad Tip sütununda; kütüphane ekleme konum/içerik/r_tool-sync/undo).
- i18n ×3 (~20 anahtar), help EN+TR (kopyala/ad/sağ-tık + OPERASYON KÜTÜPHANESİ bölümü).
- **GUI smoke test BEKLİYOR; commit BEKLİYOR.**

## 2026-07-07c — Özelleştir penceresi kutu hizası düzeltildi (kullanıcı: "kutular sağa sola kaymış")

`view_customizer._build_type_tab` satırları pack + karakter-genişlikli (width=10)
widget'larla diziyordu; Toplu sütununda Checkbutton/Label karışımı da eklenince her
satırın kutuları farklı x'e düşüyordu. FİX: başlık ve gövde artık GRID — kol 0 (parametre
adı) esner, kol 1-3 sabit 76 px (`_COLW`) ve ortalanmış; başlıkta scrollbar genişliği
kadar (18 px) boş kolon 4 telafisi. Gerçek-widget smoke (dialog kurulumu + Apply'ın
columns/advanced/batch yazması) GEÇTİ. Görsel hiza gerçek pencerede DOĞRULANACAK.

## 2026-07-07b — Toplu düzenleme: çoklu-seçim + tek parametre ayarı (Toplu… + ☑ sütunu) — TODO #67

Birçok operasyonun BİR parametresi tek adımda değişir (örn. 5 op'un start_z'sine +2 mm).
Kullanıcının tek tek seçip düzenleme derdini bitirir.

### Ne eklendi
- **Hedef seçimi (İKİSİ DE, kullanıcı kararı):** ops ağacına yeni **☑ ilk sütun**
  (`Sel`, tık = işaret; `<Button-1>` handler'ı "break" döndürür → satır seçimini bozmaz;
  çift-tık ☑ hücresinde Aç/Kapat'ı TETİKLEMEZ) + Treeview'ın yerleşik Shift/Ctrl çoklu
  seçimi. Kural: işaret varsa işaretler kazanır, yoksa seçim (`_batch_targets`).
- **"Toplu…" toolbar düğmesi:** ≥2 hedefte aktif, sayıyı gösterir ("Toplu… (3)").
  `_update_batch_button` → on_op_select + refresh_ops_tree + ☑ tık.
- **`BatchEditDialog`** (`ui/dialogs/batch_edit_dialog.py`): parametre combobox +
  mod radyoları (**+= ekle / = ata / ×= ölçekle**) + değer alanı + **CANLI önizleme
  tablosu** (# / Tip / Eski / Yeni; uygulanamayan satır gri "atlandı"). Uygula'ya
  kadar hiçbir şey yazılmaz; geçersiz değerde Uygula kapalı.
- **Saf çekirdek `ProgramTab._batch_compute`** (headless test edilir): tip evreninde
  olmayan parametre → "na" atla; +=/×= için taban yok (sayısal olmayan default) →
  "nobase" atla ama = ata çalışır; eksik değer sayısal OP_PARAM_DEFAULTS'a düşer;
  `count` tam sayıya yuvarlanır, taban 1.
- **Parametre listesi Özelleştir'den (#59 entegrasyonu, kullanıcı kararı):**
  view customizer'a ÜÇÜNCÜ **"Toplu"** kutusu (yalnız `_BATCH_ELIGIBLE` sayısal
  anahtarlarda; diğerlerinde "—"). `op_view_config[type]["batch"]` olarak .ssp ile
  kaydedilir. Eski config'de anahtar YOKSA küratörlü varsayılana düşer
  (`_DEFAULT_BATCH_KEYS`: speed/feed/count/start_z/end_z/clearance/reach/
  reach_blank_factor/pass_angle/rot/z_pos/plunge_x); açıkça boş [] saygı görür.
- **Undo entegrasyonu (#66):** tüm batch TEK snapshot (`_apply_batch` →
  `_push_undo`) → tek Ctrl+Z hepsini geri alır. Uygulama sonrası editör
  `on_op_select(_flush=False)` ile yeniden kurulur — bayat entry-saver'ın eski
  değeri geri yazması (#56 deseni) engellenir. `_schedule_auto_calc()` çağrılır.
- **☑ işaretleri yapısal değişimde temizlenir** (indeks bayatlar): del/move/split/
  undo-redo/proje yükleme (`_clear_batch_checks`).
- i18n: btn_batch, dlg_batch_title, lbl_batch_*, rb_batch_*, col_batch_old/new,
  msg_batch_noparams/done, vc_col_batch (EN/TR/ES) + vc_info güncellendi.
  Help (EN+TR): "TOPLU DÜZENLEME" bölümü + Özelleştir bölümüne üçüncü kutu notu.

### Doğrulama
- `_test_batch.py` GEÇTİ (9 senaryo: add/set/scale, na/nobase atlama, default
  fallback, count int+taban-1, bool guard, default cfg, _view_cfg geri-uyum, eligible seti).
- `_test_program_tab_toolbar.py` GENİŞLETİLDİ + GEÇTİ (☑ sütunu, undo/redo düğme
  durumları, batch düğme enable/disable + sayı, uçtan uca batch apply + tek-adım undo).
  NOT: On işareti values[1]→[2] kaydı (☑ öne eklendi) — test güncellendi.
- `_test_undo.py` / `_test_continue.py` / `_test_split.py` GEÇİYOR; 4 dosya derleniyor.
- **GUI smoke test BEKLİYOR** (☑ tıklama, canlı önizleme, gerçek pencerede).

### Geri alma
`program_tab.py`: _BATCH_* sabitleri, `_default_cfg`/`_view_cfg` "batch" anahtarı,
Sel sütunu (3 yer), `_on_tree_click`, batch metod bloğu, btn_batch, 5 adet
`_clear_batch_checks` çağrısı. `view_customizer.py`: üçüncü kutu. Dialog dosyası +
`_test_batch.py` sil. i18n anahtarları + help bölümleri.

## 2026-07-07 — Program sekmesi Geri Al / Yinele (↶/↷ + Ctrl+Z/Ctrl+Y) — TODO #66

Operasyon LİSTESİNİ değiştiren her düğme işlemi artık geri alınabilir (kullanıcının
asgari şartı: **Böl geri alınabilmeli**). Snapshot tabanlı: işlem ÖNCESİNDE
`operations` listesinin deep-copy'si yığına itilir — işlem başına özel ters-mantık yok.

### Ne eklendi
- `program_tab.py`: modül seviyesinde **`OpUndoStack`** (saf mantık, Tk'sız →
  headless test edilebilir). 50 derinlik; dolunca EN ESKİ sessizce düşer; yeni işlem
  redo yığınını temizler (standart editör kuralı). Girdiler `(etiket, ops deep-copy,
  seçili idx)`.
- İzlenen işlemler (9): `add_op`, `del_op`, `move_op` (▲▼), `toggle_op_enabled`
  (çift-tık dâhil), `continue_from_previous`, `compute_reach_from_blank` (Reach⟲),
  `compute_angle_from_surface` (Açı⟲), `open_split_op` (Böl), `_apply_suggested_ops`
  (✨Öner ekleme). Push, tüm doğrulamalardan/dialog onayından SONRA, mutasyondan
  HEMEN ÖNCE. Alan yazımı (property editor) BİLEREK izlenmiyor (kullanıcı kararı).
- Toolbar: **↶ / ↷** düğmeleri (zaman etiketinin solunda), yoksa disabled.
  Kısayollar toplevel'a bağlı: Ctrl+Z / Ctrl+Y (+Ctrl+Shift+Z). GUARD:
  Program sekmesi görünür değilse (`frame.winfo_ismapped()`) veya odak yazı
  girişindeyse (Entry/TEntry/Text/TCombobox/Spinbox) kısayol YOK SAYILIR —
  alana yazarken Ctrl+Z listeyi geri sarmaz.
- `_apply_history`: önce `_flush_entries()` (bekleyen düzenleme karşı-yığın
  snapshot'ına girsin), sonra saver'lar temizlenip editör widget'ları yıkılır
  (#56 bayat-saver deseni, del_op ile aynı), liste takas, tree yenile, seçim geri,
  `_schedule_auto_calc()` (auto-calc kapalıysa hesap YOK — mevcut davranışla uyumlu).
  Durum çubuğunda "Geri alındı: {işlem}".
- `main_window.open_project_action`: proje yüklenince `clear_undo_history()` —
  geçmiş oturuma/projeye özel.
- i18n: `act_move_op`, `msg_undo_done`, `msg_redo_done` (EN/TR/ES). Help (EN+TR):
  "GERİ AL / YİNELE" bölümü eklendi.

### Doğrulama
- `_test_undo.py` GEÇTİ (7 senaryo: restore, redo, deep-copy izolasyonu, redo-temizleme,
  50-derinlik + en-eski-düşer, boş yığın None + clear, iç içe undo/undo/redo).
- `_test_continue.py` + `_test_split.py` GEÇTİ (regresyon yok), 4 dosya derleniyor.
- **GUI smoke test BEKLİYOR** (düğme durumları, kısayol guard'ları gerçek pencerede).

### Geri alma (bu özelliği kaldırmak istersen)
`program_tab.py`: `OpUndoStack` sınıfı + "Undo / Redo for op-list actions (#66)"
metod bloğu + 9 adet `self._push_undo(...)` satırı + toolbar ↶/↷ bloğu + `__init__`
`self._op_undo` satırı. `main_window.py`: `clear_undo_history()` çağrısı.
i18n 3 anahtar, help 2 bölüm. `_test_undo.py` sil.

## 2026-07-05e — 3D sürükle-düzenle GERİ ÇEKİLDİ (kullanıcı: "hâlâ glitch, kaldıralım")

VTK sphere-widget sürükleme birkaç turdan sonra bile stabil çalışmadı (küçük kaydırma → büyük
açı/reach sıçraması, periyodik uzun/kısa salınım, çökme). Ortam GUI'siz olduğu için etkileşim
burada test edilemiyor. TAMAMEN KALDIRILDI:
- `program_tab`: Drag Edit + Revert⤺ butonları, `toggle_drag_edit`/`_refresh_drag_handle`/
  `_on_p3_drag`/`_on_drag_release`/`_active_forming_pass`/`revert_active_pass_override`,
  on_op_select + ◀/▶ kancaları. `var_drag_edit` kaldırıldı.
- `path_generator`: per-pass override motoru (`pass_overrides` bloğu, `_pass_overridden`,
  clearance-guard koşulu) GERİ ALINDI → orijinal davranış. ⚠ SONUÇ: sürükleyle bozulan op'lar
  KENDİLİĞİNDEN düzelir (op["pass_overrides"] verisi artık YOK SAYILIR).
- `main`: `self._last_cps` deposu kaldırıldı. `i18n`: btn_drag_edit/btn_revert_pass/msg_revert_*
  kaldırıldı. `_test_pass_override.py` silindi. NOT: `gui_pass_overrides` (ayrı, önceden var olan
  sistem) DOKUNULMADI.
Motor testleri (reach, foldback, progressive, real_end_z) GEÇİYOR = path_gen temiz.
Not: geri-çekilen tasarım git geçmişinde; ileride Customize-mode VTK sphere-widget YERİNE başka
yolla denenmeli.

## 2026-07-05d — 3D sürükle-düzenle: aktif pasın P3 tutamağı → per-pass override (TODO #61)

Kullanıcı seçti: **P3 (çıkış) tutamağı → reach+açı**, ve **SADECE O PAS** (per-pass override).

### Motor temeli (headless doğrulandı)
`path_generator` pas döngüsüne **per-pass override** eklendi: `op["pass_overrides"][i] =
{"angle":..,"reach":..}` (i = forming-pas indeksi, JSON string anahtar) fan'ı geçersiz kılıp O
PASIN `_eff_angle`/`_L3`'ünü sabitler. Yalnız pass-angle modunda. `_test_pass_override.py` GEÇTİ:
override'lı pas değişir, diğerleri AYNI, reach 25↔50 ucu tam 25 mm oynatır, boş override =
birebir eski davranış.

### Sürükle tutamağı (GUI — SMOKE TEST BEKLİYOR, VTK etkileşimi burada doğrulanamaz)
- `main.update_scene`: `self._last_cps = cps` (pas başına [P1,P2,P3], P3=cps[k][2]).
- `program_tab`: **"Drag Edit"** toolbar checkbox (opt-in, `toggle_drag_edit`). Açıkken aktif
  pasın P3'üne `plotter.add_sphere_widget` sarı tutamak. `_on_p3_drag`: yeni P3'ten
  exit=P3−P2 → reach=|exit|, θ_B=atan2, pass_angle=θ_B−θ_A → `pass_overrides[fi]`'ye yaz,
  350 ms debounce recalc (sürükleme akıcı kalsın). `_active_forming_pass` (back-pass/yanlış tip
  atlar), `_refresh_drag_handle` op-seçim + ◀/▶'te tutamağı taşır. i18n `btn_drag_edit`.
- ⚠ SONRAKİ: gerçek pencerede sürükleme, geri-hesap doğruluğu, recalc sonrası tutamak konumu.

### DÜZELTME (kullanıcı testi 1: "çılgın hareket, ayarlanamıyor")
Kök neden: override'lı pasa da clearance-bağımsız-reach çıkarması (`p3_x −= clearance`)
uygulanıyordu → sürüklenen P3 ile motorun yeniden ürettiği P3 uyuşmuyor → her recalc'ta pas
zıplıyor. Fix: `_pass_overridden` bayrağı; override'lı pas clearance kaydırmasını ATLAR →
P3 = P2 + reach·(cosθ_B,sinθ_B) TAM sürükleme noktası. Böylece bire-bir, açı/reach op fan'ıyla
SINIRLI DEĞİL. `_test_pass_override.py` + `_test_reach_foldback.py` GEÇTİ. **Revert⤺ butonu**
(`revert_active_pass_override`, kullanıcı seçti "düğme, düzenlemeler kalır"): aktif pasın
override'ını siler → fan varsayılanına döner, diğer paslar korunur. i18n `btn_revert_pass`.
Kullanıcı testi 2 + terminal kırmızı hataları BEKLİYOR.

## 2026-07-05c — Deforme-blank önizleme faz 1 (#63) + changelog penceresi + STEP oto-yükle + versiyon

### Deforme-blank overlay (TODO #63) — TOOLPATH-tabanlı, pasın açı+reach'ini birebir izler + SİMÜLASYON
**KULLANICI ONAYLADI (2026-07-05c): "actually you made it right."** Model son hâli: seçili pasın
GERÇEK toolpath'i (temas P2 → çıkış P3) alınır, tool yarıçapı kadar içeri çekilir, eksende
döndürülür → yüzey pasın AÇISINI (eğim) ve REACH'ini (boy) yapısı gereği izler. `_rtool_for_pass`,
`deformed_blank_offset` param (radyal ince ayar). Sığ pas→dışa yaslı, dik(~180°)→dik. Önceki
mandrel-profil/flanş-alan modelleri ÇÖP (kullanıcı "içeride/merkezden" dedi → toolpath'e geçildi).
**SİMÜLASYON (faz 3):** `SimulationController.current_pass_idx` (worker'da her cut/pass'te set,
finally'de -1); `check_sim_loop` bunu izler, değişince `active_editing_pass_idx`'i güncelleyip
`update_deformed_blank()` çağırır → sim oynarken sac pas-pas bükülür. `_sim_last_blank_pass` ile
sadece pas değişince çizer. `_test_deformed_blank.py` (toolpath-tabanlı) GEÇTİ. Gelecek: spring-back.
**MODEL YENİDEN KURULDU (kullanıcı 2026-07-05c): mandrel'e sarılan değil, PAS AÇISINA göre
bükülen sac.** Kullanıcı seçti: "flanş bu pasın açısı+reach'iyle yaslanır." Alt duvar mandrel'e
şekillenir (min-Z→pasın temas Z'si), oradan flanş **pasın kendi çıkış vektörü (P2→P3) boyunca
yaslanır** — yönü = pas açısı (θ_B), boyu = reach. Pas ilerledikçe açı yelpazelenince flanş
duvara doğru döner (sığ pas→dışa yaslı, ~180°→dikey). `main._active_pass_bend()` aktif pasın
toolpath'inden P2 (eksene en yakın) + P3 (uç) alır; `update_deformed_blank()` duvar + çıkış-
vektörü flanşı kurar, `extrude_rotate(angle=360)`; yarıçap eksene taşmaya karşı korunur; vis_off
ile mandrel/shell'den TAŞKIN çizilir (kalınlık ölçekli DEĞİL). `active_editing_pass_idx` sürer.
**Canlı yenileme düzeltmesi:** pas-nav ◀/▶ (`go_prev/go_next`) + slider (`cb_idx`) artık
`update_deformed_blank(render=True)` çağırır (eskiden sadece recolor_paths → Calculate gerekiyordu).
Toggle `show_deformed_blank`. SALT GÖRSEL. `_test_deformed_blank.py` (pas-tabanlı) GEÇTİ. Sıradaki:
simülasyon animasyonu; gelecekte spring-back. GUI smoke BEKLİYOR.

### Changelog penceresi + versiyon + STEP oto-yükle
- **version.py** `APP_VERSION="1.004"` = tek kaynak; ayarlardan yüklenen app_version bunun üstüne
  ZORLANIR (main.py) + tüm etiketler (title/gri bar/sidebar) doğrudan APP_VERSION okur (eski gri
  bar v1.003 gösteriyordu — müşteri-ayar yüklemesi params'ı geri yazıyordu; `app_version` artık
  `_load_machine_profile` clean-update'ten hariç). About metni hâlâ elle 1.002 (ayrı).
- **changelog.py** sürüm-anahtarlı; **ui/dialogs/changelog_window.py** açılışta yeni sürümde
  "Yenilikler" penceresi (Tekrar gösterme + OK). `changelog_seen_version` param; `entries_since`.
- **STEP oto-yükle**: açılışta `last_step_path` varsa sormadan yüklenir (yoksa/eksikse sorar).
  `main_window._auto_load_step`/`_startup_tasks`/`_maybe_show_changelog`.

## 2026-07-05b — Reach/açı oturumu: End Angle çerçeve düzeltmesi, çap-koruması, Angle⟲, fold-back clamp

Smoke-test sırasında bulunan 4 sorun (hepsi headless doğrulandı; **GUI smoke + commit BEKLİYOR**):

### 1. End Angle sütunu yanlış çerçevede (113° pas → 23° gösteriyordu)
`path_generator.py` ~373: son forming pasın end-angle'ı **mutlak +X'ten** kaydediliyordu
(`atan2(p3_z,p3_x)`), ama Pass Angle **yaklaşım yönüne göre** ölçülür (linear approach θ_A=−90°) →
113−90=23. Fix: pass-angle modunda `_eff_angle` (kullanıcının girdiği çerçeve, yelpaze bitişi
dahil) kaydediliyor; raw modda mutlak açı korunuyor. Sadece GÖSTERİM — toolpath değişmedi.

### 2. Reach⟲ çap-koruması (Sac Yarıçapı alanına ÇAP girilmesi)
Kök neden: `blank_radius` bir YARIÇAP alanı (i18n "Sheet Radius", main.py:676/1468). Kullanıcı
310 (çap) girmiş → reach ≈ 310−r_base ≈ 227 (gerçek ~72 olmalı). `compute_reach_from_blank`'e
uyarı eklendi: `R > br×2.5` ise "çap mı girdiniz?" (askyesno, yine de izin verir — warn-but-allow).
i18n `msg_reach_diam` (EN/TR/ES). br = `mandrel_mgr.props["br"]`.

### 3. Angle⟲ — progressive_angle_end'i mandrel yüzeyinden tahmin (opt-in, TODO #61)
Kullanıcı: "180 default yanlış — mandrel yüzey açısından hesaplansın." 180 sadece SİLİNDİR özel
hâli. `process_planner.estimate_surface_angle(mgr, z, forming_up)`: duvar teğet açısı = dış normal
`(dz,−dr)`'ye dik. `program_tab.compute_angle_from_surface()`: op end_z'de teğet → pass-angle
çerçevesine çevir (θ_end − θ_A), `progressive_angle_end`'i DOLDUR (count>1 ise fan aç). Araç çubuğu
`btn_compute_angle` (Reach⟲'dan sonra), i18n `btn_compute_angle`/`msg_angle_*`. Silindir→180 test
edildi. ⚠ Şekillendirme YÖNÜ (yukarı/aşağı) fiziksel doğrulama bekliyor (ters olursa çıkış ters döner).

### 4. Reach fold-back clamp (paslar 180°'yi geçip geri katlanıyordu) — KÖK NEDEN
Kullanıcının "paslar 180'den büyük görünüyor" sorunu. Log kanıtı: pas 30 komut açısı 179.8° ama
gerçek çıkış 182°. Kök neden = #61 clearance-bağımsız-reach: reach set iken `p3_x -= op_clearance`
(path_generator ~421). Fan ~180'e yaklaşınca p3_x→~0, tam clearance çıkarılınca NEGATİFE düşüyor →
çıkış dikeyi geçip geri katlanıyor. (Program kısaltmak / sac büyütmek ETKİLEMEZ — bu çıkarma yalnız
clearance+açıya bağlı.) Fix: clearance'ı SADECE bileşen >= 0 kaldığı sürece çıkar; aksi hâlde komut
çıkışını OLDUĞU GİBİ KORU (`if p3_x - op_clearance >= 0: p3_x -= op_clearance`, conformal'da her iki
bileşen). ⚠ ÖNEMLİ: bileşeni 0'a CLAMP ETME — o zaman clearance-altı tüm ~dikey paslar AYNI dikey
çizgiye çöker (paslar ÜST ÜSTE biner; kullanıcı bunu gördü). Komut çıkışını koruyunca her pas kendi
açısını (θ_B) korur → ne katlanma ne çakışma. Aşırı açıda uç HAFİF clearance-bağımlı olur (güvenlik/
ayrıklık > tam anchor). `_test_reach_foldback.py` GEÇTİ: (a) çıkış içe dönmüyor, (b) iki ~180° pas
AYRIK yön koruyor (dxa≠dxb), çökmüyor.

### 5. "Reach follows blank" — reach'i sac ucuna KİLİTLE (opt-in, TODO #61 option B)
Kullanıcı: "zone end z'yi artırabilmeliyim, reach otomatik sacın ucunu öpecek şekilde
hesaplansın." end_z ve reach ÇAKIŞMAZ (biri temas yüksekliği, diğeri çıkış stroju) ama reach'in
ucu ÖPMESİ için end_z'ye bağlı olması gerekir. Yeni per-op bayrak `reach_follow_blank`: açıkken
her recalc'tan önce reach flanş modelinden yeniden hesaplanır (start_z→reach, end_z→
progressive_reach_end), böylece end_z değişince çıkış otomatik yeni flanş ucuna oturur. end_z
sacın tükendiği yeri geçerse reach→0 (fold-back clamp near-flat pasları korur). Ortak yardımcılar
`_blank_reach_values`/`_apply_blank_reach` (Reach⟲ ile paylaşılır), `_refresh_auto_reach`
`_start_async_calc` başında çağrılır. Editörde checkbox (reach alanı altında), i18n
`lbl_reach_follow`, OP_PARAM_UNIVERSE/LABELS/path_shape kaydı. Manuel reach'i geçersiz kılar.

### 6. Pass Info'da reach satırı + reach payı (modifier)
- **Pass Info penceresi**: her pasta artık `Reach → |P2→P3|: xx.xx mm` satırı (gerçekleşen çıkış
  stroju = temas→uç mesafesi). `refresh_pass_info`, Contact satırından sonra.
- **Reach çarpanı** (`reach_blank_factor`, ×, opt-in, default 1.0): sactan hesaplanan reach'i
  ÖLÇEKLER. Reach⟲ ve 'Reach sacı takip etsin' değerine uygulanır (`_blank_reach_values`).
  1.00 = tam sac ucu, 0.90 = %90 (ucundan önce dur), 1.10 = %110 (geç); boş=1.0, negatife düşmez.
  Editörde alan (reach-follow altında, OP_PARAM_DEFAULTS'ta 1.0 ipucu), i18n `lbl_reach_factor`,
  OP_PARAM_UNIVERSE/LABELS/path_shape kaydı.

### Doğrulama
`spinning_cam` env'de: `_test_reach.py`, `_test_real_end_z.py`, `_test_progressive_reach.py`,
`_test_surface_angle.py` (yeni), `_test_reach_foldback.py` (yeni), `_test_reach_follow.py` (yeni,
gerçek ProgramTab yardımcılarını stub'a bağlayıp end_z↑→reach↓ doğrular) — HEPSİ GEÇTİ. Değişen
dosyalar: `path_generator.py`, `process_planner.py`, `ui/tabs/program_tab.py`, `i18n.py`.
COMMIT EDİLMEDİ.

---

## 2026-07-05 — Reach'i sactan tahmin (Reach⟲) — flanş alan-eşdeğerliği, opt-in (TODO #61 adım 4)

### Ne (kısa)
Opt-in **Reach⟲** düğmesi: seçili op'un reach'ini kalan sac FLANŞINDAN tahmin edip alanı
DOLDURUR (sessizce UYGULAMAZ — operatör değeri görür). Kullanıcı: "sac yarıçapı belli, kalan
flanşı hesapla, reach o olsun."

### Model (kullanıcı ile netleşti)
- Malzeme sayımı DAİMA kıskaç tabanından (min-Z, karşı baskının tuttuğu yer) başlar →
  yön-bağımsız ("parçaya göre değişir" cevabı). KAPALI düz taban → taban diski `r_base²`.
- `Rc(Z)² = r_base² + 2·Σ(taban..Z) r·ds` (alan-eşdeğerliği, analyze_profile ile aynı).
- Flanş dış yarıçapı `R_flanş = √(r(Z)² + R_sac² − Rc²)`; reach = RADYAL taşma `R_flanş − r(Z)`.
- RADYAL ölçüm (kullanıcı v1 için radyal seçti; tangent dik duvarlar için ertelendi).
- Tabanda büyük → tepede 0'a monoton azalır.

### Nasıl / nerede
- `process_planner.estimate_flange_reach(mandrel_mgr, blank_radius, contact_z)` — saf hesap.
- `ui/tabs/program_tab.py` `compute_reach_from_blank()`: seçili op'ta start_z'de reach,
  progressive-angle çok-paslı op'ta end_z'de `progressive_reach_end` (yelpaze) doldurur;
  refresh+recalc; "TAHMİN, doğrula" messagebox. Araç çubuğu `btn_compute_reach` (Split'ten
  sonra). i18n `btn_compute_reach`, `msg_reach_*` (EN/TR/ES). Sac Yarıçapı (blank_radius) şart.

### Doğrulama / durum
- Headless: `_test_flange_reach.py` GEÇTİ — tam sacla tepe taşması ~0, taban = R−r_base,
  monoton azalış, aşırı sac → tepede flanş kalır, bozuk girdi → 0. compile OK, i18n format OK.
- ⚠ İLK yanlış model (r_min² kapağı, nose-ucundan) test ile YAKALANDI ve düzeltildi
  (r_base, tabandan). **FİZİKSEL doğrulama + GUI smoke BEKLİYOR** (reach yanlışsa gouge riski).
- COMMIT EDİLMEDİ.

---

## 2026-07-05 — Operasyonu Parçalara Böl (Split…) — birebir üreten bitişik parçalar (TODO #64)

### Ne (kısa)
Çok-paslı bir parametrik operasyon (örn. 20 kaba pas, Z 10→60, açı 90→180) görsel bir
pencerede BİTİŞİK parçalara bölünebiliyor (örn. 1·1·5·5·4·2·2). Her parça, o pasları
BİREBİR üreten bağımsız bir operasyon olur. Sonra parçalar sıralanıp aralarına ters pas
operasyonları konabilir. Kullanıcı isteği: "20 pası ayır, aralarına ters pas koy, ama
op'u bozma." Parçalar first-class op olduğu için ayrı ayrı düzenlenebilir.

### Neden birebir çalışıyor (matematik)
Pas Z / pass_angle(→progressive_angle_end) / reach(→progressive_reach_end) / interp-tilt
hepsi pas indeksinde DOĞRUSAL ilerler. [a..b] parçası için alt-aralık uç değerleri (Z, açı,
reach, tilt) ayarlanınca parça, o dilimi aynen üretir. Tek-paslı parçalar yelpazeyi sabit
değere indirger. Diğer tüm alanlar kopyalanır. Güvenlik-düzeltmesi pas-başına deterministik
→ sıradan bağımsız → parçalarda da aynı.

### Nasıl / nerede
- `ui/tabs/program_tab.py` `_split_op(op, sizes, end_z_fallback)` — SAF (statik) dilimleme;
  `_pass_previews(op, end_z_fallback)` — diyalog için pas başına {z, angle}.
- `open_split_op()` — seçim/tip/count kontrolü, diyalog, onayda op yerine parçalar
  (`ops[idx:idx+1]=chunks`), #56 dersine göre editör-saver temizliği, refresh+recalc.
- `ui/dialogs/split_op_dialog.py` `SplitOpDialog` — kaydırmalı pas listesi, paslar arası
  tıklanabilir bölücü (✂), canlı "Parçalar (n): …" özeti, OK/İptal.
- Araç çubuğu `btn_split` (Continue'dan sonra). i18n `btn_split`, `msg_split_*`,
  `split_help`, `split_summary` (EN/TR/ES).

### Doğrulama / durum
- Headless: `_test_split.py` GEÇTİ — orijinal tek-op ile parça-op'lar BİREBİR aynı forming
  toolpath'leri üretiyor: progressive açı+reach [1,1,5,5,4,2,2] ve [10,10], sabit açı+reach,
  raw p3 modu, açık-uçlu (end_z=None→mandrel tepesi). count'a eşit olmayan sizes reddediliyor.
  compile OK, i18n format OK.
- Diyalog/düğme/akış **GUI smoke BEKLİYOR.** COMMIT EDİLMEDİ.

---

## 2026-07-05 — "Öncekinden Devam" (Continue ⤵) — tek-seferlik doldurma (TODO #61 adım 2)

### Ne (kısa)
Program tab'e **Devam ⤵** düğmesi: seçili operasyonu, ÜSTÜNDEKİ opun SON pasının bitiş
durumundan tek seferlik doldurur. Kopyalanan: Başlangıç Z (önceki bitiş), çıkış açısı
(pass_angle; yelpaze varsa `progressive_angle_end`; raw modda p3_x/p3_z oranı), reach ve
clearance. Takım KOPYALANMAZ. Doldurduktan sonra op bağımsızdır (ör. Yön=Ters yapılır).
Kullanıcı senaryosu: "önceki opun son pasıyla aynı konum/açıda ters pas" — artık elle
5. pasın değerini hesaplamak yok.

### Nasıl / nerede (ui/tabs/program_tab.py)
- `_continue_fill_values(prev, prev_end_z, prev_reach)` — SAF (statik) hesap: doldurulacak
  alan sözlüğü. Bağımsız test edilebilir. Motorun hesapladığı `last_op_end_z`/`last_op_reach`
  tercih edilir; hesap yoksa önceki opun parametrelerine düşer.
- `continue_from_previous()` — seçim/ilk-op kontrolü (messagebox uyarıları), fill uygular,
  tree+editör yeniler, `_start_async_calc` ile yeniden hesaplar, durum çubuğuna özet.
- Araç çubuğu düğmesi (toggle'dan önce). i18n `btn_continue_prev`, `msg_continue_*`.
- `messagebox` import edildi (program_tab).

### Doğrulama / durum
- Headless: `_test_continue.py` GEÇTİ — yelpaze bitiş açısı kopyalama, düz pass_angle,
  raw p3 oranı, hesap-yok fallback. program_tab/i18n compile OK, i18n format OK.
- GUI (düğme/messagebox/fill akışı) **GUI smoke BEKLİYOR.** COMMIT EDİLMEDİ.

---

## 2026-07-05 — Tek "Erişim" (reach) parametresi — pas çıkış uzunluğu (TODO #61 adım 1)

### Ne (kısa)
Pasın çıkış kolu (P2→P3) artık TEK bir "reach" (erişim) değeriyle ifade edilebilir:
büyüklük = reach, yön = (Pass Angle varsa ondan; yoksa p3_x/p3_z oranından). Operatör
açıyı bozmadan pası uzatıp kısaltabilir. `p3_x`/`p3_z` KALDIRILMADI — yön/oran onlardan
gelir, reach sadece uzunluğu ölçekler. Boş/0/geçersiz reach = ESKİ davranış (tam uyumlu).

### Motor (path_generator.py, geriye tam uyumlu)
- `_reach_v = op.get("reach")` parse (None/""/≤0 → None = legacy).
- Pass-angle modunda: `_L3 = _reach_v if set else sqrt(p3_x²+p3_z²)` — reach, _L3'ü
  (büyüklüğü) override eder; progressive_reach hâlâ paslar arası _L3'ü süpürür.
- Raw modda (Pass Angle yok): reach set ise `(p3_x, p3_z)` vektörü oranı korunarak
  reach uzunluğuna ölçeklenir.
- Okunabilir çıktı: `last_op_reach` + `last_op_end_angle` (son forming pasın büyüklüğü ve
  +X'ten açısı, derece) — RealEndZ ile aynı zamanlamada kaydedilir.

### Reach CLEARANCE'TEN BAĞIMSIZ (kullanıcı kararı 2026-07-05)
Kullanıcı: "aynı reach + farklı clearance → aynı MUTLAK bitiş noktası." Bu yüzden reach set
iken çıkış UCU (P3), sıfır-clearance temas referansına sabitlenir: P2 clearance standoff'unu
taşır (radyal / conformal'da normal boyunca), P3 offset'inden bu clearance bileşeni ÇIKARILIR
→ endpoint clearance'tan bağımsız. `path_generator.py` p2_x/p2_z bloğundan hemen sonra:
`if _reach_v: p3_x -= op_clearance*(nx conformal else 1); p3_z -= op_clearance*nz(conformal)`.
- **UYARILAR (test edildi):**
  1. **base_rot=0 için TAM** (linear approach / rotation kapalı). Auto-rotate spline'da P3,
     P2 etrafında döndüğü için YAKLAŞIK — gerekiyorsa vaka bazında doğrula.
  2. **DÜŞÜK clearance'ta güvenlik önceliklidir:** sabitlenmiş çıkış gouge yapacaksa
     safety-floor (collision) yolu dışarı iter ve ankraj geçersiz olur — bu DOĞRU/güvenli
     davranış. Test bunu düşük clearance'ta gözlemledi (P3 kontrol noktası yine de aynıydı).
- Readout (last_op_reach/end_angle) compensation ÖNCESİ yakalanır → End Reach = kullanıcının
  girdiği reach (niyet), End Angle = yön. Geometri compensation SONRASI (clearance-bağımsız uç).

### UI
- Program tab özellik editörü: yeni **reach** alanı (p3_z'den sonra), i18n `lbl_reach`.
  OP_PARAM_UNIVERSE["roughing"] + OP_PARAM_LABELS + SECTION_KEYS["path_shape"]'e eklendi
  (Customize View §21 senkron).
- İki yeni SABİT sütun (RealEndZ gibi): **End Reach** + **End Angle** — `last_op_reach`/
  `last_op_end_angle`'dan; i18n `col_end_reach`/`col_end_angle`. Finish/cut/bend → "—".

### Doğrulama / durum
- Headless: `_test_reach.py` GEÇTİ — reach unset/None/0/junk BİREBİR AYNI geometri
  (backward-compat), raw modda büyüklük ölçekleniyor + açı korunuyor (25→50 @36.87°),
  pass-angle modda reach _L3'ü override ediyor (25→40). `_test_planner_e2e.py` regresyon
  GEÇTİ (path sayıları/gcode/fan-end/passivate değişmedi). program_tab/i18n compile OK,
  UI wiring doğrulandı.
- **NOT yapıldı (sonraki rafinman):** iki-yönlü canlı bağ (reach yazınca p3_x/p3_z kutuları
  güncellensin ve tersi). Şu an reach alanı bağımsız yazılıyor; motor yön'ü p3'ten alıyor.
- 3B/GUI görünümü (alan + iki sütun) **GUI smoke BEKLİYOR.** COMMIT EDİLMEDİ.

---

## 2026-07-05 — Kıskaç/karşı-baskı bölgesi (counter-press) — Faz 1: UYARI + 3B bant (TODO #62)

### Ne (kısa)
Mandrel tabanındaki bölge karşı baskı (counter-press) ile mandrel arasında sıkışır ve
İŞLENMEZ. Şimdiye kadar operatör ilk operasyonun `start_z`'sini elle (örn. 10) girip bu
bölgeyi atlıyordu. Faz 1: bu bölge artık **parametreyle tanımlanıyor**, 3B sahnede
**yarı saydam kırmızı bant** olarak gösteriliyor ve bir operasyon bu bölgede başlarsa
**UYARI loglanıyor** (yol yine de üretilir — kırpma YOK, o Faz 2).

### Parametreler (iki katman — makine varsayılanı + program override)
- `clamp_zone_baseline` (MAKİNE profili anahtarı) — `machine_loader.MACHINE_PROFILE_KEYS`,
  `machines/ID111-1.json` + `ID112-1.json` (0.0), `config_schema.MachineProfileSchema`.
  Makine sekmesinde düzenlenir → `autosave_machine_profile` ile profile yazılır.
- `clamp_zone_length` (program/.ssp override) — `main.py load_settings` (0.0 = varsayılanı
  devral). Process sekmesi spinbox.
- **Etkin uzunluk** = `path_generator.effective_clamp_length(params)`: override > 0 ise o,
  değilse baseline. TABANDAN YUKARI mm. `clamp_top_z = mandrel min_z + etkin_uzunluk`.
  ⚠️ Bilinen tradeoff: override=0 "devral" demek → sıfır olmayan baseline'ı program bazında
  0'a çekip KAPATMAK Faz 1'de mümkün değil.

### Nasıl / nerede
- `path_generator.py`: modül düzeyi `effective_clamp_length()`; `calculate_paths` başında
  `self.last_clamp_warnings = []` + `clamp_top_z` hesabı; op döngüsünde `start_h < clamp_top_z`
  ise uyarı dict'i eklenir; sonda log. Sadece forming op'lar (roughing/finishing start_z);
  cutting/bending Faz 1'de kontrol edilmiyor.
- `main.py update_scene`: workspace bloğundan sonra `clamp_zone` aktörü — `pv.Cylinder`
  (kırmızı, opacity 0.18) min_z→clamp_top_z, yarıçap = mandrel taban yarıçapı + 5mm.
  `effective_clamp_length` main.py'ye import edildi.
- UI: Process `sp_clamp_zone`, Machine `lbl_clamp_baseline` (workspace frame'inde add_ws_entry).
  i18n EN/TR/ES. help_window "Clamp Zone Default" bölümü.
- **UYARININ GÖRÜNÜRLÜĞÜ (2026-07-05 düzeltme):** İlk sürümde uyarı SADECE log'a
  yazılıyordu → operatör görmüyordu. Eklendi: `main_window.refresh_clamp_status()` durum
  çubuğunu (`lbl_info`) amber renkte günceller. HER İKİ hesap yolundan çağrılır:
  program_tab `_poll_calc_queue` (async "⟳ Hesapla"/auto) VE process_tab `force_calc`
  ("GÜNCELLE/YOLLARI HESAPLA" düğmesi, senkron). i18n `status_clamp_warn`.
  ⚠ Uyarı SADECE bir op gerçekten bölge içinde başlarsa (start_z < min_z+len) tetiklenir;
  op'lar bandın üstünde başlıyorsa uyarı ÇIKMAZ (doğru davranış).
- **POP-UP + iki düğme (2026-07-05, kullanıcı isteği):** `refresh_clamp_status` durum
  çubuğuna EK olarak `_show_clamp_popup()` ile özel modal Toplevel gösterir. İki düğme:
  **Onayla** (kapatır; sonraki hesapta tekrar çıkabilir) ve **Tekrar gösterme**
  (`self._clamp_popup_suppressed=True` → oturum boyunca susturur; durum çubuğu kalıcı
  gösterge olarak kalır). Susturma SADECE oturumluk — güvenlik uyarısı bir sonraki açılışta
  tekrar uyarsın diye kalıcı DEĞİL (istenirse settings'e taşınabilir). Her ihlalli hesapta
  çıkar (susturulmadıysa). i18n `msg_clamp_warn_title/op/body`, `btn_confirm`,
  `btn_dont_show_again` (EN/TR/ES).

### Doğrulama / durum
- Headless: `_test_clamp_zone.py` GEÇTİ — effective_clamp_length çözümü (override/baseline/
  junk-safe), uyarı bölge içinde başlayınca tetikleniyor, üstünde/bölge yokken tetiklenmiyor,
  override=0 baseline'ı devralıyor, override baseline'ı yeniyor. 8 dosya py_compile OK
  (spinning_cam env).
- 3B bant görsel olarak headless test EDİLEMEDİ (plotter gerekir) → **GUI smoke BEKLİYOR.**
- **COMMIT EDİLMEDİ.** Geri alma: bu blokta adı geçen ekler kaldırılırsa özellik tamamen kalkar.

---

## 2026-07-04 — Operasyon tablosuna "Gerçek Bitiş Z" sütunu + yatay kaydırma

### Ne (kısa)
İki değişiklik:
1. **"Gerçek Bitiş Z" sütunu** (sabit) — her operasyonun SON ileri pasının Z'de
   gerçekte ulaştığı yeri (en derin temas P2) gösterir. Zone End Z'den farkı:
   `p2_z_extend` son pası planlanan bölge bitişinin ötesine iter → Gerçek Bitiş Z =
   Zone End Z + p2_z_extend. Değer, hesaplanan takım yolundan RAW CAM Z olarak okunur
   (makine dönüşümü YOK) → Zone Start/End Z ile AYNI referans, doğrudan zincirlenebilir.
2. **Yatay kaydırma çubuğu** — tabloda sadece dikey çubuk vardı; çok sütunda sağdakiler
   kırpılıp ulaşılamıyordu.

### Neden
Kullanıcı: "Zone Z, son pasın başlangıcı; ama p2_z_extend yüzünden gerçek Z daha ileride —
gerçek değeri görmek istiyorum." Zone End Z (op parametresi) bunu göstermiyor; asıl temas
`contact_z = target_z + p2_z_extend` (path_generator.py:300). Toolpath P2 (min-X) noktası
bunu otomatik yakalar (count==1, conformal, finishing dâhil). İLK deneme makine Z gösteriyordu
(yanlış referans) — RAW CAM Z'ye çevrildi.

### Nasıl / nerede — DEĞER PATH GENERATOR'DA HESAPLANIR (UI tahmin etmez)
- `path_generator.py` `calculate_paths`:
  - Yeni `self.last_op_end_z = {}` (op-index → son forming pasın ulaştığı CAM Z).
  - Döngü `for op_index, op in enumerate(operations):` (operations == params["operations"],
    aynı sıra/index → UI satır index'iyle birebir).
  - `end_h` belirlendikten sonra tek hesap: roughing `= (count<=1 ? start_h : end_h) +
    p2_z_extend` (satır ~294-300'deki target_z/contact_z ile birebir); finishing `= end_h`
    (tüm bölgeyi süpürür, extend=0); cutting/bending `= z_pos`.
- `ui/tabs/program_tab.py`:
  - `_compute_op_end_z()` artık SADECE `path_gen.last_op_end_z`'i okur (min-X sezgisi ÇÖPE).
  - `rebuild_tree_columns` + `_create_widgets` tree: base sütunlara `"RealEndZ"`.
  - `refresh_ops_tree`: değeri hücreye (yol yoksa "—").
  - `_create_widgets`: `tree_ops`'a `sb_x` yatay Scrollbar + `xscrollcommand`.
- `ui/main_window.py`: `update_scene` hook'u `refresh_pass_info` yanında `refresh_ops_tree`.
- `i18n.py`: `col_real_end_z` (EN "Real End Z" / TR "Gerçek Bitiş Z" / ES "Fin Real Z").

### Neden min-X sezgisi TERK EDİLDİ
İlk deneme UI'de yolun min-X (merkeze en yakın) noktasının Z'sini alıyordu = P2 sanılıyordu.
Ama `linear_approach` yaklaşım kolu, P2 ile AYNI X'te dikey bir çizgi (Z ≈ -37…+16 arası);
`argmin` kolun EN ALT-Z ucunu döndürüp op0 için ~10 gösteriyordu (kullanıcı bug'ı). Ayrıca
UI'nin `_get_pass_type_list` yol↔op eşlemesi otoriter değildi. Doğru kaynak: path generator'ın
zaten hesapladığı `contact_z` (satır 300). Headless PARAM_DEBUG doğruladı: op0 son pas
P2 Z=16.00 (=13+3), UI 16 gösteriyor.

### Not / doğrulama
SADECE görüntü — değer/takım yolu değişmez. Byte-compile OK; entegrasyon testi (gerçek
`calculate_paths`) op0=16 / op1=18.5 / finishing=30 GEÇTİ; toolbar smoke GEÇTİ; gerçek pencere
GUI smoke BEKLİYOR (kullanıcı uygulamayı yeniden başlatmalı).

---

## 2026-07-04 — Op Aç/Kapat artık UI'yi dondurmuyor (auto-calc arka plana alındı)

### Ne (kısa)
Bir operasyonu aktif/pasif yaptığında (veya bir op alanını düzenlediğinde) tetiklenen
otomatik yeniden hesap artık ARKA PLAN thread'inde çalışıyor — turuncu "Hızlı Hesapla"
düğmesiyle aynı yol. Eskiden bu, ana thread'de senkron `calculate_paths` çağırıp tüm
program yeniden hesaplanana kadar arayüzü donduruyordu.

### Neden
Kullanıcı gözlemi: "op'ları aç/kapat yapmak yavaş." Kök neden = `_fire_auto_calc`
→ `update_scene("paths")` → `path_generator.calculate_paths` ANA THREAD'de senkron
(main.py:775). "Hızlı Hesapla" düğmesi ise zaten `calculate_async` (arka plan) kullanıyordu.
NOT: pasif op'lar zaten HER YERDE atlanıyor (calculate_paths:137, generate_gcode:1461,
calculate_estimated_time:1888, main.update_scene:464) — çok sayıda pasif op hesaplamayı
yavaşlatmıyor; sorun tek bir toggle'ın senkron tam-hesap tetiklemesiydi.

### Nasıl / nerede
- `ui/tabs/program_tab.py`:
  - Yeni `_start_async_calc()` metodu — busy-state + roller_pos + `calculate_async` +
    `_poll_calc_queue` mantığı buraya taşındı (eskiden nested `_quick_calc` içindeydi).
  - `_quick_calc` artık sadece `self._start_async_calc()` çağırıyor (davranış aynı).
  - `_fire_auto_calc` artık senkron `update_scene("paths")` yerine `_start_async_calc()`
    kullanıyor + `auto_calculate_paths` kapalıysa erken dönüyor (toggle sadece listeyi
    tazeler, hesap yapmaz — ayarla tutarlı). Hızlı ardışık toggle'lar 300 ms debounce +
    `_calc_running` retry ile tek arka-plan hesaba birleşiyor.
  - Gereksiz property-editor yeniden-kurulumu kaldırıldı: `toggle_op_enabled` zaten
    seçili satırı tekrar `selection_set` ediyordu → `on_op_select` (tüm editör panelini
    baştan kurar) boşuna yeniden tetikleniyordu. `_on_tree_double_click` de aynı satırı
    yeniden seçiyordu. İkisi de artık seçim GERÇEKTEN değiştiyse set ediyor → çift-tık
    başına 1-2 tam panel yeniden-kurulumu tasarrufu.

### Beklenen / test
- Auto-calc AÇIK: op aç/kapat → arayüz donmaz, "Hesaplanıyor…" göstergesi, bitince render.
- Auto-calc KAPALI: op aç/kapat → yalnız liste güncellenir, hesap yok (Hesapla ile).
- Headless syntax doğrulandı; GERÇEK PENCERE GUI SMOKE TEST BEKLİYOR; commit EDİLMEDİ.
- Geri alma: `_fire_auto_calc` içinde `_start_async_calc()` yerine `self.app.update_scene("paths")`
  yaz ve auto-calc guard'ını kaldır.

---

## 2026-07-04 — Exe builder drift koruması: manifest + otomatik kontrol + exe öz-testi

### Ne (kısa)
Exe derleyicinin uygulamanın gerisinde SESSİZCE kalmasını önleyen bir doğrulama
katmanı eklendi. Artık tek bir build reçetesi (`build_exe.py`) var; ne paketleneceği
tek bir yerde tanımlı (`packaging_manifest.py`); ve her build sonunda otomatik bir
kontrol (`check_packaging.py --post-build`) exe'nin eksiksiz olduğunu kanıtlıyor.

### Neden
Üç ayrı build reçetesi (`build_exe.py` + `SpinningCam.spec` + `EMS_SoftSpinner.spec`)
birbirinden sapmıştı: sadece `.spec` `cryptography`'yi (lisans backend'i) paketliyordu,
asıl çalıştırılan reçete paketlemiyordu; yeni veri dosyaları (`materials.json`,
`machines/ID112-1.json`) hiç gönderilmiyordu; `--add-data` dosyaları uygulamanın hiç
okumadığı `_internal/`'e koyuyordu (`get_base_path()` == exe klasörü). Hatalar sessizdi.

### Nasıl / nerede
- **`packaging_manifest.py` (YENİ)** — tek doğruluk kaynağı:
  - `SHIP_NEXT_TO_EXE` — exe'nin YANINA konması gereken dosyalar (settings.json,
    tools.json, materials.json, machines/, logo.* opsiyonel).
  - `MUST_NOT_SHIP` — asla gönderilmemesi gerekenler (`license_private_key.pem`,
    `admin.lic`) → post-build sızıntı kontrolü.
  - `NOT_SHIPPED` — bilerek hariç tutulanlar (license.lic, layout.json, log, .nc).
  - `CRITICAL_MODULES` — frozen exe'de import edilebilmesi ZORUNLU modüller.
  - `run_selfcheck()` — GUI açmadan bütünlük kanıtı.
- **`main_tk.py`** — `--selfcheck` bayrağı eklendi: kritik modülleri import eder,
  lisans public key'ini kurar (cryptography backend'ini yüklemeye zorlar), veri
  dosyalarını exe yanında çözer, 0/1 döner.
- **`check_packaging.py` (YENİ)** — statik kontroller (kaynak var mı, modüller
  import oluyor mu, + KAYNAK TARAMASI: kodda okunan ama manifest'te olmayan veri
  dosyası için UYARI) ve `--post-build` (dosyalar exe yanında mı, sır sızmış mı,
  exe `--selfcheck` 0 mı).
- **`build_exe.py`** — artık TEK reçete. `--collect-all=cryptography` eklendi;
  kullanılmayan `images/` (uygulama okumuyor, dev ekran görüntüleri) çıkarıldı;
  build sonrası manifest exe yanına kopyalanıyor; sonra `check_packaging --post-build`
  çalışıp başarısızsa build'i düşürüyor.
- **`SpinningCam.spec` + `EMS_SoftSpinner.spec` SİLİNDİ** (git geçmişi koruyor).

### Geri alma / dikkat
- `spinning_cam` conda env'de çalıştır (OCC/fpdf/cryptography orada; sistem python'da
  import'lar başarısız olur — bkz HANDOVER_2026-07-01b).
- Yeni bir runtime veri dosyası eklersen `SHIP_NEXT_TO_EXE`'ye ekle; unutursan
  kaynak tarayıcı uyarır ama build'i düşürmez.
- Gerçek frozen rebuild (`build_exe.bat`, 2026-07-04) `BUILD SUCCESSFUL and VERIFIED`
  ile bitti: built exe'nin kendi `--selfcheck`'i tüm kritik modül + lisans crypto +
  veri dosyalarını exe yanında doğruladı. (Bütünlük/açılabilirlik doğrular; GUI
  render veya lisans mantığı doğruluğu DEĞİL.)

---

## 2026-07-04 — Program tab "Görünümü Özelleştir": yapılandırılabilir sütunlar + Temel/Gelişmiş

### Ne (kısa)
Program sekmesine iki kontrol eklendi: (1) **"Özelleştir…"** düğmesi → her operasyon
tipi için bir sekme içeren pencere; her parametre için **Sütun** (operasyon tablosuna
sütun ekle) ve **Gelişmiş** (editörden gizle) işaretlenebilir. (2) Araç çubuğunda
**Gelişmiş** kutusu → kapalıyken editör yalnızca temel (gelişmiş-olmayan) alanları
gösterir; açıkken hepsi görünür (klasik davranış). **Varsayılan: KAPALI = ilk açılışta Temel görünüm.**

### Neden
Çok parametreli programlarda editör çok uzun ve programlar arası fark takibi zor.
Sütunlar operasyonları bir bakışta karşılaştırmayı sağlar; Temel/Gelişmiş nadiren
dokunulan alanları gizler. Endüstri deseni: progressive disclosure + özelleştirilebilir
sütunlar (Fusion/Mastercam).

### Nasıl / nerede
- **Veri modeli** (`params`): `op_view_config` = {op_type: {columns:[...], advanced:[...]}}
  (program başına, .ssp içinde taşınır). `op_view_show_advanced` = global anahtar.
- **`ui/tabs/program_tab.py`:**
  - Modül tabloları: `OP_PARAM_UNIVERSE` (tip başına renderlanabilir tüm parametreler —
    `on_op_select` ile ELLE eşzamanlı tutulmalı), `OP_PARAM_LABELS`, `GROUP_DEPS`,
    `SECTION_KEYS`, `_DEFAULT_BASIC/_DEFAULT_COLUMNS`, `_default_cfg()`.
  - Çözücü/görünürlük: `_universe_for` (tilt-arm değilse tilt_* düşer), `_view_cfg`
    (yoksa default), `_hidden_keys` (grup bağımlılıklarını genişletir),
    `_apply_field_visibility` (ileri alanları + boş kalan bölüm başlıklarını gizler —
    değerlere dokunmaz), `_add_section_header`.
  - Sütunlar: `rebuild_tree_columns` (base + union), `refresh_ops_tree` genişletildi,
    `_cell_value` (uygulanamayan tip → "—"), `_column_union`.
  - Alan satırları `_pkey` ile etiketlendi (helper'lar + inline blok'lar), bölüm
    başlıkları `_section` ile.
  - Araç çubuğu: "Özelleştir…" + "Gelişmiş" kutusu.
- **`ui/dialogs/view_customizer.py`** (YENİ): sekmeli diyalog, Uygula/Sıfırla/Kapat.
- **`main.py` `load_project`:** global Gelişmiş anahtarı korunur; .ssp'de
  `op_view_config` yoksa bayat bellek temizlenir (default'a düşer).
- **`i18n.py`:** yeni EN/TR/ES anahtarları.
- **`help_window.py`:** Operasyonlar sekmesine "GÖRÜNÜMÜ ÖZELLEŞTİRME" bölümü (EN+TR).

### Güvenlik / geri alma
Tamamen görünüm-katmanı: gizli alanın değeri ve takım yolu DEĞİŞMEZ. Path generator'a
dokunulmadı. Geri almak için `params`'tan `op_view_config`/`op_view_show_advanced`
silinebilir; kod eski davranışa (hepsi görünür) düşer.

### Durum
Headless mantık testleri (9/9) GEÇTİ, tüm dosyalar derleniyor. GUI kullanıcı
tarafından ONAYLANDI (2026-07-04, "güzel görünüyor"). Commit HÂLÂ EDİLMEDİ
(kullanıcı onayı bekliyor). TODO #59.

---

## 2026-07-04 — Kalibrasyon "Challenger Rr" (eksen-fit erişim) — SADECE OPT-IN TEST

### Ne (kısa)
Kalibrasyon penceresine, mevcut hesabı DEĞİŞTİRMEDEN, alternatif bir takım erişim
değeri (`r_tool`) gösteren bir "challenger" eklendi. Amaç: farklı takımla kalibre
edip başka takımla çalışınca kalan ~1 mm boşluğun kaynağını FİZİKSEL test etmek.

### Neden (sorunun kökü)
Mevcut `get_contact_radius` = `max|XZ|/2` (kiriş/2). Disk eğik olduğu için "en uzak
nokta" ~45° sapıyor; bu ölçüm disk yarıçapı ile eğimi karıştırıyor ve takımdan
takıma ~0.5–1 mm farklı çıkıyor. Bir takımla kalibre edip diğerini çalıştırınca bu
tutarsızlık = gördüğün kalan boşluk. Challenger, diskin dönme eksenini fit edip o
eksene göre maks jant yarıçapını döndürür (eğimden bağımsız).

### Doğrulanan sayılar (headless, spinning_cam env)
| Takım | Mevcut (kiriş/2) | Challenger (eksen) |
|-------|------------------|--------------------|
| T0101 | 73.793 | 74.908 |
| T0102 | 77.528 | 77.528 |
| T0103 | 74.308 | 74.905 |

KRİTİK: göreli erişim. Mevcut: T0103−T0101 = **+0.52 mm** (103'e fazla erişim →
101 ile kalibre edilince 103 boşluk bırakıyor). Challenger: T0103−T0101 = **≈0.00 mm**
(iki disk aynı erişim). Hipotez: challenger ile boşluk ~0'a iner. FİZİKSEL TEST BEKLİYOR.

### Nerede (dosya:değişiklik)
1. **`tool_step_loader.py`** ~189: YENİ `get_contact_radius_axis()` metodu. Mevcut
   `get_contact_radius` BYTE-BYTE AYNI, hiç dokunulmadı. Yeni metot yalnızca
   diyalog ekranından çağrılıyor; path-gen / tool_manager hâlâ eskisini kullanıyor.
2. **`ui/dialogs/touch_calibration.py`**:
   - Rr satırının altına salt-okunur "Challenger Rr (axis)" etiketi + Δ + "Use ▸" düğmesi.
   - `_refresh_challenger(tool)`: seçili takım için challenger değerini hesaplar/gösterir.
   - `_use_challenger_rt()`: değeri SADECE diyalogdaki editable Rr alanına yazar.
   - `_on_tool_selected` ve `_load_last_session` bu etiketi tazeler.

### GÜVENLİK — DOĞRULANDI (kullanıcı bunu özellikle sordu)
- "Use ▸" düğmesi HİÇBİR takım değerini KAYDETMEZ. Yalnızca diyalogdaki Rr alanını
  doldurur. `tools.json` bu diyalogda ASLA yazılmaz (yalnızca satır 199'da okunur).
- Diyalogdaki iki `json.dump` da **settings.json**'a yazar (calibration_last_session
  ve calibration_view) — takım kütüphanesine değil.
- 5 Apply düğmesi yalnızca home_x / mandrel_pos_x_offset / final_part_thickness /
  home_z / machine_gcode_offset_z yazar. HİÇBİRİ r_tool'a dokunmaz. Yani challenger
  ile kalibre edip Apply'a bassan bile T0101/T0103 tools.json değerleri (73.79/74.31)
  DEĞİŞMEZ; sadece home_x gibi kalibrasyon çıktıları değişir.
- `get_contact_radius_axis` sadece okur (STEP mesh), hiçbir dosya/parametre yazmaz.

### Geri alma
Tek yaptığı ekleme; kaldırmak için `tool_step_loader.py`'deki yeni metodu ve
`touch_calibration.py`'deki challenger satır/metotlarını sil. Mevcut davranış aynen döner.

### Test prosedürü (yarın için)
1. T0101 seç → "Use ▸" (Rr→74.91) → gerçek dokunma DRO gir → Calculate → home_x Apply.
2. T0103 seç → "Use ▸" (Rr→74.91) → onun gerçek DRO'sunu gir → Calculate.
3. Delta X'e bak: ~0 → challenger kazandı (tools.json'a taşı). Hâlâ ~1 mm → eksen-fit
   yetmiyor, sıradaki adım eğim-projeksiyonlu erişim.

### Bekleyen
Fiziksel A/B testi (kullanıcı). Kazanırsa: `tools.json` r_tool'ları güncelle +
opsiyonel olarak path-gen'i bayrakla challenger'a çevir. Bkz. TODO #56.

---

## 2026-07-04 — Kademeli Uzunluk (progressive reach): pas başına P3 çıkış stroku

### Ne
Kaba operasyonlarda, mevcut **Kademeli Açı** yelpazesinin yanında yeni bir
opt-in **Kademeli Uzunluk** seçeneği. Açı P3 çıkışının *yönünü* paslar boyunca
çevirirken, uzunluk P3 çıkış kolunun *uzunluğunu* (L3 = √(P3x²+P3z²)) mevcut
değerden **Uzunluk Bitiş (mm)** değerine lineer interpolasyonla değiştirir.
İlk pas mevcut uzunluğu korur (interp ağırlığı 0), son pas bitiş değerine ulaşır.

İkisi diktir ve birlikte çalışır: P3 kutupsal formda (uzunluk × yön) üretildiği
için açı yönü, uzunluk uzunluğu ayarlar — çakışma yok. Mandrel yukarı çıktıkça
kalan flanş küçülür; uzunluğu kısaltmak çıkışı blank kenarına yakın tutar
(malzeme modeli gerekmez, gözle ayarla).

**Bağımlılık (kafa karışıklığı noktası):** Reach, **Pass Angle DEĞERİ girili** iken
çalışır — Progressive Angle *fan checkbox*'ına bağlı DEĞİL. Fan kapalı + reach açık
geçerli (yön sabit, uzunluk küçülür). Pass Angle BOŞ ise P3 ham (p3_x, p3_z) offset
olarak kullanılır ve `_L3` hiç hesaplanmaz → progress edecek "uzunluk" yok; bu yüzden
reach o modda devre dışıdır. Saf P3 X/Z modunda reach (Pass Angle kapalı) kullanıcı
kararıyla ERTELENDİ (2026-07-04) — gerekirse p3_x/p3_z orantılı küçültme ile eklenir.

### Nerede
1. **`path_generator.py`** ~265: `_L3` hesabından hemen sonra, `progressive_reach_enabled`
   açıksa ve `count > 1` iken `_L3 = max(_L3 + i*(reach_end - _L3)/(count-1), 0.0)`.
   Sadece `pass_angle` tanımlıysa çalışır (blok o koşulun içinde). Trig (cos/sin θ_B)
   bu güncellenmiş `_L3`'ü kullanır.
2. **`ui/tabs/program_tab.py`**: defaults sözlüğüne `progressive_reach_end: 30`;
   Kademeli Açı satırının altına (aynı `pass_angle is not None and count > 1` guard)
   `progressive_reach_enabled` checkbox + açıkken `progressive_reach_end` alanı.
3. **`i18n.py`**: `lbl_progressive_reach`, `lbl_reach_end` (EN/TR/ES).
4. **`ui/dialogs/help_window.py`**: `ops` bölümüne "PROGRESSIVE ANGLE & REACH" /
   "KADEMELİ AÇI VE UZUNLUK" paragrafı (EN+TR).

### Test
`_test_progressive_reach.py` — 3 kontrol GEÇTİ: (1) reach_end == mevcut reach → sıfır
değişim; (2) daha küçük reach_end sadece son pasları kısaltır, ilk pas dokunulmaz;
(3) reach, açı yelpazesinden bağımsız çalışır. Log doğrulaması: reach_end=10 ile
reach 44.7 → 33.2 → 21.6 → 10.0 lineer iniyor, yön θ_B=30° sabit.

### Geri alma
`path_generator.py` insert bloğunu, `program_tab.py` checkbox+alan bloğunu ve
defaults satırını, i18n 2 satırını, help paragraflarını sil. Eski reçeteler
etkilenmez (varsayılan `enabled=False` → sıfır davranış değişimi).

### Durum
Headless doğrulandı; derleme OK. Gerçek pencere GUI smoke test BEKLİYOR
(checkbox'ın Pas Açısı ayarlıyken göründüğü ve alanı açıp/kapadığı doğrulanmalı);
commit EDİLMEDİ.

---

## 2026-07-04 — Giriş alanlarında soluk "varsayılan + aralık" ipucu (tüm sekmeler)

### Ne
Her sayısal giriş alanının yanında, soluk gri küçük bir metin: alanın
**fabrika varsayılanı** ve (Process/Machine için) **değiştirilebilir aralığı**.
Kullanıcı boş bıraktığında hangi değerin geçerli olacağını ve hangi yöne
değiştirebileceğini kutuyu doldurmadan görebiliyor. Örn: `varsayılan 2  ·  0 - 20`.

### Ne değişti
1. **`main.py`** — `load_settings()`, kullanıcının `settings.json`'u ile birleşmeden
   ÖNCE saf varsayılanları `self.factory_defaults`'a kopyalıyor (ipucu buradan okur).
   Ayrıca `collision_resolution` (0.5) ve `exit_arc_angle` (0.0) defaults dict'e
   eklendi — önceden yoktular, bu yüzden Process sekmesinde sadece aralık görünüyordu.
2. **`ui/helpers_ui.py`** — `_fmt_num()` yardımcı + `_field_hint_text()` /
   `_add_field_hint()`. `add_spinbox` ve `add_scale` ipucu etiketini **başlık
   satırının sağına** yerleştiriyor (alta DEĞİL — düzeni aşağı kaydırmaz).
   Latin-5-güvenli karakterler (cp1254 konsol sorunu olmasın); egzotik glif yok.
   Stil sabitleri: `HINT_COLOR`, `HINT_FONT`.
3. **`i18n.py`** — `hint_default` anahtarı (EN "default" / TR "varsayılan" / ES "predet.").
4. **`ui/tabs/program_tab.py`** — op alanları paylaşılan helper'ı kullanmıyor;
   modül düzeyinde **`OP_PARAM_DEFAULTS`** tablosu (defaults `path_generator.py`
   fallback'lerinden BİREBİR alındı → davranışla asla çelişmez). `_add_prop_entry`
   ipucu etiketini **en sağa** koyar (entry genişliği korunur). Sabit defaults +
   değişken defaults (`= P1 X`, `= Feed`, `= mandrel top`, `= center + 50`),
   `pass_angle` → `off`. Op tipine bağlı `clearance` için `_add_prop_entry`'ye
   opsiyonel `default_hint` argümanı eklendi (roughing `= target clr`,
   finishing `= allow.+safety`).

### Kapsam
- Process/Machine spinbox+scale: 12/12 alan (default + aralık).
- Program op alanları: 30/31 alan. TEK istisna `exit_curve_tension` — path
  generation'dan KALDIRILMIŞ (ölü alan), dürüst bir varsayılanı yok → ipuçsuz.
  (İleride gizlenebilir; bu oturumun kapsamı dışında.)
- Machine sekmesindeki KENDİ entry widget'larıyla kurulan alanlar kapsam dışı
  (kullanıcı özellikle Program tab istedi).

### Doğrulama
`py_compile` OK (main.py, helpers_ui.py, i18n.py, program_tab.py). İpucu metin
üretimi headless doğrulandı + kapsam denetim script'i (kaynaktan tüm alan
anahtarlarını çıkarıp tablolarla diff — 2 eksik Process anahtarı böyle bulundu).
GERÇEK PENCERE GUI smoke testi BEKLİYOR: dar panelde en-sağ ipucunun sıkışıp
sıkışmadığını göz kontrolü. Commit EDİLMEDİ.

### Bekleyen
- `help_window.py` `_C` dict + (gerekirse) CODE_NAVIGATION.md bu özellik için
  GÜNCELLENMEDİ (help-window politikası gereği güncellenmeli).
- İsteğe bağlı: ipucu için Aç/Kapat ayarı (şimdilik daima açık).

### Geri alma
`main.py`: `self.factory_defaults` satırı + iki yeni default anahtarı sil.
`helpers_ui.py`: `_add_field_hint` çağrılarını ve yardımcıları kaldır.
`program_tab.py`: `OP_PARAM_DEFAULTS`, import, `_add_prop_entry` ipucu bloğu +
`default_hint` argümanı ve iki `clearance` çağrısındaki `default_hint=` sil.
`i18n.py`: `hint_default` anahtarı sil.

---

## 2026-07-04 — Operasyon silince ikinci set varsayılana dönüyor fix (Program tab)

### Sorun
İki (veya daha fazla) kaba/bitirme seti oluşturulup ikincisi varsayılandan
üretilip düzenlendikten sonra, **ilk set silinince ikinci set varsayılan
değerlere geri dönüyordu** (yaptığın düzenlemeler kayboluyordu).

### Kök neden
Özellik editöründeki her giriş alanının `save` closure'ı ve widget
`<FocusOut>`/`<Return>` binding'i, operasyona **pozisyonel index** ile yazar
(`operations[op_idx][key] = ...`, `program_tab.py:1194`). Bu closure'lar
`self._active_entry_savers` içinde toplanır ve bir sonraki etkileşimde
`_flush_entries()` ile tekrar oynatılır.

`del_op()` operasyonu `pop` ediyor ama **`_active_entry_savers`'ı temizlemiyor
ve editör widget'larını yok etmiyordu**. Silinen op0 (çoğu zaman hâlâ ekranda
duran varsayılan set) için kayıtlı bayat saver'lar index `0`'a bağlı kalıyor
ve op0'ın widget değerlerini tutuyordu. Sıradaki `_flush_entries()` (kalan op'a
tıklayınca ya da bir combobox değişince) bu bayat varsayılan değerleri
`operations[0]`'a — artık senin düzenlediğin ikinci set olan slota — yazıyordu.

### Ne değişti (`ui/tabs/program_tab.py`)
1. **`del_op()`** — `pop`'tan ÖNCE `_active_entry_savers` temizleniyor,
   `_active_op_idx=None`, ve `f_prop_editor` çocuk widget'ları yok ediliyor
   (bayat index binding'leri de ölür). Sonra `refresh_ops_tree` + o index'e
   gelen op için editör `on_op_select(None, _flush=False)` ile yeniden kuruluyor
   (liste boşsa editör temiz bırakılıyor).
2. **`move_op()`** — AYNI kök nedene sahip latent bozulma vardı (swap sonrası
   flush, taşınan op'un widget değerlerini yeni index'e gelen op'un üstüne
   yazardı). Artık önce `_flush_entries()` ile bekleyen düzenlemeler kaydedilir,
   sonra saver'lar temizlenip swap yapılır, yeni seçim için editör yeniden kurulur.

### Doğrulama
`program_tab.py` `ast.parse` ile derlendi (OK). Bu GUI-durum mantığı headless
test paketlerinde kapsanmıyor → GERÇEK PENCERE GUI smoke testi BEKLİYOR:
varsayılan kaba+bitirme oluştur → ikinci (düzenlenmiş) kaba ekle → ilkini sil →
ikinci set düzenlemelerini korumalı. Aynı şekilde ▲/▼ ile sıra değiştir.

### Geri alma
`del_op` ve `move_op`'u eski (kısa) hallerine döndür: saver temizleme /
widget yok etme / yeniden seçim satırlarını sil.

---

## 2026-07-03d — Durum çubuğu (info banner) zıplama/glitch fix

### Sorun
Sürüklenebilir panel (7-03c) sonrası: imleç yan panelde gezinirken alttaki
info çubuğu sürekli boyut değiştiriyor, tıklanmak istenen kontroller zıplıyordu.

### Kök neden
`frame_status` `height=30` ile oluşturulmuş ama **`pack_propagate(False)` YOK** →
gerçek yüksekliği içindeki `lbl_info` metnine bağlıydı. Çok satırlı tooltip'ler
(`\n` içeren) `<Enter>` ile banner'a yazılınca çubuk 2-3 satıra büyüyor, `<Leave>`
ile "Ready…" tek satıra dönünce küçülüyordu. 7-03c'de pack sırası değiştiği için
(status → paned) büyüyen çubuk artık **3D görünümden değil, paned alandan** (yani
yan panelden de) yer çalıyor → kontroller imlecin altında zıplıyor. Bug latent'ti;
yeni layout onu yan panele yönlendirdi.

### Ne değişti
1. `main_window.py` `_setup_layout`: `frame_status.pack_propagate(False)` eklendi —
   yükseklik 30px'e kilitlendi; tooltip metni artık çubuğu büyütemez.
2. `helpers_ui.py` `bind_tooltip`: `flat = " ".join(text.split())` — newline/boşluk
   dizileri tek boşluğa indirgeniyor, sabit yükseklikli çubuk temiz tek satır gösterir.

### Doğrulama
Her iki dosya `ast.parse` ile derlendi. GERÇEK PENCERE GUI smoke testi BEKLİYOR
(imleci yan panelde gezdir → banner sabit kalmalı, kontroller zıplamamalı).

### Bilinen ikincil konu (bu fix kapsamı DIŞINDA)
`program_tab.py:406` `txt_pass_info` (contact zone/pas bilgisi) `height=10` ister ama
`fill="both", expand=True` → dar pencerede istenen yüksekliğin altına sıkışabilir.
Banner artık şişmediği için daha az belirgin; gerekirse takip: Text'e minsize.

### Geri alma
`main_window.py`'den `frame_status.pack_propagate(False)` satırını sil;
`helpers_ui.py` `bind_tooltip` içinde `flat` yerine tekrar ham `text` kullan.

---

## 2026-07-03c — Sürüklenebilir panel ayırıcı + yelpaze bitiş açısı + TODO #54/#55

### Ne değişti (kullanıcı istekleri)
1. **Yan panel genişliği ayarlanabilir** — `main_window.py` `_setup_layout`:
   sabit `width=350` sidebar yerine `tk.PanedWindow` (yatay, 6px sash).
   Ayırıcı sürüklenince panel VE 3D görünüm yeniden boyutlanır; embedded
   PyVista zaten `plot_frame <Configure>` → `MoveWindow` ile takip ediyordu,
   yani mekanizma güvenli (programı bozmaz). Genişlik `params["sidebar_width"]`
   olarak sash bırakılınca settings.json'a kaydedilir; min panel 280px,
   min 3D 300px. NOT: durum çubuğu artık tam genişlik (pack sırası değişti).
   Bu, "▼ düğmesini göremiyorum" şikayetini kökten çözer.
2. **Yelpaze bitiş açısı (`progressive_angle_end`)** — `path_generator.py`
   ~255: kademeli açı artık sabit 180° yerine op'un
   `progressive_angle_end` değerine (varsayılan 180) doğru interpolasyon:
   `_eff_angle += i*(end−_eff_angle)/(count−1)`. Boş/None → 180 (eski davranış,
   mevcut reçeteler birebir aynı). Op editöründe "Yelpaze Bitiş Açısı" alanı
   (yalnızca Kademeli işaretliyken görünür; checkbox toggle artık editörü
   yeniden çizer). Önerici 180.0'ı açıkça yazar; öneri önizlemesi
   "X° → end°" gösterir. Doğrulama: end=120 ile son pas θ_B 128.7°→68.7°,
   ilk pas değişmedi (e2e assert).
3. **TODO.md #54/#55 eklendi** — önerici yol haritası: #54 daha fazla
   parametre önerisi (zones, contact feed, reverse, tilt, çok kademeli) +
   her birine WHY satırı; #55 daha isabetli öneri için ek girdiler
   (temper, tolerans, rijitlik, tavlama imkânı, rulo profili, adet).

### Doğrulama
Tüm 4 test paketi GEÇTİ (`_test_planner.py` 37 kontrol, dialog, e2e + yelpaze
bitiş açısı ve pasifleştirme, toolbar). `main_window.py` derlendi; PanedWindow
gerçek pencere GUI smoke testi BEKLİYOR.

### Geri alma
`main_window.py` `_setup_layout` sidebar/plot_frame packing'i eski haline
(sabit 350px); `path_generator.py` 180.0 sabitine; `program_tab.py`
`progressive_angle_end` alanı + `on_op_select` çağrısı; `i18n.py`
`lbl_progressive_end`; TODO #54/#55 blokları.

---

## 2026-07-03b — Önerici v2 (kullanıcı geri bildirimi): toolbar düzeni, On/Off, WHY bölümü

### Ne değişti (kullanıcı istekleri)
1. **Program sekmesi toolbar sadeleştirildi** — 4 ayrı "+ Kaba/+ Bitirme/+ Kes/+ Kıv"
   düğmesi yerine tek **"+ Ekle ▾" Menubutton** (op tipleri adapter'dan menüye).
   ✨Öner artık açık sarı `tk.Button` (görünürlük şikayeti üzerine).
2. **Operasyon pasifleştirme (silmeden karşılaştırma)** — tree'ye "Aktif" sütunu
   (✓/—), pasif satırlar gri (`op_disabled` tag). Yeni **Aç/Kapat** düğmesi +
   satıra **çift tıklama** toggle eder (`toggle_op_enabled`,
   `_on_tree_double_click`). `enabled=False` zaten calculate_paths/generate_gcode
   tarafından atlanıyordu — sadece UI eksikti. Toggle sonrası `_schedule_auto_calc()`.
3. **Öneri diyaloğu**: buton çubuğu `side="bottom"` ile ÖNCE pack ediliyor →
   pencere küçültülünce ekleme düğmesi asla kırpılmaz. Etiket netleştirildi:
   **"➕ Yeni operasyon olarak ekle"** (yeşilimsi tk.Button).
4. **Önerici daha fazla parametre öneriyor** — `direction: "forward"` (açık),
   `back_pass_enabled`: duvar açısı > 45° (BACK_PASS_BEND_THRESHOLD_DEG) ise
   AÇIK (kırışma riski, ütüleme), değilse açıkça False; `back_pass_feed` =
   kaba besleme, arc'lar 0.
5. **"BU DEĞERLER NEDEN BÖYLE" bölümü** — planner artık `notes` listesi döner
   (i18n `sug_note_*`, 8 satır): paso sayısı formülü, paso açısı yelpazesi,
   RPM hesabı, mm/dev→mm/dak, sac çapı alan korunumu, clearance mantığı,
   geri pas kararı (açık/kapalı gerekçesiyle), bitirme pası notu.
   Önizlemede gri (dim) satırlar olarak gösterilir.

### Doğrulama
- `_test_planner.py` 36 kontrol (yeni: back pass eşiği, direction, not anahtarları
  + EN/TR/ES template'lerin kwargs ile format edilebilirliği). GEÇTİ.
- `_test_suggester_dialog.py`: WHY bölümü render + buton çubuğu bottom-anchored. GEÇTİ.
- `_test_planner_e2e.py`: geri paslı 7 yol → 489 satır G-code (PLC<1000);
  op `enabled=False` yapılınca yolları düşüyor (karşılaştırma iş akışı). GEÇTİ.
- `_test_program_tab_toolbar.py` (YENİ): MagicMock app ile gerçek ProgramTab —
  Aktif sütunu, toggle, çift-tık, dropdown 4 tip, Öner düğmesi. GEÇTİ.
- Gerçek pencere GUI smoke test HÂLÂ BEKLİYOR.

### Geri alma
`program_tab.py`: `_create_widgets` toolbar bloğu + `toggle_op_enabled`/
`_on_tree_double_click` + tree cols eski haline; `process_planner.py`:
`BACK_PASS_BEND_THRESHOLD_DEG`, notes, direction/back_pass alanları çıkar;
`op_suggester.py`: pack sırası + WHY bölümü; `i18n.py`: `btn_add_op`,
`btn_toggle_op`, `col_on`, `sug_i_backpass/on/off`, `sug_h_why`, `sug_note_*`.

---

## 2026-07-03 — Operasyon Önerici (✨Öner): kural-tabanlı otomatik operasyon önerisi

### Ne değişti
Operatör know-how eksikliğinde başlangıç noktası vermek için Program sekmesine
tavsiye niteliğinde (advisory, opt-in) operasyon önerici eklendi. Hiçbir şey
otomatik uygulanmaz — öneri önizlenir, kullanıcı Uygula'ya basarsa eklenir.

1. **`process_planner.py` (YENİ)** — kural-tabanlı planlayıcı:
   - `analyze_profile(mandrel_mgr)`: profil önbelleğinden yükseklik, Ø maks/min,
     maks duvar açısı (radyal düzlemden; düz sac=0°, silindir=90°), yüzey
     uzunluğu, alan-eşdeğeri sac yarıçapı (`πR² = πr_min² + 2π∫r ds`).
   - `suggest_operations(...)`: 1 kaba op (count = ceil(bükme_açısı /
     malzeme_açı_per_paso), maks 12; `pass_angle` = −θ_A + açı_per_paso,
     `progressive_angle_enabled=True` → yelpaze 180°'ye yayılır) + 1 bitirme op.
     RPM = yüzey hızı / (π·Ø_maks), makine `max_spin_rpm` ve PLC 2550 ile
     kırpılır; besleme = mm/dev × RPM, PLC 3000 mm/dak ile kırpılır.
     Takım seçimi `add_op` ile aynı semantik (kalibre `r_tool` explicit-None,
     yoksa `radius`). Sıvama oranı β = Ø_sac / Ø_mandrel_MAJÖR (uç değil!).
   - Uyarılar (key, kwargs) çifti döner → i18n `sug_warn_*` anahtarları:
     oran aşımı, RPM/besleme kırpma, çalışma alanı X, STEP yok, >12 paso.
2. **`materials.json` (YENİ, ilk kullanımda otomatik oluşur)** — 6 malzemelik
   sezgisel tablo (Al yumuşak/5xxx, DC04, 304, bakır, pirinç): açı/paso,
   yüzey hızı, mm/dev kaba+bitirme, maks sıvama oranı, clearance'lar.
   TÜM sabitler burada — saha deneyimiyle kod değişikliği olmadan ayarlanır.
   Dosya yoksa `DEFAULT_MATERIALS` gömülü tablo kullanılır (tek-exe paketleme).
3. **`ui/dialogs/op_suggester.py` (YENİ)** — `OpSuggesterDialog`: malzeme
   combobox, sac kalınlığı (params'tan ön dolu) + sac çapı (alan-eşdeğeri
   tahminle ön dolu) girişleri, önizleme (analiz + op listesi + uyarılar),
   Uygula onay sorusu ile ekler. Kalınlık değiştirildiyse Uygula
   `on_param_change("final_part_thickness_on_mandrel", …)` üzerinden geçirir
   (önizlemede uyarı satırı gösterilir).
4. **`ui/tabs/program_tab.py`** — Tools düğmesinden sonra `✨Öner` düğmesi
   (adapter `roughing`+`finishing` destekliyorsa; her iki mevcut adapter de
   destekler). `open_op_suggester()` + `_apply_suggested_ops()` eklendi.
5. **`i18n.py`** — `btn_suggest_ops` + `sug_*` anahtarları (EN/TR/ES).
6. **`ui/dialogs/help_window.py`** — ops bölümüne "Operation Suggester"
   alt bölümü (EN+TR).

### Doğrulama
- `_test_planner.py`: 27 kontrol — profil analizi (koni: bend 63.4°, Ø tahmin),
  paso sayısı formülü, takım r_tool fallback'i, PLC/makine limit kırpmaları,
  oran/çalışma-alanı/RPM uyarı tetikleri. HEPSİ GEÇTİ.
- `_test_suggester_dialog.py`: widget smoke — önizleme render, malzeme
  değişince yeniden hesap, Apply callback. GEÇTİ.
- `_test_planner_e2e.py`: önerilen op'lar → `calculate_paths` → 4 yol →
  `generate_gcode` → 320 satır (PLC 1000 sınırı altında). GEÇTİ.
- GUI smoke test (gerçek pencerede düğme + diyalog) HENÜZ YAPILMADI.

### Geri alma
`process_planner.py`, `ui/dialogs/op_suggester.py`, `materials.json` sil;
`program_tab.py`'den `btn_suggest` bloğu + iki metodu, `i18n.py`'den `sug_*`
anahtarlarını, help_window'dan iki alt bölümü çıkar. Öneri mekanizması mevcut
hesaplama/yol üretim koduna hiç dokunmaz.

---

## 2026-07-03 — Açılı yüzey boşluk UYARISI (yalnızca bilgilendirme) + T0103 r_tool düzeltmesi

### Ne değişti
2026-07-02 araştırması: skaler r_tool boşluk modeli silindirik yüzeylerde tam,
eğimli yüzeylerde hatalı (radyal dal → dalma riski, normal dal → aşırı boşluk).
Kullanıcı kararı: şimdilik DÜZELTME YOK, sadece uyarı — mevcut mandrel
(18 konik kap) silindire yakın olduğundan uyarı sessiz kalmalı.

1. **`tools.json`** — T0103 `r_tool` 79.5 → **74.31** (saha kanıtı: T0101 ile
   kalibrasyon sonrası T0103 ~5 mm uzak kaldı; 79.5−74.31=5.19 mm birebir
   eşleşiyor; STEP mesh üç bağımsız ölçümle 74.31'i doğruladı).
2. **`tool_step_loader.py` `get_support_table()` (YENİ)** — takım STEP mesh'inden
   destek fonksiyonu δ(θ) tablosu: yüzey normali radyalden θ kadar eğildiğinde
   rulo gövdesinin uç teğet düzlemini ne kadar aştığı. [−89°,+89°], 179 nokta,
   taban düzeltmeli (δ(0)=0), mtime'lı cache, `side<0` açı işaretini aynalar.
3. **`main.py` `check_angled_clearance()` (YENİ)** — SADECE UYARI, yolu asla
   değiştirmez. Her etkin roughing/finishing op'un Z aralığını 120 noktada
   örnekler; model seçimi op'un gerçek dalıyla eşleşir (finishing + conformal
   → normal modeli `r_tool·(1−nx)−δ`; düz roughing → radyal `(blank+clr)·(nx−1)−δ`).
   |sapma| > `angled_clearance_warn_threshold` (varsayılan 0.5 mm) ise
   `logger.warning` + reçete imzası başına BİR popup (headless'ta popup yok).
   Tüm gövde try/except — advisory hesaplamayı asla bozamaz.
   Çağrı yeri: `update_scene`, `calculate_paths`/önbellek dalından hemen sonra.
4. **`i18n.py`** — `angled_clearance_warn_title/intro/legend` (EN/TR/ES).
5. **`help_window.py`** — Sorun Giderme'ye "Boşluk Uyarısı — Açılı Yüzeyler"
   bölümü (EN+TR): + = uzak kalır, − = yaklaşır (dalma riski).

### Geri alma
`update_scene`'deki `self.check_angled_clearance()` satırını sil — özellik
tamamen devre dışı kalır (metotlar ölü kod olarak zararsız). T0103 için eski
değere dönüş: `tools.json` r_tool = 79.5 (ÖNERİLMEZ — saha kanıtıyla yanlış).

### Doğrulama durumu
Headless doğrulandı: mevcut reçetede (silindirimsi mandrel) uyarı SESSİZ,
sentetik açılı senaryoda tetikleniyor. Commit EDİLMEDİ; GUI smoke test bekliyor.
İlk T0103 çalıştırması ~5.2 mm daha yakın gelecek — kuru paso veya geçici
0.5–1 mm clearance ile doğrula.

---

## 2026-07-03 — Interp eğim modu artık Z-bazlı (pas-bazlı değil)

### Ne değişti
"Başlangıç→Bitiş Açısı" (interp) eğim modu her pasın kendi içinde yay
uzunluğuna göre başlangıç→bitiş açısı tarıyordu. Kullanıcı tespiti: yüzey tek
pas içinde değişmez — açı pas ilerlemesine değil YÜZEY KONUMUNA bağlı olmalı.
Çok paslı kaba operasyonda eski model her pasta açıyı ileri-geri salındırıyordu.

1. **`path_generator.py` `_compute_tilt_for_path`** — interp artık Z-bazlı:
   `frac = clip((z − start_z)/(end_z − start_z), 0, 1)`,
   `tilt = tilt_start + frac·(tilt_end − tilt_start)`. `tilt_start` op'un
   Başlangıç Z'sinde, `tilt_end` Bitiş Z'sinde geçerli; bölge dışı kırpılır.
   `reverse` parametresi ve geri-pas uç-ters-çevirme mekanizması KALDIRILDI —
   Z-bazlı model yön-bağımsız (aynı Z her pasta/yönde aynı açı).
2. **`i18n.py`** — `lbl_tilt_start/end` → "Tilt @ Start Z (°)" / "Tilt @ End Z (°)"
   (TR "Eğim @ Başlangıç Z (°)" / "Eğim @ Bitiş Z (°)", ES karşılıkları).
3. **`program_tab.py`** — tilt mode combobox + tilt_start/end tooltip'leri
   yeni semantiğe göre; geri-pas cümlesi silindi.
4. **`help_window.py`** — ID112 interp maddesi EN+TR Z-bazlı anlatıma çevrildi.
5. **`CODE_NAVIGATION.md` §19** — yay-uzunluğu ve geri-pas cümleleri güncellendi.

Normal mod (yüzey normali) DEĞİŞMEDİ. ID111 etkilenmez (kin-gated).

### Geri alma
`_compute_tilt_for_path` interp dalını eski yay-uzunluğu koduna döndür +
`reverse` parametresini ve `generate_gcode` geri-pas çağrısındaki
`reverse=True`'yu geri koy (git: f48cd7e'deki hali).

### Doğrulama durumu
Headless doğrulandı (derleme + ID112 interp kontrol scripti + ID111 regresyon).
GUI smoke test bekliyor.

---

## 2026-07-02e — "Velocity Colors" artık temas bölgesi bandı gösteriyor

### Ne değişti
Eski "Velocity Colors" özelliği her pası nominal beslemeye göre TEK düz renkle
boyuyordu — zone/temas beslemesini yok sayıyor, üstelik hepsi tek besleme olunca
her şey sarı oluyordu (yanıltıcı). Kullanıcı isteği: pasların rengine DOKUNMADAN,
temas bölgesini 3D'de göstermek.

1. **`main.py` §2.5 (YENİ blok)** — `velocity_color_mode` açıkken mandrel
   etrafına soluk yarı saydam kırmızı bir "temas bölgesi bandı" çizilir.
   Bant yarıçapı = `yüzey + blank + shell + r_tool + contact_zone_mm` (rulo
   merkezinin temas bölgesine girdiği dış sınır). `generate_shell_mesh` yeniden
   kullanılır. Op başına bir bant (aynı kalınlıklar dedup). Yalnızca
   `contact_zone_mm > 0` olan etkin op'lar için. `actors["contact_bands"]`.
   Salt-görsel: yol üretimine/G-code'a DOKUNMAZ.
2. **`main.py` pas render** — eski düz `velocity_mode` renklendirme dalı
   KALDIRILDI; paslar artık her zaman tür renklerini korur (mavi/turuncu/teal).
   Ölü `op_feeds`/`min_feed`/`max_feed`/`velocity_mode` temizlendi (`op_types`
   korundu — hâlâ tür rengi için kullanılıyor).
3. **`main.py` `recolor_paths`** — velocity modunda erken `return` kaldırıldı
   (artık pas renkleri velocity modundan bağımsız normal boyanıyor).
4. **`process_tab.py`** — checkbox tooltip yeni davranışa göre güncellendi.
5. **`help_window.py`** — GÖRSEL ANALİZ KATMANLARI'na "Velocity Colors /
   Hız Renkleri" girişi (EN+TR).

### Geri alma
`main.py` §2.5 bloğunu ve tooltip/help girişlerini kaldır; eski velocity
renklendirme dalını geri koy. Temas bölgesi bandı tamamen `velocity_color_mode`
bayrağına bağlı — kapalıyken hiçbir aktör eklenmez.

### Doğrulama durumu
Kod düzenlendi; GUI smoke test bekliyor (checkbox aç/kapa → bant beliriyor/
kayboluyor, pas renkleri değişmiyor). Commit EDİLMEDİ.

---

## 2026-07-02d — Faz 1: ID112 döner kol (B ekseni) kinematiği

### Ne değişti
TODO #50 tamamlandı. ID112'nin X kızağı döner kol üzerinde — nokta başına eğim
(B) hesaplanıyor, görselleştiriliyor ve çıktıya yazılıyor. ID111 çıktısı
bayt-bayt AYNI (regresyonla doğrulandı).

1. **`kinematics.py` (YENİ)** — `TiltArmKinematics`: forward/inverse
   (uç XZ ⇄ B, X_kol, Z_araba), yan-farkında (`roller_positive_x_side`),
   `clamp_tilt`, `tilt_to_b`, `check_reachable` (B limit, cos≈0 tekilliği,
   x_arm<0). Fabrika: `get_kinematics(params)` → tilt_arm değilse None.
   Konvansiyon: θ=0° radyal kızak; `B = θ·sign + home`.
2. **Profil anahtarları** — `tilt_pivot_x/z`, `tilt_b_min/max/home/sign` →
   `MACHINE_PROFILE_KEYS` + `MachineProfileSchema` + `ID112-1.json`
   (çizim gelene kadar geçici değerler).
3. **`path_generator.py`** — `last_tilt_angles` (yol başına eğim dizisi;
   `_path_op_map` ile op eşlemesi; back pass'larda interp uçları ters).
   `_compute_tilt_for_path()`: `normal` modda yüzey normali + `tilt_offset`,
   `interp` modda yay-uzunluğu oranıyla `tilt_start`→`tilt_end`. Geometriden
   deterministik → PLC decimation alt kümesinde aynı sonuç. `generate_gcode`:
   her G1 + pas-başı G0'a ` B{deg}` kelimesi (konumlama rapidleri son B'yi
   tutar); `check_reachable` → `last_kinematic_warnings` + log.
4. **Görselleştirme** — `tool_step_loader._position_mesh(tilt_deg=)` (uçta
   rotate_y), `main.py` statik rulo eğimi + `update_roller_visual`
   SetOrientation (sıfır-alokasyon), `simulation_controller.current_tilt`,
   canlı monitörde ` B{deg}`.
5. **UI** — op editörde tilt_arm makinede "Eğim Modu (B)" combobox +
   `tilt_offset` / `tilt_start`+`tilt_end` alanları (moda göre);
   pas bilgisinde pas başına "Tilt → B: başlangıç → bitiş" satırı (operatör
   referansı); makine sekmesinde "Döner Kol (B Ekseni)" bölümü (`"tilt_arm"`
   section_frames'te, 111'de gizli); PDF'te pas başına B tablosu
   (`export_pdf(tilt_angles=)`); i18n EN/TR/ES; help window EN/TR.

### Bekleyen kararlar (TODO #50 açık sorular)
Kol yön işareti (pivotun dışına mı içine mi uzanıyor), gerçek pivot geometrisi,
Delta/Inovance IK sorusu ("user-defined kinematic transformation var mı?").
Ertelenen: temas noktası göçü, eğim-farkında kalibrasyon, gövde çarpışma testi.

### Geri alma
`get_kinematics()` tilt_arm dışında None döner → tüm tilt yolu atlanır; ID111
etkilenmez. Tek dosyayı geri almak için: kinematics.py'yi silme yetmez,
path_generator'daki `from kinematics import get_kinematics` importunu ve
`_b_word` çağrılarını da kaldırmak gerekir.

---

## 2026-07-02c — Makine #2 altyapısı: ID112 hot spinning + adapter katmanı aktif

### Ne değişti
İkinci makine (sıcak sıvama, döner kollu X, CODESYS IPC) için altyapı fazı.
Adapter katmanı artık STUB DEĞİL — UI gerçekten adapter'dan besleniyor:

1. **`machine_adapter.py`** — `HotTiltArmSpinningAdapter` (tip kodu `112`),
   `TYPE_DESCRIPTIONS["112"]`. Yeni yetenek kancaları: `get_export_formats()`,
   `get_kinematics()` ("xz" | "tilt_arm"), `supports_heating()`.
   112 şimdilik op tiplerini ve PathGenerator'ı 111'den miras alır (Faz 0).
2. **`machines/ID112-1.json`** — yeni profil (`kinematics: "tilt_arm"`, plc_mode 0,
   boş custom_commands/mcode_descriptions). ID111-1'e `kinematics: "xz"` eklendi.
3. **`machine_loader.py`** — `MACHINE_PROFILE_KEYS` başına `"kinematics"` eklendi
   (settings.json'a sızmaması için ŞART). `config_schema.py` → şemaya alan eklendi.
4. **`program_tab.py`** (~224) — op ekleme düğmeleri artık
   `active_adapter.get_available_op_types()`'tan geliyor (`_op_buttons` haritası).
   Adapter yoksa (headless) eski dört düğme.
5. **`machine_tab.py`** (`_create_widgets` sonu) — bölümler kurulduktan sonra
   `section_frames` haritası + `get_ui_sections()`'ta olmayanlara `pack_forget()`.
   112'de gizlenen: `plc`, `custom_cmds`, `mcode_desc` (Siemens'e özgü).
6. **`main_window.py`** — `_create_menu`: SCL / Recipe CSV menü öğeleri
   `get_export_formats()`'a bağlı (112'de yok). `_load_machine_profile`: adapter
   farklı PathGenerator sınıfı dönerse swap (şimdilik no-op; isinstance korumalı).
7. **`help_window.py`** — machine bölümüne "MACHINE TYPES / MAKİNE TİPLERİ" bloğu.

### Yol haritası
TODO.md #50 (tilt-arm kinematik), #51 (ısıtma/sıcak proses), #52 (CODESYS
post-processor). Bu fazda ID112 yolları hâlâ XZ düzleminde hesaplanır.

### Geri alma
4/5/6'daki adapter tüketimini kaldırmak yeterli (adapter None korumaları eski
davranışa döner); `machines/ID112-1.json` silinirse makine seçiciden kaybolur.
`"kinematics"`i MACHINE_PROFILE_KEYS'ten çıkarma — settings.json'a sızar.

---

## 2026-07-02b — Performans: tek render / grid cache / logging tracebacks

### 1. update_scene artık TEK render yapıyor (en büyük kazanç)
`plotter.add_mesh` ve `remove_actor` varsayılan olarak `render=True` — `update_scene("all")`
30–80 actor dokunuşu = 30–80 TAM sahne render'ı tetikliyordu (PHASE-8 "visual loading
glitches" şikayetinin muhtemel kök nedeni). Düzeltme: `update_scene` artık bir wrapper;
gövde `_update_scene_impl`'e taşındı, `plotter.suppress_rendering=True` ile sarıldı,
sonda TEK `plotter.render()`. İç içe çağrılarda (was_suppressed) render tekrarı yok.
`main_window._hooked_update_scene` public isimle çalıştığı için etkilenmez.

### 2. _update_grid_dynamic: bounds değişmediyse show_grid atlanıyor
`show_grid` her çağrıda cube-axes actor'ı yıkıp yeniden kuruyordu. Bounds 0.1'e
yuvarlanıp cache'leniyor (`_last_grid_bounds`); değişmediyse no-op.

### 3. logger_config: cp1254 konsolunda UnicodeEncodeError seli
PARAM_DEBUG mesajlarındaki θ/→/° karakterleri Türkçe konsolda (cp1254) encode edilemiyor;
her satır için stderr'e tam traceback basılıyordu (tek hesaplamada 40 adet!).
`sys.stdout.reconfigure(errors="replace")` eklendi — headless smoke testte 40 → 0.

### Doğrulama
Aktive env: py_compile OK; `SpinningApp(headless=True)` kuruldu (init update_scene
wrapper'dan geçiyor), ikinci `update_scene("all")` + `update_scene("visual")` OK,
suppress_rendering False'a geri döndü, logging error 0. GUI smoke test edilmedi.

### Geri alma
1: wrapper'ı kaldır, `_update_scene_impl` adını `update_scene` yap. 2: `_last_grid_bounds`
bloğunu sil. 3: `reconfigure` satırını sil.

### Yapılmayan öneriler (opt-in bekliyor)
- Process tab "Hesapla" + auto-calc modu hâlâ SENKRON `calculate_paths` (UI donuyor);
  Program tab'daki `calculate_async` + `_poll_calc_queue` deseni oraya da taşınabilir.
- `update_scene("all")` her seferinde mandrel mesh copy + shell mesh regen yapıyor —
  değişmeyen durumlar için daha dar mode kullanımı mümkün (refactor).
- `gui_manager.py` Tk uygulamasında ölü kod (`self.ui = None`); `update_positions`
  gövdesi 3 kez kopyalanmış — silinme adayı, çalışma zamanına etkisi yok.

---

## 2026-07-02 — Lisans sistemi: audit sonrası bug düzeltmeleri

### Sorunlar ve düzeltmeler
1. **MAC format uyuşmazlığı (kritik):** Üretici UI müşteriye MAC'i `ipconfig /all`'dan
   okutuyor — Windows tire kullanır (`AA-BB-...`), `get_mac_address()` iki nokta üretir
   (`AA:BB:...`). Karşılaştırma ham stringdi → tireli MAC'li lisans ASLA eşleşmezdi.
   Düzeltme: `license_manager.normalize_mac()` (sadece hex rakamları, uppercase) —
   `check_machine_binding` her iki tarafı normalize ederek karşılaştırıyor.
2. **Bozuk GUID parmak izi:** Registry okunamazsa `get_windows_guid()` `"unavailable"`
   döner ve `get_machine_fingerprint()` bunu hash'liyordu → GUID'i okunamayan HER makine
   aynı parmak izini paylaşırdı. Düzeltme: `""` döner; `check_machine_binding` fail-closed
   (`UNAVAILABLE` işareti, MAC yolundaki desenle aynı). `machine_info.py` de artık
   "unavailable" gösteriyor (sahte hash yerine).
3. **Bozuk `_sig` çökmesi:** `.lic` içinde `_sig` string değilse (`123` vb.)
   `bytes.fromhex` TypeError fırlatıp browse diyaloğunu çökertiyordu. Düzeltme:
   `verify_license` isinstance kontrolü → False.
4. **Bayat admin durumu (machine_selector):** Geçerli admin lisansı yüklendikten sonra
   bozuk dosya seçilirse `_license_data=None` olur ama `_is_admin`, `_allowed_machines`,
   makine filtresi ve "Generate License" düğmesi eski halinde kalırdı. Düzeltme: yeni
   `_reset_license_state()` tüm başarısızlık dallarında çağrılıyor.
5. **`ttk.Label(fg=...)` TclError (license_generator):** profil bulunamayınca çöküyordu
   (ttk `foreground` ister). Düzeltildi.
6. **UI metni + girdi doğrulama (license_generator):** "Strong (MAC + Windows GUID
   combined)" → "Strong (Windows GUID fingerprint)" (GUID-only gerçeğine uyumlu).
   Generate öncesi doğrulama: MAC 12 hex hane, fingerprint 32 hex karakter (typo →
   asla çalışmayan lisans üretimini engeller). Fingerprint lowercase normalize ediliyor
   (hexdigest lowercase üretir; büyük harf yapıştırılırsa eşleşmezdi). "Read from THIS PC"
   boş değer okursa uyarı veriyor.

### Doğrulama
Aktive `spinning_cam` env ile: py_compile 4 dosya OK; birim testleri (tire-vs-iki nokta
MAC eşleşmesi, GUID-yok fail-closed, bozuk _sig tipleri, Ed25519 imza/doğrulama + tamper)
hepsi PASS; mevcut `admin.lic` gömülü public key ile hâlâ geçerli + binding OK.
GUI smoke test edilmedi.

### Geri alma
`license_manager.py`, `machine_selector.py`, `license_generator.py`, `machine_info.py`
bu tarihli değişiklikleri geri al. Not: #1 geri alınırsa tireli MAC'li lisanslar yine
çalışmaz olur.

---

## 2026-07-01 — Machine settings (Program Start home_x/z vb.) otomatik kaydediliyor

### Sorun
Makine sekmesindeki "Program Start" X/Z (`home_x`/`home_z`) ve diğer makine alanları
değiştirildiğinde yeniden başlatınca eski değere dönüyordu. Neden: bu anahtarlar
`MACHINE_PROFILE_KEYS` içinde ve `save_settings_json` onları settings.json'dan **hariç
tutuyor** (main.py:194). Kalıcı olmaları yalnızca "Makine Profilini Kaydet" düğmesiyle
oluyordu; admin akışında aktif profil varken düğme görünse de kullanıcı elle basmadıkça
kayıp oluyordu. Yüklemede `params.update(profile)` (main_window.py:221) eski değeri geri
yazıyor.

### Ne değişti
- `main.py` `on_param_change`: değişen anahtar `MACHINE_PROFILE_KEYS` içindeyse
  (`_is_machine_key`) → (1) per-pass override dalına **girmesi engellendi** (mode="paths"
  ile geliyorlardı, "apply to specific pass only" açıkken yanlış yönlendirilebiliyordu),
  (2) `autosave_machine_profile()` çağrılarak aktif profile anında diske yazılıyor.
- `main.py` yeni `autosave_machine_profile()`: aktif profil + `_path` varsa
  `MACHINE_PROFILE_KEYS`'i params'tan profile kopyalar ve `save_machine_profile` ile yazar.
  Profil yoksa sessiz no-op. `_save_machine_profile` (buton) mantığının sessiz eşdeğeri.
- `help_window.py`: machine bölümüne "Saving machine settings / Makine ayarlarını kaydetme"
  notu (EN+TR): alanlar profile otomatik kaydedilir; sağ üst düğme aynı işi elle yapar.

### Doğrulama
`main.py` derleniyor. İzole test: `save_machine_profile` home_x/home_z'yi dosyaya yazıyor,
`_path` sızmıyor. (Tam GUI headless init bu ortamda VTK'de çöktüğü için buton/tam akış
GUI smoke test'te doğrulanmalı.)

### Geri alma
`autosave_machine_profile` çağrısını ve `_is_machine_key` guard'ını kaldır → eski davranış
(yalnız düğmeyle kayıt). Profil yokken zaten no-op olduğu için risk düşük.

---

## 2026-06-25 — Pass Direction (Forward / Reverse) per operation — TODO #49

### Ne eklendi
Roughing ve finishing operasyonlarına per-op **`direction`** alanı (`forward` varsayılan | `reverse`).
`reverse` seçilince pasın **kesim yönü** ters çevrilir (uç→kök) — geometri değişmez, sadece
nokta sırası ters döner. Çok paslı işlemde sadece her pasın kesim yönü döner; pasların
oluşturulma sırası aynı kalır. Mevcut mirror back pass korundu (ters pasta whole-path-mirror
dalını kullanarak uyumlu çalışır).

### Nerede
- `path_generator.py` (~325, `len(toolpaths) > prev_paths_len` bloğunun başı): `direction == "reverse"`
  ise `toolpaths[-1]`, `projections[-1]`, `deviations[-1]` ters çevrilir; `last_render_split_idx`'ten
  o pasın split index'i silinir (ters dizide artık eşleşmiyor → render/PLC köşe-tespiti fallback'ine
  düşer, geometri aynı). Back pass bloğu doğal olarak ters yol üzerinde çalışır.
- `program_tab.py` (count entry'sinden hemen sonra): Direction combobox (roughing/finishing).
- `i18n.py`: `lbl_direction`, `opt_forward`, `opt_reverse` (EN/TR/ES).

### Doğrulama
Headless: 3-paslı roughing forward vs reverse — her pas tam ters (`f[::-1] == r`), nokta kümesi
aynı, G-code geçerli ve farklı. `forward` (varsayılan) çıktısı eskisiyle birebir aynı.

### Geri alma
`direction` alanı yoksa veya `forward` ise davranış öncekiyle aynı (geriye dönük uyumlu).
Özelliği kaldırmak için 3 dosyadaki eklemeleri geri al.

---

## 2026-06-25 — Clearance model unified (one `clearance` per op + safety floor)

### Problem
Roughing and finishing computed the roller-to-blank gap from DIFFERENT knobs, so the same
intent produced different contact standoffs. Roughing's final gap was pinned to `target_clearance`
by a two-way correction loop that OVERRODE its allowance; finishing's gap was
`safety_clearance + finish_allowance` with no correction. Two formulas → inconsistent contact
even with "the same" settings.

### New model (one definition for every pass type)
- Per-op **`clearance`** = gap between the roller contact and the blank surface. `0` = touch.
  `standoff = r_tool + blank + clearance` for roughing AND finishing (straight/sweep/adaptive).
- **`min_safety_gap`** (renamed from `target_clearance`) = a ONE-WAY collision floor: pushes a
  shaped pass OUT if its closest point gets nearer than the floor, never pulls it in (pulling in
  was what overrode clearance). The `path_generator` correction loop is now one-way.
- `finish_allowance` and the global `safety_clearance_roller_to_part` fold into `clearance`.
  Back-pass clearance now follows the op's `clearance` (was `target_clearance`).

### Back-compat (old recipes unchanged)
- `config_schema.migrate_clearance(params)` (idempotent) upgrades any recipe on load
  (`main.load_settings` + `load_project`): roughing.clearance = old target_clearance;
  finishing.clearance = finish_allowance + safety; min_safety_gap = old target_clearance.
- `path_generator.calculate_paths` also falls back to the old keys inline when an op has no
  `clearance`, so an un-migrated op calculates exactly as before.

### Data change (this recipe — INTENDED)
settings.json ops both set `clearance = 0` (finishing should TOUCH like roughing) and
`min_safety_gap = 0`. Net effect: the finishing pass moves IN 0.5 mm (81.0 → 80.5) to match
roughing. Verified headless: roughing 80.51 / finishing 80.50 (gap −0.01); clearance=0.5 moves
both to 81.0; stripping the new keys reproduces the original 0.5 mm gap (fallback proven).

### UI / naming
- Program tab: every op now shows a **Clearance (mm)** field (`lbl_clearance`); finishing's old
  "Allowance" field rebinds to it; roughing gains one (before the Step field).
- Process tab: "Target Clearance" spinbox → **Min Safety Gap** (`min_safety_gap`); the redundant
  "Safety Standoff" spinbox removed (folded into clearance).
- i18n `lbl_clearance` / `sp_min_safety_gap` (EN/TR/ES); help_window standoff formula updated;
  `recipe_to_scl` info comment → "Min Safety Gap".

### Files
`path_generator.py`, `main.py`, `settings.json`, `constants.py`, `config_schema.py`,
`ui/tabs/program_tab.py`, `ui/tabs/process_tab.py`, `i18n.py`, `ui/dialogs/help_window.py`,
`recipe_to_scl.py`.

### `step` field hidden (was inert)
The per-op `step` field ("each pass goes radially deeper" = progressive depth) had NO effect on the
toolpath (it fed an `allowance` var the unification stopped using). Per user request it is now HIDDEN
from the Program tab, and the dead `def_step`/`allowance` chain removed from
`path_generator.calculate_paths`. The `step` value stays in the data (pass-diagram popups read it;
reserved for Phase 3). Making `step` actually work is Phase 3 — deferred until the stepping behaviour
is defined (it must not clash with Z-distributed passes).

### To undo
Revert the listed files (old recipes are unaffected regardless — fallback + shim). To restore the
old finishing standoff without reverting code, set the finishing op `clearance` to 0.5.

---

## 2026-06-25 — r_tool mismatch (finishing 4.7mm closer) — FIXED + auto-sync added

### Problem (the real root cause; 2026-06-24's normal-projection theory was a dead end)
Roughing and finishing operations used the SAME tool (T0103) but stored two DIFFERENT
snapshotted `r_tool` values — roughing 79.5, finishing 74.31. `r_tool` is copied into each op
at tool-pick time (`program_tab.py`) and never re-synced, so when `tools.json` T0103 was later
changed to 74.31, only the finishing op picked it up. That 5.19mm delta = the entire ~4.7mm gap
(finishing sat closer → gouge risk). Verified headless: `nx≈1.0` where the passes run, so the
radial-vs-normal projection (2026-06-24) was a no-op here — not the cause.

### Fix
1. `tools.json` T0103 `r_tool`: 74.31 → **79.5** (calibrated reach; user chose the SAFE value —
   a too-small r_tool drives the roller INTO the part). `radius` stays 74.31 (true disc geometry;
   `r_tool − radius = 5.19mm` mounting offset, as intended).
2. `settings.json` finishing op `r_tool`: 74.31 → 79.5 (immediate data fix).
3. `main.py` new `SpinningApp.sync_operation_r_tools()` — operations re-pull `r_tool` from the
   tool library (single source of truth) by `tool_id`. Called before BOTH `calculate_paths`
   sites (`calculate_async` pre-deepcopy; `update_scene` sync fallback) and at startup via
   `ui/main_window.py` `load_tools()`. Explicit `is None` test (NOT `or`, so `r_tool==0.0` is
   honored); logs drift; WARNS if calibrated `r_tool < disc radius` (gouge guard).

### Verified (headless, real settings.json + 18 konik kap.STEP)
Roughing min standoff 80.50, finishing 81.00 → gap **+0.50mm** (finishing now slightly FURTHER =
safe direction). Was −4.69mm. Sync unit-tested: stale op re-synced, `0.0` honored, `radius`
fallback works, unknown `tool_id` left untouched.

### To undo
Revert the edits above. Or set `tools.json` T0103 `r_tool` back to 74.31 (sync propagates it to
all T0103 ops on next Calculate). NEVER set `r_tool` below the disc radius — gouge.

### Residuals (NOT changed — separate from this bug)
- Roughing op `finish_allowance`=1.5 vs finishing=0.5; the +0.50mm residual above is partly this
  plus linear-approach pass geometry. Revisit only if the allowance design is actually wrong.
- On-screen pass-distance labels still misalign back passes (`main.py` ~746-789) — cosmetic, does
  not affect exported toolpaths (handover "SECONDARY ISSUE").

---

## 2026-06-24 — Straight-line finishing pass: radial offset — ATTEMPTED FIX, REVERTED (UNSOLVED)

### Problem
Finishing operations with `straight_line_mode=True` were computing endpoint positions using
the mandrel surface **normal direction** (`nx * total_off`, `nz * total_off`).  Roughing passes
use a **purely radial** offset (`total_off` in X, no Z shift).  On a curved/tapered mandrel
(e.g. 20° taper, nx ≈ 0.94) this caused finishing to sit ~4–5 mm closer to the mandrel than
roughing even when both had identical step/allowance values and the same tool.  The gap also
appeared in the exported G-code/SCL — it was not only a visualisation artifact.

### Root cause
`path_generator.py` ~line 292–299 (straight-line branch of the `is_finish` block):

```python
# BEFORE (wrong — normal-direction projection)
nx_s, nz_s = mandrel_mgr.get_normal_at_z(start_h)
p_s = np.array([center_x + r_s + nx_s * total_off, 0.0, start_h + nz_s * total_off])
nx_e, nz_e = mandrel_mgr.get_normal_at_z(end_h)
p_e = np.array([center_x + r_e + nx_e * total_off, 0.0, end_h + nz_e * total_off])

# AFTER (correct — purely radial, consistent with roughing P2 formula)
p_s = np.array([center_x + r_s + total_off, 0.0, start_h])
p_e = np.array([center_x + r_e + total_off, 0.0, end_h])
```

### Why this matters
A user setting the same allowance on roughing and finishing expects the same physical
clearance.  The old code silently gave less clearance on finishing for any non-flat mandrel
section.  This is a **safety issue**: an operator assuming equal standoff could crash the tool.

### What is NOT changed
- Sweeping (non-straight-line) finishing still uses normal-direction projection — that is
  intentional for surface-following passes and the user is expected to know the behavior
  differs from roughing.
- Roughing conformal mode (per-op or global `conformal_clearance_*` flag) also uses normal
  direction deliberately; it is an opt-in feature.

### Status: REVERTED
Both attempted fixes (radial-only offset) were reverted because the problem persisted
even after applying them — meaning the root cause is NOT the nx/nz projection in
straight-line mode.  The real cause is still unknown.  See handover document
`backup/HANDOVER_2026-06-24b.md` for full investigation notes.

### Rollback (already done)
Code is back to original (nx/nz projection). No code change is live.

---

## 2026-06-23 — Multi-machine support: profiles + startup selector (#48 Phase 1)

### New files
- `machine_adapter.py` — `MachineAdapter` base class + `StandardTwoAxisSpinningAdapter` (type 111); `ADAPTERS` dict; `parse_machine_id()` / `get_adapter()` helpers
- `machine_loader.py` — `MACHINE_PROFILE_KEYS` list (~32 keys); `list_machine_profiles()`, `load_machine_profile()`, `save_machine_profile()`, `migrate_from_settings()`
- `machines/ID111-1.json` — machine profile for the current lathe; all machine params extracted verbatim from old settings.json
- `ui/dialogs/machine_selector.py` — startup Toplevel dialog; auto-skips if only 1 profile and `show_machine_selector` not set

### Modified files
- `main.py` — `SpinningApp` gains `active_machine_profile` / `active_adapter`; `save_settings_json()` now strips machine keys before writing settings.json
- `main_window.py` — new `_load_machine_profile()` method called between language setup and `_setup_layout()`; `_machine_ready` flag guards against destroyed window
- `ui/tabs/machine_tab.py` — active machine header (name + ID in steelblue) + "Save Machine Profile" button at top; `_save_machine_profile()` method; `messagebox` import added
- `settings.json` — machine-specific keys removed (~32 keys); they now live in `machines/*.json`
- `config_schema.py` — `MachineProfileSchema` + `validate_machine_profile()` added
- `i18n.py` — `btn_save_profile` key added (EN/TR/ES)

### Rollback
1. Delete `machines/`, `machine_adapter.py`, `machine_loader.py`, `ui/dialogs/machine_selector.py`
2. Revert `main.py` (remove two attrs, restore `save_settings_json`)
3. Revert `main_window.py` (remove `_load_machine_profile` + `_machine_ready` + call)
4. Revert `machine_tab.py` (remove header block + save button + `_save_machine_profile`)
5. Restore machine keys to `settings.json` from `machines/ID111-1.json`

---

## 2026-06-23 — GUI Parameter Reorganisation + Help Window (#45)

### 1. Parameter layout cleanup (process_tab.py + machine_tab.py)

**Moved to Process Tab → Visual Settings:**
- `show_analysis_lines` (was in Safety section)
- `show_pass_dist_lines` (was in Safety section)

**Moved to Process Tab → Conformal Path Settings:**
- `auto_calc_angle` (was in Safety section)
- `clearance_correction_per_point` (was in Safety section)
- `exit_arc_angle` (was in Machine Tab → PLC section — wrong location, it's a path geometry param)

**Process Tab → Safety section** now contains only its 3 true safety params:
`collision_resolution`, `target_clearance`, `safety_clearance_roller_to_part`

**Machine Tab changes:**
- Removed the sparse "Safety & Limits" LabelFrame (had only `max_spin_rpm`)
- `max_spin_rpm` moved into "G-code Output" section (it produces `G50 S[val]`, it's a G-code param)
- `exit_arc_angle` removed from PLC section entirely (now lives in Process Tab → Conformal)

**Geri alma:** Reverse the `add_checkbox` / `add_spinbox` calls in each section.

---

### 2. Help window — `ui/dialogs/help_window.py` (TODO #45)

New file. Accessible via `Help → User Guide` in the menu bar.

**Design:** `tk.Toplevel` with `ttk.Notebook`, 5 tabs, scrollable read-only `tk.Text` per tab.
Content stored as `_C` dict in the file itself (not in i18n.py — too long for a string table).
Tab labels go through `t()`. Content has `"EN"` and `"TR"` keys per section.

**5 tabs:**
- Getting Started — 7-step workflow
- 3D View — navigation, colour legend, overlay explanations
- Operations — roughing/finishing/cutting/bending concepts, back pass, Calculate
- Machine & Export — coordinate system, home, calibration procedure, export formats
- Troubleshooting — 7 common problems with diagnosis logic

**Content policy:** No specific parameter names or UI locations. Conceptual terms only, so
content stays valid as the UI evolves. Update `_C` in `help_window.py` whenever a meaningful
feature or workflow changes.

**Files changed:**
- New: `ui/dialogs/help_window.py`
- `ui/main_window.py` — `_create_menu`: added `menu_user_guide` item + separator before About
- `i18n.py` — added 8 keys: `menu_user_guide`, `help_win_title`, `help_tab_*` (×5), `help_btn_close`

**Geri alma:** Delete `help_window.py`, revert menu to remove the User Guide item and separator,
remove the 8 i18n keys.

---

## 2026-06-22 — Touch Tip Audit: 3 Bugs Fixed (shell_offset, blank param, add_op r_tool)

### Özet

Roller touch tip hesabının tüm zinciri denetlendi: `tools.json` → `on_tool_change` → `operations[i].r_tool` → path generator → kalibrasyon diyaloğu. Üç gerçek hata bulundu ve düzeltildi.

---

### Bug 1 — `_create_sweeping_pass` ve straight-line finishing'de `shell_offset` eksikliği

**Dosya:** `path_generator.py`

**Problem:**
Roughing ve adaptive finishing, mandrel yarıçapına `shell_offset` (`shell_thickness` parametresi) ekler:
```python
r_contact = mandrel_mgr.get_radius_fast(z) + shell_offset   # roughing / adaptive
```
Ancak `_create_sweeping_pass` ve straight-line finishing modu `shell_offset` parametresini hiç almıyor, ham `m_rad` kullanıyordu:
```python
# HATA (önce):
m_rad = mandrel_mgr.get_radius_fast(current_z)          # shell_offset yok
rx    = center_x + m_rad + (nx * total_off)

# straight-line (önce):
r_s = mandrel_mgr.get_radius_fast(start_h)              # shell_offset yok
```

**Etki:** `shell_thickness > 0` olduğunda sweeping/straight-line finishing pasaları, roughing pasalarından `shell_thickness` mm kadar mandrel'e daha yakın konumlandırılıyordu. Roughing ve finishing aynı yüzey referansını görmüyordu.

**Düzeltme:**

`_create_sweeping_pass` imzasına `shell_offset` eklendi, fonksiyon içinde `m_rad` güncellendi:
```python
# SONRA — _create_sweeping_pass imzası:
def _create_sweeping_pass(self, start_z, end_z, mandrel_mgr, center_x,
                          r_tool, blank_thick, finish_allowance, shell_offset,
                          pass_name, t_list, p_list, c_list, d_list):
    ...
    m_rad = mandrel_mgr.get_radius_fast(current_z) + shell_offset   # ✅
```

`calculate_paths` içindeki çağrı güncellendi (satır ~304):
```python
self._create_sweeping_pass(..., shell_offset, pass_label, ...)
```

Straight-line finishing (satır ~293–298):
```python
# SONRA:
r_s = mandrel_mgr.get_radius_fast(start_h) + shell_offset   # ✅
r_e = mandrel_mgr.get_radius_fast(end_h)   + shell_offset   # ✅
```

**Geri alma:** Her iki satırdan `+ shell_offset` kaldır, `_create_sweeping_pass` imzasından `shell_offset` parametresini ve çağrısından argümanı çıkar.

---

### Bug 2 — Kalibrasyon diyaloğu blank thickness yanlış parametreden okuyor/yazıyordu

**Dosya:** `ui/dialogs/touch_calibration.py`

**Problem:**
Kalibrasyon diyaloğundaki "Blank thickness" alanı başlangıç değerini `shell_thickness`'tan alıyor, "Apply" butonu da `shell_thickness`'a yazıyordu:
```python
# HATA (önce) — satır 264:
_blank_default = float(p0.get("shell_thickness", 0.0))

# HATA (önce) — _apply_blank:
self.app.on_param_change("shell_thickness", self._new_blank, "paths")
```

Ama path generator'da blank kalınlığı olarak `final_part_thickness_on_mandrel` kullanılır:
```python
# path_generator.py:
blank_thick = params.get("final_part_thickness_on_mandrel", 2.0)
total_off   = r_tool + blank_thick + safety + allowance
```

`shell_thickness` ise mandrel yarıçapına eklenen ayrı bir görsel/geometrik offset. Blank touch kalibrasyonu bu ikisini karıştırıyordu.

**Düzeltme:**
```python
# SONRA — satır 264:
_blank_default = float(p0.get("final_part_thickness_on_mandrel",
                               p0.get("shell_thickness", 0.0)))

# SONRA — _apply_blank:
self.app.on_param_change("final_part_thickness_on_mandrel", self._new_blank, "paths")

# SONRA — except fallback'ler (3 lokasyon):
blank = float(p.get("final_part_thickness_on_mandrel", p.get("shell_thickness", 0.0)))
```

Hint ve button metinleri de güncellendi (`shell_thickness` → `final_part_thickness_on_mandrel`).

**Geri alma:** Yukarıdaki 5 lokasyonu `shell_thickness` ile geri yaz.

---

### Bug 3 — `add_op` yeni operasyon için `r_tool` yerine `radius` okuyor

**Dosya:** `ui/tabs/program_tab.py` satır ~1725

**Problem:**
Yeni operasyon eklenirken (`add_op`) varsayılan r_tool değeri `tools.json["radius"]`'ten (STEP geometrisinden hesaplanan disk yarıçapı) alınıyordu:
```python
# HATA (önce):
def_r_tool = tl.get("radius", 25.0)
```

Oysa tool seçim callback'i (`on_tool_change`) önce `r_tool`'a (kalibre değer) bakıyor, fallback olarak `radius`'a düşüyor. Tutarsızlık oluşuyordu.

**Düzeltme:**
```python
# SONRA:
def_r_tool = tl.get("r_tool") or tl.get("radius", 25.0)
```

Her iki fallback satırı da (varsayılan ID bulunmadığında ilk tool'dan okuma) aynı şekilde düzeltildi.

**Not:** Mevcut `tools.json`'da `radius` ve `r_tool` aynı değer (73.79 / 77.53 / 74.31) olduğundan bu bug şu an görünür etki yaratmıyor. `r_tool` kalibre edilince (örneğin 79.5 gibi) fark ortaya çıkacak.

**Geri alma:** `tl.get("r_tool") or tl.get("radius", 25.0)` → `tl.get("radius", 25.0)`

---

### Tasarım Notu: Adaptive finishing'de fazladan safety clearance

Düzeltilmedi ama kayıt altına alındı:

`_create_adaptive_pass` `safety_clearance_roller_to_part` (varsayılan 0.5 mm) ekliyor.
`_create_sweeping_pass` eklemıyor.

Her ikisi de finishing modu. Metal sivama'da finishing pasası yüzeye temas etmeli → sweeping doğru, adaptive 0.5 mm fazla uzakta. Kasıtlı mı yoksa hata mı — ayrı karar.

---

## 2026-06-22 — r_tool Semantics Fix: tool selection callback & get_contact_radius()

### Özet / Problem

Roughing + finishing operasyonları aynı takımı (T0103) kullanmasına rağmen finishing straight-line pasası roughing'den ~69mm uzakta görünüyordu.

### Root Cause

`tools.json` içinde **iki farklı** takım boyutu alanı var:

| Alan | T0103 değeri | Ne anlama gelir |
|------|-------------|-----------------|
| `radius` | 148.62 | Disk **çapı** (diameter) — `get_contact_radius()` tarafından hesaplanır, görselleştirme referansı |
| `r_tool` | 79.5 | Kalibre edilmiş efektif ulaşma mesafesi (makine X referansı → temas noktası) — path gen için doğru değer |

**`get_contact_radius()` neden çap döndürüyor?**
`_build_canonical()` sonrası TIP (mandrel'e en yakın nokta) orijine taşınır. Disk ekseninden (Y) en uzak nokta = diğer tarraftaki disk kenarı = TIP'ten 2R uzakta. `sqrt(X²+Z²).max()` → 2R = çap, R değil.

45° `step_rotation[1]` (Ry = mil ekseni etrafı dönüş) simetrik disk için bu ölçümü değiştirmez.

**Callback hatası:**
`program_tab.py`'daki `on_tool_change` her iki yerde de `found.get("radius", 0.0)` okuyordu (148.62 = çap), bunu operasyonun `r_tool` alanına yazıyordu. Path generator bu değeri disk yarıçapı gibi kullanınca takım yüzeye 69mm fazla uzakta konumlandı.

### Yapılan Değişiklikler

**`tool_step_loader.py` — `get_contact_radius()`**
```python
# Önce:
return float(np.sqrt(pts[:, 0] ** 2 + pts[:, 2] ** 2).max())
# Sonra:
return float(np.sqrt(pts[:, 0] ** 2 + pts[:, 2] ** 2).max()) / 2.0
```
"Calc Radius from STEP" butonu artık disk yarıçapını (~74mm) verir, çapı değil (~148mm).

**`program_tab.py` — 4 lokasyon** (satır ~555, ~565, ~614, ~625)
`on_tool_change` ve `_init_*_var` fonksiyonları artık öncelik sırası:
```python
# Önce:
r = found.get("radius", 0.0)

# Sonra:
r_cal = found.get("r_tool")
r = r_cal if r_cal is not None else found.get("radius", 0.0)
```
T0103 için → 79.5 (kalibre). T0101/T0102 için (r_tool=null) → radius'a düşer (eski davranış korunur).

**`settings.json` — Her iki operasyon düzeltildi**
`r_tool: 148.62` → `r_tool: 79.5` (roughing ve finishing).

### Geri Alma

1. `tool_step_loader.py:171` — `/ 2.0` kaldır
2. `program_tab.py` 4 lokasyon — `r_cal / r =` bloklarını `r = found.get("radius", 0.0)` ile değiştir
3. `settings.json` — her iki op'ta `r_tool` tekrar 148.62 yap

### Neden `r_tool` ≠ disk yarıçapı?

Disk 45° eğimli monte edildiğinden efektif X uzanımı `R·cos(45°) ≈ 52mm`'dir — ama kalibre edilen 79.5mm hem bu eğim açısını hem de mekanik offset'i içerir. "Calc Radius" butonu geometrik disk yarıçapını verir (~74mm); path gen için her zaman kalibre `r_tool` alanı kullanılmalıdır.

---

## 2026-06-22 — TODO Audit & Cleanup: Dead Code, Dead Params, Param Renames

### Özet
TODO listesi gözden geçirildi. Tamamlananlar işaretlendi, gereksizler kaldırıldı.
Kod temizliği yapıldı: dead code, dead parametre, ve yanıltıcı parametre isimleri.

### Tamamlandı olarak işaretlendi
- **#27** UI Internationalization — `i18n.py` zaten mevcut, 638 `t()` çağrısı var
- **#3** Roughing Clearance — `conformal_clearance_operation_specific` per-op checkbox ile zaten çözülmüş
- **#10** Linear Approach Forward Pass Geometry — `_ap_split` + `last_render_split_idx` zaten implemente
- **#11** Linear Approach Back Pass Geometry — back pass approach arm hiç dahil edilmiyor, sorun yok

### Kaldırıldı / İptal edildi
- **#2** Finishing Pass Count > 1 — kullanıcı birden fazla finishing op ekleyebilir, gerek yok
- **#21** `last_pass_extension_z` — hiç kullanılmıyordu, **tamamen kaldırıldı**

---

### `path_generator.py` — `visual_shell_offset` kaldırıldı

`visual_shell_offset = shell_offset + (1.0 if is_finish else 0.0)` satırı silindi.
Bu değişken gizlice finishing pasolarına +1mm standoff ekliyordu:
- `_create_adaptive_pass` içinde `r_contact` hesabına giriyordu
- Back pass clearance correction'ına giriyordu
- Back pass deviation görselleştirmesine giriyordu

Tüm 5 kullanım `shell_offset` ile değiştirildi. Kalibrasyon etkilenmez.

**Geri alma:** `visual_shell_offset = shell_offset + (1.0 if is_finish else 0.0)` satırını
`pass_label` tanımından önce ekle; 5 `shell_offset` → `visual_shell_offset` geri al.

---

### `path_generator.py` — Dead code kaldırıldı

- `safety_tolerance = 0.05` — hiç kullanılmıyordu, silindi
- `_calculate_adaptive_z_distribution()` — `return []` stub, silindi

---

### Parametre kaldırıldı: `last_pass_extension_z`

**Dosyalar:** `path_generator.py`, `main.py`, `constants.py`, `settings.json`, `test_headless.py`

Son pasoyu mandrel tepesinin ötesine uzatmak için planlanmıştı ama hiç kullanılmadı.
`end_h = top_z + last_pass_ext` → `end_h = top_z`

---

### Parametre kaldırıldı: `roller_nose_radius_param`

**Dosyalar:** `main.py`, `constants.py`, `settings.json`, `test_headless.py`, `deneme_mandrel.ssp`

Rulonun burun yarıçapı için planlanmıştı (CNC freze'deki kesici yarıçap kompanzasyonu gibi).
Hiç okunan bir yerde `params.get("roller_nose_radius_param")` bulunmuyordu — ölü parametre.

---

### Parametre yeniden adlandırmaları

| Eski İsim | Yeni İsim | Dosyalar |
|-----------|-----------|----------|
| `adaptive_rough_mode` | `conformal_clearance_all_operations` | `main.py`, `path_generator.py`, `process_tab.py`, `settings.json` |
| `conformal_clearance` | `conformal_clearance_operation_specific` | `path_generator.py`, `program_tab.py`, `settings.json` |
| `normal_aligned_shift` | `clearance_correction_per_point` | `main.py`, `path_generator.py`, `process_tab.py`, `settings.json` |
| `adaptive_finish_mode` | `finish_trace_mandrel_profile` | `main.py`, `path_generator.py`, `process_tab.py`, `settings.json`, `test_path_generator.py` |
| `adaptive_resolution` | `finish_trace_resolution` | `main.py`, `path_generator.py`, `process_tab.py`, `settings.json` |

**Geri alma:** her ismi eski haline çevir (tüm dosyalarda replace).

---

## 2026-06-21 — Dinamik Dil Seçimi (i18n): EN / TR / ES

### Genel

Programdaki tüm görünür metin artık `i18n.py`'deki `t(key)` fonksiyonundan gelir.
Dil, menü çubuğundan seçilir; seçim `settings.json`'a kaydedilir ve program yeniden
başlatılsa bile korunur. Dil değiştirildiğinde tüm tab'ler widget'larını yeniden oluşturur.

**Kural:** Bundan sonra yapılan her değişiklikte yeni string'ler için `i18n.py`'e
EN / TR / ES üç dil karşılığı birlikte eklenmelidir.

---

### `i18n.py` — YENİ DOSYA

- `STRINGS = { key: {"EN": ..., "TR": ..., "ES": ...} }` — ~215 anahtar
- `t(key)` — aktif dilde string döndürür; anahtar eksikse EN'e düşer, EN de yoksa key döner
- `set_language(lang)` / `get_language()` — global dil durumu
- `LANGUAGES = ["EN", "TR", "ES"]`, `LANGUAGE_NAMES` — UI için

**Geri alma:** Dosyayı sil ve tüm `from i18n import t` / `t("...")` çağrılarını eski
string literalleriyle değiştir (ama bu büyük bir geri alma olur).

---

### `main.py`

- `load_settings()` `default_params` sözlüğüne `"language": "EN"` eklendi (~satır 135).
  Program ilk açıldığında dil varsayılanı İngilizce.

---

### `ui/main_window.py`

- `import i18n` + `from i18n import t, set_language, get_language, LANGUAGES, LANGUAGE_NAMES` eklendi.
- Startup'ta: `set_language(self.app.params.get("language", "EN"))`.
- `_create_menu()`: `"Language"` cascade menüsü eklendi — her dil için `add_radiobutton`.
- `_change_language(lang)`: dil değiştirir, `settings.json`'a kaydeder, menüyü ve tab'leri yeniden oluşturur.
- `rebuild_all_tabs()`: tab başlıklarını günceller, her tab'in `rebuild()` / `refresh_ui()` metodunu çağırır.
- Menü öğeleri, dosya dialogları, mesaj kutuları, durum çubuğu — hepsi `t()` kullanıyor.

---

### `ui/tabs/process_tab.py`

- `from i18n import t` eklendi.
- `rebuild()` metodu eklendi: `self.content` altındaki widget'ları yok eder, `_create_widgets()` yeniden çağırır.
- Tüm bölüm başlıkları, butonlar, checkbox'lar, mesaj kutuları `t()` kullanıyor.

---

### `ui/tabs/machine_tab.py`

- `from i18n import t` eklendi.
- `refresh_ui()` zaten vardı (destroy + recreate pattern) → `rebuild()` yoktur, `refresh_ui()` kullanılır.
- LabelFrame başlıkları, label'lar, butonlar, treeview sütunları, mesaj kutuları `t()` kullanıyor.

---

### `ui/tabs/program_tab.py`

- `from i18n import t` eklendi (satır 5).
- **`t` değişken çakışması düzeltildi:** Dosyada `t` loop değişkeni olarak kullanılan 8 yer
  `tl` olarak yeniden adlandırıldı (list comprehension'lar, `next(...)` atamaları, `for t in` döngüleri).
- `rebuild()` metodu eklendi (dosyanın sonunda): `self.frame` altındaki widget'ları yok eder,
  `_create_widgets()` yeniden çağırır.
- Treeview başlıkları, toolbar butonları, LabelFrame'ler, prop editor label'ları, pass navigator,
  hız/besleme başlıkları, referans noktası dialog'u, pass diyagramı popup — hepsi `t()` kullanıyor.
- `update_time_estimate()`: `f"Est. Time: ..."` → `f"{t('lbl_est_time')} {m:02d}:{s:02d}"`

---

### `ui/dialogs/tool_manager.py`

- `from i18n import t` eklendi.
- Başlık, LabelFrame'ler, label'lar, butonlar, mesaj kutuları, durum label'ı — hepsi `t()` kullanıyor.
- `for t in self.ui.tool_library` döngüleri → `for tl in ...` (çakışma önleme).

---

### `i18n.py`'e eklenen yeni anahtarlar (2026-06-21 sonu itibariyle)
`btn_ok`, `btn_cancel`, `btn_edit`, `btn_ref_add`, `btn_ref_remove`,
`dlg_add_ref_point`, `dlg_edit_ref_point`,
`lbl_z_offset_tip`, `lbl_x_offset_tip`, `lbl_label_colon`

---

## 2026-06-20 — Calibration Dialog: STEP-based roller silhouette, view fixes, consistency fix

### `ui/dialogs/touch_calibration.py`

**1. STEP-based roller silhouette in 2D canvas** (replaces circle fallback)
- `_get_tool_profile_pts(tid, side)` — now delegates to `loader.get_2d_profile()` (was inline mesh processing)
- `_draw_scene` (lines ~1490–1565): roller drawn as polygon instead of oval
  - Expected roller: dashed green `create_polygon(fill="", outline=C_GOOD, dash=(4,3))`
  - Measured roller: solid yellow `create_polygon(fill=C_RFILL, outline=C_TOUCH)`
  - Tip at `cam_x_surf`; measured polygon shifted by `cam_x_actual − cam_x_exp`
  - Falls back to circles if no STEP file or mesh load fails

**2. Full mandrel cross-section in 2D canvas**
- `x_top` changed from `cx_man − side*r_max*0.25` → `cx_man − side*r_max*1.15`
  - Old: showed only 25% of mandrel radius above axis → roller looked disproportionately large
  - New: shows full mandrel diameter (both sides of spindle axis)
- Mirror half of mandrel polygon added (same profile, X-flipped, lighter outline)

**3. Consistency check surface fix**
- `self._x_surface` added to state (line ~46); saved in `_calculate` after `self._x_delta`
- `_check_consistency` now uses `self._x_surface` instead of hardcoded `"mandrel"`
  - If first touch was on blank, second touch also computed as blank → deltas truly comparable
  - Result label now shows surface name: `✓ Consistent (blank)` / `✓ Consistent (mandrel)`
- Hint text updated: "Touch a second Z location using the same surface as the first touch."

**Geri Alma:** Yukarıdaki üç değişiklik için ilgili satırları eski hâliyle değiştir.
  `x_top` ve `x_signed_span` hesabı `py_per_cam`'ı da etkiler — birlikte döndür.

### `tool_step_loader.py`

**4. `get_2d_profile(tool_entry, side)` — new public method**
- Canonical mesh al (`_get_canonical`, cached) → `rotate_x(-alpha)` uygula (alpha = step_rotation[1])
  - Ry(alpha) canonical'da eksenin etrafında döner → XZ projeksiyonunu değiştirmez (simetrik disk)
  - Rx(-alpha) diski XZ düzleminden dışarı eğer → yan görünümde doğru açı görünür
- Side flip uygula, XZ convex hull hesapla (scipy), CCW sıralı [[x,z],...] döndür
- Sonuç `self._cache`'e `("2d", path, mtime, shaft, rot, tip, side)` anahtarıyla kaydedilir

**Neden Ry değil Rx?**
Canonical'da mil Y ekseninde. Ry(45°) Y ekseni etrafında döner → simetrik disk için sıfır görsel etki.
Rx(-45°) diski Y ekseninden X-Z düzlemine eğer → XZ projeksiyonunda 45° elips görünür.

**tools.json**
- `r_tool` değerleri düzeltildi: T0103=79.5 (ölçülmüş), T0101/T0102=null (henüz ölçülmedi)
  (Kullanıcı Tool Manager'dan disc yarıçapı ile üzerine yazmıştı)

---

## 2026-06-19 — Touch Point Calibration v3 (Z-axis + canvas visualization)

### `ui/dialogs/touch_calibration.py` — tam yeniden yazım

**Yeni özellikler:**
- **Z ekseni kalibrasyonu:** Operatör bilinen bir Z referans noktasına (mandrel tabanı=Z0,
  mandrel tepesi=oto, özel CAM Z) rulоyu götürür, DRO Z değerini girer.
  `Program Start Z (home_z)` veya `G-code Z Offset (machine_gcode_offset_z)` ile düzeltilir.
- **Canvas görselleştirme** (sola yerleştirilmiş, yeniden boyutlandırılabilir, zoom+pan):
  - XZ kesit görünümü: mandrel profili (dolgulu + tarama çizgileri), blank halkası, ruloların dairesi
  - Beklenen konum (yeşil kesik daire) + ölçülen konum (sarı dolgu daire) ayrı gösterilir
  - Delta hata oku: `|ΔX|>2mm` → kırmızı, `>0.5mm` → turuncu
  - Z referans çizgileri: beklenen Z (yeşil dikine) vs ölçülen Z (sarı dikine) + ΔZ oku
  - Ölçü köşeli parantezleri: mandrel R, blank kalınlığı, ruло yarıçapı
  - Makine orijinleri: Z-origin (pembe kesik) + X-origin (yeşil kesik) referans çizgileri
  - Lejant + "scroll=zoom drag=pan dbl-click=reset" ipucu
- **Apply butonları** (5 adet): Program Start X/Z, Mandrel Offset, Blank Thickness, G-code Z Offset.
  `origin_use_home=True` iken ★ (yeşil) = Program Start X/Z; aksi hâlde Mandrel Offset + G-code Z Offset önerilir.
- **İkinci temas kontrolü** (opsiyonel X ekseni STEP tutarlılık testi) → korundu.

**Koordinat matematiği:**
```
X_machine = (cam_x - origin_x) * dir_x + off_x
Z_machine = (cam_z - origin_z) * dir_z + off_z

new_home_x  = home_x  - delta_x / dir_x
new_cx      = cx       + delta_x / dir_x
new_blank   = blank    + (delta_x / dir_x) * side
new_home_z  = home_z  - delta_z / dir_z
new_off_z   = off_z   - delta_z           (G54 Z offset'e doğrudan eklenir)
```

**Geri Alma:** `ui/dialogs/touch_calibration.py`'yi bir önceki sürümle değiştir.
  Machine Tab butonu değişmedi; `machine_gcode_offset_z` parametresi zaten mevcut.
**Dosyalar:** `ui/dialogs/touch_calibration.py` (tamamen yeniden yazıldı)

---

## 2026-06-18 — Touch Point Calibration Dialog (v2 — final)

### Touch Calibration (`ui/dialogs/touch_calibration.py` — NEW, rewritten twice this session)
Operatör rulоyu mandrele veya blanka temas ettirip DRO değerini okuyarak
program başlangıç pozisyonunu, mandrel ofsetini veya blank kalınlığını kalibre edebilir.

**Son durum (v2):**
- **Mode banner:** Diyalog açılışında mevcut `origin_use_home` durumu, `home_x` ve X yönü gösterilir.
- **Step 1:** Touch Z, Machine X, surface type (mandrel / blank)
- **Step 2:** Calculate → monospace sonuç kutusu:
  - Expected machine X (koordinat dönüşümü uygulanmış), machine X, delta (machine space)
  - Üç parametre için current → recommended yan yana: `home_x`, `mandrel_pos_x_offset`, `shell_thickness`
  - delta > 2 mm → kırmızı, > 0.5 mm → turuncu
- **Step 3:** Üç Apply butonu:
  - **Apply as Program Start X** — `home_x` günceller; `origin_use_home=True` ise yeşil + "← recommended" etiketi
  - **Apply as Mandrel Offset** — `mandrel_pos_x_offset` günceller; `origin_use_home=False` ise yeşil
  - **Apply as Blank Thickness** — `shell_thickness` günceller
- **Optional:** İkinci temas noktası + "Check Consistency"

**Koordinat matematiği (v1'de eksikti — DÜZELTİLDİ):**
`expected_machine_x = (cam_x - origin_x) * dir_x + off_x`  
Uygulama formülleri:
- `new_home_x  = home_x - delta / dir_x`
- `new_cx      = cx + delta / dir_x`
- `new_blank   = blank + (delta / dir_x) * side`

**Neden home_x çalışır:** `origin_use_home=True` olduğunda `machine_origin_x = home_x`.
Tüm G-code koordinatları home'dan mesafe olarak üretildiğinden home_x'i değiştirmek
tüm pasları machine space'te eşit miktarda kaydırır.

**Geri Alma:** `ui/dialogs/touch_calibration.py` sil; `machine_tab.py`'deki `f_touch` bloğunu kaldır.
**Dosyalar:** `ui/dialogs/touch_calibration.py` (yeni), `ui/tabs/machine_tab.py`

---

## 2026-06-18 — 6 Toplu Düzeltme / Geliştirme

### #26 Roller Radius — Auto-Calc from STEP
`ToolStepLoader.get_contact_radius()` eklendi: canonical mesh yüklendikten sonra
`sqrt(x²+z²).max()` ile XZ-düzleminde maksimum mesafeyi hesaplar.
Tool Manager'a "Calc Radius from STEP" butonu + sonuç etiketi eklendi.
**Dosyalar:** `tool_step_loader.py`, `ui/dialogs/tool_manager.py`

### #14 Safety Standoff — UI'da Görünür
`safety_clearance_roller_to_part` Process Tab → Safety & Correction bölümüne "Safety Standoff (mm)"
spinbox olarak eklendi. Daha önce path_generator'da 0.5 mm hardcode olarak kalıyordu.
**Dosyalar:** `ui/tabs/process_tab.py`
**Geri Alma:** `add_spinbox` satırını sil; path_generator.py zaten varsayılan 0.5 mm kullanıyor.

### #17 Pass Coloring — Operasyon Tipine Göre Doğru Renk
`op_types` listesi `op_feeds` ile birlikte derlendi (aynı döngü, aynı sıra).
`is_finish_pass = (i >= num_rough)` yerine `op_types[i] == "finishing"` kullanılıyor.
Back pass: yeni `is_back_pass` bayrağı → teal rengi.
`num_rough` (eski global) kaldırıldı.
**Dosyalar:** `main.py` ~525–595

### #18 Back-Pass Projections — Gerçek Yoldan Hesap
`PathGenerator._compute_proj_and_devs()` yardımcı metodu eklendi.
Back pass projection/deviation değerleri artık forward pass dizisinin tersi yerine
back pass'ın kendi noktalarından hesaplanıyor.
**Dosyalar:** `path_generator.py` ~376, ~1097

### #23 Mandrel Scan — Adaptif 2-Geçiş
Pass 1: 18 ışın (20° adım) → tüm Z dilimleri için hızlı coarse tarama.
Pass 2: 72 ışın yalnızca lokal bağlamdan >0.4 mm düşük kalan Z dilimlerinde.
Düzgün mandrellerde ~4× hızlanma; yüzey geçişlerinde doğruluk korunuyor.
`_COARSE_ANGLES` sınıf değişkeni eklendi.
**Dosyalar:** `mandrel_analyzer.py` ~115–165

### #15 Dead Code Cleanup
- `gui_manager` import kaldırıldı (`main.py`)
- `if not headless:` branchi + GuiManager instantiation kaldırıldı (`main.py`)
- `"auto_align_rotation": False` param default kaldırıldı (`main.py`)
- `auto_align = params.get("auto_align_rotation", False)` ölü okuma kaldırıldı (`path_generator.py:76`)
- `gui_manager.py`, `ui_sidebar.py` orphan dosyalar olarak kalıyor (silinmedi).
**Dosyalar:** `main.py`, `path_generator.py`

---

## 2026-06-17 — Exit Arc Angle Parametresi (`exit_arc_angle`) — exit_bow'u Değiştirdi

**Sorun:** `exit_bow` (mm) sezgisel değildi ve Bézier parabolik bir eğri üretiyordu.
Kullanıcı T2→P3 bölümünü açıyla kontrol edilebilen dairesel bir yay olarak istiyor.

**Çözüm:** `exit_arc_angle` (derece) parametresi eklendi.
T2'deki tanjant-kiriş açısını tanımlar ve gerçek bir dairesel yay üretir:

```
R = chord_len / (2 × sin(|α|))
arc_sweep = 2α  (pozitif = dışa, negatif = içe)
merkez = chord_orta - sign × R × cos(α) × perp_xz
```

`perp_xz`: XZ düzleminde kirişe dik, daima pozitif X (dışa) yönünde.
0° = düz çizgi. 20° = hafif yay, 45° = belirgin kavis.

**Geri Alma:**
`path_generator.py` ~814'te `else:` bloğunu önceki `exit_bow` Bézier koduna döndür.
`machine_tab.py`'de "Exit Arc Angle" girişini "Exit Bow" ile değiştir.
`settings.json`'da `exit_arc_angle` → `exit_bow: 0.0`.

**Değiştirilen Dosyalar:**
- `path_generator.py` ~814: dairesel yay hesabı
- `ui/tabs/machine_tab.py`: "Exit Arc Angle (°)" girişi
- `settings.json`: `exit_bow` → `exit_arc_angle: 0.0`
- `CODE_NAVIGATION.md` §15: güncellendi

---

## 2026-06-17 — Exit Bow Parametresi (`exit_bow`)

**Sorun:** `exit_curve_tension` exit eğrisini (T2→P3) hiç eğmiyordu.
Neden: `T2 = P2 + tangent_len * d2` ve `P3 = P2 + |P3-P2| * d2` olduğundan,
kontrol noktası `T2 + tension * d2` da aynı ışın üzerindeydi.
T2, ctrl_exit ve P3 üç nokta da eş doğrusal → Bézier her zaman düz çizgi.
Tek fark: `tension` değeri artınca noktalar P3 tarafında yoğunlaşıyordu
(kullanıcı "P3 yakınında nokta ekleniyor" olarak gözlemledi).

**Kök Neden:** `d2 = (P3 - P2) / |P3-P2|` yönünde konumlanan kontrol noktası,
T2'den P3'e giden kirişle paralel → sıfır eğrilik.

**Çözüm:** `exit_bow` (mm) parametresi eklendi.
Kontrol noktası, T2→P3 kirişinin **dik yönünde** kaydırılır:

```
ctrl_exit = 0.5*(T2 + P3) + 2.0 * exit_bow * perp_xz
```

`perp_xz`: XZ düzleminde kirişe dik vektör, daima pozitif X (dışa doğru) yönünde.
`2.0×`: Bézier orta noktası B(0.5) = 0.25T2 + 0.5ctrl + 0.25P3 formülünden,
ctrl'ü kirişten `exit_bow` kadar uzaklaştırmak için 2× çarpanı gerekir.

`exit_curve_tension` parametresi kaldırıldı (settings.json'da hâlâ varsa ignore edilir).

**Geri Alma:**
`path_generator.py` ~satır 814'te `else:` bloğunu şuna döndür:
```python
exit_tension = float((op or {}).get("exit_curve_tension", 0.4))
exit_len     = max(np.linalg.norm(p3_arr - T2), 0.1)
ph_dist      = exit_len * exit_tension
ctrl_exit    = T2 + ph_dist * d2
```
`machine_tab.py`'de "Exit Bow (mm)" frame bloğunu sil.

**Değiştirilen Dosyalar:**
- `path_generator.py` ~satır 814–833: Bézier kontrol noktası hesabı
- `ui/tabs/machine_tab.py` ~satır 488: "Exit Bow (mm)" girişi eklendi (PLC bölümünde)
- `CODE_NAVIGATION.md` §15: parametre tablosu güncellendi

---

## 2026-06-17 — PLC Mod: T2 Split + Exit Tolerance Parametresi

**Sorun:** `linear_approach` paslarında PLC modu exit eğrisini (T2→P3) her zaman tek
düz G1 çizgisine dönüştürüyordu. `exit_curve_tension` değeri yüksek olsa bile
düzelmiyordu. Neden: `_decimate_path_for_plc` T2'yi bilmiyordu; exit eğrisi fileto
ile aynı RDP half'ına düşüyordu. Bu half'ın kirişi `critical_pt → P3` (fileto içinden
P3'e, uzun ve çapraz) olduğundan exit noktalarının sapması küçük görünüyor ve
hepsi siliniyordu — `exit_curve_tension` ne olursa olsun.

**Çözüm:** İki bileşen:

1. **`arc_end_idx` parametresi (`_decimate_path_for_plc`)** — T2 pozisyonunu alarak
   yolu üç bağımsız RDP bölgesine ayırır:
   - Yaklaşım kolu `[ap_start..T1]` → 2 nokta olduğu gibi korunur (önceki fix)
   - Fileto `[T1..T2]` → `tolerance` ile RDP
   - Exit eğrisi `[T2..P3]` → `exit_tolerance` ile RDP, kiriş artık `T2→P3`
   
   `generate_gcode` içinde `last_render_split_idx[i][1]` (T2 konumu) `arc_end_idx`
   olarak iletilir. Spline / geri pas için `None` → mevcut davranış korunur.

2. **`plc_exit_tolerance` parametresi** — exit bölümü için bağımsız RDP toleransı.
   `None` / ayarlanmamışsa `plc_tolerance` değeri kullanılır.
   - Büyük değer (ör. 2.0 mm) → çıkış yolunda çok az nokta (retraksiyon yolu
     için yeterli; fileto hassasiyetini etkilemez)
   - Küçük değer (ör. 0.05 mm) → exit eğrisi şekli korunur

**Değişen dosyalar:**
- `path_generator.py` — `_decimate_path_for_plc`: yeni `arc_end_idx` ve
  `exit_tolerance` parametreleri; üç bölümlü dal eklendi (~1518)
- `path_generator.py` — `generate_gcode`: `_split[1]` ve `plc_exit_tolerance`
  iletimi (~1098)
- `ui/tabs/machine_tab.py` — PLC bölümüne "Exit Tolerance" giriş alanı eklendi

**Geri almak için:** `_decimate_path_for_plc` üç bölümlü dalı sil, `generate_gcode`
çağrısından `arc_end_idx` ve `exit_tolerance` kaldır, `machine_tab.py` exit tol
widgetını kaldır. Önceki iki bölümlü `approach_end_idx` davranışı korunur.

---

## 2026-06-17 — PLC Mod: Geri Pas Eğri Noktaları İleri Pasla Eşitlendi

**Sorun:** `linear_approach` + `plc_mode=True` kombinasyonunda geri pas, eğri
bölgesinde (P2 fileto + çıkış eğrisi) ileri pasa göre **daha fazla nokta**
üretiyordu. Nedeni `_decimate_path_for_plc`'nin RDP algoritmasının iki pas için
farklı referans kirişleri kullanmasıydı:

- **İleri pas half1 kirişi:** `ap_start (X büyük) → P2 (X küçük)` — düz yaklaşım
  kolunu da içerdiğinden çok uzun ve çapraz bir kiriş. RDP bu uzun kirişe göre
  ölçtüğünden fileto yayının sapmaları küçük görünüyor → fileto noktaları
  agresif siliniyor.
- **Geri pas half2 kirişi:** `P2 → T1` — sadece fileto bölümü; kiriş kısa ve
  fileto ölçeğinde. RDP daha fazla nokta koruyor.

Sonuç: aynı fiziksel fileto eğrisi ileri pas G-kod'unda az, geri pas G-kod'unda
fazla noktayla temsil ediliyordu — PLC programında tutarsız hız profili.

**Kök neden:** `_decimate_path_for_plc`, `last_render_split_idx`'ten habersizdi;
düz yaklaşım kolu (`ap_start → T1`) ile oluşturma eğrisini (`T1 → P3`) aynı
RDP çağrısında birleştiriyordu.

**Çözüm (`path_generator.py`):**

1. `_decimate_path_for_plc` yeni opsiyonel parametre aldı:
   `approach_end_idx=None` (satır ~1518).  
   Verildiğinde yaklaşım kolunu `[ap_start, T1]` (2 nokta) olduğu gibi korur,
   RDP'yi yalnızca `[T1..P3]` oluşturma eğrisine uygular.

2. `generate_gcode` PLC listesi artık her yol için `last_render_split_idx`
   tablosuna bakıp `approach_end_idx` değerini iletiyor (satır ~1098–1107).  
   Spline paslar ve geri paslar için tablo girişi yok → `None` → mevcut
   davranış korunuyor.

**Beklenen etki:**
- İleri pas PLC noktaları: fileto bölgesi artık `ap_start→P2` kirişi yerine
  `T1→P2` kirişine göre RDP uyguluyor → geri pasla aynı sayıda eğri noktası.
- Spline / geri pas / sweeping pas: parametre `None` → birebir eski davranış.
- Geriye uyumlu: `approach_end_idx` varsayılan `None`, mevcut testler etkilenmez.

**Geri almak için:** `generate_gcode`'daki liste-kavramayı eski haline getir
(`self._decimate_path_for_plc(p, plc_tolerance, center_x)`), `_decimate_path_for_plc`
imzasını eski haline getir ve `approach_end_idx` guard bloğunu sil.

---

## 2026-06-16 — Yaklaşım Kolu Yüzeye Paralel (`approach_follow_surface`)

**Sorun:** `linear_approach`'ta P1→P2 yaklaşım kolu sabit X'te (dik, Z eksenine paralel)
kuruluyordu — sadece P2 yüzeye göre yerleşiyor, kol açılı yüzeye paralel olmuyordu. Eğimli
duvarda kol boyunca clearance değişiyor; aşağı genişleyen koni gibi durumlarda kolun ALT ucu
bağlayıcı olup tüm pası dışarı itiyor, P2'yi fazla dışarı bırakıyordu (forming temasını
kaçırıyor).

**Çözüm:** yeni per-op `approach_follow_surface` (default KAPALI → mevcut davranış birebir
korunur). Açıkken `_create_and_store_pass` linear yaklaşım kolunu P2'deki yüzey TEĞETİ
boyunca kurar:
```python
_anx,_anz = mandrel_mgr.get_normal_at_z(p2.Z())
_appr = [ _anz, 0, -_anx ]   # normale dik = yüzey teğeti; alt Z'ye yönlendirilir
ap_start = p2_arr + p1_z_off * _appr
d1 = _appr                   # fileto da eğik kola teğet kalır
```
Dik yüzeyde `_appr → [0,0,-1]` olduğundan eski davranışa indirgenir.

**Doğrulandı (aşağı genişleyen koni, r=60−0.45·z):**
- OFF, parametre yokken ile BİREBİR aynı (geriye uyumlu).
- OFF: kol clearance 0.5→14.0 (spread 13.5mm), P2 = 14.0 (fazla itilmiş).
- ON: kol clearance 0.5→0.5 (spread 0.000), P2 = 0.5 (tam hedef, fazla itme yok).

**UI (`program_tab.py`):** Path Shape bölümünde Conformal Clr'in altına `Approach ∥ Surf`
checkbox'ı. Yalnızca linear_approach / linear_full'da anlamlı.

**Geri almak için:** `approach_follow_surface` dalını sil (`_appr` hep `[0,0,-1]`, `d1` hep
`[0,0,-1]`), UI checkbox'ını kaldır.

---

## 2026-06-16 — İleri Pas: Çıkış Kuyruğunu M'den Sonra Döndürme [TODO #13]

İlk tasarım (M'de G1 birleşen iki Bézier, kilitli T2→M) kullanıcı için fazla karmaşıktı.
Asıl ihtiyaca indirgendi: **çıkış eğrisi üzerinde bir M noktası seç, M'den sonrasını M
etrafında birkaç derece döndür.**

**`path_generator.py` (`linear_approach` çıkış bloğu):** çıkış yine tek quadratic T2→P3;
ardından `exit_mid_rotation` (derece) ≠ 0 ise:
- M = çıkış üzerinde `exit_mid_t` oranındaki nokta (default 0.5, 0.05–0.95 sınırlı).
- M'den sonraki tüm noktalar M etrafında `exit_mid_rotation` derece döndürülür (Y ekseni,
  XZ düzlemi, `_apply_rotation`). T2→M değişmez; P3 kuyrukla döner.
- `exit_mid_rotation = 0`/yok → identity (param yokken ile birebir aynı; geriye uyumlu).

**UI (`program_tab.py`):** iki alan — `Exit Mid Rot (deg)` ve `Exit Mid t`. (Eski
`exit_mid_enabled` / `exit_mid_x/z` / `exit_curve_tension_2` kaldırıldı.)

**Doğrulandı:** `rot=20°` kuyruğu döndürür (P3 ~6mm kayar, nokta sayısı sabit = rijit
rotasyon); clearance düzeltmesi yine uygulanıyor (rot −30° mandrel'e doğru → en kötü
clearance 0.500); geri pas otomatik takip eder.

**Geri almak için:** `exit_mid_rotation` rotasyon bloğunu sil (çıkış yine tek Bézier kalır),
UI'daki iki alanı kaldır.

---

## 2026-06-16 — Geri Pas: Retract Yok + Paso Seçimi

### 1. İleri→Geri pas arası retract kaldırıldı (`path_generator.py`)

İleri pas P3'te bitiyor, (mirror) geri pas aynı P3'ten başlıyor — aralarındaki retract +
yeniden yaklaşım gereksizdi.

- **`calculate_paths` (sequence/sim + rapids):** ileri cut sonrası `current_pt = end_pt`;
  geri pas varsa retract YOK, doğrudan geri cut'a akar. Sadece `bp_arc` bombesi/clearance
  kayması geri pas başlangıcını P3'ten uzaklaştırmışsa (`norm > 1e-3`) kısa güvenli köprü
  eklenir. Geri pas yoksa eskisi gibi retract.
- **`generate_gcode`:** `_back_follows = (global_path_idx + 1) in _bp_meta` ise ileri pas
  retract'ı atlanır; geri pas G0 yaklaşımı da, başlangıç ileri pas sonuyla çakışıyorsa
  (`norm > 1e-3` değilse) atlanır → araya hiç G0 girmeden `G1 F{back_feed}` ile devam.
- **Doğrulandı:** count=3 + geri pas → ileri/geri arası 0 retract; yalnızca her geri pas
  sonunda retract.

**Geri almak için:** ileri cut sonrası koşulsuz retract'ı geri koy, `_back_follows`
guard'ını ve geri pas G0 atlamasını kaldır.

### 2. Geri paslar Paso navigatöründe seçilebilir (`ui/tabs/program_tab.py`)

Önceden "Paso X/N" navigatörü `within * stride` ile yalnızca İLERİ pasları geziyordu;
geri paslar atlanıyordu. Artık `_within_op_idx` doğrudan toolpath-girdi offset'i:
`active_editing_pass_idx = op_start + _within_op_idx`. Navigatör `count * stride` girdiyi
gezer (ör. 5 pas + geri = 10 girdi: F1,B1,F2,B2,…). Etiket ileri/geri ayrımını gösterir
(`▶ İleri pas` / `◀ Geri pas`). Seçilen girdi 3D sahnede magenta vurgulanır (highlight
zaten `i == active_editing_pass_idx` toolpath indeks eşleşmesi). Navigatör artık
`n_entries > 1` ise gösterilir (count=1 + geri pas durumunda da geri pas seçilebilir).

**Geri almak için:** `active_editing_pass_idx = op_start + _within_op_idx * stride` ve
navigatörü `count` mantıksal pas ile sınırlayan eski sürüme dön.

### 3. Per-pas override indeks uzayı uzlaştırıldı (`main.py`)

`gui_pass_overrides` (per-pas slider override'ı, yalnızca `apply_to_specific_pass_only`
modunda) `active_editing_pass_idx` (toolpath indeks) ile anahtarlanırken `calculate_paths`
override'ları `global_pass_idx` (ileri-pas sayacı) ile okuyordu. Geri pas içeren op'larda
bu iki indeks uzayı örtüşmüyor, override'lar yanlış pasa uygulanıyor/uygulanmıyordu.

- **Yeni `SpinningApp._active_fwd_pass_idx()`:** toolpath indeksini → ileri-pas indeksine
  çevirir (geri pas girdisi ebeveyn ileri pasına eşlenir). `calculate_paths` düzenini
  birebir taklit eder (op başına stride, cutting/bending = 1 pas).
- `on_param_change` override'ı artık bu çevrilmiş indeksle anahtarlıyor.
- Doğrulandı: roughing(3)+geri, cutting, roughing(2) karışık düzeninde toolpath→fwd
  eşleme `[0,0,1,1,2,2,3,4,5]` (beklenenle birebir).

Sonuç: bir geri pas seçiliyken slider override'ı düzenlenirse, aynalandığı ileri pasa
uygulanır. (Property editor zaten doğrudan op paramlarına yazıyor; bu yol etkilenmez.)

**Geri almak için:** `on_param_change`'de `_active_fwd_pass_idx()` çağrısını
`active_editing_pass_idx` ile değiştir, helper'ı sil.

---

## 2026-06-16 — Back Pass Clearance: Yapısal Düzeltme (Çarpışma Bugfix)

**Semptom:** `linear_approach` modunda, geri paslar 5-6. pastan sonra clearance
kuralına uymuyor, mandrel tepesine yakın "kritik çizgiyi" geçip mandrele giriyordu.
İleri paslar güvenliydi.

**Kök neden (headless diagnostic ile kanıtlandı):** Geri pasın tek güvenlik ağı
`_clamp_radial_clearance` idi ve mandrel Z aralığı (`[min_z, top_z]`) dışındaki
**her noktayı atlıyordu** (`if sim_z > m_top_z: continue`). Geri pas yayı rutin olarak
`top_z`'nin üstüne taşıyor (P3 = contact_z + p3_z_offset; yüksek paslarda contact_z
zaten tepeye yakın). İçeri çeken `back_pass_arc_x` veya flaring/dışbükey profilde, bu
düzeltilmeyen üst noktalar mandrel içine giriyor; son düzeltilen nokta (z<top_z) ile
düzeltilmeyen üst nokta arasındaki düz G1 segmenti kenarın hemen altında yüzeyi kesiyordu.
Pas indeksi büyüdükçe yayın daha büyük kısmı kör noktaya düştüğü için "5-6. pastan sonra"
ortaya çıkıyordu.

**Düzeltme (`path_generator.py`):**
- `_clamp_radial_clearance` → **`_correct_clearance_uniform`** ile değiştirildi.
  İleri pasın kullandığı **uniform-radial-shift** prensibini tüm geri pas polyline'ına
  uygular: en kötü clearance'ı bulup bütün yolu rijit olarak dışarı öteler (bp_arc
  şekli korunur, sadece radyal konum düzeltilir — ileri pasın spline'ı dışarı kaydırması
  gibi). İki kör nokta kapatıldı:
  1. **Z-aralığı kör noktası yok:** radius lookup için Z `[min_z, top_z]`'ye clamp'lenir
     (atlanmaz) — kenarın hemen ötesi kenar yarıçapı gibi değerlendirilir, asla içine
     girilmez.
  2. **Segment-duyarlı:** clearance sadece köşe noktalarında değil, segment boyunca
     örneklenir — düz G1 kirişi dışbükey yüzeyi fark edilmeden kesemez.
  - Sadece dışarı (deficit > 0) düzeltir; güvenli yol asla içeri çekilmez → kasıtlı
    dışa bow korunur. Geri pas bloğunda (`if _fwd_splits is not None`) çağrılır;
    swap durumunda da düzeltme swap'tan önce uygulandığı için swapped-forward güvenli.

**Doğrulama:** Tüm geometri (dome/flare/cone/ogive/neck) × `back_pass_arc_x` 0…−25
kombinasyonlarında en kötü geri pas clearance = **0.499mm** (hedef 0.5; önceden flare/−15
→ **−1.545mm**). `bp_arc=0` iken geri pas hâlâ ileri pasın bire bir tersi (0.0mm fark).

**Geri almak için:** `_correct_clearance_uniform` çağrısını eski `_clamp_radial_clearance`
mantığıyla değiştir (Z-aralığı atlamalı per-point clamp). Not: bu kör noktayı geri getirir.

### Ek: Geri Pastan Düz Yaklaşım Kolu Çıkarıldı (`linear_approach`)

**İstek/Sorun:** Geri pasın sonunda, mandrel eksenine **paralel düz yaklaşım kolu**
(forward'ın P1→P2 yaklaşım kolu, ters çevrilmiş olarak P2→ap_start) yer alıyordu.
Bu kol istenmiyordu: (a) ironing/geri stroke yaklaşım kolunu geri izlememeli; (b) konik
(yukarı daralan) mandrelde kolun ALT ucu (daha büyük yarıçap bölgesi) bağlayıcı clearance
kısıtı olup tüm pası dışarı kaydırıyor, temas noktasını parçadan uzaklaştırıyordu
(ör. forward idx8 temas X=80.8, geometrik gereken ≈67 → ~13mm fazla).

**Düzeltme + p2_radius takibi (`calculate_paths`, geri pas bloğu):**
Geri pas artık ileri pasın **forming kısmını birebir tersine** kullanıyor
(`new_path[_line_end:]` = T1 → P2 fileto → çıkış → P3), yaklaşım kolu hariç:
```python
_line_end, _ = _fwd_splits
forming_part = np.array(new_path[_line_end:], dtype=float)  # P2 fileto + çıkış dahil
_bp_path = forming_part[::-1].copy()
# bp_arc_x/z: uçlarda (P3, T1) sıfır, ortada maksimum parabolik bombe
if (abs(bp_arc_x) > 1e-9 or abs(bp_arc_z) > 1e-9) and len(_bp_path) >= 3:
    _w = 4*_tt*(1-_tt);  _bp_path += np.outer(_w, [bp_arc_x, 0, bp_arc_z])
_bp_path = self._correct_clearance_uniform(_bp_path, ...)
```
- **p2_radius takibi:** Eski kod T1→P3 arası TEK bir quadratic Bézier yeniden kuruyordu,
  P2 filetosunu (p2_radius) yok sayıyordu. Artık forward forming noktaları aynen
  kullanıldığı için geri pas filetoyu ve çıkış eğrisini birebir izliyor.
  `bp_arc=0` → ileri forming'in tam aynası (doğrulandı: `max|bp − rev(fwd)| = 0.0000`;
  p2_radius=8'de fileto noktası dahil 15 vs 14 nokta).
- **bp_arc_x/z artık** kontrol-noktası kaydırması değil, eğriye parabolik bombe ekler.
- Yaklaşım kolu (`new_path[:_line_end]`) hâlâ hariç; clearance garantisi
  `_correct_clearance_uniform` ile aynı.

**Geri almak için:** `forming_part`/parabolik-bombe bloğunu, eski T1→P3 Bézier
yeniden-kurma koduyla değiştir (filetoyu tekrar yok sayar).

### Not: Ironing (Yüzey-Konformal) Geri Pas Modu — KALDIRILDI

Kısa süre prototiplenen `back_pass_mode = "ironing"` (yüzey-konformal dönüş stroku)
**kaldırıldı**: gerçek mandrelde mandrel'e girip çıkan "çöp" paslar üretiyordu (muhtemelen
ray-trace profilindeki normal gürültüsü + `[contact_z → P3.z]` span tanımı `pass_angle`'a
bağlı). `_build_ironing_back_pass`, `back_pass_mode`/`back_pass_allowance` paramları ve
UI (Mode combobox + Back Allowance) geri alındı. Fikir TODO #12'de saklı — ileride
düzeltilebilir (span'i `pass_angle`'dan bağımsız tanımla, profil normalini düzleştir).

Detay: **TODO #12** (ironing, ertelendi) + **TODO #13** (ileri pas P2→P3 mid-anchor).

**Geri almak için:** `back_pass_mode` dalını kaldır, `mirror` bloğunu eski girintisine al,
`_build_ironing_back_pass` metodunu sil.

---

## 2026-06-16 — Exit Curve Tension + Back Pass Unification

### 1. `exit_curve_tension` Parametresi (`path_generator.py`, `program_tab.py`)

**Yeni per-op parametre:** `exit_curve_tension` (float, default 0.4).

`linear_approach` modunda P2→P3 çıkış Bézier'inin kontrol noktası yüksekliğini P2→P3 mesafesinin oranı olarak belirler.

**Eski (hardcode):**
```python
ph_dist = max(corner_blend, p2p3_len * 0.4)
```

**Yeni:**
```python
exit_tension = float((op or {}).get("exit_curve_tension", 0.4))
ph_dist = max(corner_blend, p2p3_len * exit_tension)
```

- `0.1` → P3'e neredeyse düz çizgi
- `0.4` → eski davranış (varsayılan, geriye uyumlu)
- `1.0+` → çok kıvrımlı çıkış

**UI:** "Exit Tension" giriş alanı, Corner Blend'in hemen altına eklendi.

---

### 2. Geri Pas Bézier Tabanı Unifikasyonu (`path_generator.py:321–336`)

**Eski:** Geri pas kontrol noktası `midpoint(P3, P2) + [bp_arc_x, bp_arc_z]` idi.
`bp_arc_x=0, bp_arc_z=0` → P3→P2 düz çizgi (ileri çıkış eğrisiyle hiç ilgisi yoktu).

**Yeni:** Geri pas kontrol noktası tabanı, ileri çıkış eğrisinin kontrol noktasıyla aynı:
`ctrl_base = [p2.X, 0, p2.Z + exit_tension * p2p3_len]`
`ctrl = ctrl_base + [bp_arc_x, 0, bp_arc_z]`

`bp_arc_x=0, bp_arc_z=0` iken: geri pas, ileri çıkış eğrisinin tam tersini izler (aynı XZ yolu, ters yön).
`bp_arc_x/z ≠ 0` → asimetrik ayar için ileri tabanından offset.

**Geri almak için:** `ctrl_base_bp` satırını `mid = (p3_arr_bp + p2_arr_bp) / 2.0` ile değiştir,
`ctrl = mid + [bp_arc_x, 0, bp_arc_z]` yap. `bp_exit_ten` ve `p2p3_len_bp` satırlarını sil.

---

## 2026-06-16 — Pass Angle, Corner Blend, Rendering Smooth Fix

### 1. Pass Angle + Progressive Angle (`path_generator.py`, `program_tab.py`)

**Yeni per-op parametreler:** `pass_angle` (derece, float), `progressive_angle_enabled` (bool).

`pass_angle`: P2'deki açıyı tanımlar — P2→P1 vektörü ile P2→P3 vektörü arasındaki açı.
- 180° = düz geçiş (anti-parallel)
- Küçük açı = sivri dönüş
- **Option B:** P3 kol uzunluğu L3 = |P2→P3| sabit tutulur, sadece yön değişir.

`progressive_angle_enabled`: Aktifken birinci pas `pass_angle` kullanır, son pas 180°'ye lineer interpolasyon.

**Matematik (`path_generator.py` ~satır 227, `calculate_paths` loop içinde):**
```python
p3_z = abs(p3_z)  # normalizasyon — her zaman pozitif convention

_pa_deg = op.get("pass_angle", None)
if _pa_deg is not None:
    _eff_angle = float(_pa_deg)
    if op.get("progressive_angle_enabled", False) and count > 1:
        _eff_angle += i * (180.0 - _eff_angle) / (count - 1)
    _L3 = math.sqrt(p3_x**2 + abs(p3_z)**2)
    if _L3 > 0.001:
        _shape = op.get("pass_shape", "spline")
        if _shape in ("linear_approach", "linear_full"):
            _theta_A = -math.pi / 2   # sabit -90°
        else:
            _px, _pz = abs(p1_x), abs(p1_z)
            _theta_A = math.atan2(-_pz, _px) if _px > 0.001 else -math.pi / 2
        _theta_B = _theta_A + math.radians(_eff_angle)
        p3_x = _L3 * math.cos(_theta_B)
        p3_z = _L3 * math.sin(_theta_B)
```

**UI (`program_tab.py`):** "Path Shape" bölümüne `Pass Angle (deg)` entry + `Progressive` checkbox eklendi.

---

### 2. abs() Corruption Bugfix (`path_generator.py`)

**Semptom:** Pass angle ne kadar küçük veya negatif girilirse girilsin, P3 hep aynı yönde kalıyordu.

**Kök neden:** `_create_and_store_pass()` içinde `p3_z_offset` ve `p3_x_offset`'e `abs()` uygulanıyordu. Bu, pass_angle bloğunda hesaplanan işaretli değerleri imha ediyordu.

**Düzeltme:**
```python
# ÖNCE:
calc_p3_z = p2.Z() + abs(p3_z_offset)
p3 = gp_Pnt(p2.X() + abs(p3_x_offset), 0, calc_p3_z)

# SONRA:
calc_p3_z = p2.Z() + p3_z_offset
p3 = gp_Pnt(p2.X() + p3_x_offset, 0, calc_p3_z)
```

`calculate_paths` loop başında `p3_z = abs(p3_z)` normalizasyonu eklenerek pozitif convention garanti edildi; pass_angle bloğu ise signed değerleri gerektiği gibi üretir.

---

### 3. Corner Blend — P2 Köşesini Yumuşatma (`path_generator.py`, `program_tab.py`)

**Yeni per-op parametre:** `corner_blend` (mm, default 0).

`linear_approach` modunda yaklaşım kolu (düz Z) ile çıkış Bézier'i P2'de keskin bir köşe oluşturur. `corner_blend > 0.01` olduğunda P2 etrafına quadratic Bézier fileto eklenir.

**İleri pas (`_create_and_store_pass`, ~satır 615–660):**
```python
p_blend    = np.array([p2.X(), 0.0, p2.Z() - corner_blend])  # yaklaşım kolu üzerinde
# exit_portion: P2→P3 Bézier (ph_dist = max(corner_blend, p2p3_len * 0.4))
# p_exit: exit_portion üzerinde P2'den corner_blend uzaklığındaki nokta
fillet = quadratic_bezier(p_blend, p2_arr, p_exit, n=...)  # P2 kontrol noktası
```

**Geri pas** da benzer şekilde P2 etrafında aynı fillet'ı alır.

**UI (`program_tab.py`):** Shape mode combo'dan sonra `Corner Blend (mm)` entry eklendi. Tooltip: `linear_approach` modunda geçerli, 5–15mm tipik.

---

### 4. Forward Pass Exit Curve — Rendering Fix (`main.py`)

**Semptom:** P2→P3 arasındaki çıkış eğrisi render'da düz çizgi parçalarından oluşan poligon gibi görünüyordu. Back pass Bézier ise mükemmel düzgün görünüyordu.

**Kök neden (iki katmanlı sorun):**

**(a) `ph_dist = 1.0mm` hardcode:** Quadratic Bézier'deki kontrol noktası P2'ye çok yakın → `t`-uniform örnekleme P2 yakınında ~24× daha sıkı kümeleniyor → `gcode_res=2mm` downsampling bu kümenin neredeyse tamamını atıyor → P3 yakınında sadece birkaç nokta kalıyor.

Düzeltme: `ph_dist = max(corner_blend, p2p3_len * 0.4)` — P2→P3 mesafesinin %40'ı.

**(b) `pv.lines_from_points` düz segment render:** Stored path `gcode_res=2mm` ile örneklenmiş ~14 nokta içeriyor. `lines_from_points` bunları düz segmentlerle birleştiriyor → poligon görünümü.

Düzeltme: `main.py:447` — `pv.Spline` kullanarak görsel interpolasyon, ayrıca keskin köşede (P2) salınım sorununu önlemek için sharp corner detection ile path'i split edip her parçayı ayrı Spline/line olarak render et, sonra merge et.

**Final rendering kodu (`main.py:445–480`):**
```python
p_arr = np.array(p, dtype=float)
# Keskin köşe tespiti (P2 junction, dot < 0 → açı > 90°)
dirs = np.diff(p_arr, axis=0); dirs_n = dirs / norm(dirs)
dots = einsum(dirs_n[:-1], dirs_n[1:])
split_idx = argmin(dots) + 1 if dots.min() < 0.0 else None

def _seg_poly(pts):
    return lines_from_points(pts) if len(pts) <= 2 else pv.Spline(pts, n_points=max(50, min(200, len(pts)*10)))

poly = _seg_poly(p_arr[:split_idx+1]).merge(_seg_poly(p_arr[split_idx:])) if split_idx else _seg_poly(p_arr)
```

**G-code etkilenmedi:** Bu sadece görsel render değişikliği. Stored toolpath ve G-code üretimi aynı.

---

## 2026-06-14 — Back Pass Bézier Ark + Nokta Sayısı Düzeltmesi + P2 Z Extend

### 1. UI: P3 X Konumu Değiştirildi (`program_tab.py`)
Roughing Path Shape bölümündeki sıra: P1 X → P1 Z → **P3 X** → P3 Z → Step → Rotation.
Önceden P3 X en alttaydı; P1 Z ile birlikte düşünülmesi gerektiği için altına taşındı.

---

### 2. Back Pass Bézier Ark Özelleştirmesi (`path_generator.py`, `program_tab.py`)

**Arka plan:** Back pass başlangıçta `new_path[::-1]` (tam ters) olarak uygulandı. Sonra `linear_approach` için P3→P2 geçişi özelleştirilebilir hale getirildi.

**Son uygulama:** `linear_approach` modunda back pass, P3 ve P2 noktaları **ileri pasla aynı** tutularak quadratic Bézier eğrisi olarak üretiliyor.

```python
# path_generator.py — back pass bloğu
mid  = (p3_arr_bp + p2_arr_bp) / 2.0
ctrl = mid + np.array([bp_arc_x, 0.0, bp_arc_z])
t    = np.linspace(0, 1, num_exit_bp)
entry_arc_rev = (1-t)²·P3 + 2t(1-t)·ctrl + t²·P2   # P3→P2 yönü
```

- `back_pass_arc_x = 0, back_pass_arc_z = 0` → P3→P2 düz çizgi
- `back_pass_arc_x > 0` → ark mandrel'den uzaklaşır
- `back_pass_arc_z` → arkın Z'deki ağırlık merkezini kaydırır
- `spline` / `linear_full` modlarında: düz `new_path[::-1]` kullanılmaya devam eder

**Geri almak için:** back pass `if bp_pass_shape == "linear_approach":` bloğunu kaldır, `bp_path = np.array(new_path)[::-1]` bırak.

---

### 3. Nokta Sayısı Düzeltmesi (`path_generator.py`)

**Sorun:** Back pass çok fazla nokta içeriyordu; ileri pasın yaklaşım kolu da gereksiz yere çok noktalıydı.

**Kök neden:** `_create_and_store_pass` içinde `gcode_resolution` downsampling uygulanıyordu ama back pass doğrudan `check_res` yoğunluğunda saklanıyordu (4× fazla nokta).

**Değişiklikler:**

**(a) İleri pas yaklaşım kolu — `_create_and_store_pass` (linear_approach)**
```python
# Collision loop öncesinde:
_ap_split = None
# linear_approach branch içinde:
_ap_split = n_ap - 1   # exit portion başlangıç indeksi

# Collision loop sonrası, gcode_resolution öncesinde:
if _ap_split is not None and _ap_split > 1 and len(final_points) > _ap_split + 1:
    final_points = np.vstack([
        final_points[[0, _ap_split]],   # yaklaşım: sadece başlangıç + P2
        final_points[_ap_split + 1:]    # exit spline tam çözünürlükte
    ])
```

**(b) Back pass Bézier ark — `calculate_paths`**
```python
gcode_res_bp = float(params.get("gcode_resolution", 2.0))
# ... distance-based downsampling ile entry_arc_rev nokta sayısı azaltılıyor ...
approach_rev = np.array([p2_arr_bp, ap_start_bp])  # 2 nokta, düz çizgi
```

---

### 4. P2 Z Extend — Roughing Boşluk Doldurma (`path_generator.py`, `program_tab.py`)

**Sorun:** `count` az seçilirse paslar arasında Z yönünde kapsanmayan bölgeler oluşuyordu.

**Çözüm:** `p2_z_extend` parametresi — yaklaşım kolunun başlangıcı sabit kalır, sonu uzar.

```python
# calculate_paths — roughing loop içinde
p2_z_extend  = float(op.get("p2_z_extend", 0.0)) if not is_finish else 0.0
contact_z    = target_z + p2_z_extend          # P2 bu Z'de
effective_p1_z = p1_z + p2_z_extend            # yaklaşım kolu uzadı

# _create_and_store_pass çağrısı:
self._create_and_store_pass(p1_x, effective_p1_z, ...)
# Sonuç: ap_start = contact_z − effective_p1_z = target_z − p1_z  (değişmedi)
#         P2      = contact_z = target_z + p2_z_extend             (uzadı)
```

**Boşluk doldurma formülü:** `p2_z_extend = spacing − p1_z`
`spacing = (Zone End − Zone Start) / (Pass Count − 1)`

**Geri almak için:** `p2_z_extend = 0` bırak veya parametreyi sil.

---

## 2026-05-03 — İlk Paso Düz Çizgi Görünümü Bugfix (Fix 4 — P2 Radyal Yerleşim)

**Semptom:** İlk paso (target_z=start_z, mandrel tabanı) normal bir yay yerine
mandrel yüzeyine paralel düz bir çizgi gibi görünüyordu.

**Kök neden:** Rotasyon geometrik kısıtı eksikti. Adım adım:

1. Mandrel tabanında (z≈0) köşegen profil → yüzey normali nz ≈ -0.707
2. `surface_angle = atan2(-0.707, 0.707) = -45°`
3. `raw_rot = -(-45°) + 30° = 75°` → Fix2 tarafından **45°**'e kırpıldı
4. Y ekseni etrafında 45° rotasyon sonrası P3 konumu:
   - P3_relatif = (40, 0, 20) → `z' = -40*sin(45°) + 20*cos(45°) = -14.1mm`
   - **P3, P2'nin 14mm ALTINA indi!**
5. Hem P1 hem P3, P2'nin altında → spline P2'de tepe yapıyor → zirvenin
   küçük görünür kısmı (~5mm) neredeyse düz çizgi gibi görünüyor

**Geometrik kısıt:** Y ekseni rotasyonu θ sonrası:
`P3.z_rel = -p1_x·sin(θ) + p3_z·cos(θ) > 0` için: `θ < atan2(p3_z, p1_x)`

Varsayılan değerlerde: `atan2(20, 40) = 26.6°`. 45° kırpma çok gevşekti.

**Değişiklik:** `path_generator.py:386–400` (yaklaşık)

```python
# ÖNCE (Fix2):
raw_rot = -surface_angle + base_rot
final_rot = max(-45.0, min(45.0, raw_rot))

# SONRA (Fix4):
raw_rot = -surface_angle + base_rot
raw_rot = max(-45.0, min(45.0, raw_rot))          # Clamp 1: dejenere normal önleme
_px = abs(p1_x_offset); _p3z = abs(p3_z_offset); _p1z = abs(p1_z_offset)
if _px > 0.001 and _p3z > 0.001:
    geo_max_rot = math.degrees(math.atan2(_p3z, _px)) * 0.9  # P3 > P2 in Z
    raw_rot = min(raw_rot, geo_max_rot)
if _px > 0.001 and _p1z > 0.001:
    geo_max_neg_rot = math.degrees(math.atan2(_p1z, _px)) * 0.9  # P1 < P2 in Z
    raw_rot = max(raw_rot, -geo_max_neg_rot)
final_rot = raw_rot
```

**Etki:** Rotasyon artık P3'ün P2'nin üzerinde kalmasını garanti ediyor.
`p1_x=40, p3_z=20` → max_pos_rot = 23.9°. Bu açıda P3, P2'nin 2.1mm üzerinde kalır.

**Geri almak için (rotation clamp):** `raw_rot = max(-45.0, min(45.0, raw_rot))` satırını koru,
sonraki iki `if` bloğunu sil ve `final_rot = raw_rot` yap.

---

## 2026-05-03 — İlk Paso Düz Çizgi Görünümü Bugfix (Fix 5 — P2 Radyal Yerleşim)

**Semptom:** İlk roughing paso (target_z=0, mandrel tabanı) mandrel yüzeyine paralel
düz çizgi gibi görünüyordu; diğer pasolar normal yay şeklindeydi.

**Kök neden (log'dan tespit edildi):**
```
'Roughing 1' | P2=(x=142.2, z=122.2) | target_z=0  ← P2 122mm yukarıda!
'Roughing 2' | P2=(x=235.5, z=44.4)  | target_z=44.4 ← normal
```

Mandrel tabanı (z=0) düz yüzey → nz≈0.998. Eski P2 hesabı:
- `p2_x = r_contact + nx*122.5 = 134.5 + 0.063*122.5 = 142.2mm` (sadece 7.7mm radiyal offset!)
- `p2_z = 0 + 0.998*122.5 = 122.2mm` (temas noktasından 122mm yukarıda!)

P2, z=122mm'deki konik bölgede ve radiyal clearance'ı yetersiz (7.7 << 103mm).
`normal_aligned_shift` her spline noktasını mandrel yüzeyine hizaladı → paralel çizgi.

Pas 2–10 için nz≈0 → mevcut formül zaten `P2.Z = target_z` veriyordu. Sadece pas 1 etkileniyordu.

**Değişiklik:** `path_generator.py:192–196`

```python
# ÖNCE:
p2_x = center_x + r_contact + (nx * total_off)
p2_z = target_z + (nz * total_off)

# SONRA:
p2_x = center_x + r_contact + total_off   # her zaman tam radiyal offset
p2_z = target_z                            # temas noktasının Z'si
```

**Neden bu çalışıyor:** Auto_align rotasyonu yaklaşım açısını zaten yüzey normaline
hizalıyor. P2'nin normal yönünde ötelenmesi gereksiz. Düz yüzeylerde (nz≈1) bu öteleme
P2'yi yanlış Z'ye fırlatıyordu.

**Etki:** Pas 2–10 değişmez (nz≈0 için `p2_z = target_z` zaten aynıydı).
Sadece düz/dik yüzey bölgeleri düzelir.

**Geri almak için:** `p2_x = center_x + r_contact + (nx * total_off)` ve
`p2_z = target_z + (nz * total_off)` satırlarını geri yaz.

---

---

---

## 2026-05-03 — Spline Paso Bozulma Bugfix

**Semptom:** Bazı paso ayarlarında (özellikle ilk ve son paso) spline tamamen absürt şekil alıyordu.
Normal sapmalar değil, devasa bozulmalar.

**Kök neden:** Üç ayrı sorunun zincirleme etkisi. Mandrel tepesi/tabanına yakın `target_z`'de tetikleniyor.

---

### Fix 1 — `mandrel_analyzer.py:203–204`

**Sorun:** `get_normal_at_z()` içinde `get_radius_fast(z + delta)` çağrısı mandrel sınırını aşıyor.
Konik/küresel uçlarda profil azaldığı için ekstrapolasyon negatif radius döndürüyordu.
`get_radius_fast()` zaten `max(0.0, ...)` clamp'i yoktu bu fonksiyonda.
Sonuç: `nz` değeri ~0.99 (neredeyse tam dikey) çıkıyordu → auto_align ile ~82° rotation → spline bozulması.

**Değişiklik:**
```python
# ÖNCE:
r1 = self.get_radius_fast(z_level - delta)
r2 = self.get_radius_fast(z_level + delta)

# SONRA:
r1 = max(0.0, self.get_radius_fast(z_level - delta))
r2 = max(0.0, self.get_radius_fast(z_level + delta))
```

**Etki:** Normal hesabı için negatif ekstrapolasyon değerleri artık 0.0'a sınırlandırılıyor.
Mandrel uçlarında normal vektörü artık makul açıda kalıyor.

---

### Fix 2 — `path_generator.py:386–390`

**Sorun:** `auto_align` etkinken `surface_angle` mandrel ucunda ~80–90° çıkıyordu.
Bu açı P1/P3'ü (P2'den 50–70mm uzakta) büyük rotasyonla tamamen farklı konumlara fırlatıyordu.
P3 mandrel içine giriyordu → clearance düzeltme döngüsü 20 iterasyona ıraksıyordu → bozuk spline yazılıyordu.

**Değişiklik:**
```python
# ÖNCE:
final_rot = -surface_angle + base_rot

# SONRA:
raw_rot = -surface_angle + base_rot
final_rot = max(-45.0, min(45.0, raw_rot))
```

**Etki:** Auto-align rotasyonu ±45° ile sınırlandırıldı. Tipik mandrel yüzey açıları 0–30° arasında,
45° sınırı dik koniklere bile yeterli. Mandrel ucundaki dejenere normaller artık spline'ı bozmuyor.

**Not:** 45° sınırı kullanıcı davranışını değiştirirse `params["auto_align_max_deg"]` gibi bir
parametre eklenebilir. Şimdilik sabit.

---

### Fix 3 — `path_generator.py:399–435` (clearance check döngüleri)

**Sorun:** Spline'ın mandrel sınırı dışına çıkan noktaları (P1/P3 yakını) clearance check'e giriyordu.
Bu bölgede `get_radius_fast()` saçma/negatif değer → `max(0.0, ...)` ile 0'a çekilince
`required = 0 + r_tool + blank = ~27mm` gibi küçük değer → clearance pozitif görünüyor ama yanlış.
Veya negatif radius → büyük clearance ihlali → aşırı X shift → spline daha da bozuluyor.

**Değişiklik:**
- Her iki clearance loop'tan (normal_aligned_shift ve uniform_shift) önce mandrel Z sınırları alındı
- Her iki loop içine sınır dışı noktalar için `continue` (ya da `append(list(pt))`) eklendi
- Uniform shift için `min_clearance == float('inf')` durumu (tüm noktalar sınır dışı) `break` ile güvenli çıkış

```python
# Eklendi (iki loop öncesinde):
_m_min_z = mandrel_mgr.props.get("min_z", float('-inf'))
_m_top_z = mandrel_mgr.props.get("top_z", float('inf'))

# Normal_aligned_shift loop içinde:
if sim_z < _m_min_z or sim_z > _m_top_z:
    corrected.append(list(pt))  # noktayı olduğu gibi bırak
    continue

# Uniform_shift loop içinde:
if sim_z < _m_min_z or sim_z > _m_top_z:
    continue  # clearance hesabına dahil etme

# Uniform_shift sonrasında:
if min_clearance == float('inf'):
    break  # tüm noktalar dışarıda, çarpışma riski yok
```

**Etki:** Mandrel sınırları dışındaki spline noktaları clearance düzeltmesini tetiklemiyor.
Giriş/çıkış geometrisi (P1/P3) serbestçe mandrel dışına uzanabilir, düzeltme sadece
mandrel ile temas eden bölgede uygulanıyor.

---

### Özet

| # | Dosya | Satır | Değişiklik |
|---|-------|-------|------------|
| Fix 1 | `mandrel_analyzer.py` | 203–204 | `get_normal_at_z`: r1/r2 max(0.0) clamp |
| Fix 2 | `path_generator.py` | 386–390 | auto_align rotasyon ±45° sınırı |
| Fix 3 | `path_generator.py` | 399–440 | Clearance check mandrel Z sınırı dışını atlıyor |

**Geri almak için:** Yukarıdaki "ÖNCE" kodlarını geri koy.
Fix 2'yi geri almak istersen sadece `raw_rot = ...` satırını kaldır ve `final_rot = raw_rot` yap.

---

## 2026-05-03 — Rapid Çift Render Bugfix + Paso Seçimi

### Fix A — `main.py:416–419` (silindi)

**Sorun:** Rapid hareketleri iki kez render ediliyordu.
- 1. kez: solid kırmızı, width=1 (eski kod, silinmedi)
- 2. kez: dashed turuncu, width=2 (yeni kod)
Her rapid segmenti ekranda iki farklı çizgi olarak görünüyordu.

**Değişiklik:** Solid kırmızı rapid render döngüsü (4 satır) silindi.
`show_rapids` kontrolü dashed turuncu döngüye taşındı.

---

### Fix B — `ui/tabs/program_tab.py: on_op_select()`

**Sorun:** ProgramTab'da operasyona tıklamak `active_editing_pass_idx`'i güncellemiyordu.
Yani hangi operasyona tıklanırsa tıklansın, ekrandaki magenta paso hep idx=0 (ilk paso) kalıyordu.

**Değişiklik:** `on_op_select()` başına eklendi:
- Tıklanan operasyonun global (cumulative) pas indeksi hesaplanıyor
- `app.active_editing_pass_idx` güncelleniyor
- `update_scene("paths")` tetikleniyor (calc_active açıksa)
- `count > 1` olan operasyonlar için property editor'ın üstüne **◀ Paso: X/N ▶** navigatörü eklendi
- Operasyon değiştirildiğinde within-op sayacı sıfırlanıyor

---

### Ekstra Bilgi: Çizgi Türleri (ne neyi temsil ediyor)

| Renk | Çizgi türü | Simülasyon takip eder mi? |
|------|-----------|--------------------------|
| Magenta kalın | Aktif seçili paso | Evet |
| Mavi kalın | Roughing pasları | Evet |
| Turuncu kalın | Finishing pasları | Evet |
| Turuncu dashed ince | Rapid hareketleri (G0) | Evet |
| Cyan ince | Projeksiyon çizgileri (mandrel yüzey referansı) | **Hayır** |
| Siyah ince | Approach line (roller → ilk pas) | Hayır |

Cyan projeksiyon çizgileri görsel yardımcı; simülasyon bunları takip etmez.
Bozuk görünüyorlarsa o pasın Z bölgesinde mandrel ekstrapolasyon sorunu var demektir.

---

## 2026-05-21 — SCL Export: Dosyasız, Bellekten Doğrudan

**Dosyalar:** `ui/main_window.py`, `export_manager.py`

**Eski akış:** G-code kaydet (.nc) → dosya seç → SCL'e dönüştür
**Yeni akış:** Export SCL butonuna bas → direkt SCL kaydedilir

**Değişiklikler:**
- `export_scl_action` — dosya seçme dialogu kaldırıldı; `path_gen.generate_gcode(params)` ile
  string üretilip direkt `parse_gcode()` ve `generate_scl()`'e aktarılıyor
- `ExportManager.export_scl` — yeni `gcode_string=None` parametresi eklendi;
  verilince dosya okumayı atlar, string üzerinden dönüşüm yapar
- `ui_machine.sync_params()` export öncesi çağrılıyor (header/footer senkronizasyonu)
- Eski `gcode_filepath` yolu hâlâ çalışıyor (geriye dönük uyumlu)

---

## 2026-05-21 — Silindir (CMD=40) Enable/Disable

**Dosyalar:** `machine_tab.py`, `path_generator.py`, `main.py`

- Yeni param: `cylinder_enabled` (default `True` — geriye dönük uyumlu)
- `machine_tab.py`: Cylinder bölümüne "Enable (G-code'a M40 yaz)" checkbox eklendi
- `path_generator.py:783`: G-code gate `cylinder_enabled and cyl_pos_mm > 0` oldu
- Kapalıyken M40 komutu tamamen atlanır, 3D görsel etkilenmez

---

## 2026-05-21 — Home Gap Göstergesi Renk/Pozisyon Düzeltmesi

**Dosya:** `main.py` — home gap indicator bloğu

- Çizgi ve etiket rengi her zaman kırmızı (önceden boşluk pozitifse cyan, negatifse kırmızıydı)
- Etiket Z ofseti yarıya indirildi: `r_rad + 15` → `(r_rad + 15) / 2.0` (çizgiye daha yakın)

---

## 2026-05-21 — Home Gap Göstergesi (Yeni Özellik)

**Dosya:** `main.py` — "4. Roller & Measurement" bloğu (`dist_line` / `dist_label` aktörleri)

**Ne eklendi:** Home pozisyonunda mandrel yüzey kenarı → rulo kenarı arası mesafeyi
gösteren görsel çizgi + etiket. Pass distance indicator ile aynı konsept fakat
home/başlangıç duruşu için.

- Cyan çizgi: pozitif boşluk (güvenli)
- Kırmızı çizgi + "COLLISION" etiketi: negatif boşluk (çarpışma)
- `HOME GAP +XX.Xmm` etiketi çizginin ortasında görünür

**Detaylar:**
- Mandrel Z sınırı dışında home duruyorsa (yaygın senaryo) `rz_tip` mandrel
  `[min_z, top_z]` aralığına clamp edilerek en yakın yüzey noktasından ölçülür
- Boşluk değeri (`edge_gap`) gerçek kenar pozisyonlarından hesaplanır,
  eskiden kullanılan `gap_x` (clamp'siz, dışarıda sıfır dönüyordu) değil

**Geri almak için:** `dist_line` / `dist_label` aktör bloğunu sil (try...except dahil).

---

## 2026-05-21 — `_add_prop_entry` Auto-Calculate Bugfix

**Dosya:** `ui/tabs/program_tab.py:543`

**Semptom:** Operasyon parametresi her değiştiğinde (FocusOut / Return) program
yeniden hesaplama yapıyordu; "auto-calculate" kapalı olsa bile.

**Kök neden:** `save()` içindeki guard `calc_active` kullanıyordu — bu flag her zaman
`True` (startup'ta hardcode). `on_param_change` içindeki doğru guard olan
`auto_calculate_paths` kullanılmıyordu.

```python
# ÖNCE (hatalı):
if self.app.params.get("calc_active", False):
    self.app.update_scene("paths")

# SONRA (doğru):
if self.app.params.get("auto_calculate_paths", False):
    self.app.update_scene("paths")
```

---

## 2026-05-03 — Dokümantasyon Düzeltmeleri

| Dosya | Değişiklik |
|-------|------------|
| `PLC_Recipe_Format_Spec.md` | DEPRECATED başlığı eklendi (negatif Z, yanlış limitler, Header.Name hatası) |
| `CAM_INTERFACE_SPEC.md` | Bölüm 10 eklendi: RecipeHeader + RecipeLine UDT struct tanımları (sName ile doğru) |
| `recipe_to_scl.py` | Docstring'deki `Array[0..1399]` hatası düzeltildi (2 yerde) |
| `CODE_NAVIGATION.md` | Yeni dosya: konu→dosya:satır navigasyon kılavuzu |
