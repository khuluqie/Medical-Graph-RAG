// PERINGATAN: file ini TIDAK dijalankan otomatis oleh pipeline.
// Jalankan manual hanya jika ingin menghapus seluruh isi database.
MATCH (n)
DETACH DELETE n;
