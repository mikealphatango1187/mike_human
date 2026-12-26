"""python3 -m unittest discover -s tests"""
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SKILL = KOK / ".claude" / "skills" / "mike_human"
sys.path.insert(0, str(SKILL / "scripts"))
import denetle as d  # noqa: E402

EN, EM, EKSI = "\u2013", "\u2014", "\u2212"


def tireler(metin):
    return [b for b in d.denetle(metin, "tr")["hata"] if b["kural"] == "M1"]


def sapkalar(metin, **k):
    return [b for b in d.denetle(metin, "tr", **k)["hata"] if b["kural"] == "M2"]


class Tire(unittest.TestCase):
    def test_metinde_yakalanir(self):
        for m in (f"Bu proje {EM} beklenenin aksine {EM} bitti.", f"İstanbul{EN}Ankara hattı açıldı.",
                  f"Toplantı 10{EN}12 Mayıs tarihlerinde.", f"Savaş yılları (1914{EN}1918) zordu.",
                  f"(I. Dünya Savaşı, 1914{EN}1918) sırasında", f"Hava {EKSI}5 derece oldu.",
                  f"Fiyat 5 {EM} o da indirimli.", f"Sonuç E = mc² {EM} herkes bilir."):
            self.assertTrue(tireler(m), m)

    def test_formul_istisna(self):
        for m in (f"Burada $a {EN} b = c$ geçerlidir.", f"$$x {EM} y$$", f"\\(x {EKSI} 1\\)",
                  f"\\begin{{align}}x &= a {EKSI} b\\end{{align}}", f"Denklem y = a {EKSI} b olur.",
                  f"Korelasyon r = {EKSI}0,45 çıktı.", f"Kökler: x = ({EKSI}b ± √(b² {EKSI} 4ac)) / 2a",
                  f"F(x) = x² {EN} 3x biçimindedir.",
                  f"kar = gelir {EKSI} gider", f"Net kar = toplam gelir {EKSI} toplam gider olur."):
            self.assertFalse(tireler(m), m)

    def test_kaynak_istisna(self):
        k = f"Yılmaz, A. (2019). Türk şiiri {EM} bir inceleme. Dergi, 4(2), 45{EN}60."
        for m in (f"## Kaynakça\n\n{k}\n", f"KAYNAKÇA\n{k}\n", f"**Kaynaklar:**\n{k}", f"7. Kaynakça\n{k}",
                  f"## References\n{k}", k, f"[1] {k}", f"[^1]: Bkz. {k}",
                  f"Bunu gösterdiler (Yılmaz ve Kaya, 2019, s. 45{EN}60).", f"Önceki işler [3{EN}7] bunu buldu.",
                  f"Bkz. ss. 45{EN}60.", f"https://ornek.org/a{EN}b"):
            self.assertFalse(tireler(m), m)

    def test_kaynakca_sonrasi_yeniden_denetlenir(self):
        m = f"## Kaynakça\nA {EN} B\n\n## Ekler\nBu {EM} yasak."
        self.assertEqual([b["satir"] for b in tireler(m)], [5])
        m = f"KAYNAKÇA\nA {EN} B\n\nEK 1\nBu {EM} yasak."
        self.assertEqual([b["satir"] for b in tireler(m)], [5])

    def test_atif_icinde_ara_soz_yasak(self):
        self.assertTrue(tireler(f"Buldular (Kaya, 2019 {EM} ki bu önemli)."))

    def test_kod_istisna(self):
        self.assertFalse(tireler(f"`a{EM}b` ve\n```\nx {EM} y\n```\n"))

    def test_duz_tire_serbest(self):
        self.assertFalse(tireler("Ankara-İstanbul hattı 10-12 Mayıs'ta açık.\n- madde"))

    def test_duzelt(self):
        s, _ = d.duzelt(f"10{EN}12 Mayıs, Ankara{EN}İzmir, {EKSI}5 derece, y = a {EKSI} b", True)
        self.assertEqual(s, f"10-12 Mayıs, Ankara-İzmir, -5 derece, y = a {EKSI} b")

    def test_duzelt_cumle_tiresine_dokunmaz(self):
        m = f"Bu proje {EM} neyse {EM} bitti."
        self.assertEqual(d.duzelt(m, True)[0], m)

    def test_kaba_degisim_uyarilir(self):
        r = d.denetle("Bu proje - neyse - bitti. Ekip - sonunda - rahatladı.", "tr")
        self.assertIn("M1", [b["kural"] for b in r["uyari"]])


class Sapka(unittest.TestCase):
    def test_turkcede_yakalanir_ve_duzelir(self):
        m = "Hâlâ kârlı, resmî ve millî mekânlar, sükûnet."
        self.assertEqual(len(sapkalar(m)), 7)
        s, notlar = d.duzelt(m, True)
        self.assertEqual(s, "Hala karlı, resmi ve milli mekanlar, sükunet.")
        self.assertTrue(notlar)

    def test_ayrik_birlesen_isaret(self):
        self.assertTrue(sapkalar("Ru\u0302ya degil, ka\u0302gıt."))

    def test_buyuk_i(self):
        self.assertEqual(d.duzelt("RESMÎ", True)[0], "RESMİ")

    def test_yabanci_ad_ve_kaynakca_korunur(self):
        for m in ("Château Margaux'yu gezdik.", "Côte d'Ivoire'a gitti.",
                  "## Kaynakça\nKaya, B. (1990). Millî edebiyat. Dergâh."):
            self.assertFalse(sapkalar(m), m)
        self.assertFalse(sapkalar("Lârnaka", koru=frozenset({"lârnaka"})))

    def test_ingilizce_metinde_karisma(self):
        r = d.denetle("The château and the rôle of the maître in the tradition.")
        self.assertEqual((r["dil"], r["hata"]), ("en", []))


