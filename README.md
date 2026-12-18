# Kaçış

Tarayıcıda oynanan bir dodge oyunu. Arenanın kenarına gelen düşmanlar yeteneklerini atar, sen sağ tıkla yürüyüp kaçarsın. Ortak skor tablosunda herkesin en uzun süresi görünür; amaç onları geçmek.

## Nasıl oynanır

- **Sağ tık:** tıkladığın yere yürü, basılı tutarsan fareyi takip et. Telefonda dokun.
- **D:** kahramanının yeteneği. **F:** 1 saniyelik kalkan (25 sn bekleme).
- **Esc:** duraklat. **M:** ses aç/kapat.

| Kahraman | Can | Yetenek (D) |
|---|---|---|
| Kıvılcım | 3 | Kısa ışınlanma, 8 sn |
| Rüzgâr | 2 | Uzun atılma, 10 sn |
| Taş | 4 | 2 sn ağır kalkan, 22 sn |
| Gölge | 3 | 1,5 sn görünmezlik, 16 sn |

Düşmanlar: **Okçu** (ok, 10. sn'den sonra yelpaze), **Büyücü** (20. sn alan patlaması, 60. sn daralan halka), **Zincirci** (30. sn kanca), **Avcı** (45. sn bumerang). Her 15 saniyede seviye atlarsın.

## Çalıştırma

```bash
python3 server.py
```

`http://localhost:8000` adresinde açılır. Ek paket gerekmez.

## Render'da yayın

`render.yaml` ücretsiz bir Python web servisi tanımlar. Ücretsiz planda sunucu 15 dakika istek almazsa uyur; `.github/workflows/uyanik-tut.yml` her 10 dakikada `/health` adresine istek atarak uyanık tutar. Site adresi `https://kacis.onrender.com` değilse repo ayarlarında `KACIS_URL` değişkenini gerçek adrese ayarla.

### Skorların kalıcı olması

Ücretsiz planda sunucunun diski kalıcı değildir: her yeni sürümde ya da yeniden başlatmada `scores.json` silinir. Skorların kalıcı olması için bir GitHub Gist'e yazılabilir:

1. GitHub'da `scores.json` adlı bir dosya içeren gizli bir gist oluştur (içeriği `{}`).
2. Yalnızca **gist** yetkisi olan bir token oluştur (Settings > Developer settings > Personal access tokens).
3. Render'da servisin Environment bölümüne `GIST_ID` (gist adresindeki uzun kimlik) ve `GITHUB_TOKEN` ekle.
