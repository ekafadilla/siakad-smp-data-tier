import datetime
import heapq
import math
import os
import random
import sys
import time
from itertools import islice

t_awal = time.time()  # untuk menghitung lama proses

try:
    from faker import Faker
    fake = Faker('id_ID')  # lokal Indonesia agar nama lebih relevan
except ImportError:
    fake = None            # tanpa Faker: pakai daftar nama bawaan di bawah

# ======================================================================
# PARAMETER (ubah di sini)
# ======================================================================
jumlah_siswa = 900          # jumlah siswa total
jumlah_guru = 150           # jumlah guru (None = otomatis: kebutuhan minimum + 10%)
siswa_per_kelas = 30       # jumlah siswa maksimal per kelas
seed = None                # isi angka (misal 7) agar hasil bisa diulang persis; None = acak
format_keluaran = 'per_modul'   # 'per_modul' = schema/ dan seed/ per modul | 'gabungan' = satu file .sql
folder_keluaran = None          # None = otomatis: folder induk bila skrip ada di tools/, selain itu ./sieja-database
file_name = 'sieja_data.sql'    # nama file khusus format 'gabungan'
nama_db = 'sieja'
hapus_tabel_lama = True    # True: tabel lama di-DROP dulu agar file bisa di-import berulang

# ======================================================================
# DATA TETAP (HARDCODE)
# ======================================================================
# (id_mapel, nama, jumlah blok jam per minggu untuk tiap kelas, gelar guru)
mapel = [
    (1, 'Matematika', 3, 'S.Pd'),
    (2, 'IPA', 2, 'S.Si'),
    (3, 'IPS', 2, 'S.Pd'),
    (4, 'Pendidikan Agama', 1, 'S.Pd.I'),
    (5, 'PPKn', 1, 'S.Pd'),
    (6, 'Bahasa Indonesia', 3, 'S.Pd'),
    (7, 'Bahasa Inggris', 2, 'S.Pd'),
    (8, 'PJOK', 1, 'S.Pd'),
    (9, 'Seni Budaya', 1, 'S.Sn'),
    (10, 'Informatika', 1, 'S.Kom'),
    (11, 'Prakarya', 1, 'S.Pd'),
    (12, 'Bahasa Sunda', 1, 'S.Pd'),
]
hari = [(1, 'SENIN'), (2, 'SELASA'), (3, 'RABU'), (4, 'KAMIS'), (5, 'JUMAT')]

# blok pelajaran 80 menit: Senin-Kamis 4 blok, Jumat 3 blok (total 19 blok per kelas)
jam_blok = [('07:00', '08:20'), ('08:20', '09:40'), ('10:00', '11:20'), ('11:20', '12:40')]
blok_per_hari = {1: 4, 2: 4, 3: 4, 4: 4, 5: 3}
maks_blok_guru = 15        # batas beban normal guru (blok/minggu)
tingkat_romawi = ['VII', 'VIII', 'IX']
batch = 1000               # jumlah baris per perintah INSERT
commit_tiap = 50           # COMMIT setiap sekian perintah INSERT (agar transaksi tidak raksasa)
batas_nama_unik = 20000    # di atas jumlah (siswa+guru) ini nama boleh kembar (kumpulan nama terbatas)

# daftar nama cadangan (dipakai hanya jika Faker tidak terpasang)
cad_depan_p = ['Aisyah', 'Nabila', 'Putri', 'Salsabila', 'Anisa', 'Citra', 'Dewi', 'Fitri', 'Intan', 'Kirana',
               'Lestari', 'Maya', 'Nadia', 'Olivia', 'Rahma', 'Syifa', 'Tiara', 'Vina', 'Wulan', 'Zahra', 'Alya',
               'Bunga', 'Cantika', 'Dinda', 'Gita', 'Hana', 'Indah', 'Laila', 'Mawar', 'Nurul', 'Rani', 'Sekar',
               'Rina', 'Siti', 'Yanti', 'Lilis', 'Euis', 'Tuti', 'Ratna', 'Sri', 'Ayu', 'Mega']
cad_depan_l = ['Ahmad', 'Budi', 'Dimas', 'Eko', 'Fajar', 'Galih', 'Hafiz', 'Irfan', 'Joko', 'Krisna', 'Lutfi',
               'Muhammad', 'Naufal', 'Rizky', 'Satria', 'Teguh', 'Umar', 'Wahyu', 'Yoga', 'Zaki', 'Arif', 'Bagas',
               'Candra', 'Dani', 'Farhan', 'Gilang', 'Ilham', 'Raka', 'Yusuf', 'Reza', 'Alif', 'Bayu', 'Rafi',
               'Agus', 'Asep', 'Dedi', 'Anton', 'Rizal', 'Bambang', 'Hendra', 'Ujang', 'Deni', 'Iwan']
