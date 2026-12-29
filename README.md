# FinTrack - Kişisel Finans Yönetim ve Analiz Sistemi

Python dersi için 2 kişilik grup olarak geliştirdiğimiz bir kişisel finans takip uygulaması. Kullanıcılar gelirlerini ve giderlerini kaydedip kategorilere ayırabiliyor, kategoriler için aylık bütçe limiti belirleyebiliyor, harcamalarını raporlar ve grafiklerle takip edip Excel ya da PDF olarak dışa aktarabiliyor.

## Özellikler

- **Kayıt ve giriş:** Şifreler tuzlanıp hash'lenerek saklanır, düz metin tutulmaz.
- **İşlemler:** Gelir ve gider ekleme, silme ve listeleme. Tutar, tarih ve kategori girişte kontrol edilir.
- **Kategoriler:** Varsayılan kategoriler hazır gelir, kullanıcı yeni kategori ekleyip silebilir. İşlemi ya da bütçesi olan kategori silinemez.
- **Bütçe:** Gider kategorilerine aylık limit konur. Harcama limitin %80'ine ulaşınca uyarı, limit aşılınca aşım uyarısı verilir. Bütçe sekmesinde doluluk çubuklarıyla aylık durum görülür.
- **Raporlar:** Aylık ve yıllık gelir-gider-net özeti, en çok harcama yapılan kategori, gelir-gider çubuk grafiği ve giderlerin kategori dağılımı (pasta grafik).
- **Filtreleme:** Tarih aralığı, tür, kategori ve açıklamada arama ile geçmiş işlemleri filtreleme.
- **Dışa aktarma:** Filtrelenen işlemleri Excel (`.xlsx`) veya PDF olarak kaydetme.

## Kullanılan Teknolojiler

| Teknoloji | Ne için kullanıyoruz |
|---|---|
| Python 3.12 | Ana dil |
| CustomTkinter | Arayüz |
| SQLite3 | Veritabanı (Python ile birlikte gelir, ayrı kurulum gerekmez) |
| pandas | Veri gruplama, özetleme ve filtreleme |
| matplotlib | Grafikler |
| openpyxl | Excel çıktısı |
| reportlab | PDF çıktısı |
| hashlib | Şifre hash'leme (PBKDF2) |
| pytest | Testler |

## Kurulum

Bilgisayarında Python ve Git kurulu olmalı.

```bash
git clone https://github.com/Ayse038/fintrack-kisisel-finans.git
cd fintrack-kisisel-finans

python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Mac / Linux

pip install -r requirements.txt
```

## Çalıştırma

```bash
python main.py
```

İlk açılışta veritabanı (`fintrack.db`) ve varsayılan kategoriler kendiliğinden oluşur. Giriş ekranında önce **Kayıt Ol** sekmesinden bir kullanıcı oluşturmak gerekir. Giriş yapınca şu sekmeler açılır:

| Sekme | Ne yapar |
|---|---|
| İşlemler | Gelir/gider ekleme formu ve işlem listesi |
| Bütçe | Kategori bazlı aylık limit ve harcama durumu |
| Raporlar | Aylık/yıllık özet ve grafikler |
| Filtreleme | İşlemleri filtreleme, Excel/PDF'e aktarma |
| Kategoriler | Kategori ekleme ve silme |

## Testler

```bash
pytest
```

Testler geçici bir veritabanı kullanır, gerçek `fintrack.db` dosyasına dokunmaz.

## Proje Yapısı

```
fintrack-kisisel-finans/
├── main.py                    # Uygulamayı başlatan tek giriş noktası
├── requirements.txt
├── README.md
├── data/                      # Veri klasörü
├── src/
│   ├── core/                  # İş mantığı
│   │   ├── auth.py            # Kayıt ve giriş
│   │   ├── islemler.py        # Gelir/gider ekleme, silme, güncelleme, listeleme
│   │   └── butce.py           # Aylık bütçe limitleri ve limit uyarıları
│   ├── data/
│   │   ├── database.py        # SQLite bağlantısı, tablolar, varsayılan kategoriler
│   │   └── kisi2_sorgular.py  # Raporlar için işlemleri DataFrame olarak getirir
│   ├── utils/
│   │   ├── logger.py          # Hata ve bilgi kayıtları (logs/fintrack.log)
│   │   └── bicimlendirme.py   # Tutarları Türkçe biçimde yazar (1.234,50 ₺)
│   ├── raporlar.py            # Aylık/yıllık özet, en çok harcanan kategori
│   ├── grafikler.py           # Gelir-gider ve kategori dağılımı grafikleri
│   ├── filtreleme.py          # İşlem filtreleri (pandas maskeleri)
│   ├── kategoriler.py         # Kategori ekleme, silme, listeleme
│   ├── disari_aktar.py        # Excel/PDF seçimi
│   ├── excel_aktar.py         # Excel çıktısı
│   ├── pdf_aktar.py           # PDF çıktısı
│   └── ui/
│       ├── ana_pencere.py     # Ana pencere ve sekmeler
│       ├── giris_ekrani.py    # Giriş / kayıt ekranı
│       ├── islem_ekrani.py    # İşlem formu ve listesi
│       ├── butce_ekrani.py    # Bütçe ekranı
│       ├── rapor_ekrani.py    # Rapor ve grafik ekranı
│       ├── filtre_ekrani.py   # Filtreleme ve dışa aktarma ekranı
│       └── kategori_ekrani.py # Kategori yönetimi ekranı
└── tests/                     # pytest testleri
```

`fintrack.db` ve `logs/` klasörü uygulama çalışınca oluşur, GitHub'a yüklenmez.

## Veritabanı

| Tablo | Sütunlar |
|---|---|
| kullanicilar | id, kullanici_adi (benzersiz), sifre_hash, tuz |
| kategoriler | id, ad, tur (gelir / gider) |
| islemler | id, kullanici_id, tur, tutar (> 0), kategori_id, tarih (YYYY-MM-DD), aciklama |
| butceler | id, kullanici_id, kategori_id, aylik_limit (> 0) |

## Güvenlik ve Hata Yönetimi

- Şifreler 200.000 tekrarlı PBKDF2-SHA256 ile ve her kullanıcıya özel rastgele tuzla saklanır.
- Şifre ve hash hiçbir zaman log dosyasına yazılmaz.
- Tutar sıfır ya da negatifse, tarih bozuksa, kategori yoksa işlem kaydedilmez ve kullanıcıya hata mesajı gösterilir.
- SQL sorgularında parametre (`?`) kullanılır, kullanıcı girdisi sorgu metnine eklenmez.
- Veritabanı hatalarında işlem geri alınır (rollback), uygulama çökmez.
- Raporlar ve bütçe hesapları döngü yerine pandas ile tüm sütun üzerinde (vektörize) yapılır.

## Ekip

- Ayşe Ak
- Ezgi Hanife Erzurum

## İlerleme

- [x] Proje iskeleti ve klasör yapısı
- [x] Logger ve veritabanı katmanı
- [x] Kayıt ve giriş sistemi
- [x] Giriş ekranı ve ana pencere
- [x] Gelir/gider ekleme, silme ve listeleme
- [x] Kategori yönetimi
- [x] Bütçe limiti ve uyarılar
- [x] Raporlar ve grafikler
- [x] Filtreleme
- [x] Excel ve PDF dışa aktarma
- [x] Testler (pytest)

## Ders Bilgisi

Bu proje Python dersi dönem projesi olarak hazırlanmaktadır.