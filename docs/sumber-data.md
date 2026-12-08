# Dokumentasi Sumber Data

## 1. Sumber yang Digunakan

| Sumber | Peran | Akses |
|---|---|---|
| **Wikidata** | Label/deskripsi Bahasa Indonesia, pernyataan medis (P780 gejala, P828/P1478 penyebab, P5642 faktor risiko, P923 pemeriksaan, P924/P2176 pengobatan/obat, P1542 komplikasi, P11738 pencegahan, P279 subkelas, P3781 zat aktif, P927 lokasi anatomi), serta referensi pernyataan | https://www.wikidata.org/ (API `wbsearchentities`, `wbgetentities`) |
| **MedlinePlus — National Library of Medicine, NIH** | 150–250 artikel kesehatan; bagian "symptoms", "causes", "who is more likely", "complications", "diagnosis", "treatments", "prevention" sebagai fakta tambahan | https://medlineplus.gov/ |
| **RxNorm — National Library of Medicine, NIH** | Nama dagang obat (BN) dan bahan aktif (IN/PIN), hubungan obat–zat aktif | https://rxnav.nlm.nih.gov/ |
| **Google Translate (endpoint publik)** | Terjemahan label/deskripsi bila Wikidata belum memiliki Bahasa Indonesia | https://translate.google.com/ |

Prioritas sumber sesuai PRD bagian 6: Kemenkes, WHO, CDC, NIH, MedlinePlus, PubMed. Dataset ini memakai **NIH/MedlinePlus dan RxNorm** sebagai sumber medis utama karena keduanya menyediakan akses dokumenter yang stabil. Wikidata dipakai sebagai agregator pernyataan; referensi asli (URL, PubMed ID, atau *stated in*) tetap disimpan pada kolom `sumber_referensi` relasi. Kemenkes/WHO/CDC tidak dipakai sebagai sumber langsung karena tidak tersedia endpoint ekspor massal yang stabil untuk seluruh entitas yang dibutuhkan tanpa kredensial.

## 2. Metadata Sumber per Node

```
judul_sumber, url_sumber, nama_penerbit, tanggal_publikasi,
tanggal_akses, jenis_sumber, tingkat_verifikasi
```

- `tanggal_akses` dicatat dari tanggal eksekusi pipeline (`src/config.py`).
- `tanggal_publikasi` dikosongkan bila sumber tidak menyediakannya.
- `jenis_sumber`: `wikidata`, `medlineplus`, `rxnorm`, `klasifikasi`, atau `turunan`.

## 3. Metadata Sumber per Relasi

```
id_relasi, id_sumber, jenis_relasi, id_target,
sumber_referensi, tingkat_verifikasi, catatan
```

Urutan prioritas `sumber_referensi` untuk pernyataan Wikidata:

1. `P854` — reference URL.
2. `P698` — PubMed ID → `https://pubmed.ncbi.nlm.nih.gov/<id>/`.
3. `P248` — *stated in* → URL entitas Wikidata sumber.
4. Jika tanpa referensi: URL entitas Wikidata + status `perlu_verifikasi`.

Untuk fakta MedlinePlus, `sumber_referensi` adalah URL artikel. Untuk RxNorm, URL endpoint properties RxCUI.

## 4. Klasifikasi Verifikasi

| Status | Kriteria |
|---|---|
| `terverifikasi` | Memiliki referensi nyata (URL/PubMed/stated-in) atau berasal dari MedlinePlus/RxNorm. |
| `perlu_verifikasi` | Pernyataan Wikidata tanpa referensi tambahan, atau inferensi anatomi dari kecocokan istilah. |

Data sintetis **tidak digunakan**. Pertanyaan evaluasi bersifat turunan graph (bukan fakta medis baru) dan diberi `jenis_sumber = turunan`.

## 5. Terjemahan

Wikidata sering memiliki label/deskripsi `id`. Jika tidak tersedia, pipeline menerjemahkan dari `en` ke `id` memakai endpoint publik Google Translate dan menyimpan hasilnya di `data/raw/translations` agar dapat diaudit. Terjemahan tidak mengubah referensi fakta; referensi tetap mengarah ke pernyataan sumber asli.

## 6. Batasan dan Transparansi

- Tidak semua penyakit memiliki gejala, penyebab, atau pernyataan P927 di Wikidata. Kekurangan ditutup dengan bagian artikel MedlinePlus bila tersedia, bukan dengan fakta rekaan.
- Beberapa entity Wikidata hanya memiliki deskripsi umum; deskripsi Indonesianya diterjemahkan apa adanya.
- Hubungan gejala–penyakit adalah asosiasi menurut sumber, **bukan** aturan diagnostik ("gejala X berarti penyakit Y").
- Jika target kuantitatif belum tercapai, laporan `reports/validation.md` menyebutnya sebagai peringatan/kekurangan.