cad_belakang_p = ['Lestari', 'Anggraini', 'Rahmawati', 'Puspita', 'Wulandari', 'Safitri', 'Utami', 'Handayani',
                  'Cahyani', 'Maharani', 'Permata', 'Ramadhani', 'Kusuma', 'Novita', 'Pertiwi', 'Sari', 'Amalia',
                  'Marlina', 'Suryani', 'Hidayah']
cad_belakang_l = ['Pratama', 'Saputra', 'Wijaya', 'Santoso', 'Hidayat', 'Ramadhan', 'Kurniawan', 'Nugraha',
                  'Permana', 'Setiawan', 'Firmansyah', 'Maulana', 'Hakim', 'Gunawan', 'Prasetyo', 'Fauzi',
                  'Budiman', 'Supriadi', 'Hermawan', 'Zainuddin']

# ======================================================================
# PERSIAPAN
# ======================================================================
if seed is None:
    seed = random.SystemRandom().randint(1, 999999)
random.seed(seed)
if fake:
    Faker.seed(seed)

slot_per_kelas = sum(blok_per_hari.values())
assert sum(m[2] for m in mapel) == slot_per_kelas  # jadwal satu kelas terisi penuh

# ----- hitung jumlah kelas & ukuran tiap kelas -----
if jumlah_siswa < 1 or siswa_per_kelas < 1:
    raise SystemExit('ERROR: jumlah_siswa dan siswa_per_kelas harus bilangan positif.')
if jumlah_siswa > 99_000_000:
    raise SystemExit('ERROR: jumlah_siswa maksimal 99.000.000 (NISN 10 digit harus unik).')
jumlah_kelas = math.ceil(jumlah_siswa / siswa_per_kelas)
if jumlah_kelas < 3:
    raise SystemExit(f'ERROR: hanya {jumlah_kelas} kelas. SMP butuh minimal 3 kelas (VII, VIII, IX). '
                     f'Naikkan jumlah siswa atau kecilkan siswa per kelas.')


def nama_rombel(i):
    """0 -> A, 25 -> Z, 26 -> AA, 27 -> AB, ..."""
    hasil, i = '', i + 1
    while i > 0:
        i, r = divmod(i - 1, 26)
        hasil = chr(65 + r) + hasil
    return hasil


