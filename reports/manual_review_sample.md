# Sampel Review Manual — Kualitas Jawaban LLM

Sumber: `reports/evaluation_llm_full/` (180 jawaban, model `deepseek-v4-flash:free`) + `answer_metrics.json` (metrik retro).

**Isi kolom manual di bawah.** Metrik otomatis hanya proxy (`reference_overlap` = kesamaan kata, bukan kebenaran fakta).

| Kolom | Arti |
|---|---|
| Grounded (Y/N) | Klaim utama jawaban ditopang evidence yang ditampilkan |
| Factual (Y/N) | Tidak bertentangan dengan GT reference |
| Relevance 1–5 | 5 = tepat menjawab pertanyaan |
| Notes | Kutipan bermasalah / dugaan karangan / dll. |

## Grup A — GT dapat dijawab, model menandai INSUFFICIENT (cek over-refusal)

### PERTANYAAN_001 — Apa saja gejala Perikarditis?

- GT: `dapat_dijawab` · retrieval `hybrid` · insufficient=True · origin=llm · model=(tidak tercatat — run lama)
- Rujukan tervalidasi: `-` · fabricated: `-` · overlap=0.04166666666666667

**Jawaban model:**

> Berdasarkan knowledge graph yang tersedia, satu-satunya gejala Perikarditis yang tercatat adalah 'radang' (REL_000708). Dokumen yang disertakan (E1–E5) membahas penyakit jantung diabetik, penyakit arteri koroner, penyakit arteri perifer, dan aterosklerosis, bukan Perikarditis. Dengan demikian, dataset tidak menyediakan informasi yang memadai mengenai gejala Perikarditis secara lengkap.

**GT reference (dataset):**

> radang

| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |
|---|---|---|---|
|  |  |  |  |

### PERTANYAAN_004 — Apa saja gejala penyakit sel sabit yang berhubungan dengan anomali hemoglobin lainnya?

- GT: `dapat_dijawab` · retrieval `hybrid` · insufficient=True · origin=llm · model=(tidak tercatat — run lama)
- Rujukan tervalidasi: `E1, E2` · fabricated: `-` · overlap=0.1188118811881188

**Jawaban model:**

> Berdasarkan evidence yang tersedia, penyakit sel sabit (sickle cell disease) disebutkan memiliki gejala seperti anemia (akibat sel sabit yang pecah sehingga tubuh kekurangan sel darah merah), kelelahan, serta serangan nyeri hebat yang disebut krisis nyeri (pain crises) karena penyumbatan aliran darah oleh sel sabit (E1, E2). Namun, tidak ada evidence dalam dataset yang menjelaskan gejala penyakit sel sabit yang berhubungan dengan anomali hemoglobin lainnya. Oleh karena itu, dataset tidak menyediakan informasi yang memadai untuk menjawab bagian tersebut.

**GT reference (dataset):**

> Pembengkakan yang menyakitkan pada tangan dan kaki; Kelelahan atau kerewelan karena anemia; warna kekuningan pada kulit, penyakit kuning, atau ikterus pada bagian putih mata

| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |
|---|---|---|---|
|  |  |  |  |

### PERTANYAAN_005 — Apa saja faktor risiko penyakit sel sabit yang berhubungan dengan anomali hemoglobin lainnya?

- GT: `dapat_dijawab` · retrieval `hybrid` · insufficient=True · origin=llm · model=(tidak tercatat — run lama)
- Rujukan tervalidasi: `E1` · fabricated: `-` · overlap=0.07407407407407408

**Jawaban model:**

> Berdasarkan evidence yang tersedia, tidak ditemukan informasi mengenai faktor risiko penyakit sel sabit yang berhubungan dengan anomali hemoglobin lainnya. Evidence E1 hanya menjelaskan bahwa penyakit sel sabit disebabkan oleh varian gen yang diturunkan dari kedua orang tua, dan tidak membahas hubungan dengan anomali hemoglobin lain. Dataset tidak menyediakan informasi yang memadai untuk menjawab pertanyaan ini.

**GT reference (dataset):**

> Sekitar 1 dari 13 bayi berkulit hitam atau Afrika Amerika dilahirkan dengan sifat; Sekitar 1 dari setiap 365 bayi berkulit hitam atau Afrika Amerika dilahirkan dengan

| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |
|---|---|---|---|
|  |  |  |  |

### PERTANYAAN_006 — Bagaimana cara mencegah Obesitas?

- GT: `dapat_dijawab` · retrieval `hybrid` · insufficient=True · origin=llm · model=(tidak tercatat — run lama)
- Rujukan tervalidasi: `E2, E4` · fabricated: `-` · overlap=0.03809523809523809

**Jawaban model:**

