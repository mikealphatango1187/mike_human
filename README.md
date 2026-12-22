# mike_human

Türkçe ve İngilizce metinleri insan yazısı gibi yazan ve düzelten bir Claude skill'i. Kuralları Vikipedi'nin [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) sayfasından alır. İki de kendi kuralı var: formül ve kaynakça dışında uzun tire yok, Türkçe metinde şapkalı harf yok.

## Kurulum

Bu depoda açılan Claude Code oturumları skill'i kendiliğinden bulur. Bütün projelerde kullanmak için:

```bash
mkdir -p ~/.claude/skills && cp -r .claude/skills/mike_human ~/.claude/skills/
```

## Kullanım

`/mike_human` yazıp metni yapıştırın veya "şunu insanlaştır" deyin. Denetleyici tek başına da çalışır:

```bash
python3 .claude/skills/mike_human/scripts/denetle.py metin.md
```

## Dosyalar

- `.claude/skills/mike_human/SKILL.md`: iş akışı ve 66 maddenin kısa listesi
- `.claude/skills/mike_human/references/kurallar.md`: her kuralın kaynağı, belirtisi ve çözümü
- `.claude/skills/mike_human/references/turkce.md`: şapka, tire ve Türkçe kalıplar
- `docs/FIZIBILITE.md`: fizibilite planı ve deneme sonuçları

Testler:

```bash
python3 -m unittest discover -s tests
```

Kural özetleri Vikipedi metninden uyarlanmıştır (CC BY-SA 4.0).
