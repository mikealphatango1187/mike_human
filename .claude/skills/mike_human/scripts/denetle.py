#!/usr/bin/env python3
"""mike_human metin denetleyicisi.

Kullanım:
    python3 denetle.py metin.md                 # denetle, rapor yaz
    python3 denetle.py --duzelt metin.md        # güvenli düzeltmeleri uygula, sonucu stdout'a yaz
    python3 denetle.py --json metin.md          # makine okur çıktı
    cat metin.txt | python3 denetle.py -        # standart girdiden oku

HATA: teslimden önce mutlaka giderilmesi gereken bulgu (çıkış kodu 1).
UYARI: bağlama göre karar verilecek üslup işareti (çıkış kodunu etkilemez).

Yalnız standart kütüphane kullanır, ağa çıkmaz, girdi dosyasını değiştirmez.
"""
import argparse
import json
import re
import statistics
import sys
import unicodedata

# ASCII tire (U+002D) dışındaki tire ve eksi karakterleri.
TIRELER = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\u2e3a\u2e3b\ufe58\uff0d"
SAPKA = {"\u00e2": "a", "\u00ee": "i", "\u00fb": "u",
         "\u00c2": "A", "\u00ce": "\u0130", "\u00db": "U"}
KIVRIK = {"\u201c": '"', "\u201d": '"', "\u201e": '"', "\u2018": "'", "\u2019": "'"}

# Şapka kalkınca başka bir sözcükle karışabilenler (şapkasız biçim: okuma notu).
BELIRSIZ = {
    "hala": "babanın kız kardeşi / henüz: gerekirse 'halen' veya 'daha' yaz",
    "kar": "yağış / kazanç: gerekirse 'kazanç' yaz",
    "adet": "sayı / gelenek: gerekirse 'gelenek' yaz",
    "alem": "bayrak ucu / dünya: gerekirse 'dünya' yaz",
    "ama": "bağlaç / görme engelli: 'görme engelli' yaz",
    "sura": "sur çevresi / danışma kurulu: bağlamı kontrol et",
    "dahi": "bile / üstün zekalı: bağlamı kontrol et",
    "varis": "damar hastalığı / mirasçı: gerekirse 'mirasçı' yaz",
    "yar": "uçurum / sevgili: bağlamı kontrol et",
}
# Türkçe metinde geçebilecek, özgün yazımı korunan yabancı sözcükler.
YABANCI = {"château", "châteaux", "maître", "île", "îles", "août", "dîner", "goût",
           "nîmes", "bâle", "neuchâtel", "benoît", "jérôme", "câmara", "românia"}

KAYNAKCA_ADI = (r"(?:kaynakça|kaynaklar|kaynak listesi|referanslar|yararlanılan kaynaklar|"
                r"dipnotlar|references|reference list|bibliography|works cited|footnotes)")
EK_ADI = r"(?:ekler|ek\s*[-.:]?\s*[0-9A-Z]\b|appendix|appendices|özgeçmiş|teşekkür)"


def kucult(s):
    return s.replace("\u0130", "i").replace("I", "\u0131").lower()


# --------------------------------------------------------------------------
# İstisna bölgeleri: kod, formül, kaynakça, atıf, bağlantı
# --------------------------------------------------------------------------
IKI_HARFLI = {"ve", "bu", "şu", "de", "da", "ki", "ne", "su", "en", "ya", "mi", "mı", "iş",
              "is", "of", "in", "to", "at", "on", "an", "as", "or", "if", "by", "we", "it",
              "he", "no", "so", "up", "us", "my", "me", "be", "do", "go", "o", "a", "i"}
ISLEV = {"sin", "cos", "tan", "cot", "log", "ln", "exp", "lim", "max", "min", "var", "cov",
         "det", "mod", "std", "sd", "df", "arg"}
GUCLU = set("=≈≠≤≥<>×÷±√∑∏∫^∈∂∇≡∝")
OPERATOR = set("+-*/") | GUCLU | set(TIRELER)


