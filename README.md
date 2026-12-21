# FinTrack - Kişisel Finans Yönetim ve Analiz Sistemi

Python dersi için 2 kişilik grup olarak geliştirdiğimiz bir kişisel finans takip uygulaması. Kullanıcılar gelirlerini ve giderlerini kaydedip kategorilere ayırabiliyor, bütçe limiti belirleyebiliyor ve harcamalarını grafiklerle takip edebiliyor.

## Özellikler

- Kullanıcı kayıt ve giriş sistemi (şifreler tuzlanıp hash'lenerek saklanır, düz metin tutulmaz)
- Gelir ve gider ekleme, silme, güncelleme
- Harcamaları kategorilere ayırma
- Aylık ve yıllık harcama raporları
- Gelir-gider grafikleri
- Bütçe limiti belirleme ve limit aşılınca uyarı verme
- En çok harcama yapılan kategoriyi belirleme
- Geçmiş işlemleri filtreleme
- Raporları Excel veya PDF olarak dışa aktarma

## Kullanılan Teknolojiler

| Teknoloji | Ne için kullanıyoruz |
|---|---|
| Python 3.12 | Ana dil |
| CustomTkinter | Arayüz |
| SQLite3 | Veritabanı (Python ile birlikte gelir, ayrı kurulum gerekmez) |
| pandas | Veri gruplama ve filtreleme |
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

İlk açılışta veritabanı (`fintrack.db`) kendiliğinden oluşur. Giriş ekranında önce **Kayıt Ol** sekmesinden bir kullanıcı oluşturmak gerekir.

## Testler

```bash
pytest
```

Testler geçici bir veritabanı kullanır, gerçek `fintrack.db` dosyasına dokunmaz.

## Proje Yapısı

```
fintrack-kisisel-finans/
├── main.py                  # Uygulamayı başlatan tek giriş noktası
├── requirements.txt
├── README.md
├── data/                    # Örnek veri dosyaları
├── src/
│   ├── core/                # İş mantığı
│   │   ├── auth.py          # Kayıt ve giriş
│   │   └── islemler.py      # Gelir/gider ekleme, silme, güncelleme, listeleme
│   ├── data/
│   │   └── database.py      # SQLite bağlantısı ve tablolar
│   ├── utils/
│   │   └── logger.py        # Hata ve bilgi kayıtları (logs/fintrack.log)
│   └── ui/
│       ├── ana_pencere.py   # Ana pencere
│       └── giris_ekrani.py  # Giriş / kayıt ekranı
└── tests/                   # pytest testleri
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

## Ekip

- Ayşe Ak
- Ezgi Hanife Erzurum

## İlerleme

- [x] Proje iskeleti ve klasör yapısı
- [x] Logger ve veritabanı katmanı
- [x] Kayıt ve giriş sistemi
- [x] Giriş ekranı ve ana pencere iskeleti
- [x] Gelir/gider ekleme, silme, güncelleme, listeleme (arayüzsüz kısmı)
- [ ] İşlem ekranı
- [ ] Kategori yönetimi
- [ ] Bütçe limiti sistemi
- [ ] Raporlar ve grafikler
- [ ] Filtreleme
- [ ] Excel ve PDF dışa aktarma
- [ ] Son düzenlemeler

## Ders Bilgisi

Bu proje Python dersi dönem projesi olarak hazırlanmaktadır.
