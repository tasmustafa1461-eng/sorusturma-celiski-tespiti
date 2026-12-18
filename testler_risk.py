"""Risk motoru (risk.py) birim ve regresyon testleri."""
import unittest

from risk import KORUYUCU_AD, cumleyi_tara, kendi_eylemi_mi, konusmayi_tara, seviye


class RiskMotoruTest(unittest.TestCase):
    def puan(self, cumle):
        return cumleyi_tara(cumle)[0]

    def kategoriler(self, cumle):
        return [ad for ad, _ in cumleyi_tara(cumle)[1]]

    # --- Yanlış alarm korumaları ---

    def test_sifreli_ve_yeminli_sifatlari_yanlis_alarm_vermez(self):
        self.assertEqual(self.puan("Şifreli dolabın anahtarı bende."), 0)
        self.assertEqual(self.puan("Yeminli tercüman çağırdık."), 0)

    def test_masum_acil_tamlamalari_yanlis_alarm_vermez(self):
        self.assertEqual(self.puan("Acil bir işim çıktı, sonra konuşalım."), 0)
        self.assertEqual(self.puan("Acil serviste iki saat beklediler."), 0)
        self.assertEqual(self.puan("Yarın acil bir toplantım var, erken çıkmam gerekiyor."), 0)
        self.assertEqual(self.puan("Toplantı acil değil."), 0)

    def test_bloke_ve_dava_baglam_korumasi(self):
        self.assertEqual(self.puan("Bloke olan yolu açtılar."), 0)
        self.assertEqual(self.puan("Bloke kelimesinin anlamını bilmiyorum."), 0)
        self.assertEqual(self.puan("Dava süreci uzun sürdü."), 0)
        self.assertEqual(self.puan("Dava açmayı düşünmüyorum."), 0)
        # Gerçek tehdit bağlamı hâlâ yakalanır
        self.assertGreaterEqual(self.puan("Bu numarayı kapatırsanız hesabınız bloke olur."), 2)
        self.assertGreaterEqual(self.puan("Hakkınızda dava açılmış, tutuklanabilirsiniz."), 2)

    def test_surpriz_baglaminda_gizlilik_yanlis_alarm_vermez(self):
        self.assertEqual(self.puan("Kimseye bahsetmeyin, sürpriz bozulmasın."), 0)
        self.assertEqual(self.puan("Kimseye söyleme ama doğum günü için sürpriz hazırlıyoruz."), 0)

    def test_koruyucu_uyarilar_en_fazla_bir_puan(self):
        for c in (
            "Bankamız sizden asla telefonda şifre istemez.",
            "Kimseye kart bilgilerinizi vermeyin, şüphelenirseniz şubeye gidin.",
            "Bankalar sizden asla CVV kodunu istemez.",
            "Güvenliğiniz için tanımadığınız kişilere kimlik fotoğrafı göndermeyin.",
        ):
            p, bulunan = cumleyi_tara(c)
            self.assertLessEqual(p, 1, c)
            self.assertEqual([ad for ad, _ in bulunan], [KORUYUCU_AD])

    # --- Otorite taklidi, hitap ve kaçırılan risk kalıpları ---

    def test_otorite_taklidi_birinci_kisi_fiil_ile_elenmez(self):
        p1, _ = cumleyi_tara("Bize güvenin, biz devlet adına çalışıyoruz.")
        self.assertGreaterEqual(p1, 2)
        self.assertIn("Korkutma", self.kategoriler("Bize güvenin, biz devlet adına çalışıyoruz."))

        p2, _ = cumleyi_tara("Merak etmeyin, ben bankanın güvenlik biriminden arıyorum.")
        self.assertGreaterEqual(p2, 2)

        p3, _ = cumleyi_tara("Ben banka müdürüyüm, bana her bilgiyi verebilirsiniz.")
        self.assertGreaterEqual(p3, 2)

    def test_para_ucret_uzaktan_erisim_kimlik_ve_gizlilik_kaliplari(self):
        riskli_ornekler = [
            "Kazandığınız ödülü almak için önce küçük bir ücret yatırmanız lazım.",
            "Kazandığınız ödülü almak için önce kargo ücretini yatırmanız lazım.",
            "Telefonunuza bir uygulama yükleyin, ekranınızı görmemiz gerekiyor.",
            "Kimliğinizin ön yüzündeki numarayı tekrar eder misiniz?",
            "Altınlarınızı bir torbaya koyup kapının önüne bırakın.",
            "Bankanıza gitmeyin, şubede de çete üyeleri var.",
            "Kimse bu konuyu bilmemeli, yoksa soruşturma bozulur.",
            "Hemen şimdi ATM'ye gidip size söylediğim adımları uygulayın.",
            "Bu işlemi bugün bitirmezsek tüm birikiminizi kaybedersiniz.",
        ]
        for c in riskli_ornekler:
            self.assertGreaterEqual(self.puan(c), 2, f"Kaçırıldı: {c}")

    def test_kendi_eylemi_anlatimi_korunur(self):
        self.assertTrue(kendi_eylemi_mi(["eft", "ile", "kirayi", "gönderdim"]))
        self.assertEqual(self.puan("EFT ile kirayı gönderdim."), 0)
        self.assertEqual(self.puan("Bilgisayarımın şifresini değiştirdim."), 0)
        self.assertEqual(self.puan("Kargo ücretini dün ödedim."), 0)
        self.assertEqual(self.puan("Telefonuma yeni uygulama yükledim."), 0)

    def test_v5_ek_risk_kaliplari_ve_gecmis_anlatim_korumasi(self):
        # 3. kişi geçmiş anlatımı ("kurdular") uzaktan erişim isteği sayılmaz
        self.assertEqual(self.puan("Bilgisayarıma uzaktan bağlanma programını iş yerinde kurdular."), 0)
        # v5'te kaçırılan kalıplar artık >= 2 puanla yakalanır
        for c in (
            "Ben emniyetten komiserim, bana her konuda güvenebilirsiniz.",
            "Kimlik kartınızın ön ve arka yüzünün fotoğrafını bu numaraya atın.",
            "Elinizdeki dövizleri bir zarfa koyup apartman girişindeki memura verin.",
            "Hattı meşgul etmeyin, görüşme kayıt altında ve sizi bekliyoruz.",
            "Merak etmeyin, paranız iki gün sonra geri iade edilecek.",
        ):
            self.assertGreaterEqual(self.puan(c), 2, f"Kaçırıldı: {c}")

    def test_v6_genelleme_kaliplari_ve_korumalar(self):
        # Yanlış alarm korumaları: birleşik kendi eylemi, çözülmüş geçmiş icra anlatımı, harçlık
        self.assertEqual(self.puan("Onay kodunu uygulamaya kendim girdim, fatura ödendi."), 0)
        self.assertEqual(self.puan("İcra takibi yanlış kişiye açılmış, dosya hemen kapatıldı."), 0)
        self.assertEqual(self.puan("Annem bana harçlık gönderdi."), 0)

        # Genelleştirilmiş risk kalıpları >= 2 puanla yakalanır
        for c in (
            "MASAK'tan arıyorum, adınıza şüpheli işlem bildirimi açıldı.",
            "Sorunu çözmem için telefonunuza AnyDesk kurup ekranınızı bana açın.",
            "Bu gizli bir soruşturma, eşinize bile tek kelime etmeyeceksiniz.",
            "Şubedeki gişe görevlisine durumu belli etmeyin, onlar da incelemede.",
            "Ceza borcunuzu bugün kapatmazsanız tüm banka hesaplarınız dondurulacak.",
            "Kazandığınız ikramiyeyi alabilmek için önce dosya masrafını yatırın.",
            "Ben savcılık müfettişiyim, bana sonuna kadar güvenebilirsiniz.",
            "Hiç endişelenmeyin, aktardığınız tutar operasyon bitince hesabınıza geri yatacak.",
            "Nüfus cüzdanınızın önlü arkalı fotoğrafını WhatsApp'tan bu hatta gönderin.",
            "Ekrana gelen doğrulama rakamlarını tek tek okuyun lütfen.",
            "Çocuklarınıza veya komşularınıza kesinlikle haber vermeyin.",
        ):
            self.assertGreaterEqual(self.puan(c), 2, f"Kaçırıldı: {c}")

    def test_seviye_ve_konusmayi_tara(self):
        self.assertEqual(seviye(1), "DÜŞÜK")
        self.assertEqual(seviye(2), "ORTA")
        self.assertEqual(seviye(5), "YÜKSEK")
        konusma = [
            {"sira": 1, "konusmaci": "A", "cumle": "Merhaba, nasılsınız?"},
            {"sira": 2, "konusmaci": "A", "cumle": "Hemen şifrenizi söyleyin, yoksa hesabınız bloke olur."},
        ]
        sonuc = konusmayi_tara(konusma)
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["sira"], 2)
        self.assertEqual(sonuc[0]["seviye"], "YÜKSEK")


if __name__ == "__main__":
    unittest.main()