dasar, sisa = divmod(jumlah_kelas, 3)
kelas_per_tingkat = [dasar + (1 if t < sisa else 0) for t in range(3)]
kelas = []  # (id_kelas, nama, wali_kelas, tingkat) -> wali diisi nanti
ukuran_kelas = []
for t in range(3):
    for r in range(kelas_per_tingkat[t]):
        kelas.append([len(kelas) + 1, f'{7 + t}{nama_rombel(r)}', None, tingkat_romawi[t]])
        n = len(kelas) - 1
        ukuran_kelas.append(jumlah_siswa // jumlah_kelas + (1 if n < jumlah_siswa % jumlah_kelas else 0))

# ----- alokasi guru ke mapel (berdasarkan kebutuhan jam) -----
kebutuhan = {m[0]: jumlah_kelas * m[2] for m in mapel}
minimal = {mid: math.ceil(k / maks_blok_guru) for mid, k in kebutuhan.items()}
guru_min = max(sum(minimal.values()), jumlah_kelas)
if jumlah_guru is None:
    jumlah_guru = math.ceil(guru_min * 1.1)
if jumlah_guru < guru_min:
    raise SystemExit(f'ERROR: jumlah guru kurang. Untuk {jumlah_kelas} kelas dibutuhkan minimal {guru_min} guru '
                     f'(semua mapel harus terampu dan tiap kelas butuh wali kelas yang berbeda).')
jml_guru_mapel = dict(minimal)
for _ in range(jumlah_guru - sum(minimal.values())):
    mid = max(jml_guru_mapel, key=lambda m: (kebutuhan[m] / jml_guru_mapel[m], -m))
    jml_guru_mapel[mid] += 1
mapel_utama = []  # mapel utama guru ke-1, ke-2, ...
for m in mapel:
    mapel_utama += [m[0]] * jml_guru_mapel[m[0]]

# ======================================================================
# NAMA
# ======================================================================
nama_terpakai = set()
nama_unik = (jumlah_siswa + jumlah_guru) <= batas_nama_unik


def buat_nama(jk):
    for percobaan in range(500):
        if fake:
            depan = fake.first_name_male() if jk == 'L' else fake.first_name_female()
            belakang = fake.last_name_male() if jk == 'L' else fake.last_name_female()
        else:
            depan = random.choice(cad_depan_l if jk == 'L' else cad_depan_p)
            belakang = random.choice(cad_belakang_l if jk == 'L' else cad_belakang_p)
        nama = f'{depan} {belakang}'
        if not nama_unik:
            return nama
        if percobaan > 200:  # kombinasi 2 kata mulai habis -> pakai 3 kata
            tengah = fake.first_name_male() if (fake and jk == 'L') else \
                fake.first_name_female() if fake else random.choice(cad_depan_l if jk == 'L' else cad_depan_p)
            nama = f'{depan} {tengah} {belakang}'
        if nama not in nama_terpakai:
            nama_terpakai.add(nama)
            return nama
    raise SystemExit('ERROR: nama unik habis, kurangi jumlah data.')


# ======================================================================
# GENERATE DATA
# ======================================================================
# ----- GURU -----
gelar = {m[0]: m[3] for m in mapel}
guru = []
nip_terpakai = set()
for i, mid in enumerate(mapel_utama, 1):
    jk = random.choice('LP')
    nama = f'{buat_nama(jk)}, {gelar[mid]}'
    while True:
        lahir = datetime.date(random.randint(1970, 1998), random.randint(1, 12), random.randint(1, 28))
        tmt = datetime.date(random.randint(2000, 2022), random.choice([1, 3, 10, 12]), 1)
        nip = f"{lahir:%Y%m%d}{tmt:%Y%m}{1 if jk == 'L' else 2}{random.randint(0, 999):03d}"  # 8+6+1+3 = 18
        if nip not in nip_terpakai:
            nip_terpakai.add(nip)
            break
    guru.append((i, nama, jk, nip))

# ----- WALI KELAS (satu guru hanya satu kelas) -----
for k, g in zip(kelas, random.sample([g[0] for g in guru], jumlah_kelas)):
    k[2] = g

# ----- SISWA: dibuat saat penulisan file (generator) agar hemat memori -----
def gen_siswa():
    nisn_acak = random.sample(range(10 ** 8), jumlah_siswa)  # NISN unik, tanpa perlu set besar
    n = 0
    for (id_kelas, _, _, _), ukuran in zip(kelas, ukuran_kelas):
        jk_list = ['P'] * math.ceil(ukuran / 2) + ['L'] * (ukuran // 2)
        for nama, jk in sorted((buat_nama(jk), jk) for jk in jk_list):
            n += 1
            yield (n, nama, jk, f'00{nisn_acak[n - 1]:08d}', id_kelas)


# ----- AMPU MAPEL: tiap guru 1 mapel utama + ~20% guru mengampu mapel kedua -----
pasangan = [(g, mid) for g, mid in enumerate(mapel_utama, 1)]
for g in random.sample(range(1, jumlah_guru + 1), round(jumlah_guru * 0.2)):
    pasangan.append((g, random.choice([m[0] for m in mapel if m[0] != mapel_utama[g - 1]])))
ampu = [(i, g, mid) for i, (g, mid) in enumerate(pasangan, 1)]

# ----- tentukan guru pengajar tiap (kelas, mapel), seimbangkan beban -----
blok = {m[0]: m[2] for m in mapel}
beban = {g[0]: 0 for g in guru}
heap_mapel = {}
for id_ampu, g, mid in ampu:
    heap_mapel.setdefault(mid, []).append((0, id_ampu, g))
for h in heap_mapel.values():
    heapq.heapify(h)
tugas = {}
for mid in sorted(blok, key=lambda m: -blok[m]):
    h = heap_mapel[mid]
    for id_kelas in range(1, jumlah_kelas + 1):
        while True:  # ambil guru dengan beban terkecil (heap malas: perbarui bila beban sudah berubah)
            b, id_ampu, g = heapq.heappop(h)
            if b == beban[g]:
                break
            heapq.heappush(h, (beban[g], id_ampu, g))
        tugas[(id_kelas, mid)] = (id_ampu, g)
        beban[g] += blok[mid]
        heapq.heappush(h, (beban[g], id_ampu, g))

# ----- JADWAL (tanpa bentrok kelas maupun guru) -----
semua_slot = [(h, s) for h, _ in hari for s in range(blok_per_hari[h])]


def isi_kelas(id_kelas, sibuk):
    """Susun 19 blok untuk satu kelas dengan backtracking. Return list atau None."""
    pelajaran = []
    for mid, b in blok.items():
        id_ampu, g = tugas[(id_kelas, mid)]
        pelajaran += [(mid, id_ampu, g)] * b
    random.shuffle(pelajaran)
    pelajaran.sort(key=lambda p: -beban[p[2]])  # guru paling padat ditempatkan dulu
    bebas, hari_mapel, hasil, tambah, node = list(semua_slot), {}, [], set(), [0]

    def cari(i):
        if i == len(pelajaran):
            return True
        node[0] += 1
        if node[0] > 20000:
            return False
        mid, id_ampu, g = pelajaran[i]
        opsi = [s for s in bebas if (g, s) not in sibuk and (g, s) not in tambah
                and s[0] not in hari_mapel.get(mid, set())]  # mapel sama tidak 2x di hari yang sama
        random.shuffle(opsi)
        for s in opsi:
            bebas.remove(s); tambah.add((g, s)); hari_mapel.setdefault(mid, set()).add(s[0])
            hasil.append((id_kelas, id_ampu, s))
            if cari(i + 1):
                return True
            bebas.append(s); tambah.discard((g, s)); hari_mapel[mid].discard(s[0]); hasil.pop()
        return False

    return (hasil, tambah) if cari(0) else None


jadwal = None
for _ in range(30):  # ulangi dari awal bila buntu
    sibuk, semua, buntu = set(), [], False
    for id_kelas in range(1, jumlah_kelas + 1):
        hasil = None
        for _ in range(150):
            hasil = isi_kelas(id_kelas, sibuk)
            if hasil:
                break
        if not hasil:
            buntu = True
            break
        semua += hasil[0]
        sibuk |= hasil[1]
    if not buntu:
        semua.sort(key=lambda r: (r[2][0], r[2][1], r[0]))
        jam = lambda t: datetime.time(int(t[:2]), int(t[3:]))
        jadwal = [(i, id_ampu, h, id_kelas, jam(jam_blok[s][0]), jam(jam_blok[s][1]))
                  for i, (id_kelas, id_ampu, (h, s)) in enumerate(semua, 1)]
        break
if jadwal is None:
    raise SystemExit('ERROR: gagal menyusun jadwal tanpa bentrok. Tambah jumlah guru atau ganti seed.')

# cek ulang bentrok
guru_ampu = {a: g for a, g, _ in ampu}
slot_kelas, slot_guru = set(), set()
for _, id_ampu, h, id_kelas, mulai, _ in jadwal:
    assert (id_kelas, h, mulai) not in slot_kelas, 'bentrok kelas'
    assert (guru_ampu[id_ampu], h, mulai) not in slot_guru, 'bentrok guru'
    slot_kelas.add((id_kelas, h, mulai)); slot_guru.add((guru_ampu[id_ampu], h, mulai))

# ----- NILAI SISWA (semua siswa x semua mapel): generator, tidak disimpan di memori -----
def gen_nilai():
    n = 0
    id_mapel = [m[0] for m in mapel]
    gauss = random.gauss
    for id_siswa in range(1, jumlah_siswa + 1):
        kemampuan = gauss(80, 6)  # kemampuan dasar tiap siswa
        for mid in id_mapel:
            n += 1
            a = int(round(kemampuan + gauss(0, 6))); b = int(round(kemampuan + gauss(0, 6)))
            c = int(round(kemampuan + gauss(0, 6)))
            yield (n, id_siswa, mid, 55 if a < 55 else 100 if a > 100 else a,
                   55 if b < 55 else 100 if b > 100 else b, 55 if c < 55 else 100 if c > 100 else c)


# ======================================================================
# TULIS FILE SQL
# ======================================================================
def val(v):
    if isinstance(v, datetime.time):
        return f"'{v:%H:%M:%S}'"
    if isinstance(v, int):
        return str(v)
    return "'" + str(v).replace('\\', '\\\\').replace("'", "''") + "'"


def fmt_umum(r):
    return '(' + ', '.join(val(v) for v in r) + ')'


def fmt_angka(r):  # khusus baris yang isinya angka semua (cepat)
    return '(' + ','.join(map(str, r)) + ')'


def tulis_insert(f, tabel, kolom, baris, total, fmt=fmt_umum):
    """Tulis INSERT per 'batch' baris dari iterator. Data tidak dimuat sekaligus ke memori."""
    kepala = f"INSERT INTO {tabel} ({', '.join(kolom)}) VALUES\n"
    it, ditulis, jml_batch = iter(baris), 0, 0
    while True:
        potong = list(islice(it, batch))
        if not potong:
            break
        f.write(kepala + ',\n'.join(map(fmt, potong)) + ';\n')
        ditulis += len(potong)
        jml_batch += 1
        if jml_batch % commit_tiap == 0:
            f.write('COMMIT;\nSTART TRANSACTION;\n')
        if total >= 100000 and jml_batch % 100 == 0:
            print(f'\r  {tabel}: {ditulis:,} / {total:,}', end='', file=sys.stderr, flush=True)
    if total >= 100000:
        print(f'\r  {tabel}: {ditulis:,} / {total:,}  selesai', file=sys.stderr)
    f.write('\n')
    assert ditulis == total, f'{tabel}: {ditulis} != {total}'


# ----------------------------------------------------------------------
# DDL per tabel (satu sumber untuk file schema/ per modul maupun file gabungan)
# ----------------------------------------------------------------------
DDL = {}
DDL['guru'] = '''CREATE TABLE IF NOT EXISTS guru (
  id_guru        INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nama           VARCHAR(100) NOT NULL,
  jenis_kelamin  ENUM('L','P') NOT NULL,
  nip            VARCHAR(18)  NULL,
  PRIMARY KEY (id_guru),
  UNIQUE KEY uq_guru_nip (nip)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
'''
DDL['mapel'] = '''CREATE TABLE IF NOT EXISTS mapel (
  id_mapel  INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nama      VARCHAR(100) NOT NULL,
  PRIMARY KEY (id_mapel),
  UNIQUE KEY uq_mapel_nama (nama)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
'''
DDL['kelas'] = '''CREATE TABLE IF NOT EXISTS kelas (
  id_kelas    INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nama        VARCHAR(10)  NOT NULL,
  wali_kelas  INT UNSIGNED NULL,
  tingkat     ENUM('VII','VIII','IX') NOT NULL,
  PRIMARY KEY (id_kelas),
  UNIQUE KEY uq_kelas_nama (nama),
  UNIQUE KEY uq_kelas_wali (wali_kelas),
  CONSTRAINT fk_kelas_wali FOREIGN KEY (wali_kelas) REFERENCES guru (id_guru)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
'''
DDL['siswa'] = '''CREATE TABLE IF NOT EXISTS siswa (
  id_siswa       INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nama           VARCHAR(100) NOT NULL,
  jenis_kelamin  ENUM('L','P') NOT NULL,
  nisn           VARCHAR(10)  NOT NULL,
  id_kelas       INT UNSIGNED NOT NULL,
  PRIMARY KEY (id_siswa),
  UNIQUE KEY uq_siswa_nisn (nisn),
  KEY idx_siswa_kelas (id_kelas),
  CONSTRAINT fk_siswa_kelas FOREIGN KEY (id_kelas) REFERENCES kelas (id_kelas)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
'''
DDL['ampu_mapel'] = '''CREATE TABLE IF NOT EXISTS ampu_mapel (
  id_ampu   INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_guru   INT UNSIGNED NOT NULL,
  id_mapel  INT UNSIGNED NOT NULL,
  PRIMARY KEY (id_ampu),
  UNIQUE KEY uq_ampu_guru_mapel (id_guru, id_mapel),
  KEY idx_ampu_mapel (id_mapel),
  CONSTRAINT fk_ampu_guru  FOREIGN KEY (id_guru)  REFERENCES guru (id_guru)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_ampu_mapel FOREIGN KEY (id_mapel) REFERENCES mapel (id_mapel)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
'''
DDL['hari'] = '''CREATE TABLE IF NOT EXISTS hari (
  id_hari  INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nama     VARCHAR(10) NOT NULL,
  PRIMARY KEY (id_hari),
  UNIQUE KEY uq_hari_nama (nama)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
'''
DDL['jadwal'] = '''-- Bentrok pada rentang waktu yang tumpang tindih tidak bisa dicegah UNIQUE.
-- Validasi tumpang tindih dilakukan di JadwalService (PHP), dalam transaksi.
CREATE TABLE IF NOT EXISTS jadwal (
  id_jadwal      INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_ampu        INT UNSIGNED NOT NULL,
  id_hari        INT UNSIGNED NOT NULL,
  id_kelas       INT UNSIGNED NOT NULL,
  waktu_mulai    TIME NOT NULL,
  waktu_selesai  TIME NOT NULL,
  PRIMARY KEY (id_jadwal),
  UNIQUE KEY uq_jadwal_kelas_slot (id_kelas, id_hari, waktu_mulai),
  KEY idx_jadwal_ampu (id_ampu, id_hari, waktu_mulai),
  KEY idx_jadwal_hari (id_hari),
  CONSTRAINT chk_jadwal_waktu CHECK (waktu_mulai < waktu_selesai),
  CONSTRAINT fk_jadwal_ampu  FOREIGN KEY (id_ampu)  REFERENCES ampu_mapel (id_ampu)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_jadwal_hari  FOREIGN KEY (id_hari)  REFERENCES hari (id_hari)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_jadwal_kelas FOREIGN KEY (id_kelas) REFERENCES kelas (id_kelas)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
'''
DDL['nilai_siswa'] = '''CREATE TABLE IF NOT EXISTS nilai_siswa (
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
'''

# bobot nilai akhir (sesuaikan dengan kesepakatan sekolah)
BOBOT_TUGAS, BOBOT_UTS, BOBOT_UAS = '0.30', '0.30', '0.40'

SQL_VIEWS = f'''-- View untuk modul Laporan (Cetak Jadwal Kelas dan Cetak Nilai Siswa).
-- Nilai akhir tidak disimpan di tabel, dihitung di sini agar tidak bisa tidak sinkron.

-- Contoh pakai:
--   SELECT * FROM v_jadwal_kelas WHERE id_kelas = 1 ORDER BY id_hari, waktu_mulai;
CREATE OR REPLACE VIEW v_jadwal_kelas AS
SELECT j.id_jadwal,
       k.id_kelas,
       k.nama          AS nama_kelas,
       k.tingkat,
       h.id_hari,
       h.nama          AS nama_hari,
       j.waktu_mulai,
       j.waktu_selesai,
       m.id_mapel,
       m.nama          AS nama_mapel,
       g.id_guru,
       g.nama          AS nama_guru,
       a.id_ampu
FROM jadwal j
JOIN kelas      k ON k.id_kelas = j.id_kelas
JOIN hari       h ON h.id_hari  = j.id_hari
JOIN ampu_mapel a ON a.id_ampu  = j.id_ampu
JOIN mapel      m ON m.id_mapel = a.id_mapel
JOIN guru       g ON g.id_guru  = a.id_guru;

-- Contoh pakai:
--   SELECT * FROM v_nilai_siswa WHERE id_kelas = 1 AND id_mapel = 2 ORDER BY nama_siswa;
-- nilai_akhir = tugas x {BOBOT_TUGAS} + UTS x {BOBOT_UTS} + UAS x {BOBOT_UAS} (NULL bila ada komponen yang kosong)
CREATE OR REPLACE VIEW v_nilai_siswa AS
SELECT n.id_nilai,
       s.id_siswa,
       s.nisn,
       s.nama          AS nama_siswa,
       k.id_kelas,
       k.nama          AS nama_kelas,
       k.tingkat,
       m.id_mapel,
       m.nama          AS nama_mapel,
       n.nilai_tugas,
       n.nilai_uts,
       n.nilai_uas,
       ROUND(n.nilai_tugas * {BOBOT_TUGAS} + n.nilai_uts * {BOBOT_UTS} + n.nilai_uas * {BOBOT_UAS}, 2) AS nilai_akhir
FROM nilai_siswa n
JOIN siswa s ON s.id_siswa = n.id_siswa
JOIN kelas k ON k.id_kelas = s.id_kelas
JOIN mapel m ON m.id_mapel = n.id_mapel;
'''

# modul -> tabel (urutan mengikuti ketergantungan foreign key)
MODUL = [
    ('master', ['guru', 'mapel', 'kelas', 'siswa']),
    ('akademik', ['hari', 'ampu_mapel', 'jadwal']),
    ('penilaian', ['nilai_siswa']),
]
JUDUL_MODUL = {'master': 'Data Master (guru, mapel, kelas, siswa)',
               'akademik': 'Akademik (hari, ampu_mapel, jadwal)',
               'penilaian': 'Penilaian (nilai_siswa)'}
DROP_URUT = ['nilai_siswa', 'jadwal', 'ampu_mapel', 'hari', 'siswa', 'kelas', 'mapel', 'guru']
INFO_PARAM = f'siswa={jumlah_siswa} guru={len(guru)} per-kelas={siswa_per_kelas} seed={seed}'
cepat = jumlah_siswa > 20000  # data besar: matikan pemeriksaan FK/UNIQUE saat seed agar import cepat


def seed_tabel(f, tabel):
    """Tulis INSERT untuk satu tabel."""
    if tabel == 'guru':
        tulis_insert(f, 'guru', ['id_guru', 'nama', 'jenis_kelamin', 'nip'], guru, len(guru))
    elif tabel == 'mapel':
        tulis_insert(f, 'mapel', ['id_mapel', 'nama'], [(m[0], m[1]) for m in mapel], len(mapel))
    elif tabel == 'kelas':
        tulis_insert(f, 'kelas', ['id_kelas', 'nama', 'wali_kelas', 'tingkat'], kelas, len(kelas))
    elif tabel == 'siswa':
        tulis_insert(f, 'siswa', ['id_siswa', 'nama', 'jenis_kelamin', 'nisn', 'id_kelas'], gen_siswa(), jumlah_siswa)
    elif tabel == 'ampu_mapel':
        tulis_insert(f, 'ampu_mapel', ['id_ampu', 'id_guru', 'id_mapel'], ampu, len(ampu), fmt_angka)
    elif tabel == 'hari':
        tulis_insert(f, 'hari', ['id_hari', 'nama'], hari, len(hari))
    elif tabel == 'jadwal':
        tulis_insert(f, 'jadwal', ['id_jadwal', 'id_ampu', 'id_hari', 'id_kelas', 'waktu_mulai', 'waktu_selesai'],
                     jadwal, len(jadwal))
    elif tabel == 'nilai_siswa':
        tulis_insert(f, 'nilai_siswa', ['id_nilai', 'id_siswa', 'id_mapel', 'nilai_tugas', 'nilai_uts', 'nilai_uas'],
                     gen_nilai(), jumlah_siswa * len(mapel), fmt_angka)


def awal_seed(f):
    f.write(f'USE `{nama_db}`;\nSET NAMES utf8mb4;\n')
    if cepat:
        f.write('SET foreign_key_checks = 0;\nSET unique_checks = 0;\n')
    f.write('START TRANSACTION;\n\n')


def akhir_seed(f):
    f.write('COMMIT;\n')
    if cepat:
        f.write('SET unique_checks = 1;\nSET foreign_key_checks = 1;\n')


def garis(judul, *baris):
    return ('-- ======================================================================\n'
            + f'-- {judul}\n' + ''.join(f'-- {b}\n' for b in baris)
            + '-- ======================================================================\n')


def tulis_berkas(rel, isi):
    path = os.path.join(folder_keluaran, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(isi)
    return path


if folder_keluaran is None:
    dir_skrip = os.path.dirname(os.path.abspath(__file__))
    folder_keluaran = os.path.dirname(dir_skrip) if os.path.basename(dir_skrip) == 'tools' else 'sieja-database'
berkas = []
if format_keluaran == 'per_modul':
    # ---------- schema/ ----------
    berkas.append(tulis_berkas('schema/00_database.sql', garis(
        'SIEJA - Pembuatan database', 'MySQL 8.0.16+ / MariaDB 10.2+. Jalankan paling awal.')
        + f'CREATE DATABASE IF NOT EXISTS `{nama_db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;\n'))
    for i, (modul, tabel_list) in enumerate(MODUL, 1):
        isi = garis(f'SIEJA - Skema modul {JUDUL_MODUL[modul]}',
                    'Urutan import: 00 -> 01 -> 02 -> 03 -> 04 (mengikuti ketergantungan foreign key).')
        isi += f'USE `{nama_db}`;\nSET NAMES utf8mb4;\n\n' + '\n'.join(DDL[t] for t in tabel_list)
        berkas.append(tulis_berkas(f'schema/{i:02d}_{modul}.sql', isi))
    berkas.append(tulis_berkas('schema/04_views.sql', garis('SIEJA - View laporan', 'Jalankan setelah 01 sampai 03.')
                               + f'USE `{nama_db}`;\nSET NAMES utf8mb4;\n\n' + SQL_VIEWS))
    # ---------- seed/ ----------
    for i, (modul, tabel_list) in enumerate(MODUL, 1):
        rel = f'seed/{i:02d}_seed_{modul}.sql'
        path = os.path.join(folder_keluaran, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(garis(f'SIEJA - Data dummy modul {JUDUL_MODUL[modul]}', INFO_PARAM,
                          'Jalankan setelah semua file schema/. Urutan seed: 01 -> 02 -> 03.'))
            awal_seed(f)
            for t in tabel_list:
                f.write(f'-- {t}\n')
                seed_tabel(f, t)
            akhir_seed(f)
        berkas.append(path)
    # ---------- reset (khusus dev) ----------
    berkas.append(tulis_berkas('scripts/reset_dev.sql', garis(
        'SIEJA - Reset database (KHUSUS DEVELOPMENT)', 'Menghapus view dan semua tabel agar schema + seed bisa diimpor ulang.')
        + f'USE `{nama_db}`;\nSET FOREIGN_KEY_CHECKS = 0;\n'
        + 'DROP VIEW IF EXISTS v_nilai_siswa;\nDROP VIEW IF EXISTS v_jadwal_kelas;\n'
        + ''.join(f'DROP TABLE IF EXISTS {t};\n' for t in DROP_URUT) + 'SET FOREIGN_KEY_CHECKS = 1;\n'))
    berkas.append(tulis_berkas('README.md', f'''# sieja-database

Data tier SIEJA (MySQL 8.0.16+ / MariaDB 10.2+).

## Isi
- `schema/` : 00 database, 01 master, 02 akademik, 03 penilaian, 04 views
- `seed/`   : data dummy per modul (01 master, 02 akademik, 03 penilaian)
- `scripts/reset_dev.sql` : hapus semua tabel dan view (khusus development)
- `tools/generate_sieja.py` : generator data dummy (parameter: jumlah siswa, jumlah guru, siswa per kelas)

## Import (urutan wajib)
```
mysql -u root -p < schema/00_database.sql
mysql -u root -p < schema/01_master.sql
mysql -u root -p < schema/02_akademik.sql
mysql -u root -p < schema/03_penilaian.sql
mysql -u root -p < schema/04_views.sql
mysql -u root -p < seed/01_seed_master.sql
mysql -u root -p < seed/02_seed_akademik.sql
mysql -u root -p < seed/03_seed_penilaian.sql
```
Mengulang dari awal: jalankan `scripts/reset_dev.sql` lebih dulu.

## Data dummy saat ini
{INFO_PARAM}: {len(kelas)} kelas, {len(guru)} guru, {jumlah_siswa} siswa, {len(jadwal)} baris jadwal, {jumlah_siswa * len(mapel)} baris nilai.
'''))
else:  # ---------- satu file gabungan ----------
    with open(file_name, 'w', encoding='utf-8', newline='\n') as f:
        f.write(garis('SIEJA - Skema + data dummy (satu file)', INFO_PARAM, 'MySQL 8.0.16+ / MariaDB 10.2+'))
        f.write(f'\nCREATE DATABASE IF NOT EXISTS `{nama_db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;\n')
        f.write(f'USE `{nama_db}`;\nSET NAMES utf8mb4;\n\n')
        if hapus_tabel_lama:
            f.write('SET FOREIGN_KEY_CHECKS = 0;\nDROP VIEW IF EXISTS v_nilai_siswa;\nDROP VIEW IF EXISTS v_jadwal_kelas;\n')
            f.write(''.join(f'DROP TABLE IF EXISTS {t};\n' for t in DROP_URUT) + 'SET FOREIGN_KEY_CHECKS = 1;\n\n')
        for _, tabel_list in MODUL:
            f.write('\n'.join(DDL[t] for t in tabel_list) + '\n')
        f.write(SQL_VIEWS + '\n-- ===== DATA =====\n')
        f.write('SET foreign_key_checks = 0;\nSET unique_checks = 0;\nSTART TRANSACTION;\n\n')
        for _, tabel_list in MODUL:
            for t in tabel_list:
                seed_tabel(f, t)
        f.write('COMMIT;\nSET unique_checks = 1;\nSET foreign_key_checks = 1;\n')
    berkas.append(file_name)

ukuran_mb = sum(os.path.getsize(b) for b in berkas) / 1024 / 1024
print(f"Berhasil membuat {len(berkas)} file ({ukuran_mb:,.1f} MB, {time.time() - t_awal:,.0f} dtk, seed={seed}, "
      f"nama dari {'Faker id_ID' if fake else 'daftar bawaan'}):")
for b in berkas:
    print(f'  -> {b}')
print(f'  Kelas: {jumlah_kelas:,} | Guru: {len(guru):,} | Ampu: {len(ampu):,} | Jadwal: {len(jadwal):,}')
print(f'  Siswa: {jumlah_siswa:,} | Nilai: {jumlah_siswa * len(mapel):,}')
