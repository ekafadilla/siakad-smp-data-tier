-- ======================================================================
-- SIEJA - Skema modul Penilaian (nilai_siswa)
-- Urutan import: 00 -> 01 -> 02 -> 03 -> 04 (mengikuti ketergantungan foreign key).
-- ======================================================================
USE `sieja`;
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS nilai_siswa (
  id_nilai     INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_siswa     INT UNSIGNED NOT NULL,
  id_mapel     INT UNSIGNED NOT NULL,
  nilai_tugas  DECIMAL(5,2) NULL,
  nilai_uts    DECIMAL(5,2) NULL,
  nilai_uas    DECIMAL(5,2) NULL,
  PRIMARY KEY (id_nilai),
  UNIQUE KEY uq_nilai_siswa_mapel (id_siswa, id_mapel),
  KEY idx_nilai_mapel (id_mapel),
  CONSTRAINT chk_nilai_tugas CHECK (nilai_tugas IS NULL OR nilai_tugas BETWEEN 0 AND 100),
  CONSTRAINT chk_nilai_uts   CHECK (nilai_uts   IS NULL OR nilai_uts   BETWEEN 0 AND 100),
  CONSTRAINT chk_nilai_uas   CHECK (nilai_uas   IS NULL OR nilai_uas   BETWEEN 0 AND 100),
  CONSTRAINT fk_nilai_siswa FOREIGN KEY (id_siswa) REFERENCES siswa (id_siswa)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_nilai_mapel FOREIGN KEY (id_mapel) REFERENCES mapel (id_mapel)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