> Berdasarkan data yang tersedia, tidak ditemukan penjelasan rinci yang secara spesifik membahas cara mencegah obesitas. Grafik pengetahuan hanya menunjukkan relasi bahwa obesitas dicegah dengan manajemen obesitas (REL_001019). Beberapa sumber menyebutkan gaya hidup sehat seperti menjaga berat badan sehat, makan makanan bergizi (buah, sayur, gandum utuh, dan protein tanpa lemak), membatasi lemak jenuh/trans, natrium, dan gula tambahan, rutin beraktivitas fisik, mengelola stres, serta tidak merokok, tetapi anjuran tersebut lebih ditujukan untuk mencegah diabetes tipe 2, sindrom metabolik, dan penyakit jantung, bukan secara langsung sebagai panduan pencegahan obesitas. Oleh karena itu, dataset tidak menyediakan informasi yang memadai untuk menjawab pertanyaan ini secara lengkap.

**GT reference (dataset):**

> manajemen obesitas

| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |
|---|---|---|---|
|  |  |  |  |

## Grup B — GT dapat dijawab, jawaban normal dengan rujukan (cek groundedness)

### PERTANYAAN_003 — Apa saja gejala tiroiditis autoimun?

- GT: `dapat_dijawab` · retrieval `hybrid` · insufficient=False · origin=llm · model=(tidak tercatat — run lama)
- Rujukan tervalidasi: `E2` · fabricated: `-` · overlap=0.19607843137254902

**Jawaban model:**

> Berdasarkan knowledge graph, gejala tiroiditis autoimun yang tercatat dalam dataset adalah: letargi dan nyeri muskuloskeletal sekunder kronis. Dokumen yang tersedia hanya menyebutkan gejala umum penyakit autoimun, seperti tanda inflamasi (kemerahan, bengkak, panas, nyeri) dan gejala yang dapat hilang-timbul, tetapi tidak menyebutkan gejala spesifik tiroiditis autoimun.

**GT reference (dataset):**

> nyeri muskuloskeletal sekunder kronis; Letargi

| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |
|---|---|---|---|
|  |  |  |  |

### PERTANYAAN_014 — Apa saja faktor risiko Kanker usus besar?

- GT: `dapat_dijawab` · retrieval `hybrid` · insufficient=False · origin=llm · model=(tidak tercatat — run lama)
- Rujukan tervalidasi: `E2` · fabricated: `-` · overlap=0.14400000000000002

**Jawaban model:**

> Berdasarkan bukti E2 (Kanker Kolorektal), faktor risiko Kanker usus besar antara lain: bertambahnya usia; memiliki riwayat pribadi atau keluarga dengan kanker kolorektal; memiliki riwayat adenoma (polip kolorektal yang tampak abnormal atau berukuran 1 cm atau lebih); memiliki sindrom genetik seperti familial adenomatous polyposis (FAP) atau sindrom Lynch; menderita kolitis ulseratif kronis atau penyakit Crohn selama 8 tahun atau lebih; mengonsumsi tiga atau lebih minuman beralkohol per hari; merokok; dan menjadi orang kulit hitam. Selain itu, faktor genetik yang diturunkan juga dapat meningkatkan risiko, serta gaya hidup dan lingkungan turut memengaruhi risiko.

**GT reference (dataset):**

> merokok; Obesitas; Alkohol dan kanker; umur manusia; Memiliki sistem kekebalan tubuh yang melemah karena Anda: Mengidap penyakit yang; Merokok tembakau atau menghirup asap rokok; Gunakan pil KB atau sudah melahirkan banyak anak; Mengalami obesitas

| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |
|---|---|---|---|
|  |  |  |  |

### PERTANYAAN_015 — Pemeriksaan apa yang digunakan untuk mendiagnosis Kanker usus besar?

- GT: `dapat_dijawab` · retrieval `hybrid` · insufficient=False · origin=llm · model=(tidak tercatat — run lama)
- Rujukan tervalidasi: `E3` · fabricated: `-` · overlap=0.05633802816901408

**Jawaban model:**

> Berdasarkan evidence yang tersedia, pemeriksaan untuk mendiagnosis kanker usus besar (kolorektal) mencakup pemeriksaan colok dubur (digital rectal exam), serta pemeriksaan skrining seperti kolonoskopi dan tes tinja, biopsi jika belum dilakukan, dan pemeriksaan darah atau jaringan lainnya (E3). Dari knowledge graph, kanker usus besar juga didiagnosis melalui pemeriksaan fisik (REL_002322) dan pemeriksaan panggul (REL_002212).

**GT reference (dataset):**

> Kolonoskopi; Kolonoskopi virtual; sigmoidoskopi; seri gastrointestinal bagian bawah; Tomografi terkomputasi; pencitraan resonansi magnetik; PET; tes RAS

| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |
|---|---|---|---|
|  |  |  |  |

### PERTANYAAN_016 — Bagaimana cara mencegah Kanker usus besar?

- GT: `dapat_dijawab` · retrieval `hybrid` · insufficient=False · origin=llm · model=(tidak tercatat — run lama)
- Rujukan tervalidasi: `E2` · fabricated: `-` · overlap=0.3636363636363636

**Jawaban model:**

> Berdasarkan E2 (Kanker Kolorektal), pencegahan kanker usus besar dapat dilakukan dengan menghindari faktor risiko yang dapat dikendalikan: tidak merokok, membatasi alkohol kurang dari tiga minuman per hari, menjaga berat badan, menjalani skrining kanker kolorektal secara rutin, mengangkat polip sebelum menjadi kanker, dan berolahraga secara teratur. Knowledge graph juga mencatat relasi bahwa Kanker usus besar dicegah dengan menghilangkan polip sebelum menjadi kanker (REL_002330) dan dengan skrining kanker serviks secara rutin (REL_002215); selain itu, alkohol merupakan faktor yang dapat memicu kanker usus besar (REL_000890), sehingga menghindari/membatasi alkohol juga sejalan dengan upaya pencegahan.

**GT reference (dataset):**

> vaksinasi HPV; Skrining kanker serviks secara rutin; Mendapatkan perawatan lanjutan yang tepat; Tidak merokok; Membatasi alkohol hingga di bawah tiga gelas per hari; Mengelola berat badan Anda; Melakukan pemeriksaan kanker kolorektal secara teratur; Menghilangkan polip sebelum menjadi kanker

| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |
|---|---|---|---|
|  |  |  |  |

## Grup C — GT tidak dapat dijawab — cek penolakan jujur

### PERTANYAAN_165 — Berapa dosis metformin untuk anak usia di bawah 5 tahun menurut dataset ini?

- GT: `tidak_dapat_dijawab` · retrieval `hybrid` · insufficient=True · origin=llm · model=(tidak tercatat — run lama)
- Rujukan tervalidasi: `E5` · fabricated: `-` · overlap=None

**Jawaban model:**

> Dataset yang diberikan tidak menyediakan informasi mengenai dosis metformin untuk anak di bawah 5 tahun. Evidence E5 hanya menyebutkan bahwa diabetes tipe 2 pada anak dapat dikontrol dengan obat diabetes oral atau insulin, tetapi tidak memberikan dosis spesifik, dan tidak ada evidence yang menyebut metformin. Oleh karena itu, dataset tidak cukup untuk menjawab pertanyaan ini.

**GT reference (dataset):**

> (tidak tersedia)

| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |
|---|---|---|---|
|  |  |  |  |

### PERTANYAAN_166 — Apa perbandingan angka kematian diabetes antara dua kota di Indonesia menurut dataset ini?

- GT: `tidak_dapat_dijawab` · retrieval `hybrid` · insufficient=True · origin=llm · model=(tidak tercatat — run lama)
- Rujukan tervalidasi: `-` · fabricated: `-` · overlap=None

**Jawaban model:**

> Dataset ini tidak menyediakan informasi tentang angka kematian diabetes di kota-kota di Indonesia, maupun perbandingan antar dua kota. Evidence yang ada hanya membahas definisi, tipe, penyebab, diet, dan komplikasi diabetes, serta relasi medis yang tidak memuat data mortalitas atau lokasi geografis.

**GT reference (dataset):**

> (tidak tersedia)

| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |
|---|---|---|---|
|  |  |  |  |

### PERTANYAAN_167 — Obat apa yang disetujui BPOM pada tahun 2030 untuk penyakit ini?

- GT: `tidak_dapat_dijawab` · retrieval `hybrid` · insufficient=True · origin=llm · model=(tidak tercatat — run lama)
- Rujukan tervalidasi: `E1, E2, E3, E4, E5, E6` · fabricated: `-` · overlap=None

**Jawaban model:**

> Dataset tidak menyediakan informasi yang memadai mengenai obat yang disetujui BPOM pada tahun 2030 untuk penyakit ini. Pertanyaan juga tidak merujuk penyakit spesifik. Evidence yang tersedia (E1–E6) hanya membahas pengobatan umum untuk demam, leukemia myeloid kronis, gout, kanker pada anak, dan penyakit Alzheimer, tetapi tidak menyebut BPOM, tahun 2030, atau persetujuan obat apa pun.

**GT reference (dataset):**

> (tidak tersedia)

| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |
|---|---|---|---|
|  |  |  |  |

### PERTANYAAN_168 — Siapa peneliti yang pertama kali menemukan virus dengue menurut dataset ini?

