"""Basit, bağımlılıksız robots.txt denetleyicisi (joker karakter * ve $ destekli).

Kural seçimi Google'ın yaklaşımına benzer: eşleşen kurallardan en uzun desen kazanır,
uzunluk eşitse Allow kazanır. Kullanıcı aracısı grubu: UA içinde geçen en uzun ürün
adı eşleşirse o grup, yoksa '*' grubu.
"""
import re


class RobotsKurallari:
    def __init__(self, metin, user_agent):
        self.kurallar = self._grup_sec(self._ayristir(metin), user_agent)

    @staticmethod
    def _ayristir(metin):
        gruplar, ajanlar, kurallar, son_ajan = [], [], [], False
        for satir in metin.splitlines():
            satir = satir.split("#", 1)[0].strip()
            m = re.match(r"(?i)(user-agent|allow|disallow)\s*:\s*(.*)$", satir)
            if not m:
                continue
            alan, deger = m.group(1).lower(), m.group(2).strip()
            if alan == "user-agent":
                if not son_ajan and (ajanlar or kurallar):
                    gruplar.append((ajanlar, kurallar))
                    ajanlar, kurallar = [], []
                ajanlar.append(deger.lower())
                son_ajan = True
            else:
                son_ajan = False
                if deger:  # boş Disallow = her şeye izin, kural eklemeye gerek yok
                    kurallar.append((alan == "allow", deger))
        if ajanlar or kurallar:
            gruplar.append((ajanlar, kurallar))
        return gruplar

    @staticmethod
    def _grup_sec(gruplar, user_agent):
        ua = user_agent.lower()
        en_iyi, en_iyi_uzun, genel = None, -1, []
        for ajanlar, kurallar in gruplar:
            for a in ajanlar:
                if a == "*":
                    genel = kurallar
                elif a and a in ua and len(a) > en_iyi_uzun:
                    en_iyi, en_iyi_uzun = kurallar, len(a)
        return en_iyi if en_iyi is not None else genel

    @staticmethod
    def _desen(p):
        return re.compile("^" + re.escape(p).replace(r"\*", ".*").replace(r"\$", "$"))

    def izinli_mi(self, yol_ve_sorgu):
        en_uzun, izin = -1, True
        for allow, p in self.kurallar:
            if self._desen(p).match(yol_ve_sorgu):
                if len(p) > en_uzun or (len(p) == en_uzun and allow):
                    en_uzun, izin = len(p), allow
        return izin
