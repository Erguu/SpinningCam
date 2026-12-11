import tkinter as tk
from tkinter import ttk
from i18n import t, get_language
from ui import dialog_sizing

# ── Help content ──────────────────────────────────────────────────────────────
# Stored here (not in i18n.py) because it's long prose, not short UI labels.
# Each section key maps to {"EN": "...", "TR": "..."}.

_C = {
    "start": {
        "EN": """\
WHAT THIS SOFTWARE DOES
════════════════════════════════════════════════════════════════
SoftSpinner is a CAM tool for 2-axis CNC metal spinning. It
generates roller toolpaths that a spinning lathe will follow to
form a blank sheet over a mandrel into the desired shape.


GENERAL WORKFLOW — first time through
════════════════════════════════════════════════════════════════
1.  Load a mandrel model (STEP/STP file)
    The software analyses the profile automatically. You should
    see the mandrel shape appear in the 3D view.
    A "Loading model" window stays open until the model is read
    and the passes are recalculated; the program cannot be used
    meanwhile. Then a box says "Model loaded" (with its height
    and base radius — check it is the right part) or "Model NOT
    loaded" — in that case the previous model is still in use.
    The loaded model's name is always shown in the title bar and
    at the bottom right of the window (green "Model: …").
    Opening a program whose model file is not where it was saved
    loads NOTHING yet: it names the file and asks you to select it
    on this PC (the name is filled in). Then the model loads behind
    the same "please wait" window. Cancel — or a model that cannot
    be read — opens nothing; the program on screen stays as it was.

    BLANK RADIUS (right under LOAD MODEL) is the radius of the flat
    blank. Rows with "Reach follows blank" take their reach from it.
      Manual    — the value you type. Kept in the program, never
                  reset by loading a model.
      Suggested — base radius of the loaded mandrel + 10 % (the old
                  automatic value; older programs were tuned on it).
    The line below says which value the passes on screen were really
    calculated with; orange means it changed since — press Calculate.
    Programs saved before this change open as Manual with their own
    value, so their passes stay exactly as they were.

2.  Configure machine settings  (do this once per machine)
    Set the coordinate system, home position, workspace limits,
    and G-code header/footer for your controller.

3.  Perform touch-point calibration
    Tell the software the exact position of the roller tip in
    machine coordinates. This is the most critical step —
    everything else depends on it being correct.

4.  Set blank and material dimensions
    Enter the blank radius and the target wall thickness of the
    finished part.

5.  Add operations
    Build a sequence of passes: roughing to move material,
    finishing to reach final dimensions, cutting or bending
    as needed.

6.  Calculate and inspect
    Press the orange Calculate button ABOVE the 3D view — it is
    there whichever tab you are on. Review toolpaths in the 3D
    view. Use the heatmap and distance indicators to check for
    collisions.

7.  Export
    Everything is in one menu, Export ▸ — G-code (.nc) for your
    controller, SCL for TIA Portal, CSV recipe for the PLC, a PDF
    operation sheet for the shop floor, or the part shell as STL.


TIP
════════════════════════════════════════════════════════════════
Hover over any field or button to see a tooltip describing what
it does and what values are typical.
""",
        "TR": """\
BU YAZILIM NE YAPAR
════════════════════════════════════════════════════════════════
SoftSpinner, 2 eksenli CNC metal sıvama için bir CAM
aracıdır. CNC sıvama tezgahının bir mandrel üzerinde blank sacı
istenilen şekle getirmek için izleyeceği rulo yollarını üretir.


GENEL İŞ AKIŞI — ilk kullanım
════════════════════════════════════════════════════════════════
1.  Mandrel modelini yükle (STEP/STP dosyası)
    Yazılım profili otomatik olarak analiz eder. 3D görünümde
    mandrel şeklinin belirmesini görmelisiniz.
    Model okunup paslar yeniden hesaplanana kadar "Model
    yükleniyor" penceresi açık kalır; bu sırada program
    kullanılamaz. Sonra "Model yüklendi" (yüksekliği ve taban
    yarıçapıyla — doğru parça mı kontrol edin) ya da "Model
    YÜKLENMEDİ" kutusu çıkar — bu durumda önceki model hâlâ
    kullanılıyor.
    Yüklü modelin adı her zaman başlık çubuğunda ve pencerenin
    sağ altında görünür (yeşil "Model: …").
    Model dosyası kaydedildiği yerde olmayan bir program açılınca
    henüz HİÇBİR ŞEY yüklenmez: dosyanın adı söylenir ve bu
    bilgisayarda seçmeniz istenir (ad hazır yazılıdır). Sonra model
    aynı "lütfen bekleyin" penceresiyle yüklenir. İptal — ya da
    okunamayan bir model — hiçbir şey açmaz; ekrandaki program
    olduğu gibi kalır.

    BLANK YARIÇAPI (MODEL YÜKLE'nin hemen altında) düz blank'in
    yarıçapıdır. "Reach blank'i takip etsin" açık satırlar reach'i
    buradan alır.
      Elle      — yazdığınız değer. Programda saklanır, model
                  yüklemek onu asla sıfırlamaz.
      Önerilen  — yüklü mandrelin taban yarıçapı + %10 (eski otomatik
                  değer; eski programlar buna göre ayarlandı).
    Alttaki satır ekrandaki pasların gerçekte hangi değerle
    hesaplandığını söyler; turuncu = sonra değişti, Hesapla'ya basın.
    Bu değişiklikten önce kaydedilen programlar kendi değerleriyle
    Elle olarak açılır, pasları birebir aynı kalır.

2.  Makine ayarlarını yapılandır  (her makine için bir kez yap)
    Koordinat sistemini, home pozisyonunu, çalışma alanı
    sınırlarını ve denetleyiciniz için G-code başlık/altbilgisini
    ayarlayın.

3.  Touch-point kalibrasyonu yap
    Yazılıma rulo ucunun makine koordinatlarındaki tam konumunu
    bildirin. Bu en kritik adımdır — geri kalan her şey bunun
    doğru olmasına bağlıdır.

4.  Blank ve malzeme boyutlarını gir
    Blank yarıçapını ve bitmiş parçanın hedef duvar kalınlığını
    girin.

5.  Operasyon ekle
    Paso dizisi oluştur: malzemeyi hareket ettirmek için kaba,
    son boyutlara ulaşmak için bitirme, gerekirse kesme veya bükme.

6.  Hesapla ve incele
    3D görünümün ÜSTÜNDEKİ turuncu Hesapla düğmesine bas (hangi
    sekmede olursan ol oradadır). 3D görünümde takım yollarını
    incele. Çarpışmaları kontrol etmek için ısı haritasını ve
    mesafe göstergelerini kullan.

7.  Dışa aktar
    Tüm dışa aktarmalar tek menüde: Dışa Aktar ▸ — denetleyicin
    için G-code (.nc), TIA Portal için SCL, PLC için CSV reçetesi,
    tezgah için PDF operasyon kartı, parça kabuğu için STL.


İPUCU
════════════════════════════════════════════════════════════════
Herhangi bir alan veya düğmenin üzerine gelin; ne yaptığını ve
hangi değerlerin tipik olduğunu açıklayan bir ipucu görünür.
""",
    },

    "view": {
        "EN": """\
NAVIGATING THE 3D VIEW
════════════════════════════════════════════════════════════════
  Rotate       Left-click and drag
  Pan          Middle-click and drag  (or Shift + left-click)
  Zoom         Scroll wheel
  Reset view   Use the preset buttons (Front, ISO, etc.)

CAMERA BUTTONS (Process tab → Visual Settings)
Every angle you can reach with the mouse is also reachable with
buttons, and views you set with the buttons STICK (they no longer
snap back when the scene redraws):
  Presets        Front / Back / Left / Right / Top / Iso
  Horizontal     orbit left/right  (±5° fine, ±15° coarse)
  Vertical       tilt up/down      (±5° fine, ±15° coarse)
  Roll / Zoom    ⟲ ⟳ tilt the horizon;  🔍＋ / 🔍－ zoom
  Reset Camera   back to the default angle
  Saved Views    "＋ Save current view…" stores the current angle
                 under a name; each saved view has Go / ✕ (delete).
                 Saved views persist in settings.json. Number keys
                 1-9 jump straight to the matching saved view (they
                 are ignored while you type in a field).

If the geometry disappears or gets clipped, use the Fix View
button — it resets the camera clipping range.

The divider between the control panel and the 3D view can be
dragged to resize both — widen the panel if buttons or fields are
cut off. The chosen width is remembered.


WHAT YOU SEE
════════════════════════════════════════════════════════════════
Grey mesh          The mandrel — the form your part is shaped over.

Flat disc          The blank — the starting sheet before forming.

Coloured lines     Toolpaths. Colour = operation category:
                     Blue    = roughing
                     Orange  = finishing
                     Violet  = REVERSE pass
                     Teal    = back pass (return stroke)
                     Green   = cutting
                     Maroon  = bending
                     Magenta = the pass you are editing

Orange dashed      Rapid (G0) moves — the roller travelling between
                   passes, not cutting. Hide them with Process tab
                   → "Show Rapid (G0) Moves" when a long program
                   gets too busy to read. Hiding is a VIEW change
                   only: the moves still happen and the G-code and
                   recipe are unchanged.

Black dots         Where the machine really STOPS. Drawn only while
                   Machine ▸ PLC ▸ "Continuous-motion export" is on.
                   A long stretch with no dots runs without stopping.
                   The dots are worked out from the recipe the SCL
                   export would write right now (auto-tune included),
                   so they always match the file. Every rapid also
                   ends in a stop, but those points in the air get no
                   dot. Hide them with Process tab → "Show Stops
                   (continuous motion)". View only.

Grey triangle      A Point operation's position. It marks where the
                   machine is told to go; it is not a toolpath.

"Draw at roller tip" (Process tab) moves the drawn lines in by the
tool radius so you see where the sheet is actually formed. It moves
the passes, the rapid lines AND the Point triangles together — they
have to agree, or the rapids stop meeting the passes they connect
and the triangles sit a tool-radius away from the lines you are
reading them against.

Both of these are YOUR view settings, not part of the program.
Opening someone else's .ssp will not change them.

                   A reverse pass takes its own colour instead of
                   its operation's — telling forward from reverse
                   at a glance is the point. The pass being
                   edited is always magenta; that marks your
                   selection, not a kind of operation.

                   You can change any of these in Process tab →
                   Pass Colors, and the same colours tint the
                   rows of the operation list so the list and the
                   3D view always agree. Colours are yours, not
                   the part's: opening someone else's program
                   will not repaint your screen, and a colour can
                   never change a toolpath or an exported file.

Roller shape       The roller at its current position.
                   A small green dot marks the exact tip point.

Transparent box    The machine workspace boundary.


VISUAL ANALYSIS OVERLAYS
════════════════════════════════════════════════════════════════
Heatmap          Colours each path point by distance to the
                 mandrel surface.
                   Blue  = safe clearance
                   Red   = collision or dangerously close

Analysis lines   Short lines from each path point to the mandrel.
                 Useful for spotting where clearance is tight.

Distance labels  The minimum distance from each pass to the mandrel
                 shown as a number. Cyan lines connect to the
                 closest point.

Tip distance     The real-time gap between roller tip and mandrel
                 at the current roller position. Use this to verify
                 calibration looks sensible before running.

Tip paths        Draws each pass at the roller TOUCH POINT instead of
                 the roller centre. The stored path is the roller
                 centre; this pulls the drawn line in by the tool
                 radius (r_tool) so you see where the sheet is actually
                 formed. Visual only — path generation, G-code and the
                 simulation are untouched, and it redraws from the last
                 result without recalculating. (Radial approximation;
                 on steep walls the true contact point can shift a
                 little along the surface normal.)

Rulers           Two placeable scale bars — a horizontal X ruler and
                 a vertical Z ruler — with mm tick marks. Placement:
                 the X ruler sits at the Z level you set ("X ruler at
                 Z"), the Z ruler at the X level you set ("Z ruler at
                 X"). Direction & zero: each ruler runs from its Start
                 to its End; the Start is the zero mark and labels read
                 distance from it, so set Start at a feature to measure
                 from there, and swap Start/End to flip direction.
                 Leave End equal to Start to auto-fit the scene (with
                 Start = 0 the labels then read true machine X / Z).
                 Visual only — never affects toolpaths or G-code.

Contact Zone     Draws a faded translucent red band around the
Band             mandrel marking the contact zone — where the roller
                 slows to its contact feed. Path segments inside the
                 band run slow; segments outside run fast. It follows
                 the mandrel profile and does not alter the toolpaths.
                 Only appears for operations with a contact zone set.

Bent-Blank       A faded-blue surface showing how the SELECTED pass
Overlay          bends the blank, updated as you click operations or
                 step passes. Visual only — never affects toolpaths or
                 G-code. Toggle it under "Show Bent-Blank Overlay".
                 NOTE: rebuilding this surface is the main cost of
                 clicking an operation, so turning it OFF makes op
                 selection noticeably snappier on large programs.


TIP
════════════════════════════════════════════════════════════════
Turn overlays on selectively — having all of them on at once
makes the view cluttered. Heatmap alone is usually enough for a
quick collision check.
""",
        "TR": """\
3D GÖRÜNÜMDE GEZİNME
════════════════════════════════════════════════════════════════
  Döndür        Sol tıklayıp sürükle
  Kaydır        Orta tıklayıp sürükle  (veya Shift + sol tık)
  Yakınlaştır   Fare tekerleği
  Görünüm sıfırla   Hazır görünüm düğmeleri (Önden, İzometrik vb.)

KAMERA DÜĞMELERİ (Proses sekmesi → Görsel Ayarlar)
Fareyle ulaşabildiğin her açıya düğmelerle de ulaşabilirsin ve
düğmelerle ayarladığın görünüm SABİT KALIR (sahne yeniden
çizilince artık geri sıçramaz):
  Önayarlar     Ön / Arka / Sol / Sağ / Üst / İzo
  Yatay         sola/sağa döndür  (±5° ince, ±15° kaba)
  Dikey         yukarı/aşağı eğ   (±5° ince, ±15° kaba)
  Eksen/Zoom    ⟲ ⟳ ufku eğ;  🔍＋ / 🔍－ yakınlık
  Kamerayı Sıfırla   varsayılan açıya döner
  Kayıtlı Görünümler   "＋ Mevcut görünümü kaydet…" o anki açıyı
                 bir adla saklar; her görünümün Git / ✕ (sil)
                 düğmesi var. Kayıtlı görünümler settings.json'da tutulur.
                 1-9 rakam tuşları ilgili kayıtlı görünüme anında
                 geçer (bir alana yazı yazarken yoksayılır).

Geometri kaybolur veya kırpılırsa Görünümü Düzelt düğmesini
kullanın — kamera kırpma aralığını sıfırlar.

Kontrol paneli ile 3D görünüm arasındaki ayırıcı sürüklenerek
ikisi de yeniden boyutlandırılabilir — düğmeler veya alanlar
kesiliyorsa paneli genişletin. Seçilen genişlik hatırlanır.


NE GÖRÜRSÜNÜZ
════════════════════════════════════════════════════════════════
Gri mesh            Mandrel — parçanın şekillendirildiği form.

Düz disk            Blank — şekillendirmeden önceki başlangıç sacı.

Renkli çizgiler     Takım yolları. Renk = operasyon kategorisi:
                      Mavi        = kaba
                      Turuncu     = bitirme
                      Menekşe     = TERS pas
                      Camgöbeği   = geri pas (dönüş hamlesi)
                      Yeşil       = kesme
                      Bordo       = kıvırma
                      Macenta     = düzenlediğin pas

Turuncu kesikli     Hızlı (G0) hareketler — rulonun pasolar arasında
                    kesmeden gittiği yollar. Uzun bir programda
                    görüntü kalabalıklaşırsa Proses sekmesi →
                    "Hızlı (G0) Hareketleri Göster" ile gizle.
                    Gizlemek SADECE görünümü değiştirir: hareketler
                    olduğu gibi kalır, G-code ve reçete AYNIDIR.

Siyah noktalar      Makinenin GERÇEKTEN DURDUĞU yerler. Sadece
                    Makine ▸ PLC ▸ "Sürekli hareket dışa aktarımı"
                    açıkken çizilir. Noktasız uzun bir bölüm durmadan
                    gider. Noktalar, SCL dışa aktarımının şu an
                    yazacağı reçeteden hesaplanır (otomatik ayar
                    dahil), yani dosyayla hep aynıdır. Her hızlı
                    hareketin sonu da bir duruştur, ama havadaki o
                    noktalara nokta konmaz. Proses sekmesi →
                    "Duruşları Göster (sürekli hareket)" ile gizle.
                    Sadece görünüm.

Gri üçgen           Bir Nokta operasyonunun konumu. Makineye
                    gitmesi söylenen yeri gösterir; takım yolu
                    değildir.

"Rulo ucunda çiz" (Proses sekmesi) çizilen çizgileri takım yarıçapı
kadar içeri alır, böylece sacın gerçekte nerede şekillendiğini
görürsün. Pasoları, turuncu hızlı hareket çizgilerini VE Nokta
üçgenlerini BİRLİKTE kaydırır — kaydırmasa hızlı hareketler
bağladıkları pasolarla buluşmaz, üçgenler de okundukları
çizgilerden bir takım yarıçapı uzakta kalırdı.

Bu iki ayar SENİN görünüm tercihindir, programın parçası değildir.
Başkasının .ssp'sini açmak bunları DEĞİŞTİRMEZ.

                    Ters pas, operasyonunun rengi yerine kendi
                    rengini alır — ileri ile tersi bir bakışta
                    ayırmak bu özelliğin amacıdır. Düzenlenen pas
                    her zaman macentadır; o bir operasyon türünü
                    değil, seçimini gösterir.

                    Bunların hepsini Proses sekmesi → Pas
                    Renkleri'nden değiştirebilirsin; aynı renkler
                    operasyon listesindeki satırları da boyar,
                    böylece liste ile 3B görünüm asla çelişmez.
                    Renkler senindir, parçanın değil: başkasının
                    programını açmak ekranını yeniden boyamaz ve
                    bir renk asla takım yolunu veya dışa
                    aktarılan bir dosyayı değiştiremez.

Rulo şekli          Rulonun mevcut konumu.
                    Küçük yeşil nokta tam uç noktasını gösterir.

Şeffaf kutu         Makinenin çalışma alanı sınırı.


GÖRSEL ANALİZ KATMANLARI
════════════════════════════════════════════════════════════════
Isı haritası       Her yol noktasını mandrel yüzeyine olan
                   mesafeye göre renklendirir.
                     Mavi  = güvenli boşluk
                     Kırmızı = çarpışma veya tehlikeli yakınlık

Analiz çizgileri   Her yol noktasından mandrel'e kısa çizgiler.
                   Boşluğun dar olduğu yerleri tespit etmek için
                   kullanışlıdır.

Mesafe etiketleri  Her pasın mandrele olan minimum mesafesi sayı
                   olarak gösterilir. Camgöbeği çizgiler en yakın
                   noktaya bağlanır.

Uç mesafesi        Mevcut rulo konumunda rulo ucu ile mandrel
                   arasındaki anlık boşluk. Çalıştırmadan önce
                   kalibrasyonun mantıklı göründüğünü doğrulamak
                   için kullanın.

Uç yolları         Her pası rulo MERKEZİ yerine rulo TEMAS
                   NOKTASINDA çizer. Saklanan yol rulo merkezidir;
                   bu seçenek çizilen çizgiyi takım yarıçapı (r_tool)
                   kadar içeri çeker, böylece sacın gerçekte nerede
                   şekillendiğini görürsünüz. Yalnızca görseldir — yol
                   üretimi, G-code ve simülasyon değişmez; son
                   sonuçtan yeniden çizilir, tekrar hesaplama yapılmaz.
                   (Radyal yaklaşım; dik duvarlarda gerçek temas
                   noktası yüzey normali boyunca biraz kayabilir.)

Cetveller          Yerleştirilebilir iki ölçek çubuğu — yatay X
                   cetveli ve dikey Z cetveli — mm taksimatlı. Konum:
                   X cetveli belirlediğiniz Z seviyesine ("X cetveli Z
                   konumu"), Z cetveli belirlediğiniz X seviyesine ("Z
                   cetveli X konumu") oturur. Yön ve sıfır: her cetvel
                   Başlangıç'tan Bitiş'e uzanır; Başlangıç sıfır
                   işaretidir ve etiketler oradan itibaren mesafeyi
                   okur — yani Başlangıç'ı bir özelliğe koyarak oradan
                   ölçün, yönü çevirmek için Başlangıç/Bitiş'i
                   değiştirin. Bitiş'i Başlangıç'a eşit bırakırsanız
                   uzunluk sahneye göre otomatik ayarlanır (Başlangıç=0
                   iken etiketler gerçek makine X / Z değerini okur).
                   Yalnızca görseldir — takım yollarını veya G-code'u
                   etkilemez.

Temas Bölgesi      Mandrel etrafında soluk yarı saydam kırmızı bir
Bandı              bant çizer — rulonun temas beslemesine (contact
                   feed) yavaşladığı temas bölgesini işaretler. Bandın
                   içindeki yol kısımları yavaş, dışındakiler hızlı
                   çalışır. Mandrel profilini takip eder ve takım
                   yollarını değiştirmez. Yalnızca temas bölgesi
                   tanımlı operasyonlar için görünür.

Bükülmüş Sac      SEÇİLİ pasın sacı nasıl büktüğünü gösteren soluk
Kaplaması         mavi bir yüzey; operasyona tıkladıkça veya pas
                   değiştirdikçe güncellenir. SADECE görsel — takım
                   yolunu veya G-code'u etkilemez. "Bükülmüş Sac
                   Kaplamasını Göster" ile aç/kapat. NOT: bu yüzeyin
                   yeniden hesaplanması bir operasyona tıklamanın ana
                   maliyetidir; KAPATMAK çok operasyonlu programlarda
                   operasyon seçimini belirgin şekilde hızlandırır.

Tahmini Sac       Her şekillendirme pasosu için sacın işlenmemiş
Kenarı            KENARININ nerede olduğu tahminini halka olarak
                   gösterir. Bükülmüş Sac Kaplamasından FARKLIDIR:
                   tek bir pası değil TÜM pasları birden gösterir,
                   bu yüzden pas değiştirdikçe değişmez. Halkalar
                   yukarı çıktıkça daralır — sac tükendiğinde çizilmez.
                   Flanş DÜZ yatmaz: makara sacı P2→P3 çıkış yönünde
                   sürükler, bu yüzden halkalar pas açısı yelpazelendikçe
                   yükselir. Aynı malzeme miktarı korunur (alan eşitliği),
                   sadece eğik durur.
                   "Tahmini Blank Kenarını Göster" ile aç/kapat.
                   SADECE görsel — takım yolunu veya G-code'u etkilemez.
                   TAHMİNDİR: model sabit kalınlık ve DÜZ (kırıksız) bir
                   flanş varsayar; gerçekte sac P2 ile P3 arasında makaranın
                   üzerine sarılırken KIVRILIR ve ancak daha dışarıda
                   düzleşir. İncelme ve kenarın geri kıvrılması da hesaba
                   katılmaz. Bu yüzden kenarın geri çekilme BİÇİMİ doğrudur,
                   kesin yarıçap DEĞİLDİR. Sac çapı tanımlı değilse
                   hiçbir şey çizilmez.


İPUCU
════════════════════════════════════════════════════════════════
Katmanları seçerek açın — hepsini aynı anda açmak görünümü
karıştırır. Hızlı bir çarpışma kontrolü için ısı haritası
genellikle yeterlidir.
""",
    },

    "ops": {
        "EN": """\
OPERATION TYPES
════════════════════════════════════════════════════════════════
Roughing       The main forming passes. The roller pushes material
               progressively toward the mandrel over multiple passes.
               Each pass steps slightly closer to the final shape.
               Roughing handles the bulk of material movement.

Finishing      Final surface passes. The roller follows the mandrel
               profile closely, removing the last gap and smoothing
               the surface. Use after roughing is complete.

Cutting        A single pass that scores or cuts the material.

Bending        A single pass that bends the flange or rim at the
               edge of the part.

Point          Not a pass at all: the machine simply goes to one
               position you type and stops. Use it to park the
               roller, to clear a fixture, or to change the tool at
               a place you choose.

POINT OPERATION  (go to a position)
════════════════════════════════════════════════════════════════
Every other operation moves the axes only as a side effect of
making a pass. A Point is the one that just moves.

  Measured from       what the position is measured FROM. See below.

  Axis order          how the two axes travel:
                        Both together   one diagonal move (default)
                        X first, then Z  X goes all the way, then Z
                        Z first, then X  Z goes first, then X
                      Splitting the move costs ONE extra recipe
                      line, which matters against the 1000-line
                      limit on long programs.

  Rapid (G0)          ticked (default) = go at rapid speed.
                      Unticked = go at this operation's Feed,
                      for easing into a fixture instead of
                      arriving at full speed.

  Tool                give the Point a DIFFERENT tool than the
                      operation before it and the tool change
                      happens here, at a place you picked, instead
                      of wherever the last pass happened to end.

A Point has NO retract, on purpose. A retract runs after the move,
so it would immediately undo the position you just asked for. To
leave a point in a controlled way, add a second Point — it stays
visible in the operation list instead of hiding in a field.

A Point makes no toolpath and counts as no pass: it does not appear
in the pass table, has no reach or angle to fit, and cannot be
split or united. In the 3D view it is a grey TRIANGLE at the
position it drives to.

CONFORMAL CLR — AND WHERE ITS VALUE COMES FROM
════════════════════════════════════════════════════════════════
"Conformal Clr" places the contact point P2 along the mandrel
SURFACE NORMAL instead of straight out radially, which is what
keeps the roller-to-sheet gap correct on a sloped wall. Finishing
always works this way; for roughing it is a choice.

The choice has THREE states, not two:

  ticked        this operation runs conformal.
  unticked      this operation runs pure radial.
  (from global  the operation has no setting of its own and
   setting)     follows the Process tab's "Conformal Path – Rough"
                checkbox. The box shows what will actually run,
                and the grey note beside it tells you the value
                was inherited.

Change the box once and the operation stops inheriting: from then
on it keeps its own value and the global no longer moves it. That
is deliberate — but it does mean that ticking a box on and then
off again is NOT a no-op if the global is on. It leaves the
operation explicitly OFF where it used to follow the global, and
the pass moves from normal-projected to radial placement.

If a pass looks like it changed standoff for no reason on a
sloped surface, this is the first thing to check.

WHAT A POINT IS MEASURED FROM
════════════════════════════════════════════════════════════════
A PASS does not work like a fixed position. You give a pass its
Zone Start Z, and the software works the X out from the part:

    X = mandrel radius at that Z + tool radius + sheet + clearance

So a pass FOLLOWS the part. Change the mandrel or the sheet
thickness and every pass moves with it. A fixed Point does not.
"Measured from" lets a Point behave the same way:

  Fixed position          Point X / Point Z, exactly as typed, and
  (default)               they never move. Point X is MACHINE X —
                          the number you read on the DRO, like the
                          cutting/bending fields. NOT a part radius.

  The mandrel surface     You type Point Z and a STANDOFF; the X is
                          worked out from the part, the same way a
                          pass does. Standoff 0 sits touching the
                          sheet — the tool radius and sheet
                          thickness are already counted. The
                          resolved X is shown under the field so
                          you can check it against the DRO.
                          If Point Z falls off the end of the
                          mandrel you get a warning: the radius
                          reading is clamped there, so the X would
                          not be the number you meant.

  End of previous pass    ΔX / ΔZ from where the previous pass
                          finished CUTTING — before its retract.
                          (The retract is not the anchor: the
                          G-code side has no equivalent of it, and
                          using it would make the 3D view and the
                          program disagree.)

  Program Start           ΔX / ΔZ from the machine's Program Start
                          point. For park positions that should
                          follow the home setting.

ΔX keeps the sign you type: +20 always raises X, on either roller
side. (That is unlike Retract X, where the sign is ignored and the
direction comes from the machine — a retract means "get clear",
while a Point is a position you aimed at.)

CUTTING / BENDING GEOMETRY  (Start X/Z → End X/Z)
════════════════════════════════════════════════════════════════
Both types are one straight feed line. You type BOTH ends:

  Start X / Start Z   where the feed move begins. The tool rapids
                      (G0) here, then feeds from this point.
  End X / End Z       where the feed move ends.

Leave Start Z = End Z for a purely radial plunge; make them differ
for a diagonal or axial bend along the flange. The operation's Feed
is the feed used for that line.

Retract X / Retract Z behave exactly like they do on a roughing
pass: they pull the tool away AFTER the move and have no effect on
how far it travels.

MACHINE ZERO — type the numbers the HMI shows (2026-11-05)
════════════════════════════════════════════════════════════════
The HMI measures the axes from MACHINE ZERO. The CAM measures from
the mandrel centre. So a spot you jog to and read on the HMI used
to need a small calculation before you could type it here.

Cutting, Bending and Point now have "Measured from":

  Mandrel center (CAM)   the old way (default).
  Machine zero (HMI)     type X and Z exactly as the HMI shows
                         them. Jog there, read, copy. The same
                         numbers go to the machine unchanged.

The conversion uses the Machine tab settings (origin, axis
direction, offset). Calibration does not change the numbers sent
to the machine. It only decides where the 3D view draws the spot
next to the mandrel.

A grey line under the fields always shows the same spot in the
other system. Switching "Measured from" converts the numbers for
you, so the tool still goes to the same place.

⚠ A machine-zero position is fixed to the MACHINE. If you change
the mandrel, the passes follow the new part but this operation
stays where it is. Check it after a mandrel change.

Batch editing cannot switch "Measured from", because the numbers
would not be converted. Change it in the operation editor.

RETRACT ORDER  (which axis moves first)
════════════════════════════════════════════════════════════════
The retract runs AFTER a pass, from the point where the pass ended.
Every operation type that has a retract can choose how it leaves:

  Both together    one diagonal move. The default, and what every
                   program did before this setting existed.
  X first, then Z  lift clear of the part, THEN travel along it.
  Z first, then X  travel along the part, THEN lift clear.

⚠ Z FIRST CAN SCRATCH THE PART. The retract starts with the roller
still ON the work, so moving Z first drags it along the surface for
the whole Z offset before lifting. X first pulls clear before
travelling and is the safe way to split the move. The software
warns but does not stop you — if you have measured your setup and
want it, you can have it.

(The tool-change retract moves Z first and is fine, because by then
the pass retract has already lifted the roller off the work. Same
order, completely different starting point.)

Splitting the move costs ONE EXTRA LINE per retract in the machine
recipe. On a program with 250 passes that is 250 extra lines
against the 1000-line limit — check the capacity figure in the SCL
export dialog before committing to it on a long program.

X values are MACHINE X of the tool reference point (what the DRO
reads) — the contact point sits r_tool further in. They are NOT the
mandrel surface radius.

BEFORE v1.015: these ops had "Z Position" + "Plunge X" only, and the
start point was hidden — the engine derived it as Plunge X + Retract
X, so the retract field silently set the travelled distance. Old
recipes are converted on load and keep their exact toolpath.


HOW MULTIPLE PASSES WORK
════════════════════════════════════════════════════════════════
For roughing: the total approach depth is divided equally among
the pass count. Pass 1 makes the lightest contact; the last pass
reaches the target depth. Increasing the count means smaller
steps — less force per pass, better surface quality, slower cycle.

Anchored sweep (build it in the Pass Table): normally each roughing
pass's contact steps UP the mandrel — pass 1 near Start Z, the last
near End Z, each a separate slice. To make the passes instead grow
from a FIXED start, open the Pass Table (right-click the op) and use
the fill helpers: "Set all → Anchor Z" pins every pass's start to the
same Z, then "Progressive → Extend" ramps each pass a bit further out
than the last. The result is a fixed-start, growing sweep — and you
can then hand-tune any single pass. (These are per-pass pins, so a
pinned op becomes a summary under Split/Unite — see the Pass Table.)

For finishing: each pass traces the mandrel profile at a defined
standoff. Multiple finishing passes step down that standoff to
zero (the actual part thickness). Use 1–3 finishing passes
depending on the surface quality required.

Straight-line finishing (2-point line): for a constant-angle
(conical or cylindrical) wall you can reduce a finishing pass to a
single straight line between its Start Z and End Z — far fewer
G-code points. This is only correct while that span really is
straight: the line is offset parallel to the surface, so on a
constant angle the clearance stays even the whole way. If the
surface between Start Z and End Z is curved or changes slope, the
line drifts off it and the clearance is no longer held mid-pass.
The software checks this and shows a warning (amber status bar, and
a pop-up if the surface bulges toward the tool, which risks a
gouge). If you see it, split the operation at the slope change or
switch it to sweeping/adaptive finishing. Tune the trigger with
the flatness tolerance parameter (default 0.15 mm).

Straighten start fillet (opt-in): a cylinder/cone mandrel often has
a small rounded radius where the wall meets the end face. Normally
the passes follow that fillet, so the first passes climb the little
radius. Turn on "Straighten Start Fillet" and any pass machining
below the fillet→wall transition instead follows the EXTRAPOLATED
straight wall, ignoring the small radius. The transition is found
automatically (same detector as the "flat start" hint); a mandrel
with no straight section is never straightened. For roughing, the
whole pass follows the wall (contact point AND the approach angle),
while the collision/gouge check still uses the REAL mandrel — so on
an outward (convex) lip the tool is still pushed out to clear it; it
can never be driven into the mandrel. This applies to STRAIGHT-LINE
finishing and ROUGHING only — sweeping/adaptive finishing
intentionally keeps hugging the real surface.

When straightening is on and a pass starts low (behind the radius),
the clamp-zone advisory softens to a calm note instead of the amber
alarm — but still reminds you to verify the roller clears the
counter-press.


PROGRESSIVE ANGLE & REACH (per-pass P3 exit shaping)
════════════════════════════════════════════════════════════════
The exit point P3 is defined as a length (reach) in a direction
(angle) out from the contact point. When Pass Angle is set, two
independent per-pass sweeps are available:

  • Progressive Angle — swings the exit DIRECTION across passes,
    from the first pass's Pass Angle toward the Fan End Angle.

  • Progressive Reach — changes the exit LENGTH across passes,
    from the current P3 reach toward the Reach End (mm). Set a
    smaller Reach End to shorten the stroke on later passes.

They are orthogonal and can run together: angle steers the
direction, reach sets the length. As the passes climb the mandrel
the unformed flange gets smaller, so shortening the reach per pass
keeps the exit near the blank edge without any material model.
Both fields only appear when Pass Angle is set and count > 1.


REACH SOURCE & EXIT MODE (the editor's Path Shape section)
════════════════════════════════════════════════════════════════
A status line shows which EXIT MODE the operation is in:
  • ANGULAR (Pass Angle set): direction comes from Pass Angle,
    length from Reach. P3 X/Z are greyed ONLY when an explicit
    length source is active (Reach set, or Follow-blank on) —
    with Reach EMPTY the length still comes from |P3|, so the
    fields stay editable there.
  • RAW X/Z (Pass Angle empty): P3 X/Z are the actual exit
    offsets; entering a Reach rescales that vector to the given
    length while keeping its direction.

"Reach source" selects where the Reach value comes from:
  • Manual — you type it.
  • Follow blank — the ENGINE recomputes the reach for EVERY
    PASS from the remaining blank flange at that pass's own Z,
    so each exit kisses the blank edge. Your own values are
    NEVER overwritten: the Reach field shows the auto range
    ("oto first→last") readonly, and switching back to Manual
    reveals your numbers exactly as you left them. Two
    modifiers are yours: Blank factor (×) and Blank offset
    (mm, e.g. −5 = stop 5 mm before the edge); the result is
    flange × factor + offset. The Progressive-Reach fan is
    greyed here (the per-pass follow supersedes it) but its
    checkbox is never flipped for you. Enabling Follow is
    refused honestly if the flange model can't be computed
    (needs Blank Radius). The switch itself is undoable.
    The "oto first→last" range and the line under it come from
    the LAST calculation itself — the reach each pass really got:
      "Calculated for blank radius 150.0 mm (manual value)."
      "Follow-blank reach: 70.0 → 52.3 mm (5 passes)."
    Orange "⚠ Pass 4, 5: blank used up" = on those passes the
    blank ran out (or the result fell under the minimum), so the
    normal reach was used instead. Orange "Blank radius is now …"
    = the blank radius changed since — press Calculate.
    When rows like that exist, the status bar says so in amber
    after every calculation, and a warning lists them (again only
    when the rows or the blank radius change; "Don't show again"
    silences it until the program restarts). Those passes run on
    the row's own manual Reach — the value hidden under the greyed
    box — so a different Blank radius can make them start
    following the blank and change their reach.
  • "Fill ⟲" (Manual mode) — estimates the reach from the blank
    ONCE and fills the field; undo with Ctrl+Z.

Setting a Reach (or following the blank / pinning a pass) also
anchors the exit ENDPOINT to be clearance-independent (same reach
+ different clearance = same absolute end position). The Pass
Diagram window (formula panel) shows this whole chain with the
selected operation's live values.


EXIT CURVE SHAPE (bowing the P2→P3 leg) — linear shapes
════════════════════════════════════════════════════════════════
Reach and Pass Angle decide WHERE the exit ends (P3). Two knobs
decide the SHAPE of the curve between P2 and P3 — both leave P3
exactly where the reach/angle put it, so they never fight
Follow-blank or the Progressive-Angle fan:

  • Exit Arc Angle (°) — a tangent-chord circular arc. Positive
    bows outward, negative inward, 0 = straight. Simple, but it is
    parameterized by ANGLE: the arc sweep is TWICE the angle, so
    past ~90° it swings beyond a semicircle and folds back on
    itself. On steep near-vertical last passes (high Pass Angle /
    reach-follow) that fold is the "funny movement" where the tail
    curls over.

  • Exit Bow (mm) — the stable alternative. Parameterized by bow
    HEIGHT in millimetres, using a Bézier that reproduces P2 and P3
    exactly and grows monotonically — it CANNOT fold no matter how
    far you push it. Positive bows toward the mandrel top (+Z),
    negative toward the base, 0/empty = off. The side uses a fixed
    handedness, so EVERY pass in a progressive-angle fan bows the
    same way even as the exit tilts across the radial direction —
    no first-pass flip. Best when P2 and P3 sit at nearly the same
    Z and you want the exit to bow out and come back cleanly. When
    set, Exit Bow takes over from Exit Arc Angle. Typical 5–30 mm.
    (Replaces the old, non-functional "Exit Tension" field.)

  • Bow Bias (0–1) — where the bow's fullest point sits along the
    P2→P3 leg. 0.5 (default) centres it; lower pulls the peak toward
    P2, higher toward P3. The peak HEIGHT stays exactly Exit Bow mm
    and the endpoints stay pinned — only the peak's along-leg
    position moves. Only active while Exit Bow is set. Clamped to
    0.05–0.95.

  A bow never violates clearance — it is kept at the operation's own
  clearance (never below the hard safety floor), and P3 and the
  P1→P2 arm always stay where reach and angle put them. The "Bow
  Trim to Clr" toggle chooses HOW:
    • ON (default) — TRIM: the full bow is built, and only the part
      that would come too close is pushed back out to ride the
      clearance contour; the rest keeps the full bow. So a large bow
      survives even on a short, steep last pass (small tangent kink
      where it meets/leaves the contour).
    • OFF — CLAMP: the bow amplitude is shrunk until it just fits —
      a smaller but perfectly smooth bow (no kink).


SPLINE BOW — the same bow for spline passes (2026-11-02)
════════════════════════════════════════════════════════════════
A spline pass has no exit-shape knobs of its own: its curve is
decided only by where P1, P2 and P3 are, so the only way to make it
rounder used to be changing Pass Angle or Reach.

  • Spline Bow (mm) — bends the P2→P3 part of the spline. P1, P2
    and P3 do NOT move, so Pass Angle and Reach mean exactly what
    they did. The curve still leaves P2 and arrives at P3 in the
    same direction — no new corner at the contact point. Same sign
    as Exit Bow: + toward the mandrel top (+Z), − toward the base.
    0/empty = off (the spline is unchanged). Typical 3–15 mm.
  • Spline Bow Bias (0–1) — where the fullest part sits: lower =
    toward P2, higher = toward P3. Height is unchanged.

Clearance works like Exit Bow's TRIM: the part that would come too
close rides the operation's clearance surface. The bow never brings
the path closer to the part than the spline already was.

Why a separate field and not Exit Bow? Many saved spline operations
still carry an old Exit Bow value from when they were linear. The
spline has always ignored it; reusing it would have silently bent
all of them.


EXIT CURL — straight first, curve only near the edge (#92)
════════════════════════════════════════════════════════════════
Exit Bow and Exit Arc Angle curve the WHOLE P2→P3 leg. Often you
only want curvature near the blank edge: the first stretch should
be dead straight, because a straight run is smoother and faster on
the machine and collapses to 2 lines under PLC decimation, leaving
the line budget for the part that matters. The curve near the edge
is the forming work — a curved side is stiffer than a straight one.

  • Curl Radius (mm, signed) — turns the feature on. The exit runs
    DEAD STRAIGHT from P2 to M, then curls away at this constant
    radius, tangent at M, so there is NO corner. Empty/0 = off, and
    the toolpath is then byte-identical to before.
  • Exit Mid t — places M along the P2→P3 chord (0.05–0.95). Small
    = curl starts early (short straight run); large = long straight
    run, short curl.
  • Sign — like Exit Bow, a FIXED handedness: + curls toward the
    mandrel top (+Z), − toward the base. Every pass in a
    progressive-angle fan curls the same way; no first-pass flip.
  • Curl R End (mm) — OPTIONAL second radius, for the far end of
    the tail. Empty = constant radius (the plain arc above). Set it
    and the curvature interpolates smoothly from one to the other,
    so the curl can TIGHTEN toward the blank edge or ease out.

WHY A SECOND RADIUS: a constant-radius arc has a CURVATURE JUMP
where it meets the straight leg. The direction is continuous (no
corner), but the curvature snaps from 0 to 1/R in one step — the
tool slams into the bend and the material takes the whole bend at
one spot. Interpolating the radius spreads that bend into the
wall. It is the same trick a road uses: you never go from a
straight into a fixed-radius bend, you ease into it. (The maths is
a clothoid — the standard road/rail transition curve.)

  TYPICAL USE: leave Curl Radius EMPTY and set only Curl R End
  (e.g. −30). The tail then leaves M perfectly straight and eases
  into that radius at the edge — the smoothest option, and the one
  that puts the forming where you want it.

  Direction comes from Curl Radius when set, otherwise from Curl R
  End; the end field contributes its MAGNITUDE only, so opposite
  signs can never fold the tail into an S mid-curve.

WHERE THE PASS ENDS: the curl runs the arc length that is left over
(the old straight |M→P3| distance), so reach still decides HOW FAR
the pass goes and the radius decides only HOW MUCH it curls. The
END POINT ITSELF MOVES — that is what makes it a flare rather than
a bulge, and it is intentional: once the tail leaves the blank edge
there is no edge left for follow-blank to follow, so P3 stops being
a target. Real End Z is unaffected (it reports the contact Z), but
the Pass Table's endpoint column shows the PLANNED P3, not the
curled end.

THE RADIUS IS EXACT: R1 gives a tight hook, R60 a wide flare. The
turn is limited to 90° so the tail can never fold back on itself
(the failure Exit Arc Angle has past ~90°) — and when a tight radius
hits that limit the ARC STOPS THERE and the leftover length simply
runs on STRAIGHT in the new direction, tangent, no corner. So the
radius you type is never quietly replaced and the pass still runs
its full length.

Curl Trim works exactly like Bow Trim to Clr:
    • ON (default) — TRIM: full arc, and only the points that come
      too close ride the clearance contour.
    • OFF — FLATTEN: an arc has no amplitude, so its equivalent is
      curvature — the RADIUS is grown until nothing violates: a
      gentler but perfectly smooth curl. If the leg's own direction
      already runs inside the clearance surface, curvature cannot
      fix it, so the remainder is trimmed as a backstop — the curl
      NEVER hands a gouge downstream in either mode.
Only an inward curl can dig in; an outward curl leaves the guard
inert and both modes give the identical shape.

PRECEDENCE: when Curl Radius is set it replaces Exit Bow, Exit Arc
Angle AND Exit Mid Rot on the exit leg (Exit Mid Rot is greyed out
in the editor so this is visible, not silent). Forward-direction
linear_approach roughing passes only — reverse passes and
linear_full ignore it.

⚠ Exit Mid t has TWO readings, deliberately, so old programs stay
byte-identical: the CURL measures it along the P2→P3 chord, while
the older Exit Mid Rot measures it along the point array. With a
bow or arc also set, those two land in different places.


PASS TABLE (Paslar ▦ — see every pass before you run)
════════════════════════════════════════════════════════════════
The Pass Table action (operation right-click menu) opens one row per
pass of the selected operation: contact Z, the EFFECTIVE angle
and reach the engine will really use, the exit endpoint, the
value SOURCE (manual / fan / follow / ⭑pin / legacy override)
and warnings:
  ⚠ clearance guard — this pass's endpoint sits ~clearance
    further out than its anchored neighbors (near-180° exits);
  ⚠ ~same as previous pass — endpoints closer than 2.5 mm do no
    distinguishable extra work;
  ⚠ reach≈0 — the pass falls back to the RAW default exit;
  ⚠ exit beyond blank edge — the commanded reach overshoots the
    ESTIMATED unformed flange at that Z: the tail of the pass is
    an air move (needs Blank Radius; fix: shorten reach, pin the
    pass, or switch reach source to follow).
Selecting a row highlights that pass in the 3D view.
NOTE: warnings are recomputed from the CURRENT geometry — they
legitimately appear/disappear when blank size, reach or angles
change. The endpoint column ignores the iterative safety-floor
push, so the 3D path can sit a few mm further out in X.

EDITING: double-click a cell to stage a per-pass value (✎). You can
pin P1_Z (the pass's start), Extend (how far its P2 contact reaches
past the start), Clearance, Angle and Reach individually. P2_Z is the
resulting contact (P1_Z + Extend) and P3_Z the exit — both read-only.
(P1_Z, Extend and Clearance are for roughing operations.) To change
many passes at once use the Fill bar: pick a field, then "Set all"
(same value everywhere) or "Progressive" (smooth ramp first→last) —
e.g. Set all P1_Z + Progressive Extend = an anchored sweep. The 2D
preview at the bottom shows the passes as you edit.
Staged edits touch NOTHING until [Apply], which writes them as ONE
undo step; [Cancel] discards them. A pinned pass (⭑) keeps its values
against fans and follow mode — the highest-priority source. "Unpin"
removes pins AND any legacy hidden per-pass overrides on the selected
rows (also undoable). Pins live inside the operation, so they survive
copy, move and split (split remaps them to the right chunk). NOTE: a
pass carrying pins can't be reproduced by a single parametric
operation, so Split/Unite of a pinned op is a summary — review it.

SINGLE-PASS OPERATIONS — one number instead of two
Some operators deliberately run ONE pass per operation, to keep full
control of every pass. That single pass then gets described twice:
the operation says "Clearance 1.0" and the pass table says "0.5".
The machine runs 0.5, the operation editor keeps showing 1.0, and it
is not obvious which number is real.
Every ROUGHING operation set to 1 pass has its own tickbox for this,
"1 pass = op values", right under Pass Count. It is ON by default,
and while it is on:
  • what you type in the pass table does NOT become a separate pass
    value — it is written straight into the operation's own field
    (Clearance, Extend, Angle, Reach, Zone Start Z);
  • opening the pass table also moves any EXISTING pass values on
    that operation up into it, and the footer says how many moved.
The tickbox is PER OPERATION, so one program can hold operations
that behave both ways. Untick it on an operation where you really do
want a separate pass value; the other operations are unaffected. It
only appears on operations with 1 pass, because that is the only
place it can mean anything.
THE TOOLPATH DOES NOT CHANGE: the value that moves is the one the
engine was already using — only the second, disagreeing number
disappears. The move is a single Ctrl+Z step.
TWO EXCEPTIONS are not moved, because moving them really WOULD
change the path. Both are named in the footer with the reason:
  • Reach while "follow blank" is on for the operation — the
    pass value beats follow mode, the operation's Reach does not;
  • Angle while the operation is in RAW X/Z mode (Pass Angle empty)
    — the engine ignores an angle value there anyway.
Hand-drawn exit tails and break points are left alone; multi-pass
and finishing operations are not affected at all. With the box
unticked that operation behaves exactly as it did before.


COMPARE PASSES (Compare ⇄ — why is THAT one different?)
════════════════════════════════════════════════════════════════
The Pass Table shows one operation. When two passes ought to behave
the same and don't, the difference is usually somewhere else — so
Compare puts any TWO passes side by side, from ANY two operations,
forward against reverse included. Program-tab toolbar, or the
operation right-click menu.

Each side is picked in TWO steps: choose the OPERATION, then the
pass inside it. The operation list shows its pass count and marks
reverse and switched-off operations. Changing the operation keeps
the pass number where it fits, so stepping across operations to
compare their pass 3 does not send you back to pass 1 each time.
An operation with a single pass (cutting, bending, count 1) shows
its pass box greyed - there is nothing to choose.

Two sections, because the answer can be in either:
  • EFFECTIVE (this pass only) — what that ONE pass runs: P1_Z, Extend,
    contact Z, Clearance, Angle, Reach, the exit endpoint, how many
    exit waypoints and break points it carries, and its warnings.
    Each number is tagged with WHERE it came from (operation field /
    fan / follow / ⭑pin) — two passes can show the same value for
    different reasons, and that is often the thing you are hunting.
  • OPERATION (all its passes) — everything the pass inherits
    from its operation: shape, P2 radius, the exit bow/arc/curl, feed, speed,
    tool, direction, retract, tool-change, tilt. A pass "acting
    strangely" is very often an op-level field nobody remembers
    setting.

Rows that DIFFER are marked ● (with the numeric difference where
both sides are numbers). "Only differences" hides the rest — usually
the fastest way to the answer. A value the operation does not store
is shown as its real fallback marked "(default)", so an unset field
and a field set to the same number are NOT reported as a difference.
A parameter that does not exist for that operation type shows "—".
Click any row for a plain-language explanation of both sides;
"Copy report" puts the whole comparison on the clipboard.

EDITING: double-click a value to change it, on either side. Two
things can happen, and the window always tells you which:
  • THIS PASS ONLY — written as a per-pass pin (⭑), exactly like a
    Pass Table edit. Available for P1_Z, Extend, Clearance, Angle
    and Reach on roughing operations — those are the only values
    the engine reads per pass.
  • THE WHOLE OPERATION — written into the operation field, so it
    changes EVERY pass of that operation. You are asked to confirm
    and told how many passes that is.
Edit an EFFECTIVE row and it is always a pin. Edit an OPERATION
row for one of the five pinnable fields and you are asked
which of the two you meant; for everything else there is only the
op-wide answer, and it asks you to confirm it.
Edits are staged (✎) and previewed live — nothing touches the
program until [Apply], which writes them all as ONE undo step.
[Cancel] discards them. Clearing a cell (empty value) removes the
pin, or removes the operation field so it returns to its default.


PASS DIRECTION (FORWARD / REVERSE)
════════════════════════════════════════════════════════════════
Each roughing or finishing operation has a Direction setting.
Forward (default) cuts in the normal direction. Reverse makes the
roller travel the inverse way (e.g. tip→root).

A REVERSE PASS IS THE FORWARD PASS DRIVEN BACKWARDS. That is the
whole rule. Every exit shape - exit arc, exit bow, the curl,
break points - does exactly what it does on a forward pass, with
nothing to switch on first. In a multi-pass operation the order
the passes are laid down stays the same; only each pass's travel
is reversed.

Set no exit shape and a reverse pass runs straight into the
mandrel and straight out again, which is what most reverse
passes want and is the default.

  CHANGED IN v1.022. Before this, a reverse pass IGNORED every
  exit shape: you could type an Exit Bow or an Exit Arc Angle and
  the machine still cut a straight leg. If you have a reverse
  operation with one of those fields set, saved and proven before
  v1.022, IT NOW CUTS THAT SHAPE. Open Help ▸ Why is my pass odd?
  - it lists every operation this affects by name. Nothing became
  unsafe (clearance is enforced as always), but the part changes.

  NO BACK PASS on a reverse operation. A back pass is the return
  half of a forward pass run without stopping, so a reverse pass
  already is one. The tick does nothing there and the audit says
  so.


BACK PASS (RETURN STROKE)
════════════════════════════════════════════════════════════════
After each forward pass, an optional back pass returns the roller
toward the flange end. This irons out material, improves surface
finish, and reduces wrinkling.

The back pass follows the forward exit curve in reverse. Its
shape can be adjusted independently — a slight outward bow helps
the roller clear material on the return without catching.

Back passes double the number of toolpath lines and increase
cycle time. Use them where surface finish or material control
is critical.


ADDING AND ORGANIZING OPERATIONS
════════════════════════════════════════════════════════════════
The "+ Add ▾" dropdown adds a new operation of the chosen type
(roughing, finishing, cutting, bending).

The toolbar itself is intentionally small — it holds only Undo/Redo
(↶ ↷, at the far left), + Add ▾, Suggest, Tools…, Customize… and the
Advanced switch, plus the time readout. Every PER-ROW action
(Continue ⤵, Split, Unite, Reach⟲, Angle⟲, Pass Table, On/Off, Copy,
Delete, Batch, Library, Move ▲▼) lives on the RIGHT-CLICK menu of a
row. The bar automatically wraps onto a second line when the sidebar
is narrow or the screen is small, so Undo/Redo are never pushed out
of view.

Each operation can be turned ON or OFF without deleting it: select
it and press On/Off, or simply double-click the row. Disabled
operations show "—" in the On column and appear gray; they are
skipped by Calculate and never reach the G-code. Use this to keep
several alternative strategies in the list and compare them by
switching which ones are active. With several rows selected
(Ctrl/Shift-click), On/Off switches ALL of them: if any is on, all
go off; if all are off, all go on.

LOCK ⚿ — keep a tested row exactly as it is. Right-click the row →
Lock (several selected rows lock together). The ⚿ column shows which
rows are locked; clicking it just selects the row. With PLC auto-tune
on, locking takes a few seconds — the status bar says "Locking…"
and the window stays usable. The program saves the exact points
that row sends to the machine, and its settings. From then on
NOTHING else changes that row: not switching other rows on or off,
not PLC auto-tune, not another tolerance. Why: in PLC mode all
passes share one line budget, so turning half the rows off used to
give the other half more points and change their curves.
- A locked row is greyed out in the list and cannot be edited, but
  you can click it and read every value (the Pass Table opens view-
  only). Unlock it first to change it: right-click → Unlock, or the
  Unlock button above its fields.
- Lock freezes what an SCL export would send right now (the last
  calculation). Lock after you test, with the same rows on.
- A row must be switched on and calculated to be locked.
- The moves BETWEEN rows (retract, approach, tool change) are still
  calculated, so they connect to whatever comes before and after.
- ⚠ = locked but OUT OF DATE: unlocked, this row would now come out
  different (mandrel, tool, blank, an earlier row, or its own
  settings changed). The fields show why. Export still sends the
  LOCKED pass and asks you first. Exception: if the pass COUNT
  changed, the lock cannot be used and the new passes are sent.
- The 3D view shows the calculated pass, not the locked one. When
  the row shows ⚿ (not ⚠) the two are the same pass.
- Copies, presets and Library entries start UNLOCKED.
- Only the PLC recipe (SCL) is locked. The .nc file is the full-
  resolution reference and is never locked.
- Loading a DIFFERENT mandrel model with locked rows asks first:
    ☑ Clearance  — the locked passes move onto the new mandrel
                   surface and are locked again. Their settings and
                   PLC tolerance stay as tested.
  The window also says what the Blank radius will be (it is chosen
  in the Process & Visual tab, not here).
  Reach stays as tested, EXCEPT in rows with "Reach follows blank"
  on: there reach is the distance to the blank edge, so with
  Clearance ticked it follows the new mandrel and the Blank radius.
  Or "Unlock them and load", or Cancel. Without Clearance the locked
  rows keep sending the OLD model's passes — they can hit the part.
  Rows that are switched off cannot be recalculated, so they are
  unlocked.

"Copy" duplicates the targeted operations (the ☑ ticks if any are
set, otherwise the selected rows — same rule as Batch) and inserts
the copies right below the last target, selected and ready to
edit. One Ctrl+Z removes them. Use this instead of abusing "Save
as Default" for copying.
A named operation's copy is NUMBERED: "Rough" becomes "Rough 2",
then "Rough 3". A name that already ends in a number carries on
from it ("Rough 1" -> "Rough 2", never "Rough 1 2"), and the
number skips any already in use. Copies of an unnamed operation
stay unnamed. Names already saved in your programs are untouched.

Operations can be given a NAME ("Name" field at the top of the
property editor, or right-click → Rename…). The name replaces the
type text in the list; leave it empty to show the type again.
Names are labels only — they never affect the toolpath.

RIGHT-CLICK on any row opens a context menu with the row actions:
Rename, Copy, On/Off, Reset to factory defaults, Continue ⤵,
Split, Unite, Reach⟲, Angle⟲, Pass Table, Batch, Move up/down,
Move to #…, Delete and the operation Library. This menu is now the
primary place for these actions — they were removed from the toolbar
to keep it compact and always fit on screen.

REORDERING operations: besides Move up/down (one row at a time), you
can DRAG A ROW and drop it where you want — a blue line shows where it
will land. To reach a position that is off-screen (e.g. move row 20 up
to row 2), keep holding the drag and SCROLL with the mouse wheel to
bring the target into view, then drop. If several rows are targeted
(☑ ticks or a multi-row selection) and you grab one of them, the whole
block moves together. For an exact spot, use right-click → Move to #…
and type the target line number. All of these are one Ctrl+Z to undo.

UNITE is the opposite of Split: select two or more operations and it
combines them into one, taking the first pick's slot. They do NOT
have to be next to each other — if you pick operations with others
between them, those in-between operations are kept and slide to AFTER
the united operation. It only unites operations of the SAME type and
SAME tool. When the selection is the adjacent chunks of an earlier
Split, the union reproduces the original operation EXACTLY and applies
silently.

When the operations DIFFER, a resolver dialog opens so YOU decide how
each conflicting field is combined — one row per conflict with a
drop-down:
  • Start / End Z — the united operation spans the whole range; a Z
    choice only appears if your picks are out of Z order (then Min /
    Max recover the true extent).
  • Pass Angle / Reach / Tilt (values that change across passes) — keep
    a Ramp (first → last) or collapse to First / Last / Average.
  • Clearance and every other differing setting — First / Last /
    Average.
The default for every row reproduces the automatic merge, so just
press OK to accept it. Remember a single operation holds ONE clearance,
shape and tool and ramps the rest linearly, so uniting genuinely
different operations is a summary, not a lossless join — review the
result. One Ctrl+Z undoes a unite.

ESCAPE HATCH — factory defaults: "+ Add ▾" normally copies your
last "Save as Default" preset, so a preset polluted by experiments
produces polluted "new" operations. The dropdown's lower section
("— factory clean") adds an operation with CLEAN built-in defaults,
ignoring the preset. Right-click → "Reset to factory defaults"
does the same to an EXISTING stuck operation: all parameters are
replaced (pins, follow mode, fans dropped), while type, name and
on/off state are kept. Both are one Ctrl+Z step. Your saved preset
itself is untouched — overwrite it with "Save as Default" on a
clean operation when you want new defaults.

The "Real End Z" column shows where each operation's LAST pass
actually reaches in Z — its deepest contact point (P2), taken from
the path generator when the toolpaths are calculated. This differs
from "Zone End Z": the
p2_z_extend parameter pushes the last pass PAST the planned zone
end, so Real End Z = Zone End Z + p2_z_extend (for roughing). It is
in the same Z reference as Zone Start/End Z, so you can chain the
next operation from it directly. It shows "—" until the toolpaths
are calculated.

The planned "Zone Start Z" / "Zone End Z" columns (the Start Z /
End Z you set on each operation) can be added via Customize… (tick
them as Column). If the table has many columns, use the horizontal
scrollbar under it to reach the ones on the right.


UNDO / REDO (↶ / ↷ BUTTONS, Ctrl+Z / Ctrl+Y)
════════════════════════════════════════════════════════════════
Every operation-LIST action can be undone: Split, Unite, Delete,
Move ▲▼, + Add, Continue ⤵, Reach⟲, Angle⟲, On/Off and inserting
suggested operations. Undo (↶, Ctrl+Z) restores the operation
list exactly as it was before the last such action; Redo (↷,
Ctrl+Y) re-applies an undone action. Up to 50 steps are kept —
when full, the oldest is dropped silently.

What is NOT tracked: values typed into the parameter fields of
the property editor. Those are quick to correct by hand, and
Ctrl+Z pressed while typing in a field is deliberately ignored so
it never reverts the operation list under you.

Doing any new list action clears the Redo history (the standard
editor rule). The history is per session and per project: loading
a project clears it. After an undo/redo the toolpaths recalculate
automatically only if Auto-Calculate is on — otherwise press
Calculate as usual.


BATCH EDIT (right-click → Batch… + ☑ COLUMN)
════════════════════════════════════════════════════════════════
Change ONE parameter on MANY operations in a single step — e.g.
add 2 mm to the Start Z of five operations at once, instead of
selecting and editing each one.

Choosing the target operations, two ways:
  - Click the ☑ cells in the table's first column to tick
    operations (clicking the cell only toggles the tick — it does
    not change the row selection or fire On/Off). Click the ☑
    COLUMN HEADER to tick every row at once (click again to clear).
  - Or simply select several rows with Shift/Ctrl+click, or press
    Ctrl+A to highlight all of them.
Ticks win when any are set; otherwise the selection is used. The
right-click → Batch… item enables at 2+ targets and shows the count.

This same target rule now drives Delete and Move ▲▼ too: the
right-click → Delete (or the Delete key while the list is focused)
removes EVERY targeted operation (it asks for confirmation when 2 or
more are targeted), and Move up/down shifts the whole target set
together as one block. Both are one undo step.

In the dialog: pick the parameter, the mode — "+= add" (add a
constant), "= set" (assign a value), "×= scale" (multiply) — and
type the value. The preview table shows every target operation's
old → new value LIVE as you type; nothing is written until Apply.
Rows where the parameter doesn't apply (wrong operation type, or
no base value for +=/×=) are greyed out and skipped.

The whole batch is ONE undo step: a single Ctrl+Z reverts all of
it. EVERY field can be batched — numbers, on/off boxes and choice
lists (direction, pass shape, tool, retract order…), Point rows
included. On/off and choice fields can only be SET (a dropdown
instead of a typed value). The fields ticked "Batch" in Customize…
are your favourites: they are listed FIRST. Not offered: the row
name, and per-pass pins / hand-drawn exits. Choosing a tool also
sets each row's roller radius from the tool library. Locked rows
are never changed. Pass count is rounded to a whole number and
never drops below 1.

QUICK BATCH — "Change all selected"
════════════════════════════════════════════════════════════════
Select several rows (Shift/Ctrl+click). A switch appears above the
fields: "Change all selected (N)". It is OFF by default.
Switch it on: the field area gets an ORANGE border, and a change
you make in the open row's fields is copied to every selected row
that has that field. Only the field you actually change is copied
— the other fields of the other rows stay as they are.
- Rows without that field (e.g. back pass on a finishing row) and
  locked rows are skipped; the status bar lists the rows changed
  and the rows skipped.
- One change = one Ctrl+Z, the open row included.
- Values that a button computes per row (Reach⟲, Angle⟲,
  Continue ⤵, the Pass Table) are NOT copied.
- It only SETS the same value. For "+2 mm" or "×1.1" use Batch.
- Selecting a single row turns the switch off again.


OPERATION LIBRARY (right-click → operation Library)
════════════════════════════════════════════════════════════════
Save operations under NAMES and reuse them in any program — e.g.
three different roughing strategies, each with its own name.
Unlike "Save as Default" (one unnamed slot per type, used by
+ Add), the library holds any number of named entries.

In the dialog: "+ Save selected op" snapshots the operation
selected in the Program tab under a name you choose (same name =
overwrite after confirmation). "Insert ▸" (or double-click an
entry) adds a copy into the current program right after the
selected row; the dialog stays open so you can insert several.
Entries can be renamed and deleted. Inserting is one undo step.

The library lives in ops_library.json NEXT TO the program (exe)
— it is app-level, so it survives across programs and projects.
To share it with another PC, copy that file.

SAFETY: when an entry is inserted, its tool reach (r_tool) is
RE-SYNCED from the current tool library — an entry saved months
ago can never reintroduce a stale calibrated reach value.


CUSTOMIZE VIEW (Customize… BUTTON + Advanced CHECKBOX)
════════════════════════════════════════════════════════════════
Large programs expose dozens of parameters per operation, most of
which you rarely touch. Two controls tame this:

  - "Customize…" opens a window with one tab per operation type
    (Roughing / Finishing / Cutting / Bending / Point). For each parameter
    the type can use, tick "Column" to add it as a column in the
    operations table (so you can compare operations at a glance),
    and/or "Advanced" to hide it from the property editor. A
    parameter can be basic for one type and advanced for another.
    A third "Batch" checkbox marks FAVOURITES: they are listed
    first in the Batch dialog (every field is offered anyway;
    "—" means the field cannot be batch-edited — the row name). A "Border" dropdown draws a
    colored rectangle around that parameter's LABEL in the property
    editor (Red / Green / Blue / Orange / Purple / Yellow, or "—"
    for none) — a visual flag to point another user at the
    parameters that matter for this program. It borders only the
    label text, never the input box, and never changes any value.

  - A "Column Order" tab sets the LEFT-TO-RIGHT order of the
    operations table. It is a single global order (the table is
    shared by all operation types), shown as a strip of column
    chips reading left-to-right exactly like the real table. Click
    a chip, then move it with the ◀ / ▶ buttons; "Reset Order"
    restores the natural order. Use it to bring the columns you
    watch most (e.g. Clearance) to the front instead of scrolling
    right to them. The ☑ tick column always stays first, because
    the tick handling identifies it by position.

  - The "Advanced" checkbox in the toolbar is a global view switch.
    Off: the editor shows only the parameters NOT marked advanced —
    a short, clean form. On: every parameter is shown (the classic
    behaviour). It affects the view only.

Column choices, column order and basic/advanced tags are saved WITH the program
(.ssp), so each program remembers its own layout; the Advanced
switch is a single app-wide setting. IMPORTANT: hiding a parameter
never changes its value and never changes the toolpath — a hidden
field still feeds path generation exactly as before. This is only
about what you see, not what the machine does. A cell that shows
"—" in the table means that parameter does not apply to that
operation type. New programs start from sensible defaults.


TOOL CHANGES DO NOT STOP THE SPINDLE
════════════════════════════════════════════════════════════════
The turret indexes with the part still turning. The roller is
retracted to the tool-change point first — that is the clearance
that matters, and it is unchanged.

The new operation's speed is commanded just BEFORE the turret
moves, so the spindle has the whole tool change plus the
approach to reach it and is at speed when the first cut starts.
Before, the program stopped the spindle and restarted it at
every tool change, costing a spin-down and a spin-up each time
for no benefit on an automatic turret.

If a machine ever ships with a turret changed by hand, this must
go back to stopping the spindle.


A SPINDLE SPEED OF ZERO IS WARNED ABOUT
════════════════════════════════════════════════════════════════
If an operation's Speed is 0 (or below 10 RPM), the recipe tells
the machine to run that operation at zero RPM — the part stands
still for the whole pass. On a cut or a bend that is almost
never what you want.

Exporting now lists those operations and asks whether to carry
on. It is a warning, not a block: if you really do want it, say
yes. Note that clearing the Speed box does NOT give you zero —
it falls back to the general speed setting. A zero is a number
someone typed.


THE SPINDLE IS ONLY COMMANDED WHEN THE SPEED CHANGES
════════════════════════════════════════════════════════════════
Operations that run at the same speed as the one before them no
longer repeat the command — the spindle is already turning at
that speed, so the line did nothing except use up part of the
recipe's 1000-line budget. One real program spent 25 of its 205
lines that way; another spent 15 while sitting at 999 lines.

Every genuine speed change is still commanded, and a tool change
always re-commands the speed even if the number is unchanged.
In the .nc file a skipped line leaves a "(Spindle already at
S800)" comment, so you can see it was deliberate.


SPINDLE SPEED — RPM ONLY
════════════════════════════════════════════════════════════════
Speed Mode offers RPM only. CSS (constant surface speed, G96) is
switched off: the PLC recipe has no CSS mode — a recipe line
carries a fixed RPM target — so a surface speed in m/min was
being sent to the machine as if it were RPM. 200 m/min ran as
200 RPM, with nothing on screen saying so.

Nothing about your machine changed. Older operations saved with
CSS keep their number and now show it as RPM, which is what they
have always run. Enter the spindle speed you want in RPM
(typically 300–2000). The recipe caps at 2550 RPM.


OPERATION SUGGESTER (✨Suggest BUTTON)
════════════════════════════════════════════════════════════════
The Suggest button proposes a roughing + finishing sequence from
the loaded mandrel profile and a material table. It estimates:
  - roughing pass count from the part's total wall angle,
  - the pass-angle fan: it starts at 90° + one material angle
    increment and ends at 90° + the wall angle, i.e. with the
    sheet lying ON the wall. 90° means flat. The fan used to end
    at a fixed 180°, which is right only for a cylinder — on
    anything shallower it aimed the last exit back over the part.
  - approach arm X0 / Z3, pass shape linear_approach, step 0.5 —
    the geometry the shop's own programs use. linear_approach
    also pins the approach to vertical, which is what makes the
    pass-angle numbers above mean what they say.
  - "Follow the sheet" ON at factor 1.0, so each pass reaches the
    blank edge actually left instead of a fixed length,
  - spindle RPM from the material surface speed,
  - feeds (mm/min) from the material's mm/rev values,
  - back pass on/off (ironing stroke when the wall is steep
    enough that flange wrinkling is a risk),
  - a blank diameter estimate by surface-area equivalence.

The preview includes a "WHY THESE VALUES" section explaining each
number in one line, plus warnings (spinning ratio, RPM/feed
clamps, workspace). Nothing is inserted until you press
"Insert as new operations" — the proposal is appended to the
operation list, where you can edit or disable it like any other
operation. Suggestions come from generic cold-spinning
heuristics: treat them as a starting point, then Calculate,
check clearances and simulate as usual. The numbers (angle per
pass, speeds, feeds, ratio limits) live in materials.json next
to the program and can be tuned per machine and material.


TOOL LIBRARY — SHARING TOOLS BETWEEN PCs
════════════════════════════════════════════════════════════════
Each operation picks a roller from the Tool library (Tools…
button). A tool stores its calibrated reach (r_tool) AND its 3D
STEP geometry. Geometry now travels automatically: when you add a
tool and browse to its STEP file, the program copies it into a
tool_geometry/ folder next to the app and names it after the tool
ID (e.g. tool_geometry/T0103.STEP). It is then found by ID on any
machine — so a git pull, or a copied exe, brings the tools ready
to use, with no re-adding and no broken file paths.

To move tools between PCs outside git, use Export Library… /
Import Library… in the Tool window. Export writes one .zip holding
tools.json + every tool's STEP file; Import copies the geometry in
and merges the tools (asking before overwriting any that share an
ID). NOTE: r_tool is a calibrated, machine-specific number — after
importing tools from another machine, re-check calibration for
your own setup.


TOOL-CHANGE POSITION (per operation)
════════════════════════════════════════════════════════════════
When an operation needs a different tool than the one before it,
the machine retracts and M6 rotates the turret. EVERY operation type
has a Tool Change setting — roughing, finishing, cutting and bending
alike — that controls WHERE that retract goes:

  Global (home)        Retract to the machine home / Program Start.
                       This is the default and the safest choice.
  Absolute X/Z         Retract to an explicit point you type in.
  Relative to last     Retract to an offset (ΔX / ΔZ) from the
                       previous pass's FORMING end (its last cutting
                       point, before the automatic per-pass retract) —
                       handy for a quick change close to the work.

Axis directions: X is the RADIAL axis — a larger X moves the roller
further OUT, away from the part. Z is the AXIAL (lathe) axis — a
larger Z moves in the +Z machine direction (toward the mandrel top).
Note that increasing Z alone does NOT move away from the part; it
just slides along the axis, so mind the mandrel profile.

Move order: by default the retract goes Z first, then X — this
clears the part axially before traversing radially. Tick
Simultaneous XZ to move both axes together in one diagonal rapid
(faster). A diagonal can cut across a convex corner, so use it only
where the straight line to the point is clear.

It only matters on an operation whose tool differs from the one
before it; the first operation always homes.

Simulation cue: during playback the sim pauses briefly at every
tool change and shows a yellow banner (outgoing → incoming tool)
with a pulsing marker at the change point, so a fast run doesn't
hide where the swap happens.

SIMULATION TIMING
Playback is timed by the program's real rates, not by point count:
each cutting pass plays at that operation's own feed, so a slow
contact-feed finish looks slow next to a fast rough and a short
(2-point) straight-line finish no longer whips through. Rapids play
at the machine's rapid-traverse rate — set it in Machine ▸ Program
Start / Retract ▸ 'Rapid Rate (mm/min)'. That value only times the
simulation; it is never written into the exported program.

Sim Speed is a typed × multiplier — enter any value (0.25, 5, 50…)
or step it with the arrows. 1× plays in the real process time; 2×
takes half. The 'Process time' line shows the real machining time
(at 1×) and the scaled playback time at your chosen multiplier.

HOW THE COLLISION CHECK WORKS
After Calculate, a custom tool-change point is checked two ways:
  1. Clearance AT the point — the radial distance from the roller
     (plus its radius) to the outermost part/blank surface at that
     Z. M6 rotates the turret here, so a small value means a tool
     could strike the part as it swings in.
  2. Clearance ALONG the move — the retract path is sampled and the
     closest approach to the part is measured. The move starts at
     the part, so only a NEGATIVE value matters: it means the path
     (typically a Simultaneous-XZ diagonal) dips into the part.
Either one trips a warning. It is a geometric radial check against
the mandrel/blank profile — it does NOT model the exact shape of
the OTHER tools on the turret, so treat it as an aid, not a
guarantee, and keep generous clearance. The warning is advisory
only; the toolpath is never changed. Move the point further OUT in
X, clear of the blank in Z, or turn Simultaneous XZ off to clear it.


PASS RETRACT (per operation)
════════════════════════════════════════════════════════════════
After each pass the roller retracts by an X/Z offset before the next
move. This is set PER OPERATION — every operation (roughing,
finishing, cutting, bending) has its own Retract X / Retract Z field.
There is no global retract any more: each operation owns its value,
so different operations can retract differently. New operations
default to 50 mm; leaving a field empty also means 50 mm. Existing
programs are migrated automatically, so every operation keeps the
retract it had before. The 3D simulation and the exported G-code use
the same value, so what you see is what the machine runs.

The SIGN does not matter: a retract only ever means "pull the roller
off the work", so you set the DISTANCE and the machine decides the
direction — +X when the roller runs on the positive side of the
mandrel, -X when it runs on the negative side. Typing 10 or -10 gives
the same move.

Before v1.015 this was not true of the exported program: the 3D view
always pulled away, but the .nc used the sign literally, so on a
negative-side machine a POSITIVE retract sent the tool toward the part
while the simulation showed it clearing. If you have ever worked
around this by typing a negative number, your programs are unchanged
— the number you typed already pointed the right way.

NO RETRACT AT THE MANDREL END (reverse passes and back passes)
A reverse pass, and a back pass, end at the mandrel end of the pass,
and the next forward pass usually starts right there (0–10 mm away).
Normally the roller still retracts and comes straight back: two extra
stops and an air trip. Tick "No end retract" on that operation
(right under Retract X / Retract Z; shown only on reverse operations and
operations with a back pass; OFF by default) and that retract is replaced by one short SLOW
feed line to the next pass start — or no line at all when it is the
same point. The roller stays on the sheet there.

It is only done when EVERY condition holds; otherwise the normal
retract stays: the next pass is a forward roughing pass; no tool,
spindle-speed or feed-mode change, no Point operation and no custom
command on that pass (e.g. M41) in between; the distance is within
"Max link (mm)" (default 15 mm); and the link line never passes closer
to the part than its two ends. The last pass of the program always
retracts. The cut lines themselves never change. In the 3D view a link
is a short solid grey line instead of an orange dashed retract.

STOP SHORT (mm) — end the stroke that comes BACK early
Some strokes travel out to the blank edge, and some come back toward
the mandrel. This number only touches the ones that come BACK:

  back pass    runs P3 → the mandrel wall. Trimmed.
  reverse pass runs P3 → the far end of the straight arm. Trimmed.
  forward pass runs out to the blank edge. NEVER trimmed — use Reach
               or the blank factor for that end.

Type 10 and the inward stroke stops 10 mm before where it would have
ended, measured ALONG the path (so a bowed or curled exit still gets a
true 10 mm). Empty or 0 = off, which is the default, so no existing
program moves. The field appears only on operations that have an
inward stroke, with a grey reminder under it.

With "Swap forward and back" ticked the two strokes trade places, and
the trim still follows the one going INWARD — not simply the second
one.

On a reverse pass you can also end early by shortening P1 Z, the
approach arm. The difference: the arm length also caps the P2 fillet,
so past a point it quietly shrinks your corner radius. Stop short
leaves the corner alone.

Two things it refuses to do. A trim longer than the stroke is NOT
applied — the pass runs full length and the program reports it, rather
than shipping a stub. And it switches off "No end retract" for that
operation, because a trimmed pass no longer ends at the mandrel, which
is the one thing that option depends on.

START FROM LAST — begin a pass where the last stroke stopped
Tick this and the operation's FIRST pass begins where the previous
stroke ended, instead of down at the mandrel. It is an ordinary pass
in every other way — same angle, same reach, same curve, same P2
radius. The engine builds it as usual and then removes the part
before that point. What is left starts out in the sheet and runs
to P3.

You do not type the point. It is read from wherever the roller was
when the previous stroke finished.

THE PASS IS MOVED to meet it. The program works out the Start Z that
makes the pass run through that point and uses it — the number you
type is only a starting guess. Whatever you type, the pass lands in
the same place, the one the previous stroke decides. The shift is
printed in the pass-info box, so it is never silent.

That also means the previous stroke now decides where this pass
touches the mandrel. Change "Stop short" on the operation before it
and this pass moves up or down the wall with it.

Whatever is left over after the move — a fraction of a millimetre —
is closed by starting the pass at the point itself and joining its own
line with one short move.

Why closest, and not simply the same X: a back pass is not the forward
pass reversed. Give it a bow and it rides several millimetres off that
line, so the same X sits somewhere quite different.

Only the FIRST pass is cut: in a 3-pass operation, passes 2 and 3
begin at the mandrel as they always did. The grey note under the box
says so.

Put together with "Stop short", the two draw the letter M:

  operation 1   forward pass            out to the blank edge
                back pass, stopped      part way back
  operation 2   forward, cut            out again from there
                back pass               all the way in

A cut pass is all exit leg — its approach arm and its P2 corner were
removed — so its point count is set by "Exit Max Points", not by
"P2 Max Points". The corner that one governs is no longer there.

Two things it will not do. If nothing ran before the operation there
is no point to start from; and if the pass passes nowhere near that
point, the cut cannot be made. Either way the pass runs whole and the
program says so, rather than quietly doing nothing.


CALCULATE
════════════════════════════════════════════════════════════════
After any change to operations or parameters, press Calculate to
rebuild all toolpaths. The 3D view does not update automatically
(unless Auto-Calculate is on). Always calculate before exporting.
""",
        "TR": """\
OPERASYOn TÜRLERİ
════════════════════════════════════════════════════════════════
Kaba (Roughing)      Ana şekillendirme pasaları. Rulo, malzemeyi
                     birden fazla paso boyunca mandrel'e doğru
                     kademeli olarak iter. Her paso biraz daha yaklaşır.
                     Kaba pasolar malzeme hareketinin büyük bölümünü
                     gerçekleştirir.

Bitirme (Finishing)  Son yüzey pasaları. Rulo, mandrel profilini
                     yakından takip eder, kalan boşluğu kaldırır ve
                     yüzeyi düzeltir. Kaba işlem tamamlandıktan sonra
                     kullanılır.

Kesme (Cutting)      Malzemeyi çizen veya kesen tek bir paso.

Bükme (Bending)      Parçanın kenarındaki flanş veya kenarı büken
                     tek bir paso.

Nokta (Point)        Paso DEĞİLDİR: makine yazdığınız tek bir
                     konuma gider ve durur. Ruloyu park etmek, bir
                     aparattan uzaklaşmak veya takımı SİZİN
                     seçtiğiniz yerde değiştirmek için kullanın.

NOKTA OPERASYONU  (bir konuma git)
════════════════════════════════════════════════════════════════
Diğer bütün operasyonlar eksenleri ancak bir paso yaparken, yan
etki olarak hareket ettirir. Nokta, sadece hareket eden tek tiptir.

  Neye göre          konumun neye göre ölçüleceği. Aşağıya bakın.

  Eksen sırası       iki eksenin nasıl gideceği:
                       İkisi birlikte  tek çapraz hareket (varsayılan)
                       Önce X, sonra Z  X tamamen gider, sonra Z
                       Önce Z, sonra X  önce Z gider, sonra X
                     Hareketi bölmek BİR reçete satırı fazladan
                     yer; uzun programlarda 1000 satır sınırına
                     karşı bu önemlidir.

  Hızlı (G0)         işaretli (varsayılan) = hızlı gider.
                     İşareti kaldırırsanız bu operasyonun Besleme
                     hızıyla gider — bir aparata tam hızla
                     çarpmak yerine yavaşça yanaşmak için.

  Takım              Noktaya bir ÖNCEKİ operasyondan FARKLI bir
                     takım verirseniz takım değişimi burada, sizin
                     seçtiğiniz yerde olur; son pasonun rastgele
                     bittiği yerde değil.

Noktanın geri çekilmesi YOKTUR, bilerek. Geri çekilme hareketten
SONRA çalışır, yani az önce istediğiniz konumu hemen bozardı. Bir
noktadan kontrollü ayrılmak için ikinci bir Nokta ekleyin — böylece
bir alanın içinde saklanmak yerine operasyon listesinde görünür.

Nokta takım yolu üretmez ve paso sayılmaz: pas tablosunda çıkmaz,
uydurulacak bir erişim/açısı yoktur, bölünemez ve birleştirilemez.
3B görünümde gittiği konumda GRİ bir ÜÇGEN olarak görünür.

KONFORMAL KLR — VE DEĞERİ NEREDEN GELİR
════════════════════════════════════════════════════════════════
"Konformal Klr", temas noktası P2'yi saf radyal yerine mandrel
YÜZEY NORMALİ boyunca yerleştirir; eğimli duvarda rulo-sac
boşluğunu doğru tutan budur. Bitirme her zaman böyle çalışır;
kabada ise bir seçimdir.

Bu seçimin İKİ değil ÜÇ durumu vardır:

  işaretli        bu operasyon konformal çalışır.
  işaretsiz       bu operasyon saf radyal çalışır.
  (genel ayardan) operasyonun kendi ayarı yoktur; İşlem
                  sekmesindeki "Konformal Yol – Kaba" kutusunu
                  izler. Kutu GERÇEKTE ne çalışacağını gösterir,
                  yanındaki gri not da değerin devralındığını
                  söyler.

Kutuyu bir kez değiştirdiğinizde operasyon devralmayı bırakır:
o andan sonra kendi değerini korur ve genel ayar onu artık
oynatmaz. Bu bilinçlidir — ama şu anlama da gelir: genel ayar
AÇIKKEN kutuyu açıp tekrar kapatmak ETKİSİZ DEĞİLDİR. Operasyonu,
eskiden genel ayarı izlediği yerde açıkça KAPALI bırakır ve pas
normal-izdüşümlü yerleşimden radyal yerleşime geçer.

Eğimli bir yüzeyde bir pasın standoff'u sebepsiz değişmiş
görünüyorsa, ilk bakılacak yer burasıdır.

NOKTA NEYE GÖRE ÖLÇÜLÜR
════════════════════════════════════════════════════════════════
PASO sabit bir konum gibi çalışmaz. Pasoya Bölge Başlangıç Z'sini
verirsiniz, X'i program parçadan hesaplar:

    X = o Z'deki mandrel yarıçapı + takım yarıçapı + sac + boşluk

Yani paso parçayı TAKİP EDER. Mandrel veya sac kalınlığı değişince
bütün pasolar onunla birlikte kayar. Sabit bir Nokta kaymaz.
"Neye göre" seçeneği Noktaya da aynı davranışı kazandırır:

  Sabit konum           Nokta X / Nokta Z aynen yazdığınız gibi
  (varsayılan)          kalır, asla kaymaz. Nokta X MAKİNE X'idir
                        — DRO'da okuduğunuz sayı, kesme/kıvırma
                        alanları gibi. Parça yarıçapı DEĞİLDİR.

  Mandrel yüzeyi        Nokta Z ve bir BOŞLUK yazarsınız; X parçadan
                        hesaplanır, tıpkı bir paso gibi. Boşluk 0 =
                        saca temas ediyor; takım yarıçapı ve sac
                        kalınlığı zaten sayılmıştır. Hesaplanan X
                        alanın altında gösterilir, DRO ile
                        karşılaştırabilirsiniz. Nokta Z mandrelin
                        dışına düşerse UYARI çıkar: orada yarıçap
                        okuması kırpılır, yani X kastettiğiniz sayı
                        olmaz.

  Önceki pasın sonu     Önceki pasın KESMEYİ bitirdiği yerden ΔX /
                        ΔZ — geri çekilmesinden ÖNCE. (Geri çekilme
                        çıpa değildir: G-code tarafında onun
                        karşılığı yok, kullanılsaydı 3B görünüm ile
                        program birbirini tutmazdı.)

  Program Başlangıcı    Makinenin Program Başlangıcı noktasından
                        ΔX / ΔZ. Home ayarını takip etmesi gereken
                        park konumları için.

ΔX yazdığınız işareti KORUR: +20 her iki rulo tarafında da X'i
artırır. (Geri Çekilme X'ten farklı: orada işaret YOK SAYILIR ve
yön makineden gelir — geri çekilme "uzaklaş" demektir, Nokta ise
nişan aldığınız bir konumdur.)

KESME / KIVIRMA GEOMETRİSİ  (Başlangıç X/Z → Bitiş X/Z)
════════════════════════════════════════════════════════════════
Her iki tip de tek bir düz besleme çizgisidir. İKİ ucu da siz
girersiniz:

  Başlangıç X / Z    besleme hareketinin başladığı nokta. Takım
                     buraya hızlı (G0) gelir, buradan itibaren
                     besleme hızında ilerler.
  Bitiş X / Z        besleme hareketinin bittiği nokta.

Saf radyal dalma için Başlangıç Z = Bitiş Z bırakın; flanş boyunca
eğik veya eksenel bir kıvırma için farklı verin. Operasyonun Besleme
değeri bu çizginin besleme hızıdır.

Geri Çekilme X / Z artık roughing ile birebir aynı davranır:
hareket BİTTİKTEN sonra takımı uzaklaştırır, hareketin uzunluğunu
ETKİLEMEZ.

MAKİNE SIFIRI — HMI'daki sayıları yazın (2026-11-05)
════════════════════════════════════════════════════════════════
HMI eksenleri MAKİNE SIFIRINDAN ölçer. CAM mandrel merkezinden
ölçer. Bu yüzden jog yapıp HMI'da okuduğunuz bir noktayı buraya
yazmadan önce küçük bir hesap gerekiyordu.

Kesme, Kıvırma ve Nokta'da artık "Neye göre" var:

  Mandrel merkezi (CAM)  eski yol (varsayılan).
  Makine sıfırı (HMI)    X ve Z'yi HMI'da gördüğünüz gibi yazın.
                         Jog yapın, okuyun, kopyalayın. Aynı
                         sayılar makineye aynen gider.

Çeviri Makine sekmesindeki ayarları kullanır (orijin, eksen yönü,
ofset). Kalibrasyon makineye giden sayıları DEĞİŞTİRMEZ; sadece
3B görünümde noktanın mandrele göre nerede çizileceğini belirler.

Alanların altındaki gri satır aynı noktayı diğer sistemde gösterir.
"Neye göre"yi değiştirmek sayıları sizin için çevirir; takım yine
aynı yere gider.

⚠ Makine sıfırı konumu MAKİNEYE sabittir. Mandreli değiştirirseniz
paslar yeni parçayı takip eder ama bu operasyon yerinde kalır.
Mandrel değişiminden sonra kontrol edin.

Toplu düzenleme "Neye göre"yi değiştiremez, çünkü sayılar
çevrilmezdi. Operasyon düzenleyicide değiştirin.

ÇEKİLME SIRASI  (hangi eksen önce hareket eder)
════════════════════════════════════════════════════════════════
Geri çekilme pastan SONRA, pasın bittiği noktadan başlar. Geri
çekilmesi olan her operasyon tipi nasıl ayrılacağını seçebilir:

  İkisi birlikte   tek çapraz hareket. Varsayılan; bu ayar yokken
                   her program böyle çalışıyordu.
  Önce X, sonra Z  önce parçadan kalk, SONRA boyunca git.
  Önce Z, sonra X  önce parça boyunca git, SONRA kalk.

⚠ ÖNCE Z PARÇAYI ÇİZEBİLİR. Geri çekilme, rulo daha iş parçasının
ÜZERİNDEYKEN başlar; önce Z hareket ederse rulo kalkmadan önce tüm
Z ofseti boyunca yüzeyi sürterek gider. Önce X, gitmeden önce
kaldırır — hareketi bölmenin güvenli yolu budur. Program uyarır
ama ENGELLEMEZ: kendi düzeneğini ölçmüş biri bunu bilerek
isteyebilir.

(Takım değişimi geri çekilmesi önce Z gider ve sorun değildir:
oraya gelindiğinde pas geri çekilmesi ruloyu zaten kaldırmıştır.
Aynı sıra, tamamen farklı başlangıç noktası.)

Hareketi bölmek reçetede geri çekilme başına BİR SATIR fazladan
yer. 250 paslık bir programda bu 1000 satır sınırına karşı 250
fazladan satır demektir — uzun bir programda buna karar vermeden
önce SCL dışa aktarma penceresindeki kapasite sayısına bak.

X değerleri takım referans noktasının MAKİNE X'idir (DRO'da okunan
değer) — temas noktası r_tool kadar daha içeridedir. Mandrel yüzey
yarıçapı DEĞİLDİR.

v1.015 ÖNCESİ: bu op'larda sadece "Z Pozisyonu" + "Dalma X" vardı ve
başlangıç noktası gizliydi — motor onu Dalma X + Geri Çekilme X
olarak türetiyordu, yani geri çekilme alanı sessizce kat edilen
mesafeyi belirliyordu. Eski reçeteler yüklenirken dönüştürülür ve
takım yolları birebir korunur.


ÇOKLU PASOLAR NASIL ÇALIŞIR
════════════════════════════════════════════════════════════════
Kaba için: toplam yaklaşma derinliği paso sayısına eşit bölünür.
1. paso en hafif temaşı yapar; son paso hedef derinliğe ulaşır.
Sayıyı artırmak daha küçük adımlar demektir — paso başına daha az
kuvvet, daha iyi yüzey kalitesi, daha uzun çevrim.

Sabit başlangıç süpürme (Pas Tablosunda oluştur): normalde her kaba
pasın temas noktası mandrelde YUKARI adımlar — 1. paso Başlangıç Z,
son paso Bitiş Z yakınında, her biri ayrı bir dilim. Pasların
SABİT bir başlangıçtan büyümesi için Pas Tablosunu açın (op'a sağ
tık) ve doldurma yardımcılarını kullanın: "Hepsine ata → Kök Z" her
pasın başlangıcını aynı Z'ye sabitler, sonra "Kademeli → Uzatma" her
pası bir öncekinden biraz daha uzağa çıkarır. Sonuç: sabit başlangıç,
büyüyen süpürme — ve istediğiniz tek pası elle ince ayarlayabilirsiniz.
(Bunlar pas-başına pinlerdir; pinli op Böl/Birleştir'de bir özet olur —
Pas Tablosuna bakın.)

Bitirme için: her paso mandrel profilini belirli bir boşlukta takip
eder. Birden fazla bitirme pasası bu boşluğu sıfıra (gerçek parça
kalınlığına) indirir. Gereken yüzey kalitesine göre 1–3 bitirme
pasası kullanın.


KADEMELİ AÇI VE UZUNLUK (pas başına P3 çıkış şekli)
════════════════════════════════════════════════════════════════
Çıkış noktası P3, temas noktasından bir yönde (açı) uzanan bir
uzunluk (reach) olarak tanımlanır. Pas Açısı tanımlıysa, pas başına
iki bağımsız yelpaze kullanılabilir:

  • Kademeli Açı — çıkış YÖNÜNÜ paslar boyunca ilk pasın Pas
    Açısından Yelpaze Bitiş Açısına doğru çevirir.

  • Kademeli Uzunluk — çıkış UZUNLUĞUNU paslar boyunca mevcut P3
    uzunluğundan Uzunluk Bitiş (mm) değerine değiştirir. Daha
    küçük bir bitiş değeri sonraki pasların strokunu kısaltır.

İkisi diktir ve birlikte çalışır: açı yönü, uzunluk uzunluğu
ayarlar. Paslar mandrelde yukarı çıktıkça şekillenmemiş flanş
küçülür; bu yüzden pas başına uzunluğu kısaltmak, hiçbir malzeme
modeli olmadan çıkışı blank kenarına yakın tutar. Her iki alan da
yalnızca Pas Açısı tanımlı ve paso sayısı > 1 iken görünür.


REACH KAYNAĞI VE ÇIKIŞ MODU (editörün Yol Şekli bölümü)
════════════════════════════════════════════════════════════════
Bir durum satırı operasyonun hangi ÇIKIŞ MODUNDA olduğunu gösterir:
  • AÇISAL (Pass Angle dolu): yön Pass Angle'dan, uzunluk
    Reach'ten gelir. P3 X/Z alanları YALNIZCA açık bir uzunluk
    kaynağı etkinken grileşir (Reach dolu veya Sacı-takip açık) —
    Reach BOŞKEN uzunluk hâlâ |P3|'ten gelir, alanlar
    düzenlenebilir kalır.
  • HAM X/Z (Pass Angle boş): P3 X/Z gerçek çıkış ofsetleridir;
    Reach girilirse bu vektörün boyunu, yönünü koruyarak verilen
    uzunluğa ölçekler.

"Reach kaynağı" Reach değerinin nereden geldiğini seçer:
  • Elle — kendin yazarsın.
  • Blank'i takip et — MOTOR, HER PASIN reach'ini o pasın kendi
    Z'sindeki kalan sac flanşından hesaplar; her çıkış sacın
    ucunu öper. Senin değerlerin ASLA üzerine yazılmaz: Reach
    alanı salt-okunur "oto ilk→son" aralığını gösterir; Elle'ye
    dönünce kendi sayıların aynen ortaya çıkar. İki değiştirici
    senindir: Sac çarpanı (×) ve Sac kaydırma (mm; örn. −5 =
    kenardan 5 mm önce dur); sonuç = flanş × çarpan + kaydırma.
    Progressive-Reach yelpazesi bu modda gridir (pas-başına
    takip onu zaten kapsar) ama işaretin ASLA değiştirilmez.
    Flanş modeli hesaplanamıyorsa (Blank Yarıçapı yok) mod
    açılmaz ve dürüstçe söylenir. Geçişin kendisi Ctrl+Z ile
    geri alınır.
    "oto ilk→son" aralığı ve altındaki satır SON hesaplamanın
    kendisinden gelir — her pasın gerçekten aldığı reach:
      "Blank yarıçapı 150.0 mm (elle girilen değer) için hesaplandı."
      "Blank takip reach'i: 70.0 → 52.3 mm (5 pas)."
    Turuncu "⚠ Pas 4, 5: blank bitti" = o paslarda blank tükendi
    (ya da sonuç minimumun altında kaldı), yerine normal reach
    kullanıldı. Turuncu "Blank yarıçapı şimdi …" = blank yarıçapı
    sonra değişti — Hesapla'ya basın.
    Böyle satırlar varsa her hesaplamadan sonra durum çubuğu
    bunu turuncu söyler ve bir uyarı onları listeler (yalnızca
    satırlar ya da blank yarıçapı değişince tekrar; "Bir daha
    gösterme" program yeniden açılana kadar susturur). Bu paslar
    satırın kendi elle girilen Reach'iyle — gri kutunun altında
    saklı değerle — çalışır; farklı bir Blank yarıçapı onları
    blank'i takip etmeye başlatıp reach'lerini değiştirebilir.
      2026-09-03'ten beri: flanş modeli sacın YANA ne kadar
      taştığını verir, ama strok yana değil ÇIKIŞ YÖNÜNDE
      gider ve aynı malzeme eğik dururken daha UZUNDUR. Artık
      bu fark ekleniyor, yani Sac çarpanı = 1.0 gerçekten
      "sacın ucuna değ" demek. Düz çıkışta hiçbir şey değişmez;
      fark pas açısıyla büyür (40°'de ~%6, 60°'de ~%14,
      90°'de ~%41). Daha önce operatörler bu eksiği çarpanı
      1.2–1.5 yaparak elle kapatıyordu — o programlarda çarpanı
      1.0'a geri çekmen gerekir. Makinede kanıtlanmış bir
      programı hiç oynatmak istemiyorsan operasyona
      `reach_blank_flat_legacy: true` koy, eski kısa strok döner.
  • "Doldur ⟲" (Elle modunda) — reach'i sactan BİR KEZ tahmin
    edip alana doldurur; Ctrl+Z ile geri alınır.

Reach girmek (veya blank'i takip / pas pinlemek) ayrıca çıkış BİTİŞ
noktasını clearance'tan bağımsız kılar (aynı reach + farklı
clearance = aynı mutlak bitiş konumu). Pass Diagram penceresi
(formül paneli) bu zinciri seçili operasyonun canlı değerleriyle
gösterir.


SPLINE KAVİSİ — spline paslar için aynı kavis (2026-11-02)
════════════════════════════════════════════════════════════════
Spline pasın kendi çıkış şekli ayarı yoktu: eğrisi sadece P1, P2
ve P3'ün yerine bağlı, bu yüzden daha yuvarlak yapmanın tek yolu
Pas Açısı'nı veya Reach'i değiştirmekti.

  • Spline Kavisi (mm) — spline'ın P2→P3 kısmını büker. P1, P2 ve
    P3 YERİNDE KALIR, yani Pas Açısı ve Reach aynı anlamı taşır.
    Eğri P2'den ve P3'e aynı yönde girip çıkar — temas noktasında
    yeni köşe olmaz. İşaret Çıkış Kavisi ile aynı: + mandrel
    tepesine (+Z), − tabana. 0/boş = kapalı (spline değişmez).
    Tipik 3–15 mm.
  • Spline Kavis Konumu (0–1) — en dolgun nokta nerede: küçük =
    P2'ye yakın, büyük = P3'e yakın. Yükseklik değişmez.

Clearance, Çıkış Kavisi'nin KIRP modu gibi: parçaya fazla yaklaşan
kısım op'un clearance yüzeyinde gider. Kavis yolu parçaya hiçbir
zaman spline'ın eskiden olduğundan daha yakın getirmez.

Neden Çıkış Kavisi değil de ayrı alan? Kayıtlı birçok spline
operasyonunda, lineerken kalmış eski bir Çıkış Kavisi değeri var.
Spline bunu hep yok saydı; aynı alanı kullansaydık hepsi sessizce
bükülürdü.


ÇIKIŞ KIVRIMI — önce düz, kavis sadece kenara yakın (#92)
════════════════════════════════════════════════════════════════
Çıkış Kavisi ve Çıkış Yay Açısı P2→P3 bacağının TAMAMINI eğer.
Çoğu zaman kavis sadece blank kenarına yakın gerekir: ilk kısım
DÜMDÜZ olmalı — düz hareket makinede daha akıcı ve hızlıdır, PLC
seyreltmesinde 2 satıra iner ve satır bütçesini asıl işe bırakır.
Kenardaki kavis ise şekillendirme işidir: kıvrık bir yan duvar,
düz koni duvardan daha SAĞLAMdır.

  • Kıvrım Yarıçapı (mm, işaretli) — özelliği açar. Çıkış P2'den
    M'ye DÜMDÜZ gider, sonra bu sabit yarıçapta, M'de TEĞET olarak
    kıvrılır — yani KÖŞE OLUŞMAZ. Boş/0 = kapalı; o durumda yol
    eskisiyle bit-aynıdır.
  • Çıkış Orta t — M'yi P2→P3 KİRİŞİ üzerine yerleştirir
    (0.05–0.95). Küçük = kıvrım erken başlar (kısa düz kol),
    büyük = uzun düz kol, kısa kıvrım.
  • İşaret — Çıkış Kavisi ile aynı SABİT el-yönü: + mandrel
    tepesine (+Z), − tabana. Kademeli açı yelpazesinde tüm paslar
    aynı yöne kıvrılır; ilk pas ters dönmez.
  • Kıvrım R Bitiş (mm) — İSTEĞE BAĞLI ikinci yarıçap, kuyruğun
    UCU için. Boş = sabit yarıçap (yukarıdaki düz yay). Doldurursan
    eğrilik ikisi arasında yumuşakça geçer; kıvrım blank kenarına
    doğru SIKILAŞABİLİR ya da yayvanlaşabilir.

NEDEN İKİNCİ YARIÇAP: sabit yarıçaplı yayın düz kolla birleştiği
yerde bir EĞRİLİK SIÇRAMASI vardır. Yön süreklidir (köşe yoktur)
ama eğrilik tek adımda 0'dan 1/R'ye atlar — takım büküme çarparak
girer, sac bükümün tamamını tek noktada yer. Yarıçapı kademeli
değiştirmek bu bükümü duvara yayar. Karayolundaki mantığın aynısı:
düz yoldan sabit yarıçaplı viraja asla birden girilmez, geçiş
eğrisiyle girilir. (Matematiği klotoid — standart geçiş eğrisi.)

  TİPİK KULLANIM: Kıvrım Yarıçapı'nı BOŞ bırak, sadece Kıvrım R
  Bitiş'i doldur (örn. −30). Kuyruk M'den DÜMDÜZ çıkar ve kenarda
  o yarıçapa yumuşakça girer — en akıcı seçenek ve şekillendirmeyi
  tam istediğin yere koyar.

  Yön, doluysa Kıvrım Yarıçapı'ndan, değilse Kıvrım R Bitiş'ten
  gelir; bitiş alanının yalnız BÜYÜKLÜĞÜ kullanılır → ters
  işaretle kuyruk ortada S yapamaz.

PAS NEREDE BİTER: kıvrım, geriye kalan yay UZUNLUĞUNU koşar (eski
düz |M→P3| mesafesi). Yani reach hâlâ "ne kadar gider"i, yarıçap
"ne kadar kıvrılır"ı belirler. BİTİŞ NOKTASI OYNAR — bu bilerek
böyledir ve kıvrımı "şişkinlik" değil "açılma" yapan şeydir:
kuyruk blank kenarından ayrıldıktan sonra takip edilecek kenar
kalmaz, P3 artık bir hedef değildir. Gerçek Bitiş Z etkilenmez
(o temas Z'sini bildirir); ancak Pas Tablosu'ndaki bitiş sütunu
PLANLANAN P3'ü gösterir, kıvrılmış ucu değil.

YARIÇAP AYNEN UYGULANIR: R1 sıkı bir kanca, R60 yayvan bir açılma
verir. Dönüş 90° ile sınırlıdır — kuyruk asla kendi üstüne
katlanamaz (Çıkış Yay Açısı'nın ~90° sonrası hatası) — ve sıkı bir
yarıçap bu sınıra dayandığında YAY ORADA DURUR, kalan uzunluk yeni
yönde TEĞET olarak DÜZ devam eder (köşe oluşmaz). Yani yazdığın
yarıçap sessizce değiştirilmez ve pas yine tam boyunu koşar.

Kıvrım Kırp, Kavis Kırp ile birebir aynı çalışır:
    • AÇIK (varsayılan) — KIRP: yay tam boyunda üretilir, sadece
      fazla yaklaşan noktalar clearance konturuna biner.
    • KAPALI — DÜZLEŞTİR: yayın genliği yoktur, karşılığı
      EĞRİLİKTİR — hiçbir nokta ihlal etmeyene kadar YARIÇAP
      büyütülür (daha yayvan ama tamamen pürüzsüz kıvrım). Bacağın
      kendi yönü zaten clearance yüzeyinin içinden geçiyorsa
      eğrilikle düzeltilemez; kalan kısım emniyet için kırpılır —
      yani kıvrım HİÇBİR modda aşağıya gouge devretmez.
Sadece İÇE kıvrım parçaya girebilir; dışa kıvrımda koruma boştadır
ve iki mod birebir aynı şekli verir.

ÖNCELİK: Kıvrım Yarıçapı doluyken çıkış bacağında Çıkış Kavisi,
Çıkış Yay Açısı VE Çıkış Orta Rot'un yerine geçer (Çıkış Orta Rot
editörde griye alınır — sessizce yok sayılmaz). Sadece ileri yönlü
linear_approach kaba paslarda; ters paslar ve linear_full yok sayar.

⚠ Çıkış Orta t'nin BİLEREK İKİ ANLAMI vardır (eski programlar
bit-aynı kalsın diye): KIVRIM onu P2→P3 kirişi üzerinde, eski
Çıkış Orta ROT ise nokta dizisi üzerinde ölçer. Kavis/Yay Açısı da
doluyken bu ikisi farklı yerlere düşer.


PAS TABLOSU (Paslar ▦ — çalıştırmadan önce her pası gör)
════════════════════════════════════════════════════════════════
Pas Tablosu işlemi (operasyon sağ-tık menüsü) seçili operasyonun her
pası için bir satır açar: temas Z'si, motorun GERÇEKTE
kullanacağı açı ve reach, çıkış uç noktası, değerin KAYNAĞI
(elle / yelpaze / takip / ⭑pin / eski override) ve uyarılar:
  ⚠ klerens koruması — bu pasın ucu, demirli komşularından
    ~klerens kadar dışarıda kalır (180°'ye yakın çıkışlar);
  ⚠ öncekiyle ~aynı — uçlar 2.5 mm'den yakınsa pas ayırt
    edilir iş yapmaz;
  ⚠ reach≈0 — pas HAM varsayılan çıkışa düşer;
  ⚠ sac ucu aşımı — komut edilen reach, o Z'deki TAHMİNİ
    şekilsiz flanşı aşıyor: pasın kuyruğu boşta harekettir
    (Blank Yarıçapı gerekir; çözüm: reach'i kısalt, pası pinle
    veya reach kaynağını takibe al).
Satır seçmek o pası 3B görünümde vurgular.
NOT: uyarılar GÜNCEL geometriden yeniden hesaplanır — sac boyu,
reach veya açılar değişince görünüp kaybolmaları normaldir. Uç
noktası sütunu yinelemeli güvenlik-tabanı itmesini içermez; 3B
yol X'te birkaç mm daha dışarıda olabilir.

DÜZENLEME: bir hücreye çift tıkla → pas-başına değer BEKLEMEYE alınır
(✎). P1_Z (pasın başlangıcı), Uzatma (P2 temasının başlangıçtan ne
kadar uzağa ulaştığı), Klerens, Açı ve Reach ayrı ayrı pinlenebilir.
P2_Z sonuçtaki temastır (P1_Z + Uzatma), P3_Z çıkıştır — ikisi de
salt-okunur. (P1_Z, Uzatma ve Klerens kaba operasyonlar içindir.)
Birçok pası birden değiştirmek için Doldur çubuğunu kullan: alan seç,
sonra "Hepsine ata" veya "Kademeli" — örn. Hepsine ata P1_Z + Kademeli
Uzatma = sabit başlangıç süpürme. Alttaki 2B önizleme pasları gösterir. Beklemedekiler
[Uygula]'ya kadar HİÇBİR
ŞEYE dokunmaz; Uygula hepsini TEK Ctrl+Z adımı olarak yazar,
[İptal] atar. Pinli pas (⭑) değerlerini yelpazeye ve blank takibine
karşı korur — en yüksek öncelikli kaynaktır. "Pin temizle"
seçili satırlardaki pinleri VE eski tip gizli override'ları
kaldırır (o da geri alınabilir). Pinler operasyonun içinde
yaşar: kopyala, taşı ve böl'de korunurlar (böl, pinleri doğru
parçaya yeniden eşler). NOT: pin taşıyan bir pas tek bir parametrik
operasyonla üretilemez → pinli op'un Böl/Birleştir'i bir özettir,
sonucu gözden geçir.

TEK PASLI OPERASYONLAR — iki sayı yerine tek sayı
Bazı operatörler her operasyonda BİLEREK tek pas kullanır. O zaman
aynı tek pas iki yerde tarif edilir: operasyon "Klerens 1.0" der,
pas tablosu "0.5" der. Tezgah 0.5'i koşar, operasyon ekranı 1.0
göstermeye devam eder — hangisinin gerçek olduğu belli değilse
program "yine tuhaf" görünür.
1 pasa ayarlı her KABA operasyonun kendi kutusu var: Pas Sayısı'nın
hemen altında "1 pas = op değeri". VARSAYILAN AÇIK ve açıkken:
  • pas tablosuna yazdığın değer AYRI bir pas değeri (pin) oluşturmaz
    — doğrudan operasyonun alanına yazılır (Klerens, Uzatma, Açı,
    Reach, Bölge Başlangıç Z);
  • pas tablosunu açtığında o operasyondaki MEVCUT pas değerleri de
    operasyona taşınır ve alt satırda kaç tanesinin taşındığı yazar.
Kutu OPERASYON BAŞINA'dır: aynı programda iki türlü davranan
operasyonlar bir arada olabilir. Gerçekten pasa özel bir değer
tutmak istediğin operasyonda kutuyu kapat; diğerleri etkilenmez.
Kutu sadece 1 paslı operasyonlarda görünür — anlamlı olduğu tek yer.
TAKIM YOLU DEĞİŞMEZ: taşınan değer motorun zaten kullandığı
değerdir, sadece ikinci (çelişen) sayı ortadan kalkar. Taşıma tek
bir Ctrl+Z adımıdır.
İKİ İSTİSNA taşınmaz, çünkü taşınsa yol GERÇEKTEN değişirdi; ikisi
de alt satırda gerekçesiyle yazılır:
  • operasyonda "blank kenarını takip et" açıkken Reach — pin sac
    takibini yener, operasyonun Reach'i yenmez;
  • operasyon HAM X/Z modundayken (Pass Angle boş) Açı — motor orada
    açı değerini zaten yok sayıyor.
Elle çizilen çıkış yolu ve kırılma noktalarına dokunulmaz; çok paslı
operasyonlar ve bitirme operasyonları hiç etkilenmez. Kutu kapalıyken
O OPERASYON eskisi gibi davranır.


PASLARI KARŞILAŞTIR (Karşılaştır ⇄ — şu pas neden farklı?)
════════════════════════════════════════════════════════════════
Pas Tablosu TEK bir operasyonu gösterir. İki pasın aynı davranması
gerekirken davranmıyorsa fark genelde başka yerdedir — Karşılaştır,
HERHANGİ iki pası yan yana koyar: farklı operasyonlardan olabilir,
biri ileri biri ters olabilir. Program sekmesi araç çubuğundan veya
operasyon sağ-tık menüsünden açılır.

Her taraf İKİ adımda seçilir: önce OPERASYON, sonra o operasyonun
içindeki pas. Operasyon listesi pas sayısını gösterir, ters ve
kapalı operasyonları işaretler. Operasyon değişince pas numarası
sığdığı sürece KORUNUR — operasyonlar arasında gezip hepsinin 3.
pasına bakmak için her seferinde 1. pasa dönmek gerekmez. Tek
paslı operasyonda (kesme, kıvırma, count 1) pas kutusu soluktur;
seçilecek bir şey yoktur.

İki bölüm, çünkü cevap ikisinden birinde olabilir:
  • GEÇERLİ (yalnız bu pas) — o TEK pasın çalıştırdığı: P1_Z, Uzatma,
    temas Z'si, Klerens, Açı, Reach, çıkış uç noktası, kaç çıkış
    noktası ve kırılma noktası taşıdığı ve uyarıları. Her sayının
    yanında NEREDEN geldiği yazar (operasyon alanı / yelpaze /
    takip / ⭑pin) — iki pas aynı değeri FARKLI sebeplerle
    gösterebilir ve aranan şey çoğu zaman tam olarak budur.
  • OPERASYON (tüm pasları) — pasın operasyonundan devraldığı
    her şey:
    şekil, P2 yarıçapı, çıkış kavisi/yayı/kıvrımı, besleme, hız,
    takım, yön, geri çekilme, takım değişimi, eğim. "Tuhaf davranan"
    bir pasın sebebi çoğu zaman kimsenin hatırlamadığı bir
    operasyon-seviyesi alandır.

FARKLI satırlar ● ile işaretlenir (iki taraf da sayıysa farkın
kendisi de yazar). "Sadece farklar" gerisini gizler — cevaba en hızlı
yol genelde budur. Operasyonun saklamadığı bir değer, gerçek
varsayılanı "(varsayılan)" işaretiyle gösterilir; böylece boş bir alan
ile aynı sayıya ayarlanmış bir alan FARK olarak raporlanmaz. O
operasyon tipinde olmayan parametre "—" görünür. Herhangi bir satıra
tıklayınca iki taraf da düz dille açıklanır; "Raporu kopyala" tüm
karşılaştırmayı panoya alır.

DÜZENLEME: bir değere çift tıkla — her iki tarafta da. İki şey
olabilir ve pencere hangisi olduğunu HER ZAMAN söyler:
  • SADECE BU PAS — pas-başına pin (⭑) olarak yazılır, tıpkı Pas
    Tablosu düzenlemesi gibi. Kaba operasyonlarda P1_Z, Uzatma,
    Klerens, Açı ve Reach için geçerlidir — motorun pas başına
    okuduğu değerler yalnız bunlardır.
  • TÜM OPERASYON — operasyon alanına yazılır, yani o operasyonun
    HER pasını değiştirir. Onay istenir ve kaç pas olduğu söylenir.
GEÇERLİ bölümündeki bir satırı düzenlemek her zaman pindir.
OPERASYON bölümünde pinlenebilir beş alandan birini düzenlersen
hangisini kastettiğin sorulur; diğer her şeyde tek cevap
operasyon-geneli yazımdır ve onaylatılır.
Düzenlemeler beklemeye alınır (✎) ve canlı önizlenir — [Uygula]'ya
kadar programa HİÇBİR ŞEY yazılmaz, Uygula hepsini TEK Ctrl+Z adımı
olarak yazar, [İptal] atar. Hücreyi boşaltmak pini kaldırır, ya da
operasyon alanını silip varsayılanına döndürür.


PAS YÖNÜ (İLERİ / TERS)
════════════════════════════════════════════════════════════════
Her kaba veya bitirme operasyonunun bir Yön ayarı vardır. İleri
(varsayılan) normal yönde keser. Ters'te rulo ters yönde ilerler
(örn. uç→kök).

TERS PAS, İLERİ PASIN TERSTEN SÜRÜLMÜŞ HÂLİDİR. Kural bundan
ibarettir. Her çıkış şekli — çıkış yayı, çıkış bombesi, kıvrım,
kırılma noktaları — ileri pastaki işini birebir yapar; önceden
açılması gereken hiçbir şey yoktur. Çok paslı operasyonda
pasların oluşturulma sırası aynı kalır; sadece her pasın
ilerleyişi ters döner.

Hiçbir çıkış şekli girmezseniz ters pas mandrele DÜZ girer ve
DÜZ çıkar; çoğu ters pasın istediği budur ve varsayılandır.

  v1.022'DE DEĞİŞTİ. Öncesinde ters pas TÜM çıkış şekillerini yok
  sayıyordu: Çıkış Bombesi veya Çıkış Yayı yazsanız da makine düz
  kol kesiyordu. Elinizde v1.022'den önce kaydedilmiş ve makinede
  onaylanmış, bu alanlardan biri dolu bir TERS operasyon varsa
  ARTIK O ŞEKLİ KESER. Yardım ▸ Pasım neden tuhaf? penceresini
  açın — etkilenen operasyonları adıyla listeler. Güvenlik
  bozulmadı (clearance her zamanki gibi zorlanıyor) ama parça
  değişir.

  TERS OPERASYONDA GERİ PAS YOKTUR. Geri pas, bir ileri pasa
  durmadan bağlanan dönüş yarısıdır; ters pas zaten odur. İşaret
  bir şey üretmez ve denetim bunu söyler.


GERİ PAS (DÖNÜŞ HAMLESİ)
════════════════════════════════════════════════════════════════
Her ileri pasosundan sonra, isteğe bağlı bir geri pas rulonun
flanş ucuna doğru geri dönmesini sağlar. Bu malzemeyi ütüler,
yüzey kalitesini iyileştirir ve kırışıklığı azaltır.

Geri pas, ileri pasosunun çıkış eğrisini ters yönde takip eder.
Şekli bağımsız olarak ayarlanabilir — hafif dışa doğru bir yay,
rulonun geri dönüşte malzemeye takılmadan geçmesine yardımcı olur.

Geri paslar takım yolu çizgilerini iki katına çıkarır ve çevrim
süresini artırır. Yüzey kalitesi veya malzeme kontrolünün kritik
olduğu yerlerde kullanın.


OPERASYON EKLEME VE DÜZENLEME
════════════════════════════════════════════════════════════════
"+ Ekle ▾" açılır menüsü seçilen tipte yeni operasyon ekler
(kaba, bitirme, kesme, kıvırma).

Araç çubuğu bilinçli olarak küçük tutuldu — yalnızca Geri Al/Yinele
(↶ ↷, en solda), + Ekle ▾, Öner, Takımlar…, Özelleştir… ve Gelişmiş
anahtarı ile süre göstergesini taşır. HER SATIR-BAŞINA işlem
(Devam ⤵, Böl, Birleştir, Reach⟲, Açı⟲, Pas Tablosu, Aç/Kapat, Kopyala, Sil,
Toplu, Kütüphane, Yukarı/Aşağı ▲▼) artık satırın SAĞ-TIK menüsünde.
Kenar çubuğu dar ya da ekran küçük olduğunda araç çubuğu otomatik
olarak ikinci satıra kayar; böylece Geri Al/Yinele hiçbir zaman
görünmez olmaz.

Her operasyon silinmeden AÇIK/KAPALI yapılabilir: seçip Aç/Kapat
düğmesine basın veya satıra çift tıklayın. Kapalı operasyonlar
Aktif sütununda "—" gösterir ve gri görünür; Hesapla bunları
atlar, G-code'a asla girmezler. Birden fazla alternatif stratejiyi
listede tutup hangilerinin aktif olduğunu değiştirerek
karşılaştırmak için kullanın. Birden fazla satır seçiliyken
(Ctrl/Shift-tık) Aç/Kapat HEPSİNİ değiştirir: biri bile açıksa
hepsi kapanır; hepsi kapalıysa hepsi açılır.

KİLİT ⚿ — test edilmiş bir satırı olduğu gibi tut. Satıra sağ-tık →
Kilitle (seçili birden fazla satır birlikte kilitlenir). ⚿ sütunu
hangi satırların kilitli olduğunu gösterir; ona tıklamak sadece
satırı seçer. PLC otomatik ayar açıksa kilitlemek birkaç saniye
sürer — durum çubuğunda "Kilitleniyor…" yazar, pencere kullanılabilir
kalır. Program o satırın
makineye gönderdiği noktaları ve ayarlarını TAM olarak kaydeder.
Bundan sonra o satırı BAŞKA HİÇBİR ŞEY değiştirmez: diğer satırları
açıp kapatmak, PLC otomatik ayar, başka bir tolerans. Neden: PLC
modunda tüm paslar tek bir satır bütçesini paylaşır; satırların
yarısını kapatmak diğer yarısına daha çok nokta verip eğrilerini
değiştiriyordu.
- Kilitli satır listede gri görünür ve düzenlenemez, ama tıklayıp
  her değeri okuyabilirsiniz (Pas Tablosu sadece görüntüleme
  modunda açılır). Değiştirmek için önce kilidi açın: sağ-tık → Kilidi Aç
  veya alanların üstündeki Kilidi Aç düğmesi.
- Kilit, bir SCL aktarımının ŞU AN göndereceğini (son hesaplamayı)
  dondurur. Testten sonra, aynı satırlar açıkken kilitleyin.
- Kilitlemek için satır açık ve hesaplanmış olmalı.
- Satırlar ARASI hareketler (geri çekilme, yaklaşma, takım
  değişimi) hesaplanmaya devam eder; önceki ve sonraki satıra
  bağlanırlar.
- ⚠ = kilitli ama GÜNCEL DEĞİL: kilit açılsa bu satır şimdi farklı
  çıkardı (mandrel, takım, sac, önceki bir satır veya kendi
  ayarları değişti). Alanların üstünde nedeni yazar. Aktarım yine
  KİLİTLİ pası gönderir ve önce size sorar. İstisna: pas SAYISI
  değiştiyse kilit kullanılamaz ve yeni paslar gönderilir.
- 3B görünüm hesaplanan pası gösterir, kilitli olanı değil. Satır
  ⚿ gösteriyorsa (⚠ değil) ikisi aynı pastır.
- Kopyalar, varsayılanlar ve Kütüphane kayıtları KİLİTSİZ başlar.
- Sadece PLC reçetesi (SCL) kilitlenir. .nc dosyası tam
  çözünürlüklü referanstır, asla kilitlenmez.
- Kilitli satırlar varken FARKLI bir mandrel modeli yüklemek önce
  sorar:
    ☑ Boşluk     — kilitli paslar yeni mandrel yüzeyine taşınır ve
                   yeniden kilitlenir. Ayarları ve PLC toleransı
                   test edildiği gibi kalır.
  Pencere Blank yarıçapının ne olacağını da söyler (burada değil,
  İşlem & Görsel sekmesinde seçilir).
  Reach test edildiği gibi kalır, "Reach blank'i takip etsin" AÇIK
  satırlar HARİÇ: orada reach blank kenarına olan mesafedir; Boşluk
  seçiliyse yeni mandrele ve Blank yarıçapına uyar.
  Ya da "Kilidi aç ve yükle" veya İptal. Boşluk seçilmezse kilitli
  satırlar ESKİ modelin paslarını göndermeye devam eder — parçaya
  çarpabilirler. Kapalı satırlar yeniden hesaplanamaz, bu yüzden
  kilitleri açılır.

"Kopyala" hedef operasyonları çoğaltır (☑ işaretleri varsa onlar,
yoksa seçili satırlar — Toplu ile aynı kural) ve kopyaları son
hedefin hemen altına, seçili ve düzenlemeye hazır ekler. Tek
Ctrl+Z hepsini kaldırır. Kopyalama için "Varsayılan Kaydet"i
kullanmaya artık gerek yok.
Adı olan bir operasyonun kopyası NUMARALANIR: "Rough" -> "Rough 2",
sonra "Rough 3". Adı zaten sayıyla bitiyorsa sayı SÜRDÜRÜLÜR
("Rough 1" -> "Rough 2", asla "Rough 1 2") ve kullanılan sayılar
atlanır. Adsız operasyonun kopyası adsız kalır. Programlarınızda
KAYITLI adlara dokunulmaz.

Operasyonlara AD verilebilir (özellik editörünün üstündeki "Ad"
alanı veya sağ-tık → Yeniden adlandır…). Ad, listede tip yazısının
yerine görünür; boş bırakılırsa tekrar tip gösterilir. Ad yalnızca
bir etikettir — takım yolunu asla etkilemez.

Herhangi bir satıra SAĞ TIKLAMAK satır işlemlerini içeren menüyü
açar: Yeniden adlandır, Kopyala, Aç/Kapat, Fabrika varsayılanına
sıfırla, Devam ⤵, Böl, Birleştir, Reach⟲, Açı⟲, Pas Tablosu, Toplu,
Yukarı/Aşağı taşı, # konumuna taşı…, Sil ve operasyon Kütüphanesi. Bu
menü artık bu işlemlerin ASIL yeri — araç çubuğunu derli toplu tutmak
ve her ekranda sığdırmak için araç çubuğundan kaldırıldılar.

OPERASYON SIRALAMA: Yukarı/Aşağı taşı (tek tek) dışında, bir satırı
SÜRÜKLEYİP istediğiniz yere bırakabilirsiniz — mavi bir çizgi nereye
düşeceğini gösterir. Ekran dışı bir konuma ulaşmak için (örn. 20.
satırı 2. satıra taşımak) sürüklemeyi bırakmadan FARE TEKERİYLE kaydırıp
hedefi görünür yapın, sonra bırakın. Birden çok satır hedefliyse (☑
işaretleri veya çoklu seçim) ve içlerinden birini tutarsanız, blok
birlikte taşınır. Kesin bir konum için sağ-tık → # konumuna taşı… ile
hedef satır numarasını yazın. Bunların hepsi tek Ctrl+Z ile geri alınır.

BİRLEŞTİR, Böl'ün tersidir: iki veya daha fazla operasyon seçin, tek
operasyonda birleştirir (ilk seçimin yerine yerleşir). YAN YANA olmak
ZORUNDA DEĞİLLER — aralarında başka operasyonlar olanları seçerseniz,
o aradaki operasyonlar korunur ve birleşik operasyonun ARKASINA kayar.
Yalnızca AYNI tip ve AYNI takıma sahip operasyonları birleştirir.
Seçim daha önce Böl ile üretilmiş BİTİŞİK parçalarsa, birleşim orijinal
operasyonu BİREBİR ve sessizce uygular.

Operasyonlar FARKLIYSA, çakışan her alanı NASIL birleştireceğinize
KARAR vermeniz için bir çözüm penceresi açılır — her çakışma için bir
satır ve açılır liste:
  • Başlangıç / Bitiş Z — birleşik operasyon tüm aralığı kapsar; Z
    seçeneği yalnızca seçimleriniz Z sırasında değilse çıkar (o zaman
    En düşük / En yüksek gerçek kapsamı geri getirir).
  • Pas Açısı / Reach / Eğim (paslar arasında değişen değerler) —
    Yelpaze (ilk → son) tut ya da İlk / Son / Ortalama tek değere indir.
  • Clearance ve farklı olan diğer her ayar — İlk / Son / Ortalama.
Her satırın varsayılanı otomatik birleşimi yeniden üretir, yani kabul
etmek için TAMAM'a basın. Unutmayın: tek bir operasyon TEK clearance,
şekil ve takım tutar, gerisini doğrusal yelpazeler — bu yüzden
gerçekten farklı operasyonları birleştirmek kayıpsız bir birleşim değil,
bir ÖZETtir; sonucu gözden geçirin. Bir Ctrl+Z birleştirmeyi geri alır.

KAÇIŞ KAPISI — fabrika varsayılanları: "+ Ekle ▾" normalde son
"Varsayılan Kaydet" ön ayarınızı kopyalar; deneylerle kirlenmiş bir
ön ayar, kirli "yeni" operasyonlar üretir. Menünün alt bölümü
("— fabrika temiz") ön ayarı YOK SAYARAK yerleşik temiz
varsayılanlarla operasyon ekler. Sağ-tık → "Fabrika varsayılanına
sıfırla" aynısını MEVCUT sıkışmış bir operasyona yapar: tüm
parametreler değiştirilir (pinler, takip modu, yelpazeler silinir);
tip, ad ve açık/kapalı durumu korunur. İkisi de tek Ctrl+Z adımıdır.
Kayıtlı ön ayarınıza dokunulmaz — yeni varsayılan istediğinizde
temiz bir operasyonda "Varsayılan Kaydet"e basın.

"Gerçek Bitiş Z" sütunu her operasyonun SON pasının Z'de gerçekte
nereye ulaştığını gösterir — en derin temas noktası (P2), takım
yolları hesaplanırken yol üreticisinden alınır. Bu, "Bölge Bitiş
Z"den FARKLIDIR: p2_z_extend
parametresi son pası planlanan bölge bitişinin ÖTESİNE iter, yani
Gerçek Bitiş Z = Bölge Bitiş Z + p2_z_extend (kaba için). Bölge
Başlangıç/Bitiş Z ile aynı Z referansındadır, bu yüzden bir sonraki
operasyonu doğrudan buradan zincirleyebilirsiniz. Takım yolları
hesaplanana kadar "—" gösterir.

Planlanan "Bölge Başlangıç Z" / "Bölge Bitiş Z" sütunları (operasyona
verdiğiniz Start Z / End Z) Özelleştir… ile eklenebilir (Sütun
kutusunu işaretleyin). Tabloda çok sütun varsa, sağdakilere ulaşmak
için altındaki yatay kaydırma çubuğunu kullanın.


GERİ AL / YİNELE (↶ / ↷ DÜĞMELERİ, Ctrl+Z / Ctrl+Y)
════════════════════════════════════════════════════════════════
Operasyon LİSTESİNİ değiştiren her işlem geri alınabilir: Böl,
Birleştir, Sil, Taşı ▲▼, + Ekle, Devam ⤵, Reach⟲, Açı⟲, Aç/Kapat ve öneri
operasyonlarının eklenmesi. Geri Al (↶, Ctrl+Z) listeyi son
işlemden önceki haline birebir döndürür; Yinele (↷, Ctrl+Y) geri
alınan işlemi tekrar uygular. En fazla 50 adım tutulur — dolunca
en eski adım sessizce düşer.

Takip EDİLMEYEN: özellik düzenleyicideki parametre alanlarına
yazılan değerler. Bunlar elle kolayca düzeltilir; ayrıca bir alana
yazı yazarken basılan Ctrl+Z bilinçli olarak yok sayılır — yazı
yazarken operasyon listesi asla geri sarılmaz.

Yeni bir liste işlemi yapmak Yinele geçmişini temizler (standart
editör kuralı). Geçmiş oturuma ve projeye özeldir: proje yüklemek
geçmişi sıfırlar. Geri al/yinele sonrası takım yolları yalnızca
Otomatik Hesapla açıksa kendiliğinden yeniden hesaplanır — değilse
her zamanki gibi Hesapla'ya basın.


TOPLU DÜZENLEME (sağ-tık → Toplu… + ☑ SÜTUNU)
════════════════════════════════════════════════════════════════
TEK adımda BİRÇOK operasyonun BİR parametresini değiştirin — örn.
beş operasyonun Başlangıç Z'sine tek seferde 2 mm ekleyin, her
birini tek tek seçip düzenlemek yerine.

Hedef operasyonları seçmenin iki yolu:
  - Tablonun ilk sütunundaki ☑ hücrelerine tıklayarak operasyonları
    işaretleyin (hücreye tıklamak yalnız işareti değiştirir — satır
    seçimini bozmaz, Aç/Kapat'ı tetiklemez). ☑ SÜTUN BAŞLIĞINA
    tıklamak hepsini birden işaretler (tekrar tıklamak temizler).
  - Veya satırları Shift/Ctrl+tık ile çoklu seçin, ya da Ctrl+A ile
    hepsini birden vurgulayın.
İşaret varsa işaretler geçerlidir; yoksa seçim kullanılır. Sağ-tık →
Toplu… ögesi 2+ hedefte aktifleşir ve sayıyı gösterir.

Aynı hedef kuralı artık Sil ve Taşı ▲▼ için de geçerli: sağ-tık →
Sil (veya liste odaktayken Delete tuşu), hedeflenen TÜM operasyonları
kaldırır (2+ hedefte onay sorar) ve Yukarı/Aşağı taşı, hedef kümesini
tek blok olarak birlikte kaydırır. İkisi de tek geri-al adımıdır.

Pencerede: parametreyi, modu — "+= ekle" (sabit ekle), "= ata"
(değer ata), "×= ölçekle" (çarp) — ve değeri seçin. Önizleme
tablosu siz yazdıkça her hedef operasyonun eski → yeni değerini
CANLI gösterir; Uygula'ya basana kadar hiçbir şey yazılmaz.
Parametrenin geçerli olmadığı satırlar (yanlış operasyon tipi veya
+=/×= için taban değer yok) gri gösterilir ve atlanır.

Tüm toplu işlem TEK geri-al adımıdır: tek Ctrl+Z hepsini geri
alır. HER alan toplu düzenlenebilir — sayılar, aç/kapat kutuları ve
seçim listeleri (yön, pas şekli, takım, geri çekilme sırası…), Nokta
satırları dahil. Aç/kapat ve seçim alanları yalnız ATANIR (değer
yazmak yerine açılır liste). Özelleştir…'de "Toplu" işaretli alanlar
favorilerinizdir: listede EN ÜSTTE çıkar. Sunulmayanlar: satır adı ve
pas başına pinler / elle çizilen çıkışlar. Takım seçmek her satırın
rulo yarıçapını da takım kütüphanesinden ayarlar. Kilitli satırlar
asla değişmez. Pas sayısı tam sayıya yuvarlanır ve 1'in altına
düşmez.

HIZLI TOPLU — "Seçili hepsini değiştir"
════════════════════════════════════════════════════════════════
Birkaç satır seçin (Shift/Ctrl+tık). Alanların üstünde bir anahtar
çıkar: "Seçili hepsini değiştir (N)". Varsayılan olarak KAPALI.
Açınca alan bölgesi TURUNCU çerçeve alır ve açık satırın alanlarında
yaptığınız değişiklik, o alana sahip tüm seçili satırlara kopyalanır.
Yalnız GERÇEKTEN değiştirdiğiniz alan kopyalanır — diğer satırların
öteki alanları olduğu gibi kalır.
- O alanı olmayan satırlar (örn. bitirme satırında geri pas) ve
  kilitli satırlar atlanır; durum çubuğu değişen ve atlanan
  satırları yazar.
- Bir değişiklik = bir Ctrl+Z, açık satır dahil.
- Bir düğmenin satır başına hesapladığı değerler (Reach⟲, Açı⟲,
  Devam ⤵, Pas Tablosu) KOPYALANMAZ.
- Yalnız aynı değeri ATAR. "+2 mm" veya "×1.1" için Toplu'yu
  kullanın.
- Tek satır seçmek anahtarı yeniden kapatır.


OPERASYON KÜTÜPHANESİ (sağ-tık → operasyon Kütüphanesi)
════════════════════════════════════════════════════════════════
Operasyonları AD vererek kaydedin ve herhangi bir programda tekrar
kullanın — örn. her biri kendi adıyla üç farklı kaba strateji.
"Varsayılan Kaydet"ten (tip başına tek adsız yuva, + Ekle bunu
kullanır) farklı olarak kütüphane istediğiniz kadar adlı kayıt tutar.

Pencerede: "+ Seçili op'u kaydet", Program sekmesinde seçili
operasyonu vereceğiniz adla kaydeder (aynı ad = onay sonrası
üzerine yazar). "Ekle ▸" (veya kayda çift tık) bir kopyayı mevcut
programa, seçili satırın hemen altına ekler; pencere açık kalır —
arka arkaya birkaç kayıt ekleyebilirsiniz. Kayıtlar yeniden
adlandırılabilir ve silinebilir. Ekleme tek geri-al adımıdır.

Kütüphane exe'nin YANINDAKİ ops_library.json dosyasında yaşar —
uygulama genelindedir, programlar ve projeler arasında kalıcıdır.
Başka bir bilgisayarla paylaşmak için o dosyayı kopyalayın.

GÜVENLİK: bir kayıt eklenirken takım erişimi (r_tool) güncel takım
kütüphanesinden TAZELENİR — aylar önce kaydedilmiş bir kayıt bayat
kalibre reach değerini asla geri getiremez.


GÖRÜNÜMÜ ÖZELLEŞTİRME (Özelleştir… DÜĞMESİ + Gelişmiş KUTUSU)
════════════════════════════════════════════════════════════════
Büyük programlarda her operasyon onlarca parametre gösterir, çoğuna
nadiren dokunursunuz. İki kontrol bunu düzenler:

  - "Özelleştir…" her operasyon tipi için bir sekme içeren bir
    pencere açar (Kaba / Bitirme / Kesme / Kıvırma). Tipin
    kullanabildiği her parametre için "Sütun"u işaretleyerek onu
    operasyon tablosuna sütun olarak ekleyebilir (operasyonları bir
    bakışta karşılaştırmak için) ve/veya "Gelişmiş"i işaretleyerek
    özellik editöründen gizleyebilirsiniz. Bir parametre bir tip
    için temel, başka bir tip için gelişmiş olabilir. Üçüncü
    "Toplu" kutusu FAVORİLERİ işaretler: Toplu penceresinde en
    üstte listelenirler (her alan zaten sunulur; "—" = o alan toplu
    düzenlenemez — satır adı).

  - "Sütun Sırası" sekmesi operasyon tablosunun SOLDAN SAĞA
    sırasını belirler. Tek bir genel sıradır (tablo tüm operasyon
    tipleri tarafından paylaşılır) ve gerçek tablo gibi soldan sağa
    okunan sütun etiketleri şeridi olarak gösterilir. Bir etikete
    tıklayın, sonra ◀ / ▶ düğmeleriyle taşıyın; "Sırayı Sıfırla"
    doğal sıraya döndürür. En çok izlediğiniz sütunları (örn.
    Emniyet Payı) sağa kaydırmadan öne almak için kullanın. ☑
    işaret sütunu daima ilk sırada kalır, çünkü işaretleme onu
    konumuna göre tanır.

  - Araç çubuğundaki "Gelişmiş" kutusu genel bir görünüm anahtarıdır.
    Kapalı: editör yalnızca gelişmiş işaretlenmemiş parametreleri
    gösterir — kısa, sade bir form. Açık: tüm parametreler görünür
    (klasik davranış). Yalnızca görünümü etkiler.

Sütun seçimleri, sütun sırası ve temel/gelişmiş etiketleri programla (.ssp)
BİRLİKTE kaydedilir; her program kendi düzenini hatırlar. Gelişmiş
anahtarı ise uygulama genelinde tek bir ayardır. ÖNEMLİ: bir
parametreyi gizlemek değerini ASLA değiştirmez ve takım yolunu ASLA
değiştirmez — gizli bir alan yol üretimini eskisi gibi besler. Bu
yalnızca ne gördüğünüzle ilgilidir, makinenin ne yaptığıyla değil.
Tabloda "—" gösteren bir hücre, o parametrenin o operasyon tipine
uygulanmadığı anlamına gelir. Yeni programlar makul varsayılanlarla
başlar.


TAKIM DEĞİŞİMİ MİLİ DURDURMAZ
════════════════════════════════════════════════════════════════
Taret, parça dönmeye devam ederken döner. Rulo önce takım değişim
noktasına geri çekilir — asıl güvenlik mesafesi budur ve
değişmedi.

Yeni operasyonun hızı, taret dönmeden HEMEN ÖNCE komutlanır;
böylece mil, tüm takım değişimi ve yaklaşma boyunca o hıza
ulaşır ve ilk kesme başladığında hız hazırdır. Önceden program
her takım değişiminde mili durdurup yeniden başlatıyordu;
otomatik tarette bu, hiçbir fayda sağlamadan her seferinde bir
yavaşlama + hızlanma demekti.

Elle takım değiştirilen bir taretli makine gelirse bu davranış
mili durdurmaya geri döndürülmelidir.


SIFIR MİL HIZI İÇİN UYARI VERİLİR
════════════════════════════════════════════════════════════════
Bir operasyonun Hız değeri 0 ise (veya 10 RPM'in altındaysa),
reçete makineye o operasyonu sıfır devirde çalıştırmasını söyler
— parça pas boyunca durur. Kesme veya kıvırmada bu neredeyse
hiçbir zaman istenen şey değildir.

Dışa aktarma artık bu operasyonları listeler ve devam edilip
edilmeyeceğini sorar. Bu bir uyarıdır, engel değil: gerçekten
istiyorsanız evet deyin. Hız kutusunu BOŞALTMAK sıfır vermez —
genel hız ayarına düşer. Sıfır, birinin yazdığı bir sayıdır.


MİL SADECE HIZ DEĞİŞTİĞİNDE KOMUTLANIR
════════════════════════════════════════════════════════════════
Bir öncekiyle aynı hızda çalışan operasyonlar artık komutu
tekrarlamıyor — mil zaten o hızda dönüyor, dolayısıyla o satır
reçetenin 1000 satırlık bütçesinden yer kaplamaktan başka bir şey
yapmıyordu. Gerçek bir programda 205 satırın 25'i buydu; bir
diğeri 999 satırdayken 15 satırını böyle harcıyordu.

Her gerçek hız değişimi komutlanmaya devam eder ve takım değişimi
sayı aynı olsa bile hızı yeniden komutlar. `.nc` dosyasında
atlanan satırın yerine "(Spindle already at S800)" yorumu kalır,
böylece bunun bilinçli olduğu görülür.


MİL HIZI — SADECE RPM
════════════════════════════════════════════════════════════════
Hız Modu artık yalnızca RPM sunuyor. CSS (sabit yüzey hızı, G96)
kapatıldı: PLC reçetesinde CSS modu yok — reçete satırı sabit bir
devir hedefi taşır — bu yüzden m/dak cinsinden yüzey hızı makineye
devirmiş gibi gönderiliyordu. 200 m/dak, 200 RPM olarak çalışıyor
ve ekranda bunu söyleyen hiçbir şey yoktu.

Makinenizde değişen bir şey yok. CSS ile kaydedilmiş eski
operasyonlar sayısını korur ve artık onu RPM olarak gösterir —
zaten hep öyle çalışıyorlardı. Mil hızını RPM olarak girin
(tipik 300–2000). Reçete 2550 RPM'de sınırlanır.


OPERASYON ÖNERİCİ (✨ÖNER DÜĞMESİ)
════════════════════════════════════════════════════════════════
Öner düğmesi, yüklü mandrel profilinden ve bir malzeme tablosundan
kaba + bitirme operasyon dizisi önerir. Tahmin ettikleri:
  - parçanın toplam duvar açısından kaba paso sayısı,
  - paso açısı yelpazesi: 90° + malzemenin bir açı adımından
    başlar, 90° + duvar açısında biter — yani son paso sacı
    DUVARA yatırır. 90° düz demektir. Eskiden sabit 180°'de
    bitiyordu; bu yalnızca silindir için doğrudur, daha yatık
    parçalarda son çıkışı parçanın ÜSTÜNE geri çeviriyordu.
  - yaklaşım kolu X0 / Z3, pas şekli linear_approach, adım 0.5 —
    atölyenin kendi programlarının kullandığı geometri.
    linear_approach yaklaşımı dikeye sabitler; yukarıdaki paso
    açısı sayılarını anlamlı kılan da budur.
  - "Blank'i takip et" AÇIK, çarpan 1.0 — her paso sabit bir uzunluk
    yerine gerçekten kalan blank kenarına uzanır,
  - malzeme yüzey hızından mil devri (RPM),
  - malzemenin mm/dev değerlerinden beslemeler (mm/dak),
  - geri pas açık/kapalı (duvar açısı flanşta kırışma riski
    yaratacak kadar dikse ütüleme hamlesi),
  - yüzey alanı eşdeğerliğiyle sac çapı tahmini.

Önizlemede her sayıyı tek satırda açıklayan "BU DEĞERLER NEDEN
BÖYLE" bölümü ve uyarılar (sıvama oranı, RPM/besleme sınırlamaları,
çalışma alanı) bulunur. "Yeni operasyon olarak ekle" düğmesine
basmadan hiçbir şey eklenmez — öneri operasyon listesine eklenir
ve diğer operasyonlar gibi düzenlenebilir veya kapatılabilir.
Öneriler genel soğuk sıvama kurallarından gelir: başlangıç noktası
olarak kullanın, ardından her zamanki gibi Hesapla'ya basın,
mesafeleri kontrol edin ve simüle edin. Değerler (paso başına açı,
hızlar, beslemeler, oran sınırları) programın yanındaki
materials.json dosyasındadır; makineye ve malzemeye göre
ayarlanabilir.


TAKIM KÜTÜPHANESİ — TAKIMLARI PC'LER ARASI PAYLAŞMA
════════════════════════════════════════════════════════════════
Her operasyon, Takım kütüphanesinden (Takımlar… düğmesi) bir rulo
seçer. Bir takım hem kalibre erişimini (r_tool) HEM de 3B STEP
geometrisini saklar. Geometri artık otomatik taşınır: bir takım
ekleyip STEP dosyasına göz attığınızda, program onu uygulamanın
yanındaki tool_geometry/ klasörüne kopyalar ve takım ID'siyle
adlandırır (örn. tool_geometry/T0103.STEP). Böylece her makinede
ID ile bulunur — git pull veya kopyalanan bir exe, takımları
kullanıma hazır getirir; yeniden ekleme yok, bozuk dosya yolu yok.

Takımları git dışında PC'ler arasında taşımak için Takım
penceresindeki Kütüphaneyi Dışa Aktar… / İçe Aktar… kullanın. Dışa
aktarma tek bir .zip yazar (tools.json + her takımın STEP dosyası);
İçe aktarma geometriyi kopyalar ve takımları birleştirir (aynı
ID'lileri değiştirmeden önce sorar). NOT: r_tool kalibre, makineye
özel bir değerdir — başka bir makineden takım içe aktardıktan sonra
kendi kurulumunuz için kalibrasyonu yeniden kontrol edin.


TAKIM DEĞİŞİM KONUMU (operasyon başına)
════════════════════════════════════════════════════════════════
Bir operasyon bir öncekinden farklı bir takım gerektirdiğinde makine
geri çekilir ve M6 tareti döndürür. HER operasyon tipinde — kaba,
bitirme, kesme ve kıvırma dâhil — bu geri çekilmenin NEREYE gideceğini
belirleyen bir Takım Değişim ayarı vardır:

  Global (home)        Makine home / Program Start'a geri çekilir.
                       Varsayılan ve en güvenli seçenek budur.
  Mutlak X/Z           Girdiğiniz açık bir noktaya geri çekilir.
  Son pasa göre        Önceki pasın ŞEKİLLENDİRME bitişine (otomatik
                       pas-sonu geri çekilmeden önceki son kesme
                       noktası) göre bir ofsete (ΔX / ΔZ) geri çekilir
                       — işe yakın hızlı bir değişim için kullanışlı.

Eksen yönleri: X RADYAL eksendir — daha büyük X rulonu daha DIŞARI,
parçadan uzağa taşır. Z EKSENEL (torna) eksenidir — daha büyük Z,
+Z makine yönünde (mandrel üstüne doğru) hareket eder. Yalnızca Z'yi
artırmak parçadan UZAKLAŞMAZ; sadece eksen boyunca kayar, bu yüzden
mandrel profiline dikkat edin.

Hareket sırası: varsayılan olarak geri çekilme önce Z, sonra X gider
— traverse öncesi parçadan eksenel uzaklaşır. Her iki ekseni tek bir
çapraz rapid'de birlikte hareket ettirmek için Eşzamanlı XZ'yi
işaretleyin (daha hızlı). Çapraz hareket dışbükey bir köşeyi
kesebilir, bu yüzden yalnızca noktaya giden düz çizgi açıksa kullanın.

Yalnızca takımı bir öncekinden farklı olan operasyonda etkilidir;
ilk operasyon her zaman home'a gider.

Simülasyon ipucu: oynatma sırasında sim her takım değişiminde kısa
süre duraklar ve sarı bir başlık (giden → gelen takım) ile değişim
noktasında nabız gibi atan bir işaret gösterir; böylece hızlı bir
oynatmada değişimin nerede olduğu kaçmaz.

SİMÜLASYON ZAMANLAMASI
Oynatma, nokta sayısına değil programın gerçek hızlarına göre
zamanlanır: her kesme pası o operasyonun kendi feed'iyle oynar, bu
yüzden yavaş bir contact-feed finish hızlı bir rough'un yanında yavaş
görünür ve kısa (2 noktalı) düz-çizgi finish artık akıp geçmez.
Rapid'ler makinenin hızlı-ilerleme hızıyla oynar — bunu Makine ▸
Program Start / Retract ▸ 'Rapid Rate (mm/min)' altında ayarlayın. Bu
değer YALNIZCA simülasyonu zamanlar; dışa aktarılan programa asla
yazılmaz.

Sim Hızı bir × çarpan alanıdır — istediğiniz değeri yazın (0.25, 5,
50…) veya okçuklarla adımlayın. 1× gerçek işlem süresinde oynar; 2×
yarı sürede. 'İşlem süresi' satırı gerçek işlem süresini (1×) ve
seçtiğiniz çarpandaki ölçekli oynatma süresini gösterir.

ÇARPIŞMA KONTROLÜ NASIL ÇALIŞIR
Hesapla sonrası özel bir takım-değişim noktası iki şekilde kontrol
edilir:
  1. Noktadaki BOŞLUK — rulodan (artı yarıçapı) o Z'deki en dıştaki
     parça/taslak yüzeyine radyal mesafe. M6 tareti burada döndürür,
     bu yüzden küçük değer takımın dönerken parçaya çarpabileceği
     anlamına gelir.
  2. Hareket BOYUNCA boşluk — geri çekilme yolu örneklenir ve parçaya
     en yakın yaklaşım ölçülür. Hareket parçadan başladığı için
     yalnızca NEGATİF değer önemlidir: yol (genellikle Eşzamanlı-XZ
     çaprazı) parçaya dalıyor demektir.
Herhangi biri uyarı verir. Bu, mandrel/taslak profiline karşı
geometrik radyal bir kontroldür — taretteki DİĞER takımların tam
şeklini modellemez, bu yüzden garanti değil yardımcı olarak görün ve
bol boşluk bırakın. Uyarı yalnızca tavsiyedir; takım yolu değişmez.
Gidermek için noktayı X'te daha DIŞARI, Z'de taslaktan uzağa taşıyın
veya Eşzamanlı XZ'yi kapatın.


PAS GERİ ÇEKİLMESİ (operasyon başına)
════════════════════════════════════════════════════════════════
Her pastan sonra rulo, bir sonraki harekete geçmeden önce bir X/Z
ofseti kadar geri çekilir. Bu, OPERASYON BAŞINA ayarlanır — her
operasyonun (kaba, bitirme, kesme, bükme) kendi Geri Çekilme X /
Geri Çekilme Z alanı vardır. Artık genel bir geri çekilme değeri
YOKTUR: her operasyon kendi değerini taşır, böylece farklı
operasyonlar farklı geri çekilebilir. Yeni operasyonlar varsayılan
50 mm'dir; alanı boş bırakmak da 50 mm demektir. Mevcut programlar
otomatik taşınır, böylece her operasyon önceki geri çekilme değerini
korur. 3D simülasyon ile dışa aktarılan G-code aynı değeri kullanır.

İŞARET ÖNEMSİZDİR: geri çekilme her zaman "ruloyu işten uzaklaştır"
demektir; siz MESAFEYİ girersiniz, yönü makine belirler — rulo
mandrelin pozitif tarafındaysa +X, negatif tarafındaysa −X. 10 ya da
−10 yazmak aynı hareketi verir.

v1.015 ÖNCESİ dışa aktarılan programda bu böyle DEĞİLDİ: 3D görünüm
her zaman dışarı çekiyordu ama .nc işareti harfiyen kullanıyordu, bu
yüzden negatif taraflı bir makinede POZİTİF bir geri çekilme takımı
parçaya DOĞRU gönderiyordu — simülasyon ise uzaklaştığını gösteriyordu.
Bunu negatif sayı yazarak aşmış olanların programları DEĞİŞMEZ —
yazdığınız sayı zaten doğru yönü gösteriyordu.

MANDREL UCUNDA GERİ ÇEKİLME YOK (ters paslar ve geri paslar)
Ters pas ve geri pas, pasın MANDREL UCUNDA biter; sonraki ileri pas
genelde tam oradan (0–10 mm) başlar. Normalde rulo yine geri çekilir
ve dümdüz geri gelir: iki fazla duruş ve bir hava yolu. O operasyonda
"Uçta çekme yok" kutusunu işaretleyin (Geri Çekilme X / Z alanlarının
hemen altında; sadece ters operasyonlarda ve geri paslı operasyonlarda
görünür; varsayılan KAPALI): o geri çekilmenin yerine sonraki pasın başlangıcına kısa, YAVAŞ
bir besleme çizgisi gider — aynı noktaysa hiç çizgi yoktur. Rulo orada
sacın üzerinde kalır.

Sadece TÜM koşullar sağlanırsa yapılır, yoksa normal geri çekilme kalır:
sonraki pas ileri kaba pastır; arada takım, devir veya besleme modu
değişimi, Nokta operasyonu ve o pasa bağlı özel komut (ör. M41) yoktur;
mesafe "Maks. bağlantı (mm)" içindedir (varsayılan 15 mm); ve bağlantı
çizgisi parçaya iki ucundan daha yakın geçmez. Programın son pası her
zaman geri çekilir. Kesme çizgileri asla değişmez. 3D görünümde bağlantı,
turuncu kesikli geri çekilme yerine kısa, düz gri bir çizgidir.

ERKEN DUR (mm) — GERİ gelen stroku erken bitir
Bazı stroklar blank kenarına doğru DIŞA gider, bazıları mandrele doğru
GERİ gelir. Bu sayı yalnızca GERİ gelenlere dokunur:

  geri pas   P3 → mandrel duvarı. Kırpılır.
  ters pas   P3 → düz kolun uzak ucu. Kırpılır.
  ileri pas  blank kenarına doğru gider. ASLA kırpılmaz — o uç için
             Reach veya Sac çarpanını kullanın.

10 yazarsanız içeri giden strok, biteceği yerden 10 mm önce durur;
mesafe YOL BOYUNCA ölçülür (bükülmüş veya kıvrılmış çıkışta da gerçek
10 mm). Boş veya 0 = KAPALI, varsayılan budur; mevcut hiçbir program
oynamaz. Alan yalnızca içeri giden stroku olan operasyonlarda görünür,
altında gri bir hatırlatma ile.

"İleri ve geri pası takas et" işaretliyse iki strok yer değiştirir ve
kırpma yine İÇERİ gideni takip eder — ikinci olanı değil.

Ters pasta P1 Z'yi (yaklaşma kolu) kısaltarak da erken bitirebilirsiniz.
Farkı şu: kol uzunluğu P2 filetosunu da sınırlar, yani bir noktadan
sonra köşe yarıçapınızı sessizce küçültür. Erken dur köşeye dokunmaz.

Yapmayı REDDETTİĞİ iki şey var. Stroktan uzun bir kırpma UYGULANMAZ —
pas tam boyunda koşar ve program bunu bildirir, güdük bir pas göndermez.
Ve o operasyonda "Uçta çekme yok" seçeneğini kapatır: kırpılmış bir pas
artık mandrelde bitmez, o seçenek ise tam olarak buna dayanır.

KALDIĞI YERDEN — pası, önceki strokun bittiği yerden başlat
Bunu işaretlerseniz operasyonun İLK pası, mandrelin dibinden değil,
önceki strokun bittiği yerden başlar. Başka her açıdan sıradan bir
pastır — aynı açı, aynı reach, aynı eğri, aynı P2 yarıçapı. Motor
pası her zamanki gibi kurar, sonra o noktadan ÖNCEKİ kısmı siler.
Kalan parça sacın içinden başlar ve P3'e gider.

Noktayı siz yazmazsınız. Önceki strok bittiğinde rulo neredeyse
oradan okunur.

PAS O NOKTAYA KAYDIRILIR. Program, pası o noktadan geçirecek
Başlangıç Z'yi kendisi hesaplar ve onu kullanır — sizin yazdığınız
sayı yalnızca bir başlangıç tahminidir. Ne yazarsanız yazın pas aynı
yere oturur; yeri önceki strok belirler. Kaydırma, pas bilgisi
kutusunda yazar; gizli değildir.

Bu şu anlama da gelir: bu pasın mandrele nerede değdiğine artık
önceki strok karar verir. Önceki operasyonun "Erken dur" değerini
değiştirirseniz bu pas da duvar boyunca yukarı ya da aşağı kayar.

Kaydırmadan sonra artakalan (milimetrenin kesri kadar) pay, pasın
noktanın kendisinden başlatılması ve kısa bir birleşme hareketiyle
kendi çizgisine binmesiyle kapatılır.

Neden en yakın nokta, neden aynı X değil: geri pas, ileri pasın tersi
değildir. Ona bir yay verirseniz o çizgiden birkaç milimetre uzakta
gider, dolayısıyla aynı X bambaşka bir yere düşer.

Yalnızca İLK pas kesilir: 3 paslı bir operasyonda 2. ve 3. pas eskisi
gibi mandrelden başlar. Kutunun altındaki gri not bunu söyler.

"Erken dur" ile birlikte ikisi M harfini çizer:

  operasyon 1   ileri pas              blank kenarına doğru
                geri pas, erken durur  yolun bir kısmı geri
  operasyon 2   ileri, kesilmiş        oradan yine dışarı
                geri pas               ta içeri kadar

Kesilmiş pasın TAMAMI çıkış kolu sayılır — yaklaşma kolu ve P2 köşesi
silindi — bu yüzden nokta sayısını "Çıkış Maks. Nokta" belirler,
"P2 Maks. Nokta" değil. Onun yönettiği köşe artık orada yok.

Yapmayacağı iki şey var. Operasyondan önce hiçbir şey koşmadıysa
başlanacak nokta yoktur; pas o noktanın yakınından hiç geçmiyorsa da
kesim yapılamaz.
Her iki durumda da pas tam boyunda koşar ve program bunu bildirir,
sessizce hiçbir şey yapmaz.


HESAPLA
════════════════════════════════════════════════════════════════
Operasyonlarda veya parametrelerde herhangi bir değişiklikten sonra
tüm takım yollarını yeniden oluşturmak için Hesapla'ya basın. 3D
görünüm otomatik olarak güncellenmez (Otomatik Hesaplama açık
değilse). Dışa aktarmadan önce her zaman hesaplayın.
""",
    },

    "tools": {
        "EN": """\
TOOL SETUP & CALIBRATION
════════════════════════════════════════════════════════════════
Every operation forms metal with a ROLLER, chosen from the Tool
library (Program tab -> Tools...). Getting a tool right has two
independent parts: its GEOMETRY (the 3D shape) and its CALIBRATED
REACH (where its contact point sits in machine coordinates).


1. ADD A TOOL
----------------------------------------------------------------
Program tab -> Tools... -> fill in:
  - ID    - a unique code, e.g. T0104. This ALSO names the tool's
            geometry file.
  - Name / Type / Color - labels only.
Then click Browse and pick the roller's STEP file. On Add/Save the
program COPIES that file into a tool_geometry/ folder next to the
app and renames it after the ID (tool_geometry/T0104.STEP), so the
tool is portable: it travels on a git pull or a copied exe and is
found automatically on any machine. You never manage the path by
hand.


2. RADIUS vs Rr (r_tool) - READ THIS
----------------------------------------------------------------
These are two DIFFERENT numbers:

  - Radius - pure geometry: the disc radius measured from the STEP
    file (centre to rim). The "Calculate radius from STEP" button
    fills this.

  - Rr / r_tool - the CALIBRATED distance from the machine's X
    reference (the disc centre) to the point that actually touches
    the part. This is what the toolpath USES. If you leave Rr
    empty, the path falls back to Radius.

THE RULE: Rr must be GREATER THAN OR EQUAL TO Radius. Rr is the
distance to the contact rim; set it SMALLER than the disc radius
and the machine drives the roller centre too close, so the rim
GOUGES the part. Whenever you change a tool's STEP/geometry,
recalculate Radius AND update Rr - a stale Rr from the old shape
is the classic gouge trap.

Safe options when you have no calibrated number yet:
  - set Rr = the calculated Radius (a correct starting point), or
  - clear Rr so it falls back to Radius automatically.

The tool list has an Rr column so you can see this at a glance. A
tool with no calibrated Rr reads "! <number> (uncalibrated)", where
<number> is the Radius the path will use instead. It is a LABEL,
not a block - the tool still behaves exactly as it always has, and
clearing Rr remains a valid choice. It only tells you that nobody
has confirmed that number on the machine yet. Worth knowing,
because an uncalibrated tool also skips the Rr-vs-Radius gouge
check above, which can only run once Rr is set.


3. CALIBRATE (touch-point)
----------------------------------------------------------------
Radius from the STEP is only geometry. The TRUE Rr comes from
touch-point calibration, because the machine's zero may not sit
exactly at the disc centre. Open the touch-point calibration
dialog, jog the roller until it just touches a known surface, read
the DRO, enter the values and apply. See "Calibration - the most
important step" in the Machine tab for the full procedure and the
Challenger Rr helper. Re-calibrate whenever you change the roller
or re-home the machine.


4. CHANGE A TOOL'S STEP LATER
----------------------------------------------------------------
Tools... -> click the tool in the list -> Browse a new STEP ->
Save changes (keep the ID the same). The new file replaces
tool_geometry/<id>.STEP automatically. Recalculate Radius and
re-check Rr afterwards (see the rule in step 2).


5. SHARE TOOLS WITH ANOTHER PC
----------------------------------------------------------------
In the Tool window: Export Library... writes one .zip (all tools +
their STEP files); Import Library... reads it back, copies the
geometry in and merges (asking before overwriting same-ID tools).
Geometry travels by ID, so nothing has to be re-added - but Rr is
machine-specific, so re-check calibration after importing.


QUICK CHECKLIST FOR A NEW TOOL
----------------------------------------------------------------
  [ ] ID set, STEP browsed, Add/Save (auto-copied by ID)
  [ ] Calculate radius from STEP  -> Radius filled
  [ ] Rr set (calibrated, or = Radius as a start; never < Radius)
  [ ] Select the tool -> 3D roller looks right
  [ ] Touch-point calibration done for this machine
""",
        "TR": """\
TAKIM KURULUMU & KALİBRASYON
════════════════════════════════════════════════════════════════
Her operasyon metali bir RULO ile şekillendirir; rulo Takım
kütüphanesinden seçilir (Program sekmesi -> Takımlar...). Bir
takımı doğru ayarlamanın iki bağımsız parçası vardır: GEOMETRİSİ
(3B şekil) ve KALİBRE ERİŞİMİ (temas noktasının makine
koordinatlarındaki yeri).


1. TAKIM EKLEME
----------------------------------------------------------------
Program sekmesi -> Takımlar... -> doldurun:
  - ID    - benzersiz bir kod, örn. T0104. Bu AYNI ZAMANDA takımın
            geometri dosyasını adlandırır.
  - Ad / Tip / Renk - yalnızca etiket.
Sonra Gözat'a tıklayıp rulonun STEP dosyasını seçin. Ekle/Kaydet'te
program bu dosyayı uygulamanın yanındaki tool_geometry/ klasörüne
KOPYALAR ve ID ile adlandırır (tool_geometry/T0104.STEP); böylece
takım taşınabilir olur: git pull veya kopyalanan bir exe ile gelir
ve her makinede otomatik bulunur. Yolu asla elle yönetmezsiniz.


2. RADIUS ile Rr (r_tool) FARKI - MUTLAKA OKUYUN
----------------------------------------------------------------
Bunlar İKİ FARKLI sayıdır:

  - Radius - salt geometri: STEP dosyasından ölçülen disk yarıçapı
    (merkezden kenara). "STEP'ten yarıçap hesapla" düğmesi bunu
    doldurur.

  - Rr / r_tool - makinenin X referansından (disk merkezi) parçaya
    gerçekten TEMAS eden noktaya kadar olan KALİBRE mesafe. Takım
    yolu BUNU kullanır. Rr boş bırakılırsa yol Radius'a düşer.

KURAL: Rr, Radius'tan BÜYÜK VEYA EŞİT olmalıdır. Rr temas kenarına
olan mesafedir; disk yarıçapından KÜÇÜK ayarlarsanız makine rulo
merkezini fazla yaklaştırır ve kenar parçayı DALAR (gouge). Bir
takımın STEP/geometrisini her değiştirdiğinizde Radius'u yeniden
hesaplayın VE Rr'yi güncelleyin - eski şekilden kalan bayat Rr,
klasik dalma tuzağıdır.

Henüz kalibre değeriniz yoksa güvenli seçenekler:
  - Rr = hesaplanan Radius yapın (doğru bir başlangıç), veya
  - Rr'yi boşaltın; otomatik olarak Radius'a düşer.

Takım listesinde bir Rr sütunu vardır; durumu tek bakışta
görürsünüz. Kalibre Rr'si olmayan takım "! <sayı> (kalibresiz)"
şeklinde görünür; <sayı>, yolun onun yerine kullanacağı Radius
değeridir. Bu bir ETİKETTİR, engel değil - takım her zamanki gibi
çalışır ve Rr'yi boş bırakmak hâlâ geçerli bir seçimdir. Yalnızca
o sayıyı makinede henüz kimsenin doğrulamadığını söyler. Bilmekte
fayda var: kalibresiz bir takım, yukarıdaki Rr-Radius dalma
kontrolünü de atlar; o kontrol ancak Rr girilince çalışır.


3. KALİBRASYON (touch-point)
----------------------------------------------------------------
STEP'ten gelen Radius yalnızca geometridir. GERÇEK Rr, touch-point
kalibrasyonundan gelir, çünkü makinenin sıfırı tam olarak disk
merkezinde olmayabilir. Touch-point kalibrasyon diyaloğunu açın,
ruloyu bilinen bir yüzeye tam değecek şekilde ilerletin, DRO'yu
okuyun, değerleri girip uygulayın. Tam prosedür ve Challenger Rr
yardımcısı için Makine sekmesindeki "Kalibrasyon - en önemli adım"
bölümüne bakın. Ruloyu değiştirdiğinizde veya makineyi yeniden
home'ladığınızda yeniden kalibre edin.


4. BİR TAKIMIN STEP DOSYASINI SONRADAN DEĞİŞTİRME
----------------------------------------------------------------
Takımlar... -> listeden takıma tıklayın -> yeni STEP'e Gözat ->
Değişiklikleri Kaydet (ID'yi aynı tutun). Yeni dosya
tool_geometry/<id>.STEP'i otomatik değiştirir. Sonrasında Radius'u
yeniden hesaplayın ve Rr'yi yeniden kontrol edin (2. adımdaki
kural).


5. TAKIMLARI BAŞKA BİR PC İLE PAYLAŞMA
----------------------------------------------------------------
Takım penceresinde: Kütüphaneyi Dışa Aktar... tek bir .zip yazar
(tüm takımlar + STEP dosyaları); Kütüphaneyi İçe Aktar... geri
okur, geometriyi kopyalar ve birleştirir (aynı ID'lileri
değiştirmeden önce sorar). Geometri ID ile taşınır, yani hiçbir şey
yeniden eklenmez - ama Rr makineye özeldir, içe aktardıktan sonra
kalibrasyonu yeniden kontrol edin.


YENİ BİR TAKIM İÇİN HIZLI KONTROL LİSTESİ
----------------------------------------------------------------
  [ ] ID girildi, STEP seçildi, Ekle/Kaydet (ID ile otomatik kopya)
  [ ] STEP'ten yarıçap hesapla  -> Radius doldu
  [ ] Rr ayarlandı (kalibre, ya da başlangıç için = Radius; asla < Radius)
  [ ] Takımı seç -> 3B rulo doğru görünüyor
  [ ] Bu makine için touch-point kalibrasyonu yapıldı
""",
    },

    "machine": {
        "EN": """\
MACHINE SETUP — KEY CONCEPTS
════════════════════════════════════════════════════════════════
Coordinate system
  The software works in its own CAM coordinate space. You define
  how that maps to machine coordinates: where the origin is,
  which direction each axis points, and whether to output radius
  or diameter values.

  Get this right first. All exported coordinates depend on it.

Home / Program Start position
  Where the roller goes at the start of the program and returns
  to after each pass. Set this to a position that is safely
  clear of the workpiece, chuck, and tailstock on all axes.
  Too close = crash risk. Too far = wasted cycle time.

  Both Program Start fields carry a reminder of the last touch
  calibration underneath — the raw DRO reading you entered, tagged
  with the tool and the date. Program Start is a CAM coordinate that
  the post-processor converts on the way out, so it will not look
  like the DRO number; the reminder is there so you can see at a
  glance which calibration this machine profile is standing on.

  A saved .nc file opens with two moves to this position (Z first,
  then X) so the control starts from a known point. A PLC recipe
  (SCL) does NOT: the machine homes before every run, so those two
  moves would only pull the roller back to zero after homing — or
  after the operator has jogged it in. The recipe therefore starts
  straight into the program. Program End is unaffected; the roller
  still parks here when the program finishes.

Program End position
  Where the roller parks after the last pass. It defaults to
  "Same as Program Start", which is what the program has always
  done — untick the box only if you want it to finish somewhere
  else, for example clear of the tailstock for unloading.

  Use this rather than putting a G0 move in the G-Code Footer. The
  footer text is sent to the machine exactly as you type it, so it
  is raw machine coordinates: it bypasses the axis inversion, G54
  offset and diameter-mode conversion, it will not follow a later
  change to the machine profile, and the 3D simulation never sees
  it. Program End goes through the same transform as every other
  coordinate and does show up in the simulation.

Retract distances
  After each pass, the roller steps back by the retract amount
  before returning home. This prevents the roller from dragging
  across the part on the repositioning move.

Workspace limits
  Define the physical travel range of your machine. These are
  used to draw the workspace box in the 3D view as a visual
  reference. The software does not currently enforce hard limits
  — it is your responsibility to check that paths stay inside.

Clamp Zone Default (counter-press)
  The base region of the part is held between the counter-press
  and the mandrel and is never formed. Set the clamped depth here
  (mm, measured up from the mandrel base) as the machine default.
  Each program can override it on the Process tab ("Clamp Zone");
  0 there means "use this machine default". The excluded region is
  drawn as a translucent red band in the 3D view. For now this is
  advisory only: an operation that starts inside the band is logged
  as a warning but the path is still generated — so keep setting the
  first operation's Start Z above the band as you do today.

Roller approach side
  Whether the roller approaches from the positive or negative X
  side of the mandrel axis. Changing this mirrors all path
  coordinates. Set it to match your machine's physical layout.

Saving machine settings
  All fields on this tab (home, retract, offsets, workspace,
  G-code output, …) belong to the active machine profile. They
  are auto-saved to that profile as soon as you change them, so
  your edits survive a restart. The "Save Machine Profile" button
  at the top-right does the same thing on demand.


MACHINE TYPES
════════════════════════════════════════════════════════════════
The machine you selected at startup (license window) decides what
this software shows:

ID111 — Spinning Lathe (cold, two-axis)
  Full feature set including the Siemens PLC sections (PLC mode,
  custom commands, M-code table) and SCL / Recipe CSV export.

ID112 — Hot Spinning Lathe (tilt-arm)
  Hot spinning machine with the X slide on a rotary arm and a
  CODESYS-based controller. The Siemens-specific sections and
  SCL export are hidden for this machine.

  Tilt-arm (B axis) kinematics:
  - Machine tab gains a "Tilt Arm (B Axis)" section: pivot X/Z,
    B min/max limits, B home and B sign. These are placeholder
    values until the machine drawings arrive.
  - Each roughing/finishing operation gains a "Tilt Mode (B)"
    selector: "Surface Normal" makes the roller follow the
    mandrel surface normal (plus an optional Tilt Offset
    lead/lag angle); "Start→End Angle" ties the angle to the
    surface position — "Tilt @ Start Z" applies at the
    operation's Start Z, "Tilt @ End Z" at its End Z, with a
    linear transition in Z between them. The same Z always
    yields the same angle, on every pass and in both travel
    directions. Tilt is clamped to the B limits; violations
    are reported as kinematic warnings in the log.
  - B = 0° means the slide is purely radial (same posture as
    machine ID111); positive B leans the tool toward +Z.
  - G-code output carries a B word on every cutting move; the
    pass info panel and the PDF operation sheet show each
    pass's B start → end angles as an operator reference.
  - The 3D simulation tilts the roller live and the position
    monitor shows the current B angle.
  Heating control and the CODESYS controller export are added
  in upcoming versions.

Each physical machine has its own profile file and settings; the
license file controls which machines you can open.


CALIBRATION — the most important step
════════════════════════════════════════════════════════════════
Calibration defines where the roller tip is in machine
coordinates. Without correct calibration, all paths will be
offset by a fixed amount — correct shape, wrong position.

Procedure:
1. Manually jog the roller until the tip just touches the
   mandrel surface (or blank surface, depending on the
   calibration reference you are using).
2. Read the X and Z coordinates from the machine's DRO.
3. Enter those values in the calibration dialog.
4. Apply to the appropriate parameters (the dialog shows
   which apply buttons affect which parameters).

Repeat the calibration whenever you change the roller, re-home
the machine, or suspect the position has drifted.

Challenger Rr — a second way to measure the tool's reach:
"Rr" is how far the roller reaches from the machine reference to
the point that touches the part. Normally each tool's Rr is
measured one way. The problem: that measurement can come out a
little different for each tool, so calibrating with one tool and
then running another can leave a small gap.

Example: you calibrate with tool 1 and it is correct. You switch
to tool 2, and it stops about 1 mm short of the part. The tool is
fine — the two tools were just measured slightly differently.

The dialog now shows a "Challenger Rr" for the selected tool. It
measures every tool the SAME way (from the tool's STEP file), so
the tools stay consistent with each other. To test it:

  1. Pick tool 1, click "Use ▸", do the touch, and Apply.
  2. Pick tool 2, click "Use ▸", and do its touch.
  3. If the gap is gone, this way of measuring is better.

Important: "Use ▸" only fills the Rr box for this calibration. It
does NOT change the tool library and saves no tool value.


M-CODES
════════════════════════════════════════════════════════════════
M-codes drive things that are not the roller — an air cylinder, a
clamp, a valve. They are set up here in the Machine tab, and they
go into every program made for this machine WITHOUT appearing in
the operation list. Two sections work together:

  M-Code Definitions   What each code MEANS. One line per code.
                       Describe the parameter in the same
                       sentence, e.g.
                         M41 → "Back support cylinder:
                                1 for relax, 2 for retract"
                       Select a row to load it into the fields;
                       Add then updates that code in place.

  Adding M code        WHEN each code fires, one row per firing.
                       Each row reads as a sentence:
                         When [pass] = [3] do [M41 P2] note […]

                         program_start → at the very top of the
                                         program, BEFORE the tool
                                         change and BEFORE the
                                         spindle starts. Use this
                                         for anything that must
                                         act while the part is
                                         still stationary. No
                                         value needed.
                         pass          → before that global pass
                                         number (1-based)
                         z             → when Z crosses that
                                         value inside a pass
                       The Note column is a short label for THAT
                       row — the description covers the whole
                       code, so it cannot tell M41 P1 apart from
                       M41 P2, but the note can ("relax" /
                       "retract"). Press "?" to read the full
                       description of the selected row's code.
                       Select a row to load it into the fields,
                       then Update to change it.

The back-support cylinder has no special section any more. Its
extend is just another row: trigger program_start, command
M40 P<mm>. Extend, relax and retract therefore sit together in
one list, in the order the machine runs them. That matters —
when the extend lived in a separate checkbox it could be
switched off while the valve rows kept firing, commanding
valves on a cylinder that had never come out.

The cylinder's 3D-view settings (show it, X position, Z base)
are in the Process & Visual tab, since they only affect the
drawing. How far it is drawn extended is read from your M40
command, so the picture cannot disagree with the program.

The P value of any custom command — M40 included — is exported
to the PLC exactly as you typed it. The CAM does not rescale or
reinterpret it; what the number means is defined on the PLC
side. P must be a whole number from 0 to 255, because the PLC's
Param field is one byte; anything else is refused at export
rather than quietly rounded.

TO SEE WHAT A PROGRAM ACTUALLY CONTAINS, use
Help ▸ Preview & Analyze. It lists every M-code the program will
carry, in the order the machine will execute them, each with its
description. This is the only place that shows them all together
— if a command you expected is missing, or one you forgot is
still there, it shows up in that list.

Watch out: a "pass" trigger is pinned to a pass NUMBER. Add a
pass, delete one, or reorder operations, and the command moves to
a different point in the process without warning. After changing
the program list, check the list in Preview & Analyze again.

If a command points at a pass the program does not have, the
export stops and asks: move it to the last pass, leave it out of
this file, or cancel so you can fix the table. Either of the
first two applies to that file only — your command table is
never edited for you.

Two commands on the SAME pass both run, in table order (top
first). Use the ▲ ▼ buttons to set that order.


TOOLS THIS COMPUTER DOES NOT HAVE
════════════════════════════════════════════════════════════════
The tool library is local to each computer — it is never carried
inside a program file. A program only records WHICH tool each
operation uses; the tool's calibrated reach is refreshed from
your own library before every calculation, so your calibration
always wins.

The one case that cannot self-correct is a tool your library does
not contain: there is nothing to refresh from, so the operation
keeps the reach saved inside the program file — calibrated on
another machine. Reach is the clearance, so export is BLOCKED
with a window naming the tool and the operations using it.

Fix it by adding the tool in the Tools window, or by importing
the tool library from the machine the program came from
(Tools ▸ Export / Import).


SAVING A PROGRAM — and the questions before big changes
════════════════════════════════════════════════════════════════
Project ▸ Save (Ctrl+S) saves to the program's own .ssp file. A
program that has no file yet asks for a name the first time.
Project ▸ Save Project As… saves a copy under a new name; from then
on Ctrl+S saves to that new file.

The title bar shows the program's name. A "*" after it means
there are changes that are not saved yet. Undoing back to the
saved state makes the "*" go away again. Camera, view switches,
colours and machine settings do not count — they are not part
of the program.

When there are unsaved changes, SoftSpinner asks before it
replaces or closes the program:  opening another program,
loading a different model, closing SoftSpinner.
  Save        — save first, then go on
  Don't save  — go on; the changes are lost
  Cancel      — nothing happens

Loading a DIFFERENT model always shows one window first: old →
new model, how many operations get new passes, the blank radius
that will be used, and that heights / reach / angles keep their
mm values (they are not scaled). With unsaved changes it offers
"Save, then change". With locked rows the locked-rows window is
shown instead (after the save question).

BACKUP COPIES (the "autosave" folder next to SoftSpinner)
Every 10 minutes (Settings menu), when there are unsaved changes,
a copy of the program goes to the autosave folder. A copy is also made just
before a different model is loaded. Your own .ssp file is never
touched by this — only Save / Ctrl+S writes it. The newest 10
copies of each kind are kept (auto_… and model_…); a copy opens
like any program (Project ▸ Open Project).

If SoftSpinner did not close normally (crash, power cut), the next
start asks whether to open the newest copy from that session. It
opens under the program's own name and stays "*" until you save.

SETTINGS (the Settings menu, next to View) — SoftSpinner on THIS PC
Not machine settings (Machine tab), not program settings: nothing
here goes into a .ssp, and opening a program never changes it.
  Language        English / Türkçe / Español (was its own menu)
  Backup copies   on/off, folder (Open folder shows it), every how
                  many minutes, how many copies of each kind to keep
  Start folders   where Open Project, Load Model and the exports
                  start looking. Empty = the last folder Windows
                  remembers (as before).
  Hidden messages "Show hidden warnings again" brings back the
                  warnings you hid with "Don't show again" this
                  session; "Show What's New" opens the news window.
  When something goes wrong — "Open log folder" (spinning_cam.log).


OPENING A SAVED PROGRAM (.ssp)
════════════════════════════════════════════════════════════════
A program file also carries the machine settings that were in
force when it was saved. Those are NOT applied to your machine.
The part shape, operations and passes come from the file as
always, but Program Start / End, offsets, workspace limits, PLC
and recipe settings and the turret table stay as YOU have them.

If the file disagrees, a window lists each setting side by side —
yours and the program's. Every row starts on "Mine", so pressing
OK without reading changes nothing. Click a row (or press Space)
to take that one value from the program instead. "Don't open"
abandons the load.

Why: the machine in front of you is the real one. Before this,
opening an old program silently restored that day's settings, and
the next edit on the Machine tab made them permanent.


EXPORT FORMATS
════════════════════════════════════════════════════════════════
G-code (.nc)     Standard CNC moves. Use for most controllers.
                 Contains G0 (rapid) and G1 (feed) moves with
                 feed rates, spindle speed commands, and your
                 custom header/footer.

SCL (.scl)       Siemens TIA Portal format. Use when the machine
                 runs a Siemens S7 PLC. The paths are written as
                 structured data arrays for the PLC program.
                 PLC memory is limited (max lines per program), so
                 enable PLC Mode (Machine tab) to reduce points.
                 Tick "Auto-tune tolerance to line limit" and set a
                 Target Max Lines to have the tolerance fitted to
                 your budget automatically on export — it never
                 lowers clearance below the normal G-code path
                 (it warns if the target can't be met safely).

                 PASS MARKERS (Machine tab, PLC section): the
                 operator's screen normally shows only "Line 47 of
                 99", which says nothing about the job. Tick "Emit
                 pass markers" and the recipe carries the operation
                 and pass numbers too, so the screen reads
                 "Op 2 of 5, Pass 3 of 10". Most useful when you are
                 proving out a new part and someone is standing at
                 the machine watching.

                 IT COSTS LINES: one per operation and one per pass
                 (about 19 on a typical program, 32 on a long one).
                 On a program near the 1000-line limit that has to
                 come out of the toolpath, so the path is thinned a
                 little more. Auto-tune already allows for this - it
                 reserves the marker lines before it picks the
                 tolerance, so a program that fits still fits.
                 Leave the box off for production programs where
                 you want every line spent on the path.

                 The numbers shown are the ones already written in
                 the file as "[Op1 P2]" comments: an operation keeps
                 its row number from the operation list even if a
                 row above it is switched off, and a return pass
                 carries the same number as the pass it returns
                 from.

                 RECIPE CHAIN (Machine tab, PLC section): one PLC
                 slot holds only a limited number of lines (the
                 "Recipe DB layout", 8 x 100 = 800 on the machine
                 today). Tick "Split long programs over several
                 recipe slots" and a program that needs more is
                 written as several slots - e.g. 6, 7 and 8 - which
                 the PLC runs one after the other on the same part,
                 with the spindle turning and no operator action.
                 Needs the PLC build that knows recipe chaining.

                 On export a window asks for the product name, the
                 FIRST slot and HOW MANY slots. The point reduction
                 follows that number: with auto-tune on, the finest
                 tolerance that still fits those slots is used, so
                 giving more slots keeps more detail. A program that
                 fits fewer slots is written to fewer files, and one
                 that fits one slot is an ordinary recipe.

                 The window lists each slot with its line count. A
                 split is always between two passes or two
                 operations - never inside a pass - and a return
                 pass stays with its pass. Each split has a list
                 next to it to move it; the slots after it are then
                 re-planned. Your choices are saved with the program.

                 At a split where the roller is still at the end of
                 a pass, it first makes an EXTRA rapid move away from
                 the part ("Retract at split X / Z", 10 mm by
                 default), because a pass may have no retract of its
                 own. If the roller already moved away with a rapid,
                 or sits at the tool change point, no extra move is
                 added. The move never goes below 0. The roller
                 waits there while the PLC loads the next slot.

                 Choose a folder: one file per slot is written
                 (DB_RecipeProgram6.scl, 7, 8 ...), named "Product
                 2/3" on the operator's screen. Import ALL of them
                 into TIA together: every export gets a new chain
                 number, and the PLC refuses a slot from an older
                 export. A later slot can also be started on its own
                 for testing - its first lines set the tool, the
                 spindle and the back support as the slot before
                 left them; inside the chain the PLC skips them.

                 CONTINUOUS MOTION (Machine tab, PLC section) -
                 EXPERIMENTAL PLC ONLY: normally the machine stops
                 at every point of a pass. With "Continuous-motion
                 export" ticked, cutting moves are written so the
                 experimental PLC can run through them without
                 stopping. Load such a file ONLY on that PLC: a
                 production PLC skips those lines and jumps between
                 the remaining points.

                 Where the path turns sharply the machine still
                 stops exactly on the point ("Exact stop at corners
                 from"). At smaller corners it slows down just
                 enough to stay within the corner tolerance - the
                 line INTO the corner and the line OUT of it, because
                 after a turn the axes keep drifting for a moment
                 while they already run the next line. A feed belongs
                 to a whole line, so a sharp corner between two long
                 straight lines slows both of them. Rounding the corner (a P2 radius) avoids both:
                 many small turns keep running at full feed. Lower
                 the stop angle if you would rather stop at sharp
                 corners than slow down before them; 90 degrees is the
                 ceiling, because above it the PLC faults instead of
                 blending.

                 "Drive smoothing T" is how long the DRIVE takes to
                 change speed after a corner - not the PLC scan time.
                 The corner feed is planned from it. The PLC team's
                 rule is T = 0.5 x t1 + 0.015 s, where t1 is the drive
                 smoothing time they set; t1 = 0.06 s today, so
                 T = 0.045. Ask them before changing it, and keep the
                 feed override at 100% in this mode - above it any
                 corner plan is void.

                 SHORT LINES: the PLC re-aims a non-stop line about
                 once per scan, so a line should last a few scans
                 (suggested length = 5 × feed × T, 2.5 mm at F300).
                 Before saving, the export lists the operations
                 with shorter lines and, where one helps, suggests
                 a smaller P2 Max Points or Exit Max Points to try.
                 Nothing is changed for you, and those settings
                 still refuse any value that would bring the
                 roller closer to the mandrel. Short lines are not unsafe,
                 only less smooth; you can export anyway.

                 LONG LINES ON A CURVE: the opposite problem. A curve
                 cut into a few long straight lines turns sharply at
                 each point, so the machine slows there, and every
                 line cuts inside the curve. Aim for about 2.5 mm per
                 line on curves. The same window lists these too and
                 says what to change: a bigger Exit Max Points or P2
                 Max Points when that limit is what made them long,
                 otherwise a smaller Exit Tolerance or Tolerance, or -
                 with auto-tune on - a higher line target. Straight
                 lines are never reported, however long. More points
                 only bring the path closer to the true shape.

                 In that window the green lines are what to change,
                 and the value to type is highlighted.

                 The export message and the file header say how
                 many lines run non-stop, how many corners stop and
                 how many were slowed. Nothing about the toolpath
                 changes and no line is added. With the box off the
                 file is exactly what it was before.

                 WAYPOINTS (per pass, from the Pass Table - this
                 button was called "Exit tail"): lets
                 you place the points the roller passes THROUGH
                 after P2, instead of describing the exit with
                 Reach and Pass Angle. The LAST point is where the
                 pass ends - there is no P3 - so Reach, Pass Angle
                 and P3 X/Z go read-only on an operation that uses
                 it. Remove the tail and they come back.

                 SHAPE (per pass, top of the window):
                   Straight lines  Your points ARE the path. Five
                                   points cost five lines in the
                                   recipe. This is the default and
                                   what this machine wants: it
                                   stops at every point and has a
                                   1000-line budget.
                   Smooth curve    A curve is drawn through your
                                   points. Rounder motion, but it
                                   turns five points into about a
                                   hundred - normally too many to
                                   afford here. Kept for a control
                                   system that can blend corners.
                 The status line tells you what the tail costs
                 before you commit it.

                 Each point is measured either From P2 (moving it
                 moves only that point) or From previous (moving it
                 drags the ones after it). Both describe the same
                 shape; pick whichever is easier to think in.
                 +DX is always AWAY FROM THE AXIS and +DZ toward
                 the open end, whichever side of the mandrel your
                 roller is mounted on - the same sense as the
                 operation's own P3 X / P3 Z fields. A
                 Feed on a point applies to the stretch ARRIVING at
                 it, so put the slow number on the point near the
                 blank edge; leave it empty to keep the previous
                 speed.

                 The window opens filled with the pass's current
                 shape, so you always start from something that
                 already runs. A point that would put the roller
                 inside the operation's clearance is REFUSED and
                 the old value kept - the red dashed line in the
                 preview is that limit. Because the roller passes
                 through every point, the whole tail is re-checked
                 on each edit: two safe points can still bow into
                 the part between them.

                 Needs a LINEAR Pass Shape. A "spline" shape draws
                 P1-P2-P3 as one curve and never looks at your
                 points. Also not available on reverse passes or on
                 operations with a back pass, and an operation that
                 ends in a waypoint cannot be used by Continue.

                 BEFORE AN EXPORT you are told about three things,
                 because a drawn path is the one place you type raw
                 geometry: a path that comes closer to the part than
                 the operation allows; points that are stored but
                 not running (one of the cases above); and a pass the
                 safety floor had to move outward, which takes the
                 drawn path with it - worth checking it still touches
                 the part where you meant.

                 BREAK POINTS (per pass, from the Pass Table):
                 the other way to shape the exit, and the one to
                 reach for first because it is cheap. Instead of
                 placing points, you say "at 40% along the exit,
                 bend the rest by -12 degrees", and you can list
                 several. Angles are RELATIVE: two rows of 10
                 degrees turn the tail 20 degrees in total. Each
                 break is one corner, so it costs about one recipe
                 line.

                 This replaces the old Exit Mid Rotation field,
                 which allowed a single break and lived on the
                 operation. Programs that still carry it keep
                 running exactly as before - the window opens
                 showing that break, and it stays on the operation
                 until you press OK here.

                 APPLY TO: this pass, or all passes at once. With
                 ALL PASSES you can also RAMP THE ANGLE: each row
                 goes from its Angle on the first pass to the
                 "Angle at last pass" value on the last one, in
                 equal steps - the same idea as Progressive in the
                 Pass Table. Leave the last column empty to keep a
                 row constant. The ramp writes the values once; you
                 can edit any single pass afterwards.

                 Break points need Pass Shape = linear_approach,
                 and are off when the Exit Mid Radius curl is set
                 (the curl shapes that leg instead). If a break
                 swings the tail too close to the part you are
                 WARNED rather than blocked: the safety floor will
                 push the whole pass outward to keep it clear,
                 which also moves where the roller touches.

                 ON A REVERSE PASS they work the same way, with
                 nothing to switch on first - a reverse pass is
                 just the forward pass driven backwards. Exit Max
                 Points caps them the same way, and warns the same
                 way when a tight cap flattens one. Three things
                 differ, and they are worth knowing:

                 1. The percentage is a PLACE ON THE PART, not a
                    moment in the stroke. 0% is at the mandrel, 100%
                    at the far end of the leg - the same in both
                    directions. A reverse pass simply drives that
                    leg the other way, so the roller reaches your
                    40% break near the END of its travel, not near
                    the beginning. The shape it cuts is identical.
                 2. Adding breaks MOVES WHERE THE PASS STARTS. On a
                    forward pass the breaks move the end point; on a
                    reverse pass that same point is where the roller
                    first touches down, so the rapid approach lands
                    somewhere new. Check it before running.
                 3. NO BACK PASS. A reverse pass already is the
                    return stroke, so the Back Pass tick does
                    nothing on a reverse operation.

                 Angles mean the same thing in both directions: the
                 same numbers produce the same shape on the metal.

                 EXIT MAX POINTS (Path Shape): the same idea for
                 the P2->P3 exit leg, and it applies whichever
                 shape made that leg - Exit Bow, Exit Arc Angle or
                 the mid-curl all end up there. Measured on one
                 pass: a straight exit costs 1 point in the recipe,
                 an Exit Bow of 14 mm costs 8. Empty = no cap.
                 Same safety rule as below, and it is NEVER applied
                 to a hand-drawn exit path - those points are yours.

                 P2 MAX POINTS (roughing, Path Shape): caps how
                 many points the P2 corner fillet may use in the
                 PLC recipe. The machine stops and re-accelerates
                 at every point, so a densely sampled fillet runs
                 slow and choppy; fewer points give smoother
                 motion at the cost of a coarser corner. Empty =
                 no cap (today's behaviour). Two things to know:
                 it affects the SCL recipe ONLY — the 3D view and
                 the .nc file stay full resolution, so nothing on
                 screen changes; and the cap is ignored on any
                 pass where it would reduce clearance, because a
                 long chord across a fillet can cut the corner
                 into the part. You are told which passes kept
                 their points. Typical: 4-8.

                 Tools > SCL Inspector shows this thinned route
                 over the full one, plus every move between the
                 passes, read from the recipe itself: rapids to
                 the pass start, retracts, mandrel-end links,
                 tool change / program end and Point ops. Each
                 kind has its own checkbox. Mouse wheel zooms,
                 dragging moves the view, a click on a line picks
                 its pass, a double-click zooms to it, and the ☑
                 column hides or shows single passes. It follows
                 the program while open (no need to press
                 Refresh), and shows only a note when PLC mode is
                 off, because then the SCL file keeps every point.
                 Its tolerance, line count, line numbers and feeds
                 are exactly the export's (pass markers and
                 continuous planning included). "Colour by feed"
                 colours each line by its planned speed (slow =
                 red, fast = cyan) and "Full stops" marks every
                 point where the machine stands still; each has
                 its own checkbox. Hovering a point shows its
                 recipe line (e.g. line 147 = Lines2[47]), CMD
                 and F; "Go to line" jumps to a number read off
                 the HMI. "Open .scl file..." shows a file that
                 went to the machine instead of this program, and
                 "Compare with .scl..." lays a second file over it
                 in light grey (its own checkbox too). Files are
                 drawn with this program's machine settings.

                 The generated block is a LOAD-MEMORY recipe DB
                 (standard access, UNLINKED) matching the PLC's
                 DB_RecipeProgram1..10 layout. It cannot be
                 monitored online — that is expected; the PLC
                 copies it into DB_SelectedRecipe at cycle start.

                 RECIPE DATABASE LAYOUT: set once, under
                 Machine ▸ PLC ▸ "Recipe DB layout…". The current
                 setting is shown next to the button. The lines are
                 split into chunk arrays — Lines1..Lines10, each
                 100 lines by default — because the PLC copies the
                 recipe out of load memory one declared array at a
                 time. Global line g lands at
                 Lines[(g / 100) + 1][g mod 100]; the line count in
                 the header still counts globally.

                 It describes the PLC on the other end, not the
                 program, so it is saved with the MACHINE and the
                 export does not ask about it. The export opens the
                 window only when the saved layout cannot hold the
                 recipe it is about to write — a size smaller than
                 the line count gets grown automatically, and growing
                 it adds arrays the PLC loader was not built for.

                 BOTH NUMBERS MUST MATCH THE PLC'S LOADER. Too few
                 arrays is a TIA compile error (harmless), but a
                 wrong chunk SIZE compiles cleanly and reassembles
                 the recipe scrambled — the dialog warns when you
                 leave the layout the PLC expects. The geometry is
                 written into the file as "// CHUNKS: 10 x 100" and
                 the export refuses to write a file whose mapping
                 does not check out.

                 Chunk size 0 emits the old single Lines array; the
                 current PLC loader cannot read it.

                 CHECKSUM: the header also carries a checksum over
                 the emitted lines, shown when the export finishes.
                 The PLC recomputes it after loading and refuses to
                 run if it disagrees (error 16#0316) — that catches
                 a recipe that arrived complete but wrong, which the
                 PLC's own line check cannot see. If a load is
                 refused, quote this number and re-export.

Recipe CSV       A simplified pass-by-pass parameter table.
                 Useful for documentation, setup sheets, and
                 importing into other tools.

PDF report       A printable sheet with the operation list, pass
                 summary, and a 2D XZ diagram of the toolpaths.
                 Use as a machine-side setup reference.
""",
        "TR": """\
MAKİNE KURULUMU — TEMEL KAVRAMLAR
════════════════════════════════════════════════════════════════
Koordinat sistemi
  Yazılım kendi CAM koordinat uzayında çalışır. Bunun makine
  koordinatlarıyla nasıl eşleştiğini tanımlarsınız: orijin nerede,
  her eksen hangi yönde, çıkışta yarıçap mı çap mı kullanılsın.

  Önce bunu doğru ayarlayın. Dışa aktarılan tüm koordinatlar
  buna bağlıdır.

Home / Program Başlangıç Pozisyonu
  Rulonun program başında gittiği ve her pasosundan sonra döndüğü
  konum. Bunu tüm eksenlerde iş parçasından, bağlama aparatından
  ve puntadan güvenli şekilde uzakta bir konuma ayarlayın.
  Çok yakın = çarpışma riski. Çok uzak = gereksiz çevrim süresi.

  Her iki Program Başlangıç alanının altında son temas
  kalibrasyonunun hatırlatması vardır — girdiğiniz ham DRO okuması,
  takım ve tarih etiketiyle. Program Başlangıcı, post-processor'ın
  dışa aktarırken dönüştürdüğü bir CAM koordinatıdır; bu yüzden DRO
  değerine benzemez. Hatırlatma, bu makine profilinin hangi
  kalibrasyona dayandığını bir bakışta görebilmeniz içindir.

  Kaydedilen .nc dosyası bu konuma iki hareketle başlar (önce Z,
  sonra X) — böylece kontrol bilinen bir noktadan başlar. PLC reçetesi
  (SCL) ise BAŞLAMAZ: makine her çalıştırmadan önce home yapıyor,
  dolayısıyla bu iki hareket rulonu home'dan sonra (veya operatör
  içeri jog ettikten sonra) yalnızca sıfıra geri çeker. Bu yüzden
  reçete doğrudan programa girer. Program Sonu etkilenmez; program
  bittiğinde rulo yine buraya park eder.

Program Sonu konumu
  Son pastan sonra rulonun park ettiği yer. Varsayılanı "Program
  Başlangıcı ile aynı"dır — programın her zaman yaptığı şey budur.
  Kutunun işaretini yalnızca program başka bir yerde bitsin
  istiyorsanız kaldırın (örneğin parça çıkarmak için puntadan uzak).

  Bunun için G-Code Alt Bilgi'ye G0 satırı YAZMAYIN. Alt bilgi metni
  makineye yazdığınız gibi aynen gider, yani ham makine koordinatıdır:
  eksen çevirme, G54 ofseti ve çap modu dönüşümünü atlar, makine
  profilinde sonradan yaptığınız değişikliği takip etmez ve 3B
  simülasyon onu hiç görmez. Program Sonu ise diğer tüm koordinatlarla
  aynı dönüşümden geçer ve simülasyonda görünür.

Geri çekilme mesafeleri
  Her pasosundan sonra, rulo home'a dönmeden önce geri çekilme
  miktarı kadar geri adım atar. Bu, yeniden konumlandırma
  hareketinde rulonun parça üzerinden sürünmesini önler.

Çalışma alanı sınırları
  Makinenizin fiziksel hareket aralığını tanımlar. Bunlar 3D
  görünümde görsel referans olarak çalışma alanı kutusunu çizmek
  için kullanılır. Yazılım şu anda sert sınırları zorlamaz —
  yolların içinde kalmasını kontrol etmek sizin sorumluluğunuzdadır.

Rulo yaklaşım tarafı
  Rulonun mandrel eksenine pozitif mi yoksa negatif X tarafından
  mı yaklaştığı. Bunu değiştirmek tüm yol koordinatlarını
  yansıtır. Makinenizin fiziksel düzenine uyacak şekilde ayarlayın.

Makine ayarlarını kaydetme
  Bu sekmedeki tüm alanlar (home, geri çekilme, ofsetler, çalışma
  alanı, G-code çıkışı, …) aktif makine profiline aittir.
  Değiştirdiğiniz anda profile otomatik kaydedilir, böylece
  düzenlemeleriniz yeniden başlatmadan sonra da korunur. Sağ
  üstteki "Makine Profilini Kaydet" düğmesi de aynı işi elle yapar.


MAKİNE TİPLERİ
════════════════════════════════════════════════════════════════
Başlangıçta (lisans penceresinde) seçtiğiniz makine, yazılımın
neleri göstereceğini belirler:

ID111 — Sıvama Tezgahı (soğuk, iki eksen)
  Siemens PLC bölümleri (PLC modu, özel komutlar, M-code tablosu)
  ve SCL / Reçete CSV dışa aktarımı dahil tüm özellik seti.

ID112 — Sıcak Sıvama Tezgahı (döner kollu)
  X kızağı döner bir kol üzerinde olan, CODESYS tabanlı
  denetleyicili sıcak sıvama makinesi. Bu makinede Siemens'e özgü
  bölümler ve SCL dışa aktarımı gizlidir.

  Döner kol (B ekseni) kinematiği:
  - Makine sekmesine "Döner Kol (B Ekseni)" bölümü eklenir:
    pivot X/Z, B min/maks limitleri, B ev konumu ve B işareti.
    Makine çizimleri gelene kadar bunlar geçici değerlerdir.
  - Her kaba/bitirme operasyonuna "Eğim Modu (B)" seçici gelir:
    "Yüzey Normali" ruloyu mandrel yüzey normalini izletir
    (istenirse Eğim Ofseti ile öne/arkaya yatırma); "Başlangıç→
    Bitiş Açısı" açıyı yüzey konumuna bağlar — "Eğim @
    Başlangıç Z" operasyonun Başlangıç Z'sinde, "Eğim @ Bitiş
    Z" Bitiş Z'sinde geçerlidir, arada Z'ye göre doğrusal
    geçilir. Aynı Z her pasta ve her iki yönde de aynı açıyı
    verir. Eğim B limitlerine kırpılır; aşımlar günlükte
    kinematik uyarı olarak raporlanır.
  - B = 0° kızağın tamamen radyal olduğu anlamına gelir (ID111
    makinesiyle aynı duruş); pozitif B takımı +Z yönüne eğer.
  - G-code çıktısında her kesme hareketi B kelimesi taşır; pas
    bilgi paneli ve PDF operasyon sayfası her pasın B başlangıç
    → bitiş açısını operatör referansı olarak gösterir.
  - 3D simülasyon ruloyu canlı olarak eğer ve konum monitörü
    anlık B açısını gösterir.
  Isıtma kontrolü ve CODESYS denetleyici çıktısı sonraki
  sürümlerde eklenecektir.

Her fiziksel makinenin kendi profil dosyası ve ayarları vardır;
hangi makineleri açabileceğinizi lisans dosyası belirler.


KALİBRASYON — en önemli adım
════════════════════════════════════════════════════════════════
Kalibrasyon, rulo ucunun makine koordinatlarında nerede olduğunu
tanımlar. Doğru kalibrasyon olmadan tüm yollar sabit bir miktar
kadar ofsetlenecektir — doğru şekil, yanlış konum.

Prosedür:
1. Rulo ucunu tam olarak mandrel yüzeyine (veya kullandığınız
   kalibrasyon referansına bağlı olarak blank yüzeyine) temas
   edene kadar manuel olarak hareket ettirin.
2. X ve Z koordinatlarını makinenin DRO'sundan okuyun.
3. Bu değerleri kalibrasyon diyaloğuna girin.
4. Uygun parametrelere uygulayın (diyalog hangi uygula düğmelerinin
   hangi parametreleri etkilediğini gösterir).

Ruloyu değiştirdiğinizde, makinenin home'unu sıfırladığınızda
veya konumun kaymış olabileceğinden şüphelendiğinizde kalibrasyonu
tekrarlayın.

Challenger Rr — takımın erişimini ölçmenin ikinci bir yolu:
"Rr", rulonun makine referansından parçaya değen noktaya kadar ne
kadar uzandığıdır. Normalde her takımın Rr'si tek bir yöntemle
ölçülür. Sorun: bu ölçüm her takım için biraz farklı çıkabilir; bu
yüzden bir takımla kalibre edip başka takımla çalışınca küçük bir
boşluk kalabilir.

Örnek: Takım 1 ile kalibre ediyorsun, doğru. Takım 2'ye geçiyorsun
ve parçaya ~1 mm kala duruyor. Takım kusurlu değil — iki takım
sadece biraz farklı ölçülmüş.

Diyalog artık seçili takım için bir "Challenger Rr" gösteriyor. Bu
değer HER takımı AYNI şekilde ölçer (takımın STEP dosyasından), böylece
takımlar birbiriyle tutarlı kalır. Test etmek için:

  1. Takım 1'i seç, "Use ▸"e bas, dokunuşu yap ve Apply'la.
  2. Takım 2'yi seç, "Use ▸"e bas ve onun dokunuşunu yap.
  3. Boşluk kaybolduysa bu ölçüm yöntemi daha iyidir.

Önemli: "Use ▸" yalnızca bu kalibrasyon için Rr kutusunu doldurur.
Takım kütüphanesini DEĞİŞTİRMEZ ve hiçbir takım değerini KAYDETMEZ.


M-CODE'LAR
════════════════════════════════════════════════════════════════
M-code'lar rulo dışındaki şeyleri sürer — bir hava silindiri, bir
kıskaç, bir valf. Burada, Makine sekmesinde kurulurlar ve bu
makine için üretilen HER programa girerler; ama operasyon
listesinde GÖRÜNMEZLER. Birlikte çalışan iki bölüm var:

  M-Code Tanımları    Her kodun NE ANLAMA geldiği. Kod başına tek
                      satır. Parametreyi de aynı cümlede anlatın,
                      örn.
                        M41 → "Arka destek silindiri:
                               1 gevşetme, 2 geri çekme"
                      Bir satırı seçince alanlara dolar; Ekle o
                      kodu yerinde günceller.

  M kodu ekleme       Her kodun NE ZAMAN çalışacağı; her çalışma
                      için bir satır. Her satır cümle gibi okunur:
                        Şu anda: [pas] = [3] şunu yap: [M41 P2]

                        program_start → programın en başında,
                                        takım değişiminden VE mil
                                        dönmeye başlamadan ÖNCE.
                                        Parça hâlâ dururken
                                        yapılması gereken her şey
                                        için bunu kullanın.
                                        Değer gerekmez.
                        pass          → o global pas numarasından
                                        önce (1'den başlar)
                        z             → pas içinde Z o değeri
                                        geçtiğinde
                      Not sütunu O SATIRA özel kısa bir etikettir
                      — açıklama tüm kodu kapsar, bu yüzden
                      M41 P1 ile M41 P2'yi ayırt edemez; not
                      edebilir ("gevşet" / "geri çek"). Seçili
                      satırın kodunun tam açıklamasını okumak
                      için "?" düğmesine basın. Satırı seçince
                      alanlara dolar, Güncelle ile değiştirirsiniz.

Arka destek silindirinin artık ayrı bir bölümü YOK. Uzaması da
sıradan bir satır: tetikleyici program_start, komut M40 P<mm>.
Böylece uzat / gevşet / geri çek üçü tek listede, makinenin
çalıştırdığı sırayla durur. Bu önemli — uzatma ayrı bir onay
kutusundayken kapatılabiliyordu ve valf satırları yine de
çalışıp hiç çıkmamış bir silindirin valflerine komut veriyordu.

Silindirin 3D görünüm ayarları (göster, X konumu, Z tabanı)
Process & Visual sekmesindedir; yalnızca çizimi etkilerler.
Ne kadar uzamış çizileceği M40 komutunuzdan okunur, böylece
resim programla çelişemez.

Herhangi bir özel komutun P değeri — M40 dahil — PLC'ye tam
olarak yazdığınız gibi aktarılır. CAM bu sayıyı ölçeklemez,
yeniden yorumlamaz; ne anlama geldiği PLC tarafında tanımlıdır.
PLC'nin Param alanı tek bayt olduğu için P, 0 ile 255 arasında
tam sayı olmalıdır; başka bir değer sessizce yuvarlanmaz,
dışa aktarımda reddedilir.

BİR PROGRAMDA GERÇEKTE NE OLDUĞUNU GÖRMEK İÇİN
Yardım ▸ Önizle ve Analiz Et'i kullanın. Programın taşıyacağı
bütün M-code'ları, makinenin çalıştıracağı sırayla ve
açıklamalarıyla listeler. Hepsini bir arada gösteren tek yer
burasıdır — beklediğiniz bir komut eksikse ya da unuttuğunuz bir
komut hâlâ duruyorsa o listede ortaya çıkar.

DİKKAT: "pass" tetikleyicisi bir pas NUMARASINA sabitlenmiştir.
Pas eklerseniz, silerseniz veya operasyonları yeniden sıralarsanız
komut uyarı vermeden sürecin başka bir noktasına kayar. Program
listesini değiştirdikten sonra Önizle ve Analiz Et'teki listeye
tekrar bakın.

Bir komut programda olmayan bir pası gösteriyorsa dışa aktarma
durur ve sorar: son pasa taşı, bu dosyada atla, ya da iptal edip
tabloyu düzelt. İlk ikisi SADECE o dosyayı etkiler — komut
tablonuz sizin yerinize hiç değiştirilmez.

Aynı pasa konan iki komutun İKİSİ de çalışır, tablo sırasıyla
(üstteki önce). Sırayı ▲ ▼ düğmeleriyle ayarlayın.


BU BİLGİSAYARDA OLMAYAN TAKIMLAR
════════════════════════════════════════════════════════════════
Takım kütüphanesi her bilgisayara özeldir — program dosyasının
içinde TAŞINMAZ. Program yalnızca hangi operasyonun hangi takımı
kullandığını kaydeder; takımın kalibre edilmiş erişimi her
hesaplamadan önce sizin kütüphanenizden tazelenir, yani sizin
kalibrasyonunuz her zaman kazanır.

Kendi kendini düzeltemeyen tek durum: kütüphanenizde OLMAYAN bir
takım. Tazelenecek bir kaynak yoktur, bu yüzden operasyon program
dosyasında kayıtlı erişimi kullanmaya devam eder — başka bir
makinede kalibre edilmiş bir değeri. Erişim = clearance olduğundan
dışa aktarma ENGELLENİR; pencere takımı ve onu kullanan
operasyonları adıyla söyler.

Çözüm: takımı Takımlar penceresinden ekleyin ya da programın
geldiği makinenin takım kütüphanesini içe aktarın
(Takımlar ▸ Dışa / İçe Aktar).


PROGRAMI KAYDETME — ve büyük değişikliklerden önceki sorular
════════════════════════════════════════════════════════════════
Proje ▸ Kaydet (Ctrl+S) programı kendi .ssp dosyasına kaydeder.
Henüz dosyası olmayan bir program ilk seferde isim sorar.
Proje ▸ Projeyi Farklı Kaydet… yeni bir isimle kopya kaydeder;
bundan sonra Ctrl+S o yeni dosyaya kaydeder.

Başlık çubuğu programın adını gösterir. Arkasındaki "*" henüz
kaydedilmemiş değişiklikler olduğu anlamına gelir. Geri alarak
kaydedilmiş hâle dönerseniz "*" yine kaybolur. Kamera, görünüm
anahtarları, renkler ve makine ayarları sayılmaz — bunlar
programın parçası değildir.

Kaydedilmemiş değişiklik varsa SoftSpinner programı değiştirmeden
veya kapatmadan önce sorar: başka program açma, farklı model
yükleme, SoftSpinner'ı kapatma.
  Kaydet      — önce kaydet, sonra devam et
  Kaydetme    — devam et; değişiklikler kaybolur
  İptal       — hiçbir şey olmaz

FARKLI bir model yüklemek her zaman önce bir pencere gösterir:
eski → yeni model, kaç operasyonun yeni pas alacağı, kullanılacak
sac (blank) yarıçapı ve yükseklik / reach / açıların mm değerlerini
koruduğu (ölçeklenmezler). Kaydedilmemiş değişiklik varsa
"Kaydet, sonra değiştir" seçeneği çıkar. Kilitli satır varsa onun
yerine kilitli satırlar penceresi gelir (kaydetme sorusundan sonra).

YEDEK KOPYALAR (SoftSpinner'ın yanındaki "autosave" klasörü)
Kaydedilmemiş değişiklik varken her 10 dakikada bir (Ayarlar menüsü)
programın kopyası autosave klasörüne kaydedilir. Farklı bir model yüklenmeden
hemen önce de bir kopya alınır. Kendi .ssp dosyanıza bu yolla
DOKUNULMAZ — onu yalnızca Kaydet / Ctrl+S yazar. Her türden en yeni
10 kopya saklanır (auto_… ve model_…); bir kopya her program gibi
açılır (Proje ▸ Proje Aç).

SoftSpinner normal kapanmadıysa (çökme, elektrik kesintisi), bir
sonraki açılışta o oturumun en yeni kopyasını açmak isteyip
istemediğiniz sorulur. Kopya programın kendi adıyla açılır ve siz
kaydedene kadar "*" ile kalır.

AYARLAR (Görünüm'ün yanındaki Ayarlar menüsü) — BU PC'deki SoftSpinner
Makine ayarları (Makine sekmesi) ve program ayarları değil: buradaki
hiçbir şey .ssp'ye girmez, program açmak da bunları değiştirmez.
  Dil                English / Türkçe / Español (eskiden ayrı menüydü)
  Yedek kopyalar     aç/kapa, klasör (Klasörü aç gösterir), kaç
                     dakikada bir, her türden kaç kopya saklanacağı
  Başlangıç klasörleri  Proje Aç, Model Yükle ve dışa aktarmaların
                     açıldığı klasör. Boş = Windows'un hatırladığı
                     son klasör (eskisi gibi).
  Gizlenen mesajlar  "Gizlenen uyarıları yine göster" bu oturumda
                     "Bir daha gösterme" dediğiniz uyarıları geri
                     getirir; "Yenilikleri göster" haber penceresini açar.
  Bir sorun olduğunda — "Kayıt (log) klasörünü aç" (spinning_cam.log).


KAYITLI PROGRAM (.ssp) AÇMA
════════════════════════════════════════════════════════════════
Program dosyası, kaydedildiği andaki makine ayarlarını da içinde
taşır. Bunlar makinenize UYGULANMAZ. Parça şekli, operasyonlar ve
pasolar her zamanki gibi dosyadan gelir; ama Program Başlangıç /
Sonu, ofsetler, çalışma alanı sınırları, PLC ve reçete ayarları ile
taret tablosu SİZDEKİ gibi kalır.

Dosya farklıysa, her ayarı yan yana gösteren bir pencere açılır —
sizinki ve programdaki. Her satır "Benimki" ile başlar; okumadan
Tamam'a basmak hiçbir şeyi değiştirmez. Bir satıra tıklayarak
(veya Boşluk tuşuyla) o değeri programdan alabilirsiniz. "Açma"
düğmesi yüklemeyi tamamen iptal eder.

Neden: karşınızdaki makine gerçek olandır. Bundan önce eski bir
program açmak o günün ayarlarını sessizce geri getiriyordu ve
Makine sekmesindeki ilk düzenleme bunu kalıcı hale getiriyordu.


DIŞA AKTARMA FORMATLARI
════════════════════════════════════════════════════════════════
G-code (.nc)      Standart CNC hareketleri. Çoğu denetleyici için
                  kullanın. Besleme hızları, mil hızı komutları ve
                  özel başlık/altbilginizle G0/G1 hareketlerini içerir.

SCL (.scl)        Siemens TIA Portal formatı. Makine bir Siemens S7
                  PLC ile çalışıyorsa kullanın. Yollar PLC programı
                  için yapılandırılmış veri dizileri olarak yazılır.
                  PLC belleği kısıtlıdır (program başına azami satır),
                  bu yüzden nokta azaltmak için PLC Modunu (Makine
                  sekmesi) açın. "Toleransı satır limitine otomatik
                  ayarla" kutusunu işaretleyip Hedef Azami Satır girin;
                  tolerans dışa aktarımda bütçenize otomatik oturtulur —
                  clearance normal G-code yolunun altına asla düşürülmez
                  (hedef güvenle karşılanamazsa uyarır).

                  PASO İŞARETLERİ (Makine sekmesi, PLC bölümü):
                  operatör ekranı normalde yalnızca "Satır 47 / 99"
                  gösterir; bu, iş hakkında hiçbir şey söylemez.
                  "Paso işaretleri ekle" kutusunu işaretleyin;
                  reçete operasyon ve paso numaralarını da taşır ve
                  ekranda "Op 2 / 5, Paso 3 / 10" yazar. En çok yeni
                  bir parçayı denerken, başında biri dururken işe
                  yarar.

                  SATIR MALİYETİ VAR: her operasyon ve her paso için
                  bir satır (tipik programda ~19, uzun programda 32).
                  1000 satır sınırına yakın bir programda bu, takım
                  yolundan gider; yol biraz daha seyreltilir.
                  Otomatik ayar bunu zaten hesaba katar — toleransı
                  seçmeden ÖNCE işaret satırlarını ayırır, yani sığan
                  program sığmaya devam eder. Üretim programlarında,
                  her satırın yola harcanmasını istiyorsanız kutuyu
                  kapalı bırakın.

                  Gösterilen numaralar dosyada zaten "[Op1 P2]"
                  yorumlarında yazan numaralardır: üstündeki bir
                  satır kapatılsa bile operasyon, operasyon
                  listesindeki sıra numarasını korur; geri pas ise
                  döndüğü pasın numarasını taşır.

                  REÇETE ZİNCİRİ (Makine sekmesi, PLC bölümü): bir
                  PLC slotu sınırlı sayıda satır alır ("Reçete DB
                  düzeni"; makinede bugün 8 x 100 = 800). "Uzun
                  programı birden çok reçete slotuna böl" kutusunu
                  işaretleyin; daha uzun bir program birden çok slota
                  (örn. 6, 7 ve 8) yazılır. PLC bunları aynı parçada,
                  mil dönerken, operatör bir şey yapmadan arka
                  arkaya çalıştırır. Reçete zinciri bilen PLC sürümü
                  gerekir.

                  Dışa aktarımda bir pencere ürün adını, İLK slotu ve
                  KAÇ slot kullanılacağını sorar. Nokta azaltma bu
                  sayıya uyar: otomatik ayar açıksa o slotlara sığan
                  en ince tolerans seçilir; daha çok slot = daha çok
                  detay. Daha az slota sığan program daha az dosyaya,
                  tek slota sığan program normal bir reçeteye yazılır.

                  Pencere her slotu satır sayısıyla listeler. Bölme
                  her zaman iki pas ya da iki operasyon arasındadır,
                  asla pasın ortasında değil; geri pas kendi pasıyla
                  kalır. Her bölmenin yanındaki listeden yerini
                  değiştirebilirsiniz; sonraki slotlar yeniden
                  planlanır. Seçimleriniz programla birlikte saklanır.

                  Her bölmede merdane önce parçadan EK olarak
                  uzaklaşır ("Bölmede geri çekilme X / Z", varsayılan
                  10 mm). Bu, pasın kendi geri çekilmesine HER ZAMAN
                  eklenir, çünkü pasın hiç olmayabilir. PLC sıradaki
                  slotu yüklerken merdane orada bekler.

                  Bir klasör seçin: her slot için bir dosya yazılır
                  (DB_RecipeProgram6.scl, 7, 8 ...); operatör
                  ekranında "Ürün 2/3" diye görünür. HEPSİNİ birlikte
                  TIA'ya aktarın: her aktarım yeni bir zincir numarası
                  alır ve PLC eski bir aktarımdan kalan slotu reddeder.
                  Sonraki bir slot test için tek başına da
                  başlatılabilir: ilk satırları takımı, mili ve karşı
                  desteği önceki slotun bıraktığı gibi kurar; zincir
                  içinde PLC bu satırları atlar.

                  SÜREKLİ HAREKET (Makine sekmesi, PLC bölümü) -
                  YALNIZCA DENEYSEL PLC: normalde makine bir pasın
                  her noktasında durur. "Sürekli hareket dışa
                  aktarımı" işaretliyken kesme hareketleri, deneysel
                  PLC'nin durmadan akarak geçebileceği şekilde
                  yazılır. Böyle bir dosyayı YALNIZCA o PLC'ye
                  yükleyin: üretim PLC'si bu satırları atlar ve kalan
                  noktalar arasında atlar.

                  Yolun keskin döndüğü yerde makine yine noktada tam
                  durur ("Tam duruş: köşe açısı en az"). Daha küçük
                  köşelerde köşe toleransı içinde kalacak kadar
                  yavaşlar - köşeye GİREN satır da köşeden ÇIKAN
                  satır da, çünkü dönüşten sonra eksenler bir an
                  eski yönde kaymaya devam ederken artık sonraki
                  satırı sürerler. Besleme bütün satıra aittir; iki
                  uzun düz satır arasındaki keskin köşe İKİSİNİ de
                  yavaşlatır. Köşeyi yuvarlatmak (P2
                  yarıçapı) ikisini de önler: çok sayıda küçük dönüş
                  tam beslemeyle akar. Keskin köşelerde yavaşlamak
                  yerine durmayı tercih ediyorsanız duruş açısını
                  düşürün; TAVAN 90 derecedir, üstünde PLC harmanlamak
                  yerine hata verir.

                  "Sürücü yumuşatma T", bir köşeden sonra SÜRÜCÜNÜN
                  hızını değiştirme süresidir - PLC tarama süresi
                  değil. Köşe beslemesi buradan planlanır. PLC ekibinin
                  kuralı: T = 0.5 x t1 + 0.015 s; şu an t1 = 0.06 s,
                  yani T = 0.045. Değiştirmeden önce onlara sorun ve bu
                  modda besleme override'ını %100'de tutun - üstünde
                  köşe planı geçersizdir.

                  KISA SATIRLAR: PLC duraksız bir satırı yaklaşık her
                  taramada bir yeniden hedefler; bu yüzden bir satır
                  birkaç tarama sürmeli (önerilen uzunluk = 5 ×
                  besleme × T, F300'de 2.5 mm). Kaydetmeden önce dışa
                  aktarım, daha kısa satırı olan operasyonları
                  listeler ve işe yarayacaksa denenecek daha küçük
                  bir P2 Maks. Nokta veya Çıkış Maks. Nokta önerir.
                  Sizin yerinize hiçbir şey değiştirilmez; bu
                  ayarlar ruloyu mandrele yaklaştıracak değeri yine
                  reddeder. Kısa satırlar güvensiz değildir, sadece
                  daha az akıcıdır; yine de dışa aktarabilirsiniz.

                  EĞRİDE UZUN SATIRLAR: tersi sorun. Birkaç uzun düz
                  satıra bölünmüş bir eğri her noktada keskin döner;
                  makine orada yavaşlar ve her satır eğrinin içinden
                  keser. Eğrilerde satır başına yaklaşık 2.5 mm
                  hedefleyin. Aynı pencere bunları da listeler ve neyi
                  değiştireceğinizi söyler: satırları o sınır uzattıysa
                  daha büyük Çıkış Maks. Nokta veya P2 Maks. Nokta,
                  değilse daha küçük Çıkış Toleransı veya Tolerans, ya
                  da otomatik ayar açıksa daha yüksek satır hedefi. Düz
                  satırlar ne kadar uzun olursa olsun bildirilmez. Daha
                  çok nokta yolu yalnızca gerçek şekle yaklaştırır.

                  O pencerede yeşil satırlar değiştirilecek şeydir,
                  yazılacak değer ayrıca vurgulanır.

                  Dışa aktarım mesajı ve dosya başlığı kaç satırın
                  duraksız aktığını, kaç köşede durulduğunu ve
                  kaçının yavaşlatıldığını söyler. Takım yolu
                  değişmez, satır eklenmez. Kutu kapalıyken dosya
                  eskisinin aynısıdır.

                  ARA NOKTALAR (pas başına, Pas Tablosundan; bu
                  düğmenin eski adı "Çıkış yolu" idi): P2'den
                  sonra rulonun ÜZERİNDEN GEÇECEĞİ noktaları elle
                  koymanızı sağlar — çıkışı Reach ve Pas Açısıyla
                  tarif etmek yerine. SON nokta pasın bittiği yerdir;
                  P3 YOKTUR. Bu yüzden bu özelliği kullanan bir
                  operasyonda Reach, Pas Açısı ve P3 X/Z salt-okunur
                  olur. Yolu kaldırınca hepsi geri gelir.

                  ŞEKİL (pas başına, pencerenin üstünde):
                    Düz çizgiler  Noktalarınız YOLUN KENDİSİDİR.
                                  Beş nokta reçetede beş satır eder.
                                  VARSAYILAN budur ve bu makinenin
                                  istediği de budur: her noktada
                                  durur ve 1000 satır bütçesi vardır.
                    Yumuşak eğri  Noktalarınızdan geçen bir eğri
                                  çizilir. Hareket daha yuvarlaktır
                                  ama beş nokta yaklaşık yüz noktaya
                                  çıkar — burada genelde karşılanamaz.
                                  Köşe harmanlayabilen bir kontrol
                                  sistemi için saklandı.
                  Durum satırı, onaylamadan ÖNCE yolun kaç satıra
                  mal olacağını söyler.

                  Her nokta ya P2'den ya da ÖNCEKİ noktadan ölçülür.
                  "P2'den" sadece o noktayı taşır; "Öncekinden" ise
                  sonraki noktaları da sürükler. İkisi de aynı şekli
                  anlatır; hangisiyle düşünmek kolaysa onu seçin.
                  +ΔX her zaman EKSENDEN UZAĞA, +ΔZ ise açık uca
                  doğrudur — rulo mandrelin hangi tarafında olursa
                  olsun. Bu, operasyonun kendi P3 X / P3 Z
                  alanlarıyla AYNI işaret kuralıdır.
                  Bir noktadaki İlerleme, o noktaya GELEN bölüme
                  uygulanır — yavaş değeri blank kenarına yakın noktaya
                  yazın; boş bırakırsanız önceki hız sürer.

                  DOĞRUSAL bir Pas Şekli gerekir. 'spline' şekli
                  P1-P2-P3'ü tek eğri çizer ve noktalarınıza HİÇ
                  bakmaz. Ayrıca ters paslarda ve geri pası olan
                  operasyonlarda kullanılamaz.

                  DIŞA AKTARMADAN ÖNCE üç durum size bildirilir —
                  çünkü çizilen yol, ham geometriyi ELLE yazdığınız
                  tek yerdir: parçaya operasyonun izin verdiğinden
                  fazla yaklaşan bir yol; kayıtlı ama ÇALIŞMAYAN
                  noktalar (yukarıdaki durumlardan biri); ve güvenlik
                  tabanının dışarı itmek zorunda kaldığı bir pas —
                  çizilen yol da onunla birlikte kayar, parçaya
                  istediğiniz yerde değdiğini kontrol edin.

                  Pencere, pasın MEVCUT şekliyle dolu açılır; yani
                  hep çalışan bir şeyden başlarsınız. Rulonun
                  operasyonun clearance'ı içine girmesine yol açacak
                  bir nokta REDDEDİLİR ve eski değer korunur —
                  önizlemedeki kırmızı kesikli çizgi o sınırdır.
                  Rulo her noktanın üzerinden geçtiği için her
                  düzenlemede TÜM yol yeniden kontrol edilir: iki
                  güvenli nokta arasındaki eğri yine de parçaya
                  dalabilir.

                  Ters paslarda ve geri pası olan operasyonlarda
                  kullanılamaz; son noktada biten bir operasyondan
                  "Devam" ile devam edilemez.

                  KIRILMA NOKTALARI (pas başına, Pas Tablosundan):
                  çıkışı şekillendirmenin ÖTEKİ yolu ve ucuz olduğu
                  için önce buna bakın. Nokta koymak yerine "çıkışın
                  %40'ında, geri kalanı −12 derece bük" dersiniz ve
                  birden fazla satır yazabilirsiniz. Açılar
                  GÖRELİDİR: 10 derecelik iki satır kuyruğu toplam
                  20 derece çevirir. Her kırılma bir köşedir, yani
                  yaklaşık bir reçete satırına mal olur.

                  Bu, tek kırılmaya izin veren ve operasyon üzerinde
                  duran eski "Çıkış Orta Rot" alanının yerine geçti.
                  O alanı taşıyan programlar aynen çalışmaya devam
                  eder: pencere o kırılmayı göstererek açılır ve siz
                  burada Tamam'a basana kadar operasyonda kalır.

                  UYGULA: bu pas ya da tüm paslar. TÜM PASLAR
                  seçiliyken AÇIYI RAMPALAYABİLİRSİNİZ: her satır,
                  ilk pastaki Açı değerinden son pastaki "Son
                  pastaki açı" değerine eşit adımlarla gider — Pas
                  Tablosundaki Progressive ile aynı fikir. Bir satır
                  sabit kalsın isterseniz son sütunu boş bırakın.
                  Rampa değerleri BİR KEZ yazar; sonradan tek bir
                  pası elle düzeltebilirsiniz.

                  Kırılma noktaları için Pas Şekli = linear_approach
                  olmalıdır; Çıkış Kıvrım Yarıçapı doluyken kapalıdır
                  (o kolu kıvrım şekillendirir). Bir kırılma kuyruğu
                  parçaya fazla yaklaştırırsa ENGELLENMEZSİNİZ,
                  UYARILIRSINIZ: güvenlik tabanı temizliği korumak
                  için tüm pası dışarı iter, bu da rulonun temas
                  ettiği yeri kaydırır.

                  TERS PASTA da aynı şekilde çalışır; önceden
                  açılması gereken bir şey YOKTUR — ters pas, ileri
                  pasın tersten sürülmüş hâlidir. Çıkış Maks. Nokta
                  da aynı şekilde sınırlar ve dar bir sınır bir
                  kırılmayı düzleştirdiğinde aynı şekilde uyarır.
                  Bilinmesi gereken üç fark var:

                  1. Yüzde, PARÇA ÜZERİNDE BİR YERDİR; hamlenin bir
                     ANI değil. %0 mandrelin yanı, %100 kolun uzak
                     ucu — iki yönde de aynı. Ters pas o kolu ters
                     sürer, yani rulo %40 kırılmanıza yolun BAŞINDA
                     değil SONUNA doğru varır. Kestiği şekil aynıdır.
                  2. Kırılma eklemek PASIN BAŞLADIĞI YERİ OYNATIR.
                     İleri pasta kırılmalar bitiş noktasını taşır;
                     ters pasta o nokta rulonun İLK değdiği yerdir,
                     dolayısıyla hızlı yaklaşma başka bir yere iner.
                     Çalıştırmadan önce kontrol edin.
                  3. GERİ PAS YOK. Ters pas zaten dönüş hamlesidir;
                     ters operasyonda Geri Pas işareti bir şey
                     üretmez.

                  Açılar iki yönde de aynı anlama gelir: aynı
                  sayılar metal üzerinde aynı şekli verir.

                  ÇIKIŞ MAKS. NOKTA (Yol Şekli): aynı fikrin
                  P2→P3 çıkış kolu için olanı; o kolu HANGİ şekil
                  oluşturduysa geçerlidir — Çıkış Kavisi, Çıkış Yay
                  Açısı ve Kıvrım hepsi orada oluşur. Tek pasta
                  ölçüldü: düz bir çıkış reçetede 1 nokta, 14 mm'lik
                  bir Çıkış Kavisi 8 nokta. Boş = sınır yok. Güvenlik
                  kuralı aşağıdakiyle aynı, ve ELLE ÇİZİLEN çıkış
                  yoluna ASLA uygulanmaz — o noktalar sizindir.

                  P2 MAKS. NOKTA (kaba pas, Yol Şekli): P2 köşe
                  filetosunun PLC reçetesinde kaç nokta kullanacağını
                  sınırlar. Tezgah her noktada durup yeniden hızlanır;
                  bu yüzden sık noktalı fileto yavaş ve kesik kesik
                  çalışır. Az nokta = daha akıcı hareket, daha kaba
                  köşe. Boş = sınır yok (bugünkü davranış). İki önemli
                  nokta: SADECE SCL reçetesini etkiler — 3B görünüm ve
                  .nc dosyası tam çözünürlükte kalır, yani ekranda bir
                  değişiklik görmezsiniz; ve clearance'ı düşürecek olan
                  paslarda sınır UYGULANMAZ, çünkü fileto boyunca uzun
                  bir kiriş köşeyi kesip parçaya dalabilir. Hangi
                  pasların noktalarını koruduğu size bildirilir.
                  Tipik: 4-8.

                  Araçlar > SCL İnceleyici bu seyreltilmiş yolu tam
                  yolun üstünde gösterir; paslar arasındaki her
                  hareketi de reçetenin kendisinden okuyarak çizer:
                  pas başına hızlı gidiş, geri çekilme, mandrel ucu
                  bağlantısı, takım değişimi / program sonu ve Nokta
                  op'ları. Her türün kendi onay kutusu var. Tekerlek
                  yakınlaştırır, sürüklemek kaydırır, çizgiye tıklamak
                  pasını seçer, çift tıklamak o pasa yakınlaşır;
                  tablodaki ☑ sütunu tek tek pasları gizler/gösterir.
                  Açıkken programı takip eder (Yenile'ye basmak
                  gerekmez). PLC modu kapalıyken sadece bir not
                  gösterir, çünkü o zaman SCL dosyası tüm noktaları
                  taşır. Tolerans, satır sayısı, satır numaraları ve
                  ilerlemeler dışa aktarımınkiyle BİREBİR aynıdır
                  (pas işaretçileri ve sürekli hareket planı dahil).
                  "İlerlemeye göre renk" her çizgiyi planlanan hızına
                  göre boyar (yavaş = kırmızı, hızlı = camgöbeği);
                  "Tam duruşlar" makinenin durduğu her noktayı
                  işaretler; ikisinin de kendi onay kutusu var. Bir
                  noktanın üstüne gelince reçete satırı (ör. satır
                  147 = Lines2[47]), CMD ve F görünür; "Satıra git"
                  HMI'dan okunan numaraya atlar. ".scl dosyası aç..."
                  bu program yerine makineye giden bir dosyayı
                  gösterir; ".scl ile karşılaştır..." ikinci bir
                  dosyayı açık gri olarak üstüne koyar (onun da kendi
                  onay kutusu var). Dosyalar bu programın makine
                  ayarlarıyla çizilir.

                  Üretilen blok YÜK-BELLEĞİ (load memory) reçete
                  DB'sidir (standart erişim, UNLINKED) — PLC'deki
                  DB_RecipeProgram1..10 düzeniyle aynıdır. Online
                  izlenemez — bu normaldir; PLC çevrim başında
                  DB_SelectedRecipe'e kopyalar.

                  REÇETE DATABASE DÜZENİ: bir kez ayarlanır —
                  Makine ▸ PLC ▸ "Reçete DB düzeni…". Geçerli ayar
                  düğmenin yanında yazar. Satırlar parça dizilerine
                  bölünür — Lines1..Lines10, varsayılan olarak her
                  biri 100 satır — çünkü PLC reçeteyi yük belleğinden
                  her seferinde bir dizi olarak kopyalar. Global g
                  satırı Lines[(g / 100) + 1][g mod 100] konumuna
                  düşer; başlıktaki satır sayısı yine GLOBAL sayar.

                  Bu düzen karşıdaki PLC'yi tarif eder, programı
                  değil; bu yüzden MAKİNEYLE birlikte saklanır ve dışa
                  aktarım artık sormaz. Pencere yalnızca kayıtlı düzen
                  yazılacak reçeteyi alamayacaksa açılır — satır
                  sayısından küçük bir boyut otomatik büyütülür,
                  büyütmek de PLC yükleyicisinin tanımadığı yeni
                  diziler ekler.

                  HER İKİ SAYI DA PLC YÜKLEYİCİSİYLE AYNI OLMALIDIR.
                  Dizi sayısı az olursa TIA derleme hatası verir
                  (zararsız), ama parça BOYUTU yanlışsa dosya sorunsuz
                  derlenir ve reçete karışık birleştirilir — PLC'nin
                  beklediği düzenden çıkınca pencere uyarır. Geometri
                  dosyaya "// CHUNKS: 10 x 100" olarak yazılır ve
                  eşlemesi tutmayan bir dosya hiç yazılmaz.

                  Parça boyutu 0, eski tek Lines dizisini üretir;
                  mevcut PLC yükleyicisi bunu okuyamaz.

                  SAĞLAMA (checksum): başlık, yazılan satırlar
                  üzerinden bir sağlama değeri de taşır; dışa aktarma
                  bitince gösterilir. PLC yükledikten sonra bunu
                  yeniden hesaplar ve uyuşmazsa çalışmayı reddeder
                  (hata 16#0316) — bu, PLC'nin kendi satır kontrolünün
                  göremediği "eksiksiz geldi ama yanlış" durumunu
                  yakalar. Yükleme reddedilirse bu sayıyı bildirip
                  yeniden dışa aktarın.

                  TARET / TAKIM TABLOSU: Her SCL reçetesinin başlığına
                  taret düzeni (yuva→takım-kodu, yuva sayısı, açılar)
                  yazılır — PLC takım eşlemesini artık HMI'dan değil
                  REÇETEDEN alır. Makine sekmesindeki "Taret / Takım
                  Tablosu" bölümünde 4 yuvayı ayarlayın (kod 0 = boş);
                  "Takım kütüphanesinden doldur" ID'lerden kodları çeker
                  (T0103 → 103). "Açıları otomatik" işaretliyse açıları
                  PLC eşit aralıkla hesaplar, değilse ölçülen açıları
                  elle girin. Programda kullanılan bir takım hiçbir yuvaya
                  eşlenmemişse dışa aktarma ENGELLENİR (yanlış takıma
                  dönmeyi önler). Bu değişiklikten ÖNCE üretilmiş eski
                  reçeteler geçersizdir → yeniden üretin.

Reçete CSV        Basitleştirilmiş paso-paso parametre tablosu.
                  Dokümantasyon, kurulum sayfaları ve diğer araçlara
                  aktarım için kullanışlıdır.

PDF raporu        Operasyon listesi, paso özeti ve takım yollarının
                  2D XZ diyagramını içeren yazdırılabilir sayfa.
                  Makinede kurulum referansı olarak kullanın.
""",
    },

    "trouble": {
        "EN": """\
IF THE PROGRAM DOES NOT START
════════════════════════════════════════════════════════════════
When the program crashes while opening, it does not just close.
It looks for the cause in its settings and asks you, for example:
"The likely cause is these operations ... Switch them off?"

  Yes   the operations are switched off (nothing is deleted)
        and the program starts. Switch them back on yourself.
  No    nothing is changed.

If that is not enough it offers to reset the settings. Your
operations are KEPT (switched off); machine settings are not
touched.

Before any change your old settings are saved as
settings_backup_<date>_<time>.json next to the program.
Help ▸ Put my old settings back… restores one of them and closes
the program; open it again to use them.

SENDING A REPORT TO THE DEVELOPERS
════════════════════════════════════════════════════════════════
Help ▸ Send Report to Devs… collects everything needed to
reproduce your problem into a single .zip file.

Nothing is sent automatically. You tick what to include, save the
file, and then send it however you normally contact us. It works
with no internet connection.

What is offered, and what each one is for:

  The program on screen   the operation list exactly as it is
                          now, INCLUDING edits you have not
                          saved yet. This is the important one.
  Log files               this session and the one before it
  Settings                app state; contains your folder paths
  Machine profile         your machine settings AND the factory
                          ones, so we can see what was changed
  Tool library            roller sizes and calibration
  Generated G-code        what would go to the machine
  Mandrel model (STEP)    off by default — tick it only if the
                          problem is about the shape
  Roller models           off by default — tick it only for
                          roller reach problems

Every row shows its size and has a Preview button, so you can
read any file before you send it. A typical report is about
25 KB. Your license file is never included.

WRITE THE DESCRIPTION BOX. One or two sentences — what you
expected and what the machine did instead. Every file in the
bundle can be read by us, but only you can say which pass looked
wrong. A report with no description usually costs a full extra
day of questions.

Best moment to send one: right after the problem happens, before
you close the program.


ONE PASS BEHAVES DIFFERENTLY AND I CAN'T FIND WHY
════════════════════════════════════════════════════════════════
A pass gets its numbers from a priority chain, and only the FIRST
link is visible in the operation panel:

   operation setting  →  progressive fan  →  follow blank edge
                      →  value set by hand on that one pass

A value set by hand on a single pass beats everything above it and
does not appear in the operation panel at all. That is the usual
reason "the operation says 95 but this pass clearly runs longer".

Two ways to see it:

1. Help ▸ Preview & Analyze
   Lists every value in the whole program that did NOT come from
   the operation panel, most serious first. It separates a field
   set by hand on EVERY pass (a deliberate ramp you built) from a
   field set by hand on only SOME passes — the second is almost
   always the surprise you are hunting, and it is shown in RED
   with a ◆ marker. Grey lines are deliberate, nothing to do.
   Double-click a line to jump to that operation; Copy report to
   send it to support.

2. Program List ▸ right-click the operation ▸ Passes ▦
   Click any cell in the table. The line under the table names
   where that one number came from and what it overrode, e.g.
   "Reach mm = 118 ← set by hand on this pass. It overrode:
   follow blank edge 62.3 · the operation setting 95.26".

To remove a hand-set value: open the pass table, double-click the
cell, clear it (submit an empty box), then press Apply.

Values shown as "leftover data" are ignored by the machine — they
come from older versions of the program and are safe to ignore.


PATHS DON'T APPEAR AFTER A CHANGE
════════════════════════════════════════════════════════════════
Press Calculate. Some parameters do not trigger an automatic
recalculation to avoid slowing down the interface during editing.
Always press Calculate after making operation changes, and
always calculate before exporting.


ROLLER APPEARS TOO FAR FROM THE MANDREL
════════════════════════════════════════════════════════════════
The roller standoff is the sum of several stacked values: roller
tip radius + part thickness + clearance (the per-operation gap). If
the roller looks too far away in the 3D view:

1. Check calibration first. An incorrect roller tip position
   is the most common cause. Re-run the touch calibration from
   scratch and verify the tip radius in the tool library.

2. Check that the part thickness matches your actual blank
   material thickness — not the mandrel shell offset, which
   is a separate visual parameter.

3. Verify the roller radius value in the tool library is the
   calibrated effective reach distance, not the geometric
   disc radius from the STEP file (these are different things).


RED HEATMAP AREAS (collision or near-collision)
════════════════════════════════════════════════════════════════
Red means the roller is calculated to pass too close to or
through the mandrel. The collision correction pushes it out,
but if large areas are red it means the correction is working
hard and the geometry may not be reliable:

• Reduce pass depth — more passes for the same total depth
  means smaller steps and less chance of collision.

• Increase the number of roughing passes rather than going
  deep in one step.

• For curved or conical surfaces, enable conformal clearance
  mode — this makes the collision correction follow the
  mandrel surface normal rather than pushing in a fixed
  radial direction.

• Check that the part thickness is not set too low — a value
  of zero would put the path on the mandrel surface itself.


SIMULATION ROLLER JUMPS OR MOVES UNEXPECTEDLY
════════════════════════════════════════════════════════════════
The simulation plays back the actual stored toolpath. Unexpected
movement in simulation is unexpected movement on the machine.
Do not dismiss it. Likely causes:

• Home position is inside the mandrel or blank volume.
• Retract distance is too small — the roller doesn't clear
  the part before moving home.
• Calibration is off and the coordinate offset makes a rapid
  move pass through the workpiece.

Re-check the home position, retract distances, and calibration.


EXPORTED G-CODE IS EMPTY OR HAS NO MOVES
════════════════════════════════════════════════════════════════
You exported before calculating. The path list was empty, so the
file contains only the header. Press Calculate first, confirm
toolpaths appear in the 3D view, then export.


MACHINE MOVES IN THE WRONG DIRECTION
════════════════════════════════════════════════════════════════
Check the axis inversion settings and the roller approach side
setting. These are the only two controls that flip output
coordinate directions. Change one at a time and recalculate
after each change so you can isolate which axis is the problem.


PATHS LOOK CORRECT IN 3D BUT ARE WRONG ON THE MACHINE
════════════════════════════════════════════════════════════════
This is almost always a calibration problem. The 3D view shows
CAM-space coordinates; the machine uses its own coordinate
system. If the mapping between them is wrong by any amount,
every path will be shifted by that amount.

Re-run the full touch calibration procedure. Pay attention to
which surface you are touching (mandrel vs. blank) and which
reference point the calibration dialog is applying to.


"CLEARANCE ADVISORY — ANGLED SURFACES" WARNING APPEARS
════════════════════════════════════════════════════════════════
This warning is informational only — toolpaths are never changed
by it. It appears when the mandrel has angled (conical or curved)
surfaces inside an operation's Z range. On such slopes the
clearance model is less accurate, because the roller is a tilted
disc rather than a sphere:

• A positive (+) deviation means the roller will stay farther
  from the part than the commanded clearance (safe, but the
  gap on the part will be larger than expected).

• A negative (−) deviation means the roller can come CLOSER
  to the part than commanded — treat this as a gouge risk and
  verify the first run with a dry pass or extra clearance.

On cylindrical (straight) mandrel sections the model is exact
and this warning does not appear. The popup is shown once per
recipe; the same details are always written to the log.
""",
        "TR": """\
PROGRAM AÇILMIYORSA
════════════════════════════════════════════════════════════════
Program açılırken çökerse hemen kapanmaz. Sebebi ayarlarında
arar ve size sorar, örneğin:
"Büyük ihtimalle sebep şu operasyonlar ... Kapatılsın mı?"

  Evet   operasyonlar kapatılır (hiçbir şey silinmez) ve program
         açılır. Sonra kendiniz tekrar açabilirsiniz.
  Hayır  hiçbir şey değişmez.

Bu yetmezse ayarları sıfırlamayı önerir. Operasyonlarınız
KORUNUR (kapalı olarak); makine ayarlarına dokunulmaz.

Her değişiklikten önce eski ayarlarınız programın yanına
settings_backup_<tarih>_<saat>.json olarak kaydedilir.
Yardım ▸ Eski ayarlarımı geri getir… bunlardan birini geri
getirir ve programı kapatır; kullanmak için yeniden açın.

GELİŞTİRİCİLERE RAPOR GÖNDERME
════════════════════════════════════════════════════════════════
Yardım ▸ Geliştiricilere Rapor Gönder… sorununuzu yeniden
oluşturmak için gereken her şeyi tek bir .zip dosyasında toplar.

Hiçbir şey kendiliğinden gönderilmez. Neyin ekleneceğini siz
işaretlersiniz, dosyayı kaydedersiniz ve bize her zamanki yolla
gönderirsiniz. İnternet bağlantısı olmadan da çalışır.

Neler sunulur ve her biri ne işe yarar:

  Ekrandaki program    operasyon listesi şu anki hâliyle,
                       HENÜZ KAYDETMEDİĞİNİZ düzenlemeler
                       dâhil. Önemli olan budur.
  Günlük dosyaları     bu oturum ve bir öncekisi
  Ayarlar              uygulama durumu; klasör yollarınızı içerir
  Makine profili       sizin makine ayarlarınız VE fabrika
                       ayarları — neyin değiştiğini görebilelim
  Takım kütüphanesi    rulo ölçüleri ve kalibrasyon
  Üretilen G-kodu      makineye gidecek olan
  Mandrel modeli       varsayılan KAPALI — yalnızca sorun şekille
  (STEP)               ilgiliyse işaretleyin
  Rulo modelleri       varsayılan KAPALI — yalnızca rulo erişim
                       sorunları için işaretleyin

Her satır boyutunu gösterir ve bir Önizle düğmesi vardır; yani
göndermeden önce her dosyayı okuyabilirsiniz. Tipik bir rapor
yaklaşık 25 KB'dir. Lisans dosyanız asla eklenmez.

AÇIKLAMA KUTUSUNU DOLDURUN. Bir iki cümle — ne bekliyordunuz ve
makine bunun yerine ne yaptı. Paketteki her dosyayı biz
okuyabiliriz ama hangi pasın yanlış göründüğünü yalnızca siz
söyleyebilirsiniz. Açıklamasız bir rapor genellikle bir tam gün
fazladan soru-cevaba mal olur.

Göndermek için en iyi an: sorun olur olmaz, programı
kapatmadan önce.


BİR PAS FARKLI DAVRANIYOR AMA NEDENİNİ BULAMIYORUM
════════════════════════════════════════════════════════════════
Bir pasın sayıları bir ÖNCELİK ZİNCİRİNDEN gelir ve bu zincirin
sadece İLK halkası operasyon panelinde görünür:

   operasyon ayarı  →  kademeli yelpaze  →  blank kenarını takip
                    →  o TEK pasta elle ayarlanmış değer

Tek bir pasta elle ayarlanmış bir değer üstündeki her şeyi geçersiz
kılar ve operasyon panelinde hiç görünmez. "Operasyon 95 diyor ama
bu pas belli ki daha uzun gidiyor" durumunun olağan sebebi budur.

Görmenin iki yolu:

1. Yardım ▸ Önizle ve Analiz Et
   Tüm programda operasyon panelinden GELMEYEN her değeri, en
   ciddisi üstte olacak şekilde listeler. HER pasta elle ayarlı bir
   alanı (bilerek kurduğunuz bir rampa) yalnızca BAZI paslarda elle
   ayarlı bir alandan ayırır — ikincisi neredeyse her zaman
   aradığınız sürprizdir ve KIRMIZI renkte, ◆ işaretiyle gösterilir.
   Gri satırlar bilinçlidir, yapılacak bir şey yoktur. Satıra çift
   tıklayınca o operasyona gider; "Raporu kopyala" ile desteğe
   gönderebilirsiniz.

2. Program Listesi ▸ operasyona sağ tık ▸ Paslar ▦
   Tablodaki herhangi bir hücreye tıklayın. Tablonun altındaki
   satır o sayının nereden geldiğini ve neyi geçersiz kıldığını
   söyler, örn. "Reach mm = 118 ← bu pasta elle ayarlandı.
   Şunları geçersiz kıldı: blank kenarını takip 62.3 · operasyon
   ayarı 95.26".

Elle ayarlanmış bir değeri kaldırmak için: pas tablosunu açın,
hücreye çift tıklayın, kutuyu BOŞ bırakıp onaylayın, sonra
Uygula'ya basın.

"Artık veri" olarak gösterilen değerleri makine kullanmaz — eski
sürümlerden kalmadır, yok sayabilirsiniz.


DEĞİŞİKLİKTEN SONRA YOLLAR GÖRÜNMEDİ
════════════════════════════════════════════════════════════════
Hesapla düğmesine basın. Bazı parametreler, düzenleme sırasında
arayüzü yavaşlatmamak için otomatik yeniden hesaplamayı tetiklemez.
Operasyon değişikliklerinden sonra her zaman Hesapla'ya basın,
dışa aktarmadan önce de her zaman hesaplayın.


RULO MANDRELDEN ÇOK UZAKTA GÖRÜNüYOR
════════════════════════════════════════════════════════════════
Rulo boşluğu, üst üste gelen birkaç değerin toplamıdır: rulo ucu
yarıçapı + parça kalınlığı + güvenlik boşluğu + pay. 3D görünümde
rulo çok uzakta görünüyorsa:

1. Önce kalibrasyonu kontrol edin. Yanlış rulo ucu konumu en
   yaygın nedendir. Touch kalibrasyonunu sıfırdan yeniden çalıştırın
   ve takım kütüphanesindeki uç yarıçapını doğrulayın.

2. Parça kalınlığının gerçek blank malzeme kalınlığıyla eşleştiğini
   kontrol edin — ayrı bir görsel parametre olan mandrel kabuk
   ofsetiyle değil.

3. Takım kütüphanesindeki rulo yarıçapı değerinin, STEP dosyasından
   gelen geometrik disk yarıçapı değil (bunlar farklı şeylerdir),
   kalibre edilmiş efektif erişim mesafesi olduğunu doğrulayın.


KIRMIZI ISI HARİTASI ALANLARI (çarpışma veya yakın çarpışma)
════════════════════════════════════════════════════════════════
Kırmızı, rulonun mandrel'e çok yakın geçmek veya içinden geçmek
üzere hesaplandığı anlamına gelir. Çarpışma düzeltmesi onu dışarı
iter, ancak geniş alanlar kırmızıysa düzeltme çok zorlanıyor
demektir ve geometri güvenilir olmayabilir:

• Paso derinliğini azaltın — aynı toplam derinlik için daha fazla
  paso, daha küçük adımlar ve daha az çarpışma şansı demektir.

• Tek bir adımda derin gitmek yerine kaba paso sayısını artırın.

• Eğri veya konik yüzeyler için konformal boşluk modunu etkinleştirin
  — bu, çarpışma düzeltmesinin sabit bir radyal yönde itmek yerine
  mandrel yüzey normalini takip etmesini sağlar.

• Parça kalınlığının çok düşük ayarlanmadığını kontrol edin —
  sıfır değeri yolu mandrel yüzeyinin kendisine koyar.


SİMÜLASYON RULOSU BEKLENMEDIK ŞEKILDE ATLIYOR VEYA HAREKETedİYOR
════════════════════════════════════════════════════════════════
Simülasyon, depolanan gerçek takım yolunu oynatır. Simülasyonda
beklenmedik hareket, makinede de beklenmedik harekettir.
Göz ardı etmeyin. Olası nedenler:

• Home pozisyonu mandrel veya blank hacminin içinde.
• Geri çekilme mesafesi çok küçük — rulo home'a gitmeden önce
  parçayı temizlemiyor.
• Kalibrasyon hatalı ve koordinat ofseti hızlı hareketi iş
  parçasından geçiriyor.

Home pozisyonunu, geri çekilme mesafelerini ve kalibrasyonu
yeniden kontrol edin.


DIŞA AKTARILAN G-CODE BOŞ VEYA HAREKET İÇERMİYOR
════════════════════════════════════════════════════════════════
Hesaplamadan önce dışa aktardınız. Yol listesi boştu, dolayısıyla
dosya yalnızca başlığı içeriyor. Önce Hesapla'ya basın, 3D görünümde
takım yollarının göründüğünü doğrulayın, ardından dışa aktarın.


MAKİNE YANLIŞ YÖNDE GİDİYOR
════════════════════════════════════════════════════════════════
Eksen ters çevirme ayarlarını ve rulo yaklaşım tarafı ayarını
kontrol edin. Bunlar çıkış koordinat yönlerini değiştiren tek iki
kontroldür. Bir seferde birini değiştirin ve hangi eksenin sorun
olduğunu izole edebilmek için her değişiklikten sonra yeniden
hesaplayın.


PASOLAR 3D'DE DOĞRU GÖRÜNÜYOR AMA MAKİNEDE YANLIŞ
════════════════════════════════════════════════════════════════
Bu neredeyse her zaman bir kalibrasyon sorunudur. 3D görünüm
CAM uzay koordinatlarını gösterir; makine kendi koordinat sistemini
kullanır. Aralarındaki eşleme herhangi bir miktarda yanlışsa,
her yol o miktar kadar kaymış olacaktır.

Tam touch kalibrasyon prosedürünü yeniden çalıştırın. Hangi yüzeye
temas ettiğinize (mandrel ve blank) ve kalibrasyon diyaloğunun
hangi referans noktasına uyguladığına dikkat edin.


"BOŞLUK UYARISI — AÇILI YÜZEYLER" UYARISI GÖRÜNÜYOR
════════════════════════════════════════════════════════════════
Bu uyarı yalnızca bilgilendirme amaçlıdır — takım yolları asla
değiştirilmez. Mandrelin, bir operasyonun Z aralığı içinde açılı
(konik veya eğri) yüzeyleri olduğunda görünür. Bu tür eğimlerde
boşluk modeli daha az hassastır, çünkü rulo bir küre değil,
eğik bir disktir:

• Pozitif (+) sapma, rulonun parçadan komut verilen boşluktan
  daha uzak kalacağı anlamına gelir (güvenli, ancak parçadaki
  boşluk beklenenden büyük olur).

• Negatif (−) sapma, rulonun parçaya komut verilenden daha çok
  YAKLAŞABİLECEĞİ anlamına gelir — bunu dalma (gouge) riski
  olarak değerlendirin ve ilk çalıştırmayı kuru paso veya ek
  boşlukla doğrulayın.

Silindirik (düz) mandrel bölümlerinde model tamdır ve bu uyarı
görünmez. Açılır pencere reçete başına bir kez gösterilir; aynı
ayrıntılar her zaman log'a yazılır.
""",
    },
}


class HelpWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title(t("help_win_title"))
        dialog_sizing.fit(self, 720, 580)
        self.minsize(560, 400)
        self.resizable(True, True)

        lang = get_language()

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=8, pady=(8, 4))

        sections = [
            ("help_tab_start",   "start"),
            ("help_tab_view",    "view"),
            ("help_tab_ops",     "ops"),
            ("help_tab_tools",   "tools"),
            ("help_tab_machine", "machine"),
            ("help_tab_trouble", "trouble"),
        ]

        for label_key, content_key in sections:
            frame = ttk.Frame(notebook)
            notebook.add(frame, text=t(label_key))

            sb = ttk.Scrollbar(frame, orient="vertical")
            sb.pack(side="right", fill="y")

            txt = tk.Text(
                frame,
                wrap="word",
                font=("Consolas", 9),
                relief="flat",
                bg="#fafafa",
                padx=10,
                pady=8,
                yscrollcommand=sb.set,
                state="normal",
            )
            txt.pack(side="left", fill="both", expand=True)
            sb.config(command=txt.yview)

            content = _C.get(content_key, {}).get(lang) or _C.get(content_key, {}).get("EN", "")
            txt.insert("1.0", content)
            txt.config(state="disabled")

        btn_close = ttk.Button(self, text=t("help_btn_close"), command=self.destroy)
        btn_close.pack(pady=(4, 8))

        self.transient(parent)
        self.focus_force()