class Diger(unittest.TestCase):
    def test_artiklar(self):
        for m in ("Metin :contentReference[oaicite:1] devam.", "Metin [cite: 2, 6] devam.", "Metin【85†L261-269】.",
                  "https://a.com/?utm_source=chatgpt.com", "Sayın [Adınız Soyadınız], merhaba",
                  "Umarım yardımcı olmuştur.", "Metin [web:1] devam."):
            self.assertTrue(d.denetle(m, "tr")["hata"], m)

    def test_sade_metin_temiz(self):
        m = ("Kütüphane 1987'de açıldı. İçinde 40 bin kitap var ve çoğu bağışla gelmiş; en eskisi 1902 tarihli bir "
             "atlas. Pazartesi kapalı. Geçen yıl çatısı aktığı için üst kat dört ay kullanılamadı, belediye onarımı "
             "ancak eylülde bitirdi.")
        r = d.denetle(m)
        self.assertEqual((r["dil"], r["hata"], r["uyari"]), ("tr", [], []))

    def test_uslup_kaliplari(self):
        m = ("Bu proje sadece bir yazılım değil, aynı zamanda bir dönüşüm hikayesidir. Uzmanlar bunu vurguluyor. "
             "Sonuç olarak önemli bir rol oynamaktadır.")
        kod = {b["kural"] for b in d.denetle(m)["uyari"]}
        self.assertLessEqual({"K13", "K08", "K57"}, kod)

    def test_baslik_buyuk_harf(self):
        def k18(m):
            return "K18" in [b["kural"] for b in d.denetle(m, "tr")["uyari"]]
        self.assertFalse(k18("# Çınarlı Halk Kütüphanesi\n\nMetin burada."))
        self.assertTrue(k18("## Dijital Dönüşümün Etkisi\n\nMetin.\n\n## Geleceğe Yönelik Adımlar\n\nMetin."))

    def test_cikis_kodu(self):
        def kos(m):
            return subprocess.run([sys.executable, str(SKILL / "scripts/denetle.py"), "-"], input=m.encode(),
                                  capture_output=True).returncode
        self.assertEqual((kos("Temiz bir cümle."), kos(f"Kirli {EM} bir cümle.")), (0, 1))


class Skill(unittest.TestCase):
    def test_her_wikipedia_basligi_kural_dosyasinda(self):
        kurallar = (SKILL / "references/kurallar.md").read_text("utf-8")
        for b in (KOK / "tests/wikipedia_basliklar.txt").read_text("utf-8").splitlines():
            if b and not b.startswith("#"):
                self.assertIn(f"`{b}`", kurallar)

    def test_wikipedia_soz_listeleri_eksiksiz(self):
        kurallar = (SKILL / "references/kurallar.md").read_text("utf-8")
        for k in json.loads((KOK / "tests/wikipedia_sozler.json").read_text("utf-8")):
            kayit = re.search(rf"### {k['kural']}\..*?(?=\n### |\n## |\Z)", kurallar, re.S).group()
            self.assertIn(k["sozler"], kayit)

    def test_skill_md_her_kurali_icerir(self):
        ayrinti = re.findall(r"^### (K\d\d)\.", (SKILL / "references/kurallar.md").read_text("utf-8"), re.M)
        ozet = re.findall(r"^- (K\d\d) ", (SKILL / "SKILL.md").read_text("utf-8"), re.M)
        self.assertEqual(ayrinti, [f"K{i:02}" for i in range(1, len(ayrinti) + 1)])
        self.assertEqual(ozet, ayrinti)

    def test_belgeler_kendi_kurallarina_uyar(self):
        for f in [*SKILL.glob("*.md"), *SKILL.glob("references/*.md"), KOK / "docs/FIZIBILITE.md", KOK / "README.md"]:
            h = d.denetle(f.read_text("utf-8"), "tr")["hata"]
            self.assertEqual(h, [], f.name)


class WindowsKonsolu(unittest.TestCase):
    """Çıktı, konsolun karakter seti (Türkçe Windows'ta cp1254) ne olursa olsun UTF-8 olmalı."""

    def calistir(self, metin, *secenek):
        return subprocess.run([sys.executable, str(SKILL / "scripts/denetle.py"), *secenek, "-"],
                              input=metin.encode("utf-8"), capture_output=True,
                              env={**os.environ, "PYTHONIOENCODING": "cp1254", "PYTHONUTF8": "0"})

    def test_rapor_cokmez(self):
        r = self.calistir(f"Değer {EKSI}5 oldu \u2011 kâğıt.\n")
        self.assertNotIn(b"Traceback", r.stderr)
        self.assertIn("U+2011", r.stdout.decode("utf-8"))
        self.assertIn("UYARI", r.stdout.decode("utf-8"))

    def test_duzelt_utf8_yazar(self):
        r = self.calistir("Kâğıt ığüşöç \u2192 tamam.\n", "--duzelt")
        self.assertEqual((r.returncode, r.stdout.decode("utf-8")), (0, "Kağıt ığüşöç \u2192 tamam.\n"))

    def test_duzelt_satir_sonunu_korur(self):
        r = self.calistir("Bir satır.\r\nİki satır.\r\n", "--duzelt")
        self.assertEqual(r.stdout.decode("utf-8"), "Bir satır.\r\nİki satır.\r\n")


if __name__ == "__main__":
    unittest.main()
