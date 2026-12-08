// Analisis struktur dan statistik graph (PRD bagian 10).
// Catatan: connected components penuh memerlukan plugin GDS. Alternatif
// tanpa GDS disediakan pada bagian terakhir.

// 1. Total node dan relasi
MATCH (n)
WITH count(n) AS nodes
MATCH ()-[r]->()
RETURN nodes, count(r) AS relationships;

// 2. Jumlah setiap label node
MATCH (n) RETURN labels(n)[0] AS label, count(n) AS jumlah ORDER BY jumlah DESC;

// 3. Jumlah setiap jenis relasi
MATCH ()-[r]->() RETURN type(r) AS jenis_relasi, count(r) AS jumlah ORDER BY jumlah DESC;

// 4. Degree distribution
MATCH (n)
OPTIONAL MATCH (n)-[r]-()
WITH n, count(r) AS degree
RETURN degree, count(n) AS jumlah_node ORDER BY degree;

// 5. Node dengan relasi terbanyak
MATCH (n)
OPTIONAL MATCH (n)-[r]-()
WITH n, count(r) AS degree
RETURN n.id_node, n.nama, labels(n)[0] AS label, degree
ORDER BY degree DESC LIMIT 25;

// 6. Komponen graph (membutuhkan Neo4j Graph Data Science)
//    Pasang plugin GDS lalu jalankan:
//    CALL gds.graph.project('healthGraph', '*', '*');
//    CALL gds.wcc.stream('healthGraph') YIELD nodeId, componentId
//    RETURN gds.util.asNode(nodeId).nama AS nama, componentId
//    ORDER BY componentId LIMIT 50;
// Alternatif tanpa GDS: komponen yang tersambung ke node derajat tertinggi
MATCH (n)
OPTIONAL MATCH (n)-[r]-()
WITH n, count(r) AS degree
WHERE degree = 0
RETURN count(n) AS node_terisolasi;

// 7. Node terisolasi (detail)
MATCH (n)
WHERE NOT (n)--()
RETURN n.id_node, n.nama, labels(n)[0] AS label LIMIT 100;

// 8-12. Contoh jalur multi-hop
MATCH p=(d:Penyakit)-[:MEMILIKI_GEJALA]->(:Gejala)-[:GEJALA_PADA_ORGAN]->(:Organ)-[:ORGAN_DALAM_SISTEM]->(s:SistemTubuh)
RETURN d.nama AS penyakit, s.nama AS sistem, length(p) AS panjang LIMIT 25;

// 13. Penyakit dengan variasi gejala terbanyak
MATCH (d:Penyakit)-[:MEMILIKI_GEJALA]->(g:Gejala)
RETURN d.nama AS penyakit, count(DISTINCT g) AS jumlah_gejala
ORDER BY jumlah_gejala DESC LIMIT 20;

// 14. Penyakit dengan faktor risiko terbanyak
MATCH (d:Penyakit)-[:DIPICU_OLEH]->(f:FaktorRisiko)
RETURN d.nama AS penyakit, count(DISTINCT f) AS jumlah_faktor
ORDER BY jumlah_faktor DESC LIMIT 20;

// 15. Penyakit yang memiliki hubungan dengan komplikasi
MATCH (d:Penyakit)-[:MENYEBABKAN_KOMPLIKASI]->(k:Komplikasi)
RETURN d.nama AS penyakit, collect(DISTINCT k.nama) AS komplikasi
ORDER BY size(komplikasi) DESC LIMIT 20;

// 16. Hubungan penyakit, pengobatan, dan obat
MATCH (d:Penyakit)-[:DIOBATI_DENGAN|PENYAKIT_MENGGUNAKAN_OBAT]->(t)
RETURN d.nama AS penyakit, labels(t)[0] AS jenis, t.nama AS penanganan
ORDER BY penyakit LIMIT 100;

// 17. Rantai obat hingga zat aktif
MATCH p=(d:Penyakit)-[:PENYAKIT_MENGGUNAKAN_OBAT]->(:Obat)-[:OBAT_MENGANDUNG_ZAT_AKTIF]->(:ZatAktif)
RETURN d.nama AS penyakit, [node IN nodes(p) | node.nama] AS jalur LIMIT 25;
