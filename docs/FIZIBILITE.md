# mike_human fizibilite planı

22 Aralık 2026

## Karar

Skill yapılabilir ve ilk sürümü bu depoda çalışır durumda. İstediğiniz iki kesin kural (tire ve şapka) betikle denetleniyor. Vikipedi kurallarının hepsi numaralı liste olarak içeride. Yapılamayacak tek şey, metnin yapay zeka tespit araçlarından geçeceğini garanti etmek.

## Kaynakta ne var

"Wikipedia:Signs of AI writing" sayfasının 21 Aralık 2026 sürümünü ve iki alt sayfasını (Style, Markup) baştan sona okudum. Gizli bölümle birlikte 95 başlık çıktı. Birbirinin parçası olanları birleştirince 66 madde oldu, K01-K66 diye numaraladım. Bunların 65'i uygulanıyor. Sayfadaki 21 "Words to watch" listesi ilgili kuralın altında kısaltılmadan duruyor. Yedi tanesi yalnız Vikipedi'ye yazarken işe yarıyor (kategori, şablon, taslak başvurusu gibi). "Hepsi olsun" dediğiniz için onları da tuttum ve listede işaretledim.

Sayfada planı etkileyen dört nokta vardı:

1. Sayfa kendini kural listesi olarak sunmuyor. Belirtileri silmenin alttaki sorunu çözmediğini, yalnız tespiti zorlaştırabileceğini açıkça söylüyor. Skill bu yüzden önce içeriğe bakıyor: kaynaksız iddia, boş yorum, uydurma ayrıntı.
2. Uzun tire artık "eski belirti" sayılıyor. Eylül 2026'dan beri tersi de işaret: yalnız nokta ve virgülle yazılmış metin. Uzun tireyi yasaklarken ayraç, iki nokta ve noktalı virgülü serbest bıraktım.
3. Kusursuz dilbilgisi, resmi dil ve geçiş sözcükleri işaret değil. Skill metne bilerek hata eklemiyor.
4. Sayfanın kodunda okura görünmeyen bir bölüm var. Yapay zekanın penguen benzetmesinden kaçındığını yazıyor ve insan işareti diye penguen benzetmesi öneriyor. Sayfayı otomatik kopyalayanlara kurulmuş bir tuzağa benziyor. Listede K66 olarak duruyor ama uygulanmıyor.

## Kurallar nasıl uygulanıyor

| İş | Kim yapıyor | Güvenilirlik |
|---|---|---|
| Uzun tire (M1), şapka (M2) | Betik | Yüksek, testle korunuyor |
| Sohbet botu kodu, yer tutucu, izleme eki | Betik | Yüksek |
| Kalıp cümle, sözlük yoğunluğu, kalın yazı, ritim | Betik uyarır, karar modelde | Orta, yanlış uyarı çıkabilir |
| Boş yorum, belirsiz ilişki, içerik sorunu | Model | Metne göre değişir |
| Bağlantı, DOI, sayfa numarası | Model, internet erişimi varsa | Erişim yoksa kullanıcıya bildirilir |

Betik 65 kuralın 29'u için en az bir belirti arıyor. Kalanı modelin okuyup karar vereceği kurallar.

### Tire kuralı

Metinde yalnız `-` kalıyor. Şu yerlerdeki uzun tire ve eksi işaretine dokunulmuyor:

- `$...$`, LaTeX ortamları ve düz yazılmış denklemler (`y = a − b`, `r = −0,68`)
- Kaynakça bölümü, dipnotlar, başlıksız künye satırları
- Metin içi atıf (`(Demir, 2018, s. 112–118)`, `[3–7]`)
- DOI, bağlantı ve kod

Cümle içindeki uzun tireyi betik kendisi değiştirmiyor, modele bırakıyor. Hepsini ` - ` yapmak aynı kalıbı başka karakterle sürdürürdü.

### Şapka kuralı

