-- ======================================================================
-- SIEJA - Reset database (KHUSUS DEVELOPMENT)
-- Menghapus view dan semua tabel agar schema + seed bisa diimpor ulang.
-- ======================================================================
USE `sieja`;
SET FOREIGN_KEY_CHECKS = 0;
DROP VIEW IF EXISTS v_nilai_siswa;
DROP VIEW IF EXISTS v_jadwal_kelas;
DROP TABLE IF EXISTS nilai_siswa;
DROP TABLE IF EXISTS jadwal;
DROP TABLE IF EXISTS ampu_mapel;
DROP TABLE IF EXISTS hari;
DROP TABLE IF EXISTS siswa;
DROP TABLE IF EXISTS kelas;
DROP TABLE IF EXISTS mapel;
DROP TABLE IF EXISTS guru;
SET FOREIGN_KEY_CHECKS = 1;
