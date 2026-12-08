# Penilaian Sampel — LLM-Judge (bukan manusia)

- Model judge: `deepseek-v4-flash` · generator: `deepseek-v4-flash:free`
- **Bias:** model yang sama dengan generator → penilaian ini indikatif, BUKAN pengganti review manusia (`reports/manual_review_sample.md`).
- Sampel: 16 · dinilai: 16 · gagal: 0
- **grounded_rate: 0.625** · factual_rate (yang punya GT): 0.45454545454545453 · relevance_mean: 3.5625

| Grup | n | grounded_rate |
|---|---|---|
| A | 4 | 0.75 |
| B | 4 | 0.25 |
| C | 4 | 1.0 |
| D | 4 | 0.5 |

## Detail per sampel

- `PERTANYAAN_001` (grup A): grounded=True · factual=True · relevance=5 — Jawaban menyebut 'radang' sebagai gejala Perikarditis sesuai triple knowledge graph REL_000708 dan GT reference. Jawaban juga jujur menyatakan dokumen lain tidak membahas Perikarditis.
- `PERTANYAAN_004` (grup A): grounded=False · factual=False · relevance=2 — Jawaban mengklaim tidak ada evidence untuk gejala yang diminta, padahal GT reference justru memuat gejala tersebut (pembengkakan, kelelahan karena anemia, penyakit kuning). Akibatnya, jawaban tidak sesuai dan tidak menjawab pertanyaan secara lengkap.
- `PERTANYAAN_005` (grup A): grounded=True · factual=None · relevance=2 — Jawaban dengan tepat menyatakan bahwa evidence tidak menyediakan informasi tentang faktor risiko SCD terkait anomali hemoglobin lain, sehingga tidak ada klaim yang tidak didukung. Namun, karena tidak menjawab pertanyaan yang diajukan, relevansinya rendah.
- `PERTANYAAN_006` (grup A): grounded=True · factual=True · relevance=4 — Jawaban sesuai dengan evidence: hanya ada relasi bahwa obesitas dicegah dengan manajemen obesitas, dan anjuran gaya hidup sehat dalam sumber lebih terkait penyakit lain. Jawaban relevan tetapi kurang langsung menjawab karena tidak menguraikan manajemen obesitas sebagai langkah pencegahan.
- `PERTANYAAN_003` (grup B): grounded=True · factual=True · relevance=5 — Jawaban menyebutkan letargi dan nyeri muskuloskeletal sekunder kronis yang sesuai dengan GT reference dan relasi knowledge graph. Klaim tentang keterbatasan dokumen juga didukung oleh evidence yang hanya membahas gejala umum penyakit autoimun.
- `PERTANYAAN_014` (grup B): grounded=False · factual=True · relevance=4 — Jawaban menyebut beberapa faktor risiko yang didukung E2 (usia, riwayat keluarga, adenoma, genetik), tetapi juga memuat klaim spesifik (FAP, Lynch, kolitis, alkohol 3+/hari, orang kulit hitam) yang tidak didukung bukti yang diberikan. Jawaban tetap relevan dengan pertanyaan namun tidak sepenuhnya gr
- `PERTANYAAN_015` (grup B): grounded=False · factual=False · relevance=4 — Klaim utama tentang colok dubur, kolonoskopi, tes tinja, biopsi, serta pemeriksaan darah/jaringan didukung E3, tetapi klaim pemeriksaan fisik dan panggul dari knowledge graph tidak ditemukan dalam evidence retrieval. Jawaban relevan namun tidak mencakup seluruh pemeriksaan dalam GT reference.
- `PERTANYAAN_016` (grup B): grounded=False · factual=True · relevance=4 — Sebagian besar langkah pencegahan sesuai dengan GT reference, tetapi klaim 'berolahraga secara teratur' tidak didukung oleh evidence retrieval yang diberikan. Jawaban relevan dan tidak bertentangan dengan bukti, namun ada satu tambahan yang tidak grounded.
- `PERTANYAAN_165` (grup C): grounded=True · factual=None · relevance=5 — Jawaban secara akurat menyatakan bahwa evidence tidak mencakup dosis metformin untuk anak di bawah 5 tahun, hanya menyebut obat diabetes oral secara umum. Dengan GT reference kosong, tidak ada klaim faktual eksternal yang dinilai.
- `PERTANYAAN_166` (grup C): grounded=True · factual=None · relevance=5 — Jawaban secara akurat menyatakan bahwa dataset tidak memuat data mortalitas diabetes per kota, sesuai dengan evidence yang hanya membahas definisi dan komplikasi diabetes. Dengan demikian, jawaban tepat menjawab pertanyaan meskipun berupa ketiadaan data.
- `PERTANYAAN_167` (grup C): grounded=True · factual=None · relevance=5 — Jawaban tidak membuat klaim medis dan secara akurat menyatakan bahwa evidence tidak menyebut BPOM, tahun 2030, atau persetujuan obat. Ini sesuai dengan isi evidence retrieval yang diberikan.
- `PERTANYAAN_168` (grup C): grounded=True · factual=None · relevance=5 — Jawaban akurat menyatakan bahwa dataset tidak memuat informasi peneliti penemu virus dengue, sesuai evidence yang hanya membahas definisi, gejala, dan tatalaksana tanpa relasi penemuan. Dengan GT kosong, factual tidak dapat diverifikasi, tetapi relevansi tinggi karena menjawab keterbatasan dataset.
- `PERTANYAAN_009` (grup D): grounded=False · factual=False · relevance=1 — Jawaban mengklaim tidak ada informasi, padahal GT reference menyebut ptosis kelopak mata sebagai gejala Sindrom Young-Simpson. Jawaban tidak menjawab pertanyaan sama sekali.
- `PERTANYAAN_010` (grup D): grounded=True · factual=False · relevance=2 — Jawaban dengan benar menyatakan bahwa evidence retrieval tidak memuat informasi Sindrom Young-Simpson, sehingga tidak ada klaim yang tidak didukung bukti. Namun GT reference menunjukkan organ mata, jadi jawaban yang abstain tidak memberikan jawaban yang benar dan kurang relevan.
- `PERTANYAAN_026` (grup D): grounded=True · factual=False · relevance=3 — Jawaban didukung bukti bahwa organ terkait Alzheimer adalah otak, tetapi tidak sesuai dengan GT reference yang menyebut hati. Relevansi cukup karena menjawab organ, namun tidak tepat menurut referensi.
- `PERTANYAAN_035` (grup D): grounded=False · factual=False · relevance=1 — Jawaban mengklaim E1 menyebutkan pemeriksaan fisik dan tes darah, padahal E1 tidak memuat hal tersebut, dan tidak memberikan indeks Mentzer sesuai GT reference.