`â î û` Türkçe metinde kalkıyor. "Hala", "kar", "adet" gibi iki anlama gelebilen sözcüklerde skill bağlama bakıyor, gerekirse "halen", "kazanç", "gelenek" yazıyor. Yabancı özel adlar ve kaynakçadaki özgün başlıklar korunuyor.

### Türkçe karşılıklar

Vikipedi yalnız İngilizce örnek veriyor. "Gözler önüne sermek", "mihenk taşı", "sadece X değil, aynı zamanda Y" gibi Türkçe liste benim uyarlamam, ölçülmüş bir araştırmaya dayanmıyor. Kullandıkça eklenip çıkarılması gerekecek.

## Deneme sonuçları

Üç istemi skill'li ve skill'siz çalıştırdım. İstemlerde skill'in adı geçmedi, üçünde de kendiliğinden devreye girdi.

Tez bölümünde skill'siz sonuç bir orta tire (`2021–2023`), üç şapkalı harf (`kârlı`, `hâlâ`) ve kaynaksız bir "Uzmanlar" cümlesi bıraktı. Skill'li sonuçta bunların hiçbiri yoktu; formül, `r = −0,68` ve künye aynen kaldı.

Tanıtım yazısında skill'siz sonuç kalın mini başlıklı liste ve "köşesinde görüşmek üzere" kapanışıyla geldi. Skill'in ilk sürümü ise kelime sayısını tekrar ederek doldurdu, ikinci sürümü 50 kelimede kaldı. Kuralı iki kez düzelttim, son iki denemede metin 162 ve 169 kelime çıktı.

İngilizce blog metninde fark küçüktü. Skill'siz model de kalıpların çoğunu temizledi.

Örneklem küçük: üç senaryo ve toplam on bir çalıştırma. Sonuçları gözle ve betikle değerlendirdim, bağımsız bir okur bakmadı.

## Riskler

- Fazla kısaltma: süslü ama bilgisiz metin temizlenince geriye az şey kalıyor. Skill eksik bilgiyi uydurmuyor, sizden istiyor.
- Yanlış uyarı: "sürdürülebilir" bir çevre tezinde olağan sözcük. Bu yüzden üslup bulguları uyarı düzeyinde ve metni durdurmuyor.
- Alışılmadık formül: betik düz yazılmış ve sözcüklü denklemleri tanıyor (`kar = gelir − gider`), ama eşittir işareti olmayan uzun bir ifadeyi kaçırabilir. Böylelerini `$...$` içine almak sorunu çözer.
- Kaynağın eskimesi: sayfa sık değişiyor. Üç ayda bir yeniden okunması yeterli olur; başlık listesi testte durduğu için eklenen kural kolay bulunur.
- Beyan yükümlülüğü: üniversite veya dergi yapay zeka kullanımının bildirilmesini isteyebilir. Skill böyle bir beyanı silmiyor.

## Ad ve kurulum

`mike_human` adı Claude Code'da çalışıyor, `/mike_human` ile çağırdım. Teslim edilen paket de bu adı taşıyor. Skill paketleme aracının ad denetimi alt çizgiyi kabul etmiyor, claude.ai'ın yüklemeyi kabul edip etmeyeceğini buradan deneyemedim. Reddederse aynı içeriğin `mike-human` adlı kopyası kullanılabilir.

## İş planı

| Aşama | Durum |
|---|---|
| Kaynağı okuma, kural çıkarma | Bitti |
| Denetim betiği ve testleri | Bitti |
| SKILL.md, kural kataloğu, Türkçe kılavuz | Bitti |
| Üç senaryoda karşılaştırma ve düzeltme | Bitti |
| Sizin gerçek metinlerinizle deneme | Sizden 3-5 metin gerekiyor |
| Kendi yazı örneğinize göre üslup ayarı | İsteğe bağlı, 2-3 sayfa örnek yeter |
| Türkçe kalıp listesini genişletme | Kullanımdan gelen örneklerle |