def _matematik_mi(tok):
    """Boşlukla ayrılmış parça bir formül parçası olabilir mi?"""
    t = tok.strip(",;")
    if not t:
        return False
    if all(c in OPERATOR for c in t):
        return True
    if not re.fullmatch(r"[\w()\[\]{}.,+\-*/=<>≤≥≈≠×÷·^√∑∏∫±%|∞∂∇′'²³¹⁰⁴-⁹₀-₉⁺⁻₊₋∈≡∝"
                        + TIRELER + r"]+", t):
        return False
    for harfler in re.findall(r"[^\W\d_]+", t):
        k = harfler.lower()
        if k in ISLEV:
            continue
        if len(t) > 1 and any(c in GUCLU for c in t) and len(harfler) <= 3:
            continue                      # E=mc² gibi bitişik yazım
        if len(harfler) > 2 or k in IKI_HARFLI - {"a", "i"}:
            return False
    return True


def _duz_formuller(satir, bas):
    """Ayraçsız yazılmış formülleri bulur: y = a − b, r = −0,45 gibi."""
    tokenler = [(m.start(), m.end(), m.group()) for m in re.finditer(r"\S+", satir)]
    i = 0
    while i < len(tokenler):
        if not _matematik_mi(tokenler[i][2]):
            i += 1
            continue
        j = i
        while j < len(tokenler) and _matematik_mi(tokenler[j][2]):
            son_tok = tokenler[j][2]
            j += 1
            if son_tok[-1] in ",;.":      # noktalama formülü bitirir
                break
        a, b = i, j
        tire = set(TIRELER + "-")
        while a < b and set(tokenler[a][2]) <= tire:
            a += 1
        while b > a and set(tokenler[b - 1][2]) <= tire:
            b -= 1
        if a < b:
            parca = satir[tokenler[a][0]:tokenler[b - 1][1]]
            islenen = re.search(r"[\w)\]²³]\s*\u2212\s*[\w(\[√]", parca)
            if any(c in GUCLU for c in parca) or islenen:
                yield bas + tokenler[a][0], bas + tokenler[b - 1][1]
        i = j


# Sözcüklü denklem: net kar = toplam gelir − toplam gider
_TERIM = r"[\w()%.,]+(?: [\w()%]+){0,2}"
SOZCUKLU = re.compile(r"=\s*" + _TERIM + r"(?:\s*[+×·*/\u2212]\s*" + _TERIM + r")+")


def istisnalar(metin):
    """Her karakter için istisna türü (None ise denetlenir)."""
    tur = [None] * len(metin)

    def isaretle(a, b, ad):
        for k in range(a, b):
            if tur[k] is None:
                tur[k] = ad

    for m in re.finditer(r"^(```|~~~).*?(?:^\1[ \t]*$|\Z)", metin, re.S | re.M):
        isaretle(*m.span(), "kod")
    for m in re.finditer(r"(`+)(?!`)[^\n]+?(?<!`)\1(?!`)", metin):
        isaretle(*m.span(), "kod")

    for desen in (r"\$\$.+?\$\$", r"\\\[.+?\\\]", r"\\\(.+?\\\)", r"<math\b.*?</math>",
                  r"\\begin\{(equation|align|gather|multline|eqnarray)(\*?)\}.*?\\end\{\1\2\}"):
        for m in re.finditer(desen, metin, re.S):
            isaretle(*m.span(), "formül")
    for m in re.finditer(r"(?<![\\$])\$(?![\s$])([^$\n]*?[^\s$\\])\$(?![\d$])", metin):
        isaretle(*m.span(), "formül")

    for m in re.finditer(r"(?:https?://|www\.|doi:\s*10\.|\b10\.\d{4,9}/)[^\s<>\"]+", metin):
        isaretle(*m.span(), "bağlantı")

    # Satır tabanlı: kaynakça bölümü, dipnot tanımı, kaynak satırı, düz formül
    kaynakca, duzey, konum = False, 0, 0
    for satir in metin.splitlines(keepends=True):
        a, b = konum, konum + len(satir)
        konum = b
        cip = satir.strip()
        md = re.match(r"(#{1,6})\s+(.*?)\s*#*$", cip)
        govde = re.sub(r"^[\d.\s]+|[*_:]+", "", md.group(2) if md else cip).strip()
        if re.fullmatch(KAYNAKCA_ADI, kucult(govde)) or re.fullmatch(KAYNAKCA_ADI, govde.lower()):
            kaynakca, duzey = True, len(md.group(1)) if md else 0
            continue
        if kaynakca and md and (duzey == 0 or len(md.group(1)) <= duzey):
            kaynakca = False
        elif kaynakca and duzey == 0 and re.match(EK_ADI, govde, re.I) and len(cip) < 60:
            kaynakca = False
        if kaynakca:
            isaretle(a, b, "kaynakça")
        elif re.match(r"\[\^[^\]]+\]:", cip) or _kaynak_satiri(cip):
            isaretle(a, b, "kaynakça")
        else:
            for x, y in _duz_formuller(satir, a):
                isaretle(x, y, "formül")
            for m in SOZCUKLU.finditer(satir):
                isaretle(a + m.start(), a + m.end(), "formül")

    # Metin içi atıflar: yalnız iki yanı dolu (boşluksuz) tireler korunur
    tire = "[" + TIRELER + "]"
    atif = [
        r"\((?=[^()]*[^\W\d_])[^()]*\b(?:1[5-9]|20)\d{2}[a-z]?\s*(?:[,;:]|\))[^()]*\)",
        r"\[\d+(?:\s*[,;" + TIRELER + r"-]\s*\d+)*\]",
        r"\b(?:ss?|pp?|sayfa|pages?)\.?\s*\d+\s?" + tire + r"\s?\d+",
    ]
    for no, desen in enumerate(atif):
        for m in re.finditer(desen, metin):
            if no == 0 and not re.search(
                    r"[^\W\d_](?:\.|\b)[^()]*?,?\s*(?:1[5-9]|20)\d{2}", m.group()):
                continue
            if no == 0 and re.search(r"(?:1[5-9]|20)\d{2}\s*" + tire, m.group()):
                continue                  # (Savaş, 1914-1918) tarih aralığıdır, atıf değildir
            for k in range(*m.span()):
                if metin[k] in TIRELER and not metin[k - 1].isspace() \
                        and k + 1 < len(metin) and not metin[k + 1].isspace():
                    isaretle(k, k + 1, "atıf")
    return tur


