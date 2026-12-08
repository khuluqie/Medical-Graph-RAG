// Contoh query Graph RAG: gabungkan konteks dokumen dan penelusuran graph.
// 1. Ambil potongan dokumen relevan beserta entitas yang disebut
MATCH (d:DokumenMedis)-[:MEMILIKI_POTONGAN]->(p:PotonganDokumen)
WHERE d.nama CONTAINS 'diabetes'
WITH p
MATCH (p)-[:POTONGAN_MENYEBUTKAN_ENTITAS]->(e)
RETURN p.isi AS konteks, collect(DISTINCT e.nama) AS entitas LIMIT 10;

// 2. Jawab pertanyaan multi-hop: gejala → organ → sistem tubuh
MATCH (d:Penyakit {nama: 'diabetes mellitus'})
OPTIONAL MATCH path=(d)-[:MEMILIKI_GEJALA]->(g:Gejala)-[:GEJALA_PADA_ORGAN]->(o:Organ)-[:ORGAN_DALAM_SISTEM]->(s:SistemTubuh)
RETURN d.nama AS penyakit, collect(DISTINCT [g.nama, o.nama, s.nama]) AS jalur;

// 3. Konteks dokumen untuk pertanyaan evaluasi tertentu
MATCH (q:Pertanyaan {id_node: 'PERTANYAAN_001'})-[:PERTANYAAN_MENGGUNAKAN_DOKUMEN]->(d:DokumenMedis)-[:MEMILIKI_POTONGAN]->(p:PotonganDokumen)
RETURN q.teks_pertanyaan, d.judul, collect(p.isi)[0..3] AS potongan;

// 4. Telusuri penyebab hingga mikroorganisme
MATCH (d:Penyakit)-[:DIOLEH_MIKROORGANISME]->(m:Mikroorganisme)
RETURN d.nama AS penyakit, m.nama AS mikroorganisme
ORDER BY penyakit LIMIT 25;

// 5. Agregasi faktor risiko dan komplikasi per kategori penyakit
MATCH (d:Penyakit)
OPTIONAL MATCH (d)-[:DIPICU_OLEH]->(f:FaktorRisiko)
OPTIONAL MATCH (d)-[:MENYEBABKAN_KOMPLIKASI]->(k:Komplikasi)
RETURN d.kategori AS kategori, count(DISTINCT d) AS penyakit,
       count(DISTINCT f) AS faktor_risiko, count(DISTINCT k) AS komplikasi
ORDER BY penyakit DESC;
