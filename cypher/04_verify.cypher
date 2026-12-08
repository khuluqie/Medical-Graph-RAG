// Query verifikasi setelah proses import.

// Total node
MATCH (n) RETURN count(n) AS total_node;

// Total relasi
MATCH ()-[r]->() RETURN count(r) AS total_relasi;

// Jumlah node per label
MATCH (n) RETURN labels(n)[0] AS label, count(n) AS jumlah ORDER BY jumlah DESC;

// Node tanpa sumber
MATCH (n) WHERE n.url_sumber IS NULL OR n.url_sumber = '' RETURN labels(n)[0] AS label, count(n) AS jumlah;

// Relasi tanpa sumber
MATCH ()-[r]->() WHERE r.sumber_referensi IS NULL OR r.sumber_referensi = '' RETURN count(r) AS jumlah;

// Dokumen tanpa potongan
MATCH (d:DokumenMedis) WHERE NOT (d)-[:MEMILIKI_POTONGAN]->() RETURN count(d) AS jumlah;

// Potongan tanpa induk
MATCH (p:PotonganDokumen) WHERE NOT ()-[:MEMILIKI_POTONGAN]->(p) RETURN count(p) AS jumlah;

// ID relasi duplikat
MATCH ()-[r]->() WITH r.id_relasi AS id, count(*) AS n RETURN id, n ORDER BY n DESC LIMIT 10;

// Contoh jalur multi-hop
MATCH p=(d:Penyakit)-[:MEMILIKI_GEJALA]->(:Gejala)-[:GEJALA_PADA_ORGAN]->(:Organ)-[:ORGAN_DALAM_SISTEM]->(:SistemTubuh) RETURN p LIMIT 5;