def _kaynak_satiri(s):
    """Kaynakça başlığı olmadan verilmiş künye satırı."""
    s = re.sub(r"^(?:[-*•]|\[?\d+[\].)])\s*", "", s)
    if re.match(r"[^\W\d_][\w'’.\s" + TIRELER + r"-]{1,60},\s+(?:[^\W\d_]\.\s?){1,3}.{0,200}?"
                r"\((?:1[5-9]|20)\d{2}[a-z]?\)", s):
        return True
    return bool(re.search(r"(?:doi\.org/|doi:\s*)10\.\d{4,9}/", s)
                and re.search(r"\b(?:1[5-9]|20)\d{2}\b", s))


# --------------------------------------------------------------------------
# Kesin kurallar
# --------------------------------------------------------------------------
YZ_ARTIGI = [
    (r"contentReference\s*\[|oaicite|oai_citation|turn\d+(?:search|view|news|image)\d+|"
     r"attributableIndex", "ChatGPT iç işaretleme artığı"),
    (r"\[cite(?:_start)?\s*[:\]]|\[span_\d+\]|\((?:start|end)_span\)", "Gemini iç işaretleme artığı"),
    (r"grok[-_]card|grok_render", "Grok iç işaretleme artığı"),
    (r"【[^】]*†[^】]*】", "DeepSeek/ChatGPT atıf artığı"),
    (r"\[(?:attached_file|web|file):\d+\]|ppl-ai-file-upload", "Perplexity atıf artığı"),
    (r":::\s*\w+\s*\{|\bwriting\{variant=", "yazma bloğu artığı"),
    (r"[?&](?:utm_source=(?:openai|chatgpt\.com|copilot\.com)|referrer=grok\.com)",
     "bağlantıda yapay zeka izleme parametresi"),
    (r"[\ue000-\uf8ff]", "özel kullanım alanı karakteri"),
    (r"\bas an? (?:AI|large) language model\b|bir (?:yapay zeka|büyük) dil modeli olarak|"
     r"\bas of my last (?:knowledge|training) update\b|son (?:bilgi|eğitim) güncellemem",
     "sohbet botu ifadesi"),
    (r"\bI hope this (?:helps|email finds you)|\byou'?re absolutely right\b|"
     r"umarım (?:bu )?(?:yardımcı|faydalı) ol|işte (?:size|sizin için) (?:bir |hazırladığım )|"
     r"başka bir sorunuz (?:olursa|varsa)|istersen(?:iz)? (?:daha|bunu|şunu)[^.\n]{0,60}"
     r"(?:hazırlayabilirim|yazabilirim|ekleyebilirim|düzenleyebilirim)",
     "kullanıcıya dönük sohbet cümlesi"),
    (r"\[(?:insert|your|add|describe|link to|isim|adınız|tarih|buraya|kurum adı|şirket adı|"
     r"kaynak ekle)[^\]\n]{0,60}\](?!\()|INSERT_\w+|\b20\d\d-(?:XX|xx)-(?:XX|xx)\b",
     "doldurulmamış yer tutucu"),
]