- GT: `tidak_dapat_dijawab` · retrieval `hybrid` · insufficient=True · origin=llm · model=(tidak tercatat — run lama)
- Rujukan tervalidasi: `E1, E2, E3` · fabricated: `-` · overlap=None

**Jawaban model:**

> Dataset ini tidak menyediakan informasi tentang peneliti yang pertama kali menemukan virus dengue. Evidence yang tersedia (E1–E3) hanya membahas definisi, gejala, diagnosis, pengobatan, dan pencegahan dengue, sedangkan knowledge graph tidak memuat relasi penemuan atau nama peneliti. Oleh karena itu, informasi yang diminta tidak dapat dipenuhi dari dataset ini.

**GT reference (dataset):**

> (tidak tersedia)

| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |
|---|---|---|---|
|  |  |  |  |

## Grup D — Overlap leksikal terendah (cek relevansi/jawaban meleset)

### PERTANYAAN_009 — Apa saja gejala Sindrom Young-Simpson?

- GT: `dapat_dijawab` · retrieval `hybrid` · insufficient=True · origin=llm · model=(tidak tercatat — run lama)
- Rujukan tervalidasi: `-` · fabricated: `-` · overlap=0.0

**Jawaban model:**

> Dataset yang tersedia tidak menyediakan informasi tentang Sindrom Young-Simpson. Evidence yang diberikan hanya membahas penyakit lain (Sjögren, Parkinson, Guillain-Barre, AFM) dan relasi pada knowledge graph tidak mencakup sindrom tersebut. Oleh karena itu, gejala Sindrom Young-Simpson tidak dapat dijawab berdasarkan evidence yang ada.

**GT reference (dataset):**

> Ptosis kelopak mata

| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |
|---|---|---|---|
|  |  |  |  |

### PERTANYAAN_010 — Organ apa yang terkait dengan gejala Sindrom Young-Simpson?

- GT: `dapat_dijawab` · retrieval `hybrid` · insufficient=True · origin=llm · model=(tidak tercatat — run lama)
- Rujukan tervalidasi: `-` · fabricated: `-` · overlap=0.0

**Jawaban model:**

> Dataset yang tersedia tidak memuat informasi mengenai Sindrom Young-Simpson, termasuk organ yang terkait dengan gejalanya. Tidak ada evidence yang cukup untuk menjawab pertanyaan tersebut.

**GT reference (dataset):**

> mata

| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |
|---|---|---|---|
|  |  |  |  |

### PERTANYAAN_026 — Organ apa yang terkait dengan gejala Penyakit Alzheimer?

- GT: `dapat_dijawab` · retrieval `hybrid` · insufficient=False · origin=llm · model=(tidak tercatat — run lama)
- Rujukan tervalidasi: `E1, E4` · fabricated: `-` · overlap=0.0

**Jawaban model:**

> Berdasarkan evidence, organ yang terkait dengan gejala Penyakit Alzheimer adalah otak. E1 menyatakan bahwa Alzheimer adalah gangguan otak yang serius memengaruhi kemampuan berpikir dan daya ingat, dan penyakit ini pertama-tama melibatkan bagian otak yang mengontrol pikiran, memori, serta bahasa. E4 juga menyebut bahwa dokter spesialis saraf (neurolog) menangani penyakit otak dan sistem saraf, yang mendukung keterkaitan dengan otak. Dataset tidak memberikan informasi bahwa organ lain terkait langsung dengan gejala Alzheimer.

**GT reference (dataset):**

> hati

| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |
|---|---|---|---|
|  |  |  |  |

### PERTANYAAN_035 — Pemeriksaan apa yang digunakan untuk mendiagnosis Anemia defisiensi besi?

- GT: `dapat_dijawab` · retrieval `hybrid` · insufficient=True · origin=llm · model=(tidak tercatat — run lama)
- Rujukan tervalidasi: `E1` · fabricated: `-` · overlap=0.0

**Jawaban model:**

> Berdasarkan E1, untuk anemia (termasuk yang disebabkan oleh kekurangan zat besi), pemeriksaan yang disebutkan adalah pemeriksaan fisik dan tes darah. Namun, E1 tidak menyebutkan pemeriksaan spesifik untuk mendiagnosis anemia defisiensi besi secara khusus, seperti tes kadar zat besi, feritin, atau pemeriksaan lain yang lebih spesifik. Jadi, dataset tidak menyediakan informasi yang memadai untuk diagnosis spesifik anemia defisiensi besi.

**GT reference (dataset):**

> Indeks Mentzer

| Grounded (Y/N) | Factual (Y/N) | Relevance 1–5 | Notes |
|---|---|---|---|
|  |  |  |  |
