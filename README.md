# mike_human

ChatGPT, Claude veya benzeri bir araçla yazılmış metinler çoğu zaman kendini ele verir. Süslü ama boş cümleler, "uzmanlara göre" diye başlayıp uzmanın adını vermeyen iddialar, her paragrafta bir uzun tire. mike_human bu kalıpları ayıklayan bir Claude skill'i; Türkçe ve İngilizce metinlerde çalışıyor.

Kuralların kaynağı, Vikipedi editörlerinin tuttuğu [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) sayfası. Sayfadaki belirtiler 66 maddeye ayrıldı, 65'i uygulanıyor. Üstüne iki kesin kural eklendi:

- Metinde kısa tireden (`-`) başka tire kullanılmaz. Formüller, kaynakça ve kod bunun dışında.
- Türkçe metinde `â`, `î`, `û` yazılmaz.

## Kurulum

Bütün projelerinizde kullanmak için depoyu indirip şunu çalıştırın:

```bash
mkdir -p ~/.claude/skills && cp -r .claude/skills/mike_human ~/.claude/skills/
```

claude.ai için `paket/mike_human.skill` dosyasını yükleyin. Alt çizgili ad kabul edilmezse `paket/mike-human.skill` aynı içeriği taşıyor.

## Kullanım

Claude Code'da `/mike_human` yazıp metni yapıştırın ya da "şunu insanlaştır" deyin. Tire ve şapka denetimi tek başına da çalışır:

```bash
python3 .claude/skills/mike_human/scripts/denetle.py metin.md
```

Windows'ta `python3` yerine `python` yazın.

## Neyi yapmaz

Eksik bilgiyi uydurmaz, size sorar. Metnin yapay zeka tespit araçlarından geçeceğine söz vermez, çünkü o araçlar da yanılıyor. Türkçe kalıp listesi İngilizce kaynaktan uyarlandı; gözden kaçan bir kalıp görürseniz issue açın.

Kuralların ayrıntısı `.claude/skills/mike_human/references/kurallar.md`, deneme sonuçları `docs/FIZIBILITE.md` içinde. Kural özetleri Vikipedi metninden uyarlandı (CC BY-SA 4.0).