def turkce_mi(metin):
    harf = sum(c.isalpha() for c in metin) or 1
    ozgu = sum(c in "ğĞışŞİçÇöÖüÜ" for c in metin)
    sozcuk = re.findall(r"\b(?:ve|bir|bu|için|ile|olarak|daha|gibi|çok|değil|var)\b", metin.lower())
    ing = re.findall(r"\b(?:the|and|of|to|is|in|that|with|for)\b", metin.lower())
    return (ozgu / harf > 0.02 or len(sozcuk) > 0) and len(sozcuk) * 2 >= len(ing)


def satir_no(metin, k):
    return metin.count("\n", 0, k) + 1


def kesit(metin, k, pay=28):
    a, b = max(0, k - pay), min(len(metin), k + pay + 1)
    return re.sub(r"\s+", " ", metin[a:b]).strip()


def _sapka_yerleri(metin, tur, koru):
    for m in re.finditer(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*", metin):
        kelime = m.group()
        if not any(c in SAPKA for c in kelime):
            continue
        kok = re.split(r"['’]", kelime)[0]
        parcalar = {kok.lower(), *re.split(r"-", kok.lower())}
        if parcalar & (YABANCI | koru) or any(c in "éèêëàôñãåæø" for c in kok.lower()):
            continue
        for k in range(*m.span()):
            if metin[k] in SAPKA and tur[k] is None:
                yield k, kelime


def kesin_bulgular(metin, tur, tr, koru=frozenset()):
    out = []
    for k, c in enumerate(metin):
        if c in TIRELER and tur[k] is None:
            ad = unicodedata.name(c, "?")
            out.append(("M1", k, f"yasak tire U+{ord(c):04X} ({ad})", kesit(metin, k)))
    if tr:
        for k, kelime in _sapka_yerleri(metin, tur, koru):
            out.append(("M2", k, f"şapkalı harf: {kelime}", kesit(metin, k)))
    for desen, ad in YZ_ARTIGI:
        for m in re.finditer(desen, metin, re.I):
            if tur[m.start()] in ("kod", "formül"):
                continue
            out.append(("K25-K32,K40,K56-K58", m.start(), ad, kesit(metin, m.start())))
    return sorted(out, key=lambda x: x[1])


def duzelt(metin, tr, koru=frozenset()):
    """Anlam riski taşımayan düzeltmeler. Cümle arası tireler bilerek bırakılır:
    onları '-' ile değiştirmek kalıbı aynen korur, cümlenin yeniden kurulması gerekir."""
    metin = unicodedata.normalize("NFC", metin)
    tur = istisnalar(metin)
    s = list(metin)
    notlar = []
    for k, c in enumerate(metin):
        if tur[k] is not None:
            continue
        if c in KIVRIK:
            s[k] = KIVRIK[c]
        elif c in TIRELER:
            onceki = metin[k - 1] if k else "\n"
            sonraki = metin[k + 1] if k + 1 < len(metin) else "\n"
            satir_basi = not metin[metin.rfind("\n", 0, k) + 1:k].strip()
            bitisik = not onceki.isspace() and not sonraki.isspace()
            aralik = re.search(r"\d\s?$", metin[:k][-3:]) and re.match(r"\s?\d", metin[k + 1:k + 3])
            if c in "\u2010\u2011" or (c in "\u2212\ufe58\uff0d" and sonraki.isdigit()) \
                    or (aralik and c not in "\u2014\u2015") or (c in "\u2012\u2013" and bitisik) \
                    or (satir_basi and sonraki == " "):
                s[k] = "-"
    if tr:
        for k, kelime in _sapka_yerleri(metin, tur, koru):
            s[k] = SAPKA[metin[k]]
            if metin[k] == "\u00ce" and not kelime.isupper() and k and metin[k - 1].isalpha():
                s[k] = "i"
            sade = kucult("".join(SAPKA.get(c, c) for c in kelime))
            if sade in BELIRSIZ:
                notlar.append((satir_no(metin, k), kelime, BELIRSIZ[sade]))
    return "".join(s), sorted(set(notlar))


# --------------------------------------------------------------------------
# Üslup uyarıları
# --------------------------------------------------------------------------
EN_SOZLUK = (r"additionally|align(?:s|ed|ing)? with|boasts?|bolster(?:s|ed|ing)?|crucial(?:ly)?|"
             r"deep dive|delv(?:e|es|ed|ing)|emphasi[sz]ing|enduring|enhanc(?:e|es|ed|ing)|"
             r"foster(?:s|ed|ing)?|garner(?:s|ed|ing)?|highlight(?:s|ed|ing)|interplay|intrica\w+|"
             r"landscape|meticulous(?:ly)?|pivotal|robust|showcas\w+|tapestry|testament|"
             r"underscor\w+|valuable|vibrant|dependable|echoed|leverag\w+|multifaceted|"
             r"prioriti[sz]e\w*|quietly|universally|nestled|groundbreaking|renowned|profound|"
             r"seamless(?:ly)?")
TR_SOZLUK = (r"önemli bir (?:rol|dönüm|yer|adım)\w*|kritik (?:bir )?(?:rol|önem)\w*|hayati (?:bir )?"
             r"(?:rol|önem)\w*|dönüm noktası\w*|gözler önüne ser\w*|vurgula(?:makta|yarak|r\b|maktadır)\w*|"
             r"altını çiz\w*|ışık tut\w*|kapı arala\w*|zemin hazırla\w*|öne çık(?:an|makta|ıyor)\w*|"
             r"dikkat çek(?:en|mekte|iyor)\w*|yadsınamaz\w*|vazgeçilmez\w*|bütüncül\w*|çok yönlü\w*|"
             r"çok boyutlu\w*|dinamik\w*|zengin (?:bir )?(?:kültür|tarih|miras|içerik)\w*|benzersiz\w*|"
             r"eşsiz\w*|kusursuz\w*|titizlikle|sorunsuz (?:bir )?\w+|sürdürülebilir\w*|"
             r"yenilikçi\w*|kapsamlı\w*|derinlemesine|günümüz(?:de|ün)? \w+ dünyası\w*|"
             r"hızla (?:değişen|gelişen)|ev sahipliği yap\w*|adından söz ettir\w*|"
             r"(?:katkı|değer|avantaj) sağla(?:makta|yarak|yan)\w*|teşkil et\w*|mihenk taşı\w*|"
             r"kilit (?:bir )?rol\w*|derin (?:bir )?(?:iz|etki)\w*|harmanla\w*|"
             r"(?:yeni|farklı) (?:bir )?(?:boyut|soluk)\w*|ekosistem\w*|yolculu[kğ]\w*")
KALIPLAR = [
    ("K13", r"\bnot (?:only|just|merely|simply)\b[^.\n]{1,120}?\bbut\b|"
            r"\b(?:isn'?t|is not|it'?s not) (?:just|only|merely)\b|"
            r"\b(?:sadece|yalnızca|yalnız)\b[^.\n]{1,120}?(?:değil|kalmayıp|kalmaz|kalmıyor)[^.\n]{0,80}?"
            r"(?:aynı zamanda|bunun yanı sıra|\bda\b|\bde\b)", "'sadece X değil, aynı zamanda Y' kalıbı"),
    ("K14", r"\b(?:it|this|that)(?:'s| is) not\b[^.\n]{1,60}[.,;]\s*(?:it|this|that)(?:'s| is)\b|"
            r"(?:mesele|konu|sorun|amaç|olay)\w* [^.\n]{1,60} değil[,;.] ", "'X değil, Y' kalıbı"),
    ("K15", r"\brather than\b|\b\w+(?:mak|mek)tan ziyade\b|\b\w+(?:mak|mek) yerine\b|\bziyade\b",
     "'X yerine / X'ten ziyade Y' kalıbı"),
    ("K08", r"\b(?:experts|critics|observers|scholars) (?:argue|say|note|believe|have)\b|"
            r"industry reports|\buzmanlar(?:a göre|ın çoğu)?\b[^.\n]{0,60}(?:belirt|vurgul|göre|ifade)\w*|"
            r"(?:birçok|pek çok|çeşitli) (?:araştırmacı|uzman|kaynak|çalışma|eleştirmen)\w*|"
            r"araştırmalar (?:göster|ortaya koy)\w*", "adı verilmeyen otoriteye atıf"),
    ("K09", r"\bdespite (?:its|these|the)\b[^.\n]{0,80}challenges|future (?:outlook|prospects)|"
            r"tüm (?:bu )?zorluklara rağmen|bu zorluklara rağmen|gelecekte (?:daha da )?önem\w* (?:kazan|art)\w*",
     "zorluklar ve gelecek formülü"),
    ("K06", r",\s*(?:highlighting|underscoring|emphasizing|reflecting|symbolizing|showcasing|"
            r"ensuring|fostering|enhancing|contributing to|cultivating)\b|"
            r"(?:vurgulayarak|yansıtarak|pekiştirerek|güçlendirerek|zenginleştirerek|sağlayarak|"
            r"ortaya koyarak)\b|bu (?:durum|da|gelişme),? [^.\n]{0,80}(?:göster|yansıt|vurgul|"
            r"ortaya koy)\w*(?:mektedir|maktadır|iyor|ır|ir)\b", "cümle sonuna eklenen yüzeysel yorum"),
    ("K07", r"\b(?:is|was|been|became) (?:\w+ )?(?:associated|connected) with\b|in connection with|"
            r"ile (?:ilişkilendiril|bağlantılı olarak|ilişkili olarak)\w*", "belirsiz ilişki ifadesi"),
    ("K12", r"\b(?:serves?|stands?|functions?|acts?|operates?) as\b|"
            r"(?:işlevi|görevi|rolü) (?:gör|üstlen)\w*|niteliği taşı\w*|"
            r"olarak (?:hizmet ver|konumlan|karşımıza çık|öne çık)\w*|özelliği(?:ni)? taşı\w*",
     "'-dır / var' yerine dolambaçlı fiil"),
    ("K26", r"it(?:'s| is) (?:important|crucial|worth) (?:to )?(?:note|noting|remember)|"
            r"based on (?:the )?available information|should be (?:treated|understood) as|"
            r"does not (?:by itself )?establish|(?:unutulmamalıdır|belirtmek gerekir|not etmek gerekir|"
            r"belirtilmelidir|unutmamak gerekir) ?(?:ki)?|mevcut bilgilere (?:göre|dayanarak)|"
            r"olarak değerlendirilmelidir", "kalıp uyarı cümlesi"),
    ("K57", r"(?:^|[.\n]\s*)(?:in (?:summary|conclusion)|overall|sonuç olarak|özetle|özetlemek gerekirse|"
            r"kısacası|genel olarak bakıldığında)\b", "özet cümlesiyle kapanış"),
    ("K01", r"(?:testament|reminder) (?:to|of)|setting the stage|evolving landscape|indelible mark|"
            r"deeply rooted|turning point|broader (?:trend|movement|history)|"
            r"(?:köklü|silinmez) (?:bir )?(?:geçmiş|iz|miras)\w*|(?:simgesi|sembolü) haline gel\w*",
     "önem şişirme"),
    ("K05", r"(?:active|strong) (?:social media|digital|online) presence|"
            r"sosyal medyada aktif (?:bir )?(?:varlık|şekilde|olarak)", "çevrimiçi varlık vurgusu"),
]
EMOJI = "[\u2600-\u27bf\u2b50\u2b55\U0001f300-\U0001faff]"


def uslup(metin, tur, tr):
    out = []
    acik = "".join(c if t is None or c == "\n" else " " for c, t in zip(metin, tur))
    kelimeler = re.findall(r"[^\W\d_]+", acik)
    n = len(kelimeler) or 1

    def ekle(kod, k, ad, parca):
        out.append((kod, k, ad, parca))

    bul = [m for m in re.finditer(r"\b(?:" + (TR_SOZLUK if tr else EN_SOZLUK) + r")\b", acik, re.I)]
    if len(bul) >= 3 and len(bul) * 1000 / n >= 8:
        ornek = ", ".join(dict.fromkeys(m.group().lower() for m in bul))
        ekle("K11", bul[0].start(), f"yapay zeka sözlüğü yoğun: {len(bul)} kullanım / {n} kelime", ornek[:220])
    for kod, desen, ad in KALIPLAR:
        for m in re.finditer(desen, acik, re.I):
            ekle(kod, m.start(), ad, kesit(metin, m.start() + len(m.group()) // 2, 45))

    uclu = list(re.finditer(r"[^\W\d_]+(?: [^\W\d_]+){0,2}, [^\W\d_]+(?: [^\W\d_]+){0,2},? (?:ve|and) [^\W\d_]+", acik))
    if len(uclu) >= 3 and len(uclu) * 1000 / n >= 10:
        ekle("K17", uclu[0].start(), f"üçlü sıralama sık: {len(uclu)} kez", uclu[0].group())

    kalin = re.findall(r"\*\*[^*\n]+\*\*", acik)
    if len(kalin) >= 4 and len(kalin) * 1000 / n >= 15:
        ekle("K19", acik.find(kalin[0]), f"kalın yazı sık: {len(kalin)} kez", " | ".join(kalin[:4]))
    basliklar = list(re.finditer(r"^\s*(?:[-*•]|\d+[.)])\s+\*\*[^*\n]+\*\*\s*:?|^\s*(?:[-*•]|\d+[.)])\s+\*\*[^*\n]+:\*\*",
                                 acik, re.M))
    if len(basliklar) >= 2:
        ekle("K20", basliklar[0].start(), f"kalın mini başlıklı liste: {len(basliklar)} madde", basliklar[0].group().strip())
    buyuk = []
    for m in re.finditer(r"^#{1,6}\s+(.+)$", acik, re.M):
        w = [x for x in re.findall(r"[^\W\d_]+", m.group(1)) if len(x) > 3]
        if len(w) >= 2 and all(x[0].isupper() for x in w) and not m.group(1).isupper():
            buyuk.append((m, len(w)))
    # Tek kısa başlık kurum veya kişi adı olabilir; iki başlık ya da dört sözcük aranır
    if len(buyuk) >= 2 or any(k >= 4 for _, k in buyuk):
        for m, _ in buyuk:
            ekle("K18", m.start(), "başlıkta her kelime büyük harfle", m.group(1))
    h1 = re.findall(r"^# .+$", acik, re.M)
    if len(h1) > 1:
        ekle("K21", acik.find(h1[1]), f"{len(h1)} adet birinci düzey başlık", h1[1])
    for m in re.finditer(r"^(#{1,6}) .+\n+(?=(#{1,6}) )", acik, re.M):
        if len(m.group(2)) > len(m.group(1)) > 1:
            ekle("K21", m.start(), "yalnız alt başlık içeren başlık", m.group().strip())
    for m in re.finditer(r"^\s*(?:#{1,6}\s+|[-*•]\s+)?\**" + EMOJI, acik, re.M):
        ekle("K22", m.start(), "satır başında emoji", kesit(metin, m.end()))
    if len(re.findall(r"^\s*(?:---|\*\*\*|___)\s*$", acik, re.M)) > 2:
        ekle("K30", 0, "bölümler arasında yatay çizgi", "---")
    kiv = [k for k, c in enumerate(acik) if c in KIVRIK]
    if kiv:
        ekle("K24", kiv[0], f"kıvrık tırnak veya kesme: {len(kiv)} adet", kesit(metin, kiv[0]))
    ayrac = re.findall(r"[^\s-] - [^\s-]", acik)
    if len(ayrac) >= 3 or (len(ayrac) >= 2 and n < 200):
        ekle("M1", acik.find(ayrac[0]), f"uzun tire yerine ' - ' konmuş görünüyor: {len(ayrac)} kez",
             kesit(metin, acik.find(ayrac[0]) + 1))

    # Ritim: başlık, liste ve tablo satırları dışındaki düzyazı
    duz = "\n".join(s for s in acik.split("\n") if s.strip() and not re.match(r"\s*(?:#|[-*•|>]|\d+[.)])", s))
    cumle = [len(re.findall(r"[^\W_]+", c)) for c in re.split(r"(?<=[^\W\d_])[.!?…]+[\"')]*(?:\s+|$)", duz)]
    cumle = [c for c in cumle if c > 1]
    olcum = {"kelime": n, "cümle": len(cumle)}
    if len(cumle) >= 8:
        ort, sap = statistics.mean(cumle), statistics.pstdev(cumle)
        olcum.update({"ortalama cümle": round(ort, 1), "değişkenlik": round(sap / ort, 2)})
        if sap / ort < 0.35:
            ekle("K63", 0, f"cümle uzunlukları tekdüze (ortalama {ort:.0f} kelime, değişkenlik {sap / ort:.2f})", "")
        if n >= 250 and not re.search(r"[;:()?!…]", duz):
            ekle("K59", 0, "noktalama yalnız nokta ve virgülden oluşuyor", "")
    return sorted(out, key=lambda x: x[1]), olcum


def denetle(metin, dil="auto", koru=frozenset()):
    metin = unicodedata.normalize("NFC", metin)
    tr = turkce_mi(metin) if dil == "auto" else dil == "tr"
    tur = istisnalar(metin)
    hata = kesin_bulgular(metin, tur, tr, koru)
    uyari, olcum = uslup(metin, tur, tr)
    korunan = {}
    for c, t in zip(metin, tur):
        if t and c in TIRELER:
            korunan[t] = korunan.get(t, 0) + 1

    def soz(b):
        return {"kural": b[0], "satir": satir_no(metin, b[1]), "bulgu": b[2], "parca": b[3]}
    return {"dil": "tr" if tr else "en", "hata": [soz(b) for b in hata],
            "uyari": [soz(b) for b in uyari], "olcum": olcum, "korunan_tire": korunan}


def main():
    # Windows konsolu cp1254 olabilir; çıktı her yerde UTF-8 olsun, satır sonları değişmesin.
    sys.stdout.reconfigure(encoding="utf-8", newline="")
    sys.stderr.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="mike_human metin denetleyicisi")
    p.add_argument("dosya", help="metin dosyası veya standart girdi için -")
    p.add_argument("--dil", choices=["auto", "tr", "en"], default="auto")
    p.add_argument("--duzelt", action="store_true", help="güvenli düzeltmeleri uygula, sonucu stdout'a yaz")
    p.add_argument("--json", action="store_true")
    p.add_argument("--koru", default="", help="şapkası korunacak yabancı sözcükler, virgülle ayrılmış")
    a = p.parse_args()
    ham = sys.stdin.buffer.read() if a.dosya == "-" else open(a.dosya, "rb").read()
    metin = ham.decode("utf-8-sig")
    koru = frozenset(x.strip().lower() for x in a.koru.split(",") if x.strip())
    if a.duzelt:
        tr = turkce_mi(metin) if a.dil == "auto" else a.dil == "tr"
        yeni, notlar = duzelt(metin, tr, koru)
        sys.stdout.write(yeni)
        for no, kelime, ne in notlar:
            print(f"satır {no}: {kelime}: {ne}", file=sys.stderr)
        return 0
    r = denetle(metin, a.dil, koru)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print(f"Dil: {r['dil']}  |  " + ", ".join(f"{k}: {v}" for k, v in r["olcum"].items()))
        if r["korunan_tire"]:
            print("İstisna olarak korunan tireler: " + ", ".join(f"{k} {v}" for k, v in r["korunan_tire"].items()))
        for ad, liste in (("HATA", r["hata"]), ("UYARI", r["uyari"])):
            print(f"\n{ad}: {len(liste)}")
            for b in liste:
                print(f"  satır {b['satir']} [{b['kural']}] {b['bulgu']}" + (f"  >> {b['parca']}" if b["parca"] else ""))
    return 1 if r["hata"] else 0


if __name__ == "__main__":
    sys.exit(main())
