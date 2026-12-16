"""engine.py - mesin validasi alokasi manpower.

Membaca file Excel "Alokasi Manpower" (periode 21 sampai 20), menghitung rata-rata manpower
per sheet dari kolom tanggal, lalu memvalidasi angka dan rumus seperti auditor.
Tidak bergantung pada Streamlit, jadi bisa diuji lewat terminal.
"""
import io
import math
import re

from openpyxl import load_workbook

MONTHS = {'jan': 'Jan', 'januari': 'Jan', 'feb': 'Feb', 'februari': 'Feb', 'mar': 'Mar', 'maret': 'Mar',
          'apr': 'Apr', 'april': 'Apr', 'mei': 'Mei', 'may': 'Mei', 'jun': 'Jun', 'juni': 'Jun',
          'jul': 'Jul', 'juli': 'Jul', 'agu': 'Ags', 'agt': 'Ags', 'agustus': 'Ags', 'aug': 'Ags',
          'sep': 'Sep', 'sept': 'Sep', 'september': 'Sep', 'okt': 'Okt', 'oktober': 'Okt', 'oct': 'Okt',
          'nov': 'Nov', 'november': 'Nov', 'des': 'Des', 'desember': 'Des', 'dec': 'Des'}


# ---------- util ----------
def col_name(n):
    s, n = '', n + 1
    while n > 0:
        m = (n - 1) % 26
        s = chr(65 + m) + s
        n = (n - 1) // 26
    return s


def col_idx(s):
    r = 0
    for ch in s:
        r = r * 26 + ord(ch) - 64
    return r - 1


def addr(r, c):
    return col_name(c) + str(r + 1)


def low(s):
    return re.sub(r'\s+', ' ', str(s).lower()).strip()


def isnum(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def mon(s):
    return MONTHS.get(low(s))


def parse_range(f):
    m = re.search(r'\$?([A-Z]{1,3})\$?(\d+)\s*:\s*\$?([A-Z]{1,3})\$?(\d+)', f or '')
    if not m:
        return None
    return {'c1': col_idx(m.group(1)), 'r1': int(m.group(2)) - 1, 'c2': col_idx(m.group(3)), 'r2': int(m.group(4)) - 1}


def stats(daily):
    d = len(daily)
    md = sum(daily)
    act = sum(1 for v in daily if v > 0)
    mx, mn = {'v': 0, 'i': -1}, {'v': math.inf, 'i': -1}
    for i, v in enumerate(daily):
        if v > mx['v']:
            mx = {'v': v, 'i': i}
        if 0 < v < mn['v']:
            mn = {'v': v, 'i': i}
    return {'days': d, 'manDays': md, 'activeDays': act, 'avgCal': md / d if d else 0,
            'avgActive': md / act if act else 0, 'max': mx, 'minActive': {'v': 0, 'i': -1} if mn['i'] < 0 else mn}


def parse_period(t):
    m = re.search(r"(\d{1,2})\s+([A-Za-z]+)\s*-\s*(\d{1,2})\s+([A-Za-z]+)(?:\s+['’]?(\d{2,4}))?", str(t or '').replace('_', ' '))
    if not m:
        return None
    a, b = mon(m.group(2)), mon(m.group(4))
    if not (a and b):
        return None
    return {'startDay': int(m.group(1)), 'startMonth': a, 'endDay': int(m.group(3)), 'endMonth': b, 'year': m.group(5)}


# ---------- pembacaan Excel ----------
class Sheet:
    def __init__(self, name):
        self.name = name
        self.v, self.f, self.t = {}, {}, {}      # nilai, rumus, tipe ('e' = error)
        self.maxr = self.maxc = -1

    def text(self, r, c):
        x = self.v.get((r, c))
        return '' if x is None else str(x).strip()


def _norm_num(x):
    if isinstance(x, float) and x.is_integer():
        return int(x)
    return x


def load_sheets(raw):
    """Baca semua sheet yang terlihat: nilai tersimpan dan rumusnya. Sheet tersembunyi dilewati."""
    wv = load_workbook(io.BytesIO(raw), data_only=True, read_only=True)
    wf = load_workbook(io.BytesIO(raw), data_only=False, read_only=True)
    sheets, hidden = [], []
    try:
        for name in wv.sheetnames:
            wsv = wv[name]
            if wsv.sheet_state != 'visible':
                hidden.append(name.strip())
                continue
            sh = Sheet(name.strip())
            for row in wsv.iter_rows():
                for c in row:
                    if c.value is None:
                        continue
                    k = (c.row - 1, c.column - 1)
                    sh.v[k] = _norm_num(c.value)
                    if c.data_type == 'e':
                        sh.t[k] = 'e'
                    sh.maxr, sh.maxc = max(sh.maxr, k[0]), max(sh.maxc, k[1])
            for row in wf[name].iter_rows():
                for c in row:
                    if isinstance(c.value, str) and c.value.startswith('='):
                        sh.f[(c.row - 1, c.column - 1)] = c.value[1:]
            sheets.append(sh)
    finally:
        wv.close()
        wf.close()
    return sheets, hidden


# ---------- analisis satu sheet ----------
def analyze_sheet(sh):
    """Mengembalikan (hasil, None) atau (None, alasan_dilewati)."""
    if sh.maxr < 0:
        return None, 'sheet kosong'
    maxR, maxC = sh.maxr, sh.maxc
    hr = -1
    for r in range(0, min(12, maxR + 1)):
        if low(sh.text(r, 1)) == 'nama karyawan':
            hr = r
            break
    if hr < 0:
        return None, 'tidak ada header "Nama Karyawan"'

    dr, dates = hr + 1, []
    for c in range(5, maxC + 1):
        x = sh.v.get((dr, c))
        if isnum(x) and sh.t.get((dr, c)) != 'e' and float(x).is_integer() and 1 <= x <= 31:
            dates.append({'col': c, 'day': int(x)})
    if len(dates) < 28:
        return None, 'tidak ada kolom tanggal (butuh minimal 28 hari)'
    W, D, lastCol = dates[1]['col'] - dates[0]['col'], len(dates), dates[-1]['col'] + (dates[1]['col'] - dates[0]['col']) - 1
    ccLabels = [sh.text(hr + 2, dates[0]['col'] + k) or ('Kolom %d' % (k + 1)) for k in range(W)]

    totalRow = -1
    for r in range(hr + 3, maxR + 1):
        if 'total manpower' in low(sh.text(r, 0)):
            totalRow = r
            break
    endRow = totalRow if totalRow >= 0 else maxR + 1
    firstRow = hr + 3

    groups, cur = [], None
    for r in range(firstRow, endRow):
        s = sh.text(r, 4)
        if re.match(r'^shift\s*1', s, re.I) or (cur is None and not s):
            cur = {'r0': r, 'rows': [r], 'name': sh.text(r, 1), 'cc': sh.text(r, 2), 'dl': sh.text(r, 3), 'no': sh.text(r, 0)}
            groups.append(cur)
        elif cur is not None:
            cur['rows'].append(r)

    colJJ = colJK = -1
    for c in range(lastCol + 1, maxC + 1):
        t = low(sh.text(hr, c))
        if t == 'total hari':
            colJJ = c
        elif t == 'total hari kerja':
            colJK = c
    hasF = all(sh.text(hr + 2, 5 + k) == ccLabels[k] for k in range(W))

    # ---------- hitung ulang dari kolom tanggal ----------
    daily = [0] * D
    dailyCC = [[0] * W for _ in range(D)]
    byShift, dbl, unnamed = {}, [], []
    odd = {'nol': [], 'teks': [], 'nilai': []}
    oddN = {'nol': 0, 'teks': 0, 'nilai': 0}

    def note(kind, a, extra):
        oddN[kind] += 1
        if len(odd[kind]) < 8:
            odd[kind].append(dict({'a': a}, **extra))

    for g in groups:
        g['perDay'], g['cc'], g['rowSum'], g['rowCC'] = [0] * D, [0] * W, {}, {}
        g['ccName'] = g.pop('cc') if False else g['cc']
        for r in g['rows']:
            rs, rcc = 0, [0] * W
            m = re.search(r'shift\s*(\d)', sh.text(r, 4), re.I)
            sk = 'Shift ' + m.group(1) if m else 'Tanpa shift'
            for i, d in enumerate(dates):
                for k in range(W):
                    key = (r, d['col'] + k)
                    x = sh.v.get(key)
                    if x is None or x == '':
                        continue
                    a = addr(*key)
                    if isnum(x) and sh.t.get(key) != 'e':
                        if x == 0:
                            note('nol', a, {'name': g['name'], 'day': d['day']})
                            continue
                        if x != 1:
                            note('nilai', a, {'name': g['name'], 'day': d['day'], 'v': x})
                        daily[i] += x
                        dailyCC[i][k] += x
                        g['perDay'][i] += x
                        rs += x
                        rcc[k] += x
                        byShift[sk] = byShift.get(sk, 0) + x
                    else:
                        note('teks', a, {'name': g['name'], 'day': d['day'], 'v': str(x)})
            g['rowSum'][r], g['rowCC'][r] = rs, rcc
        g['manDays'] = sum(g['perDay'])
        for i, v in enumerate(g['perDay']):
            if v > 1:
                dbl.append({'name': g['name'] or '(tanpa nama)', 'day': dates[i]['day'], 'v': v})
        if not g['name'] and g['manDays'] > 0:
            unnamed.append({'row': g['r0'] + 1, 'manDays': g['manDays']})
    # jumlah per cost center per orang (untuk laporan) dihitung dari rowCC
    for g in groups:
        g['ccTot'] = [sum(g['rowCC'][r][k] for r in g['rows']) for k in range(W)]

    people = [g for g in groups if g['name'] or g['manDays'] > 0]
    st = stats(daily)
    out = {
        'name': sh.name, 'hr': hr, 'firstRow': firstRow, 'totalRow': totalRow, 'W': W, 'D': D, 'lastCol': lastCol,
        'ccLabels': ccLabels, 'days': [d['day'] for d in dates],
        'headcount': len(people), 'namedCount': sum(1 for g in groups if g['name']),
        'activeHeads': sum(1 for g in people if g['manDays'] > 0), 'empty': (not people and not st['manDays']),
        'manDays': st['manDays'], 'activeDays': st['activeDays'], 'avgCal': st['avgCal'], 'avgActive': st['avgActive'],
        'max': st['max'], 'minActive': st['minActive'],
        'avgPerPerson': st['manDays'] / len(people) if people else 0,
        'daily': daily, 'dailyCC': dailyCC, 'periodLabel': sh.text(1, 0), 'checks': [],
    }
    out['byCC'] = []
    for k, label in enumerate(ccLabels):
        s = stats([row[k] for row in dailyCC])
        if s['manDays'] > 0:
            out['byCC'].append({'label': label, 'manDays': s['manDays'], 'activeDays': s['activeDays'], 'avgCal': s['avgCal'], 'avgActive': s['avgActive']})
    dlMap = {}
    for g in people:
        key = (g['dl'] or '(kosong)').upper()
        o = dlMap.setdefault(key, {'label': key, 'heads': 0, 'daily': [0] * D})
        o['heads'] += 1
        for i, v in enumerate(g['perDay']):
            o['daily'][i] += v
    out['byDL'] = []
    for o in dlMap.values():
        s = stats(o['daily'])
        out['byDL'].append({'label': o['label'], 'heads': o['heads'], 'manDays': s['manDays'], 'avgActive': s['avgActive']})
    out['byShift'] = [{'label': k, 'manDays': byShift[k]} for k in sorted(byShift)]
    out['employees'] = [{'name': g['name'] or '(tanpa nama, baris %d)' % (g['r0'] + 1), 'cc': g['cc'], 'dl': g['dl'],
                         'manDays': g['manDays'], 'activeDays': sum(1 for v in g['perDay'] if v > 0)} for g in people]

    # ---------- pemeriksaan audit ----------
    def add(cid, sev, title, detail='', examples=None):
        out['checks'].append({'id': cid, 'sev': sev, 'title': title, 'detail': detail, 'examples': examples or []})

    def numv(r, c):
        x = sh.v.get((r, c))
        return x if isnum(x) else 0

    seq = True
    for i in range(1, D):
        p, q = dates[i - 1]['day'], dates[i]['day']
        if not (q == p + 1 or (q == 1 and p >= 28)):
            seq = False
    if seq:
        add('tanggal', 'ok', 'Urutan tanggal berurutan (%d sampai %d, %d hari)' % (dates[0]['day'], dates[-1]['day'], D))
    else:
        add('tanggal', 'bad', 'Urutan tanggal pada header tidak berurutan', 'Tanggal terbaca: ' + ', '.join(str(d['day']) for d in dates))
    if D not in (28, 29, 30, 31):
        add('jumlah-hari', 'warn', 'Jumlah hari pada periode tidak lazim: %d' % D)

    if totalRow >= 0:
        bad = []
        for i, d in enumerate(dates):
            for k in range(W):
                v = numv(totalRow, d['col'] + k)
                if abs(v - dailyCC[i][k]) > 1e-9:
                    bad.append({'a': addr(totalRow, d['col'] + k), 'day': d['day'], 'cc': ccLabels[k], 'sheet': v, 'hitung': dailyCC[i][k]})
        if bad:
            add('total-harian', 'bad', 'Total harian di baris TOTAL tidak sama dengan hitung ulang dari data (%d sel)' % len(bad), '', bad[:8])
        else:
            add('total-harian', 'ok', 'Total harian di baris TOTAL cocok dengan hitung ulang dari kolom tanggal')
    else:
        add('total-harian', 'warn', 'Baris "TOTAL MANPOWER" tidak ditemukan')

    if colJJ >= 0:
        bad = []
        for g in groups:
            for r in g['rows']:
                v = numv(r, colJJ)
                if abs(v - g['rowSum'][r]) > 1e-9:
                    bad.append({'a': addr(r, colJJ), 'name': g['name'], 'sheet': v, 'hitung': g['rowSum'][r]})
            if colJK >= 0:
                x = sh.v.get((g['r0'], colJK))
                if isnum(x) and abs(x - g['manDays']) > 1e-9:
                    bad.append({'a': addr(g['r0'], colJK), 'name': g['name'], 'sheet': x, 'hitung': g['manDays'], 'kolom': 'Total Hari Kerja'})
        if bad:
            add('total-karyawan', 'bad', 'Total hari per karyawan tidak sama dengan hitung ulang (%d sel)' % len(bad), '', bad[:8])
        else:
            add('total-karyawan', 'ok', 'Total hari per karyawan cocok dengan hitung ulang')
    if hasF:
        bad = []
        for g in groups:
            for r in g['rows']:
                for k in range(W):
                    v = numv(r, 5 + k)
                    if abs(v - g['rowCC'][r][k]) > 1e-9:
                        bad.append({'a': addr(r, 5 + k), 'name': g['name'], 'cc': ccLabels[k], 'sheet': v, 'hitung': g['rowCC'][r][k]})
        if bad:
            add('total-cc', 'bad', 'Total per cost center (kolom F sampai M) tidak sama dengan hitung ulang (%d sel)' % len(bad), '', bad[:8])
        else:
            add('total-cc', 'ok', 'Total per cost center (kolom F sampai M) cocok dengan hitung ulang')

    if totalRow >= 0:
        cols = []
        if hasF:
            for k in range(W):
                cols.append({'c': 5 + k, 'want': sum(row[k] for row in dailyCC), 'label': ccLabels[k]})
        if colJJ >= 0:
            cols.append({'c': colJJ, 'want': out['manDays'], 'label': 'Total Hari'})
        if colJK >= 0:
            cols.append({'c': colJK, 'want': out['manDays'], 'label': 'Total Hari Kerja'})
        bad = []
        for o in cols:
            key = (totalRow, o['c'])
            if key not in sh.v and key not in sh.f:
                continue
            f = sh.f.get(key)
            rg = parse_range(f)
            v = numv(totalRow, o['c'])
            short = bool(rg and rg['r2'] < totalRow - 1)
            wrong = abs(v - o['want']) > 1e-9
            if short or wrong:
                bad.append({'a': addr(*key), 'kolom': o['label'], 'rumus': ('=' + f) if f else '(nilai tetap)', 'sheet': v, 'hitung': o['want'],
                            'baris': ('baris %d sampai %d' % (rg['r1'] + 1, rg['r2'] + 1)) if rg else '',
                            'seharusnya': 'baris %d sampai %d' % (firstRow + 1, totalRow)})
        bad.sort(key=lambda b: 0 if abs(b['sheet'] - b['hitung']) > 0 else 1)
        wrongN = sum(1 for b in bad if abs(b['sheet'] - b['hitung']) > 1e-9)
        if bad:
            add('rumus-total', 'bad', 'Baris TOTAL tidak menjumlah seluruh karyawan: rumus berhenti sebelum baris %d pada %d sel (%d sel nilainya sudah salah)' % (totalRow, len(bad), wrongN),
                'Total per cost center dan Total Hari menjadi terlalu kecil.', bad[:8])
        else:
            add('rumus-total', 'ok', 'Rumus baris TOTAL mencakup seluruh baris karyawan')

    g0 = next((g for g in groups if g['name']), groups[0] if groups else None)
    if g0:
        chk = []
        if colJJ >= 0:
            chk.append({'c': colJJ, 'label': 'Total Hari'})
        if hasF:
            chk.append({'c': 5, 'label': 'Kolom F sampai M (SUMIF)'})
        impact, endC, ex = 0, -1, []
        for o in chk:
            f = sh.f.get((g0['r0'], o['c']))
            rg = parse_range(f)
            if not rg or rg['c2'] >= lastCol:
                continue
            endC = rg['c2']
            ex.append({'a': addr(g0['r0'], o['c']), 'kolom': o['label'], 'rumus': '=' + f})
            for g in groups:
                for r in g['rows']:
                    for c in range(rg['c2'] + 1, lastCol + 1):
                        y = sh.v.get((r, c))
                        if isnum(y):
                            impact += y
        if ex:
            add('rumus-kolom', 'bad' if impact > 0 else 'info',
                'Rumus per baris berhenti di kolom %s, padahal kolom tanggal berakhir di %s' % (col_name(endC), col_name(lastCol)),
                ('Ada nilai %s pada kolom yang tidak ikut terjumlah.' % impact) if impact > 0 else
                'Belum berdampak karena kolom %s masih kosong, tetapi akan salah bila kolom itu terisi (tanggal terakhir, kolom Others).' % col_name(lastCol), ex)

    recapCol = -1
    for c in range(lastCol + 1, maxC + 1):
        if 'rekap total manpower' in low(sh.text(hr, c)):
            recapCol = c
            break
    if recapCol >= 0:
        items, bad = [], []
        for r in range(hr + 2, maxR + 1):
            lb = sh.text(r, recapCol)
            if not lb:
                break
            items.append(lb)
            a, b = sh.v.get((r, recapCol + 1)), sh.v.get((r, recapCol + 2))
            if sh.t.get((r, recapCol + 1)) == 'e' or sh.t.get((r, recapCol + 2)) == 'e':
                fb = sh.f.get((r, recapCol + 2))
                bad.append({'a': addr(r, recapCol + 2), 'departemen': lb, 'hasil': str(b if b is not None else a), 'rumus': ('=' + fb) if fb else ''})
            elif not re.fullmatch(r'total', lb, re.I) and isnum(a) and a == 0 and out['headcount'] > 0:
                fa = sh.f.get((r, recapCol + 1))
                bad.append({'a': addr(r, recapCol + 1), 'departemen': lb, 'hasil': '0 orang', 'rumus': ('=' + fa) if fa else ''})
        out['recapLabels'] = [i for i in items if not re.fullmatch(r'total', i, re.I)]
        if bad:
            add('rekap', 'bad', 'Rekap per departemen (kolom %s sampai %s) menghasilkan error atau 0 orang' % (col_name(recapCol), col_name(recapCol + 2)),
                'Label departemen pada rekap: %s. Rumus COUNTIF mencari nama ini di kolom Cost Center sehingga hasilnya tidak sesuai isi sheet.' % ', '.join(out['recapLabels']), bad[:4])
        else:
            add('rekap', 'ok', 'Rekap per departemen tidak menghasilkan error')

    if oddN['teks']:
        add('teks', 'warn', 'Ada teks di dalam kolom tanggal (%d sel); sel ini tidak dihitung' % oddN['teks'], 'Isi sel yang kosong atau angka 1.', odd['teks'])
    if oddN['nilai']:
        add('nilai', 'warn', 'Ada angka selain 1 di kolom tanggal (%d sel); nilainya ikut dijumlahkan' % oddN['nilai'], '', odd['nilai'])
    if oddN['nol']:
        add('nol', 'info', 'Ada sel berisi angka 0 (%d sel). Petunjuk pengisian meminta sel dikosongkan; 0 tidak mempengaruhi hitungan' % oddN['nol'], '', odd['nol'])

    if dbl:
        add('ganda', 'bad', 'Satu karyawan terhitung lebih dari 1 pada hari yang sama (%d kejadian)' % len(dbl), 'Rata-rata manpower terlalu besar jika ini bukan kesengajaan.', dbl[:8])
    elif people:
        add('ganda', 'ok', 'Tidak ada karyawan yang terhitung ganda pada satu hari')
    if unnamed:
        add('tanpa-nama', 'warn', 'Ada tanda kehadiran pada baris tanpa nama karyawan (%d kelompok)' % len(unnamed), '', unnamed[:6])
    noDL = [g for g in people if g['name'] and not g['dl']]
    noCC = [g for g in people if g['name'] and not g['cc']]
    if noDL:
        add('dl', 'warn', 'DL/IDL belum diisi untuk %d karyawan' % len(noDL), '', [{'name': g['name'], 'baris': g['r0'] + 1} for g in noDL[:6]])
    if noCC:
        add('cc', 'warn', 'Cost Center belum diisi untuk %d karyawan' % len(noCC), '', [{'name': g['name'], 'baris': g['r0'] + 1} for g in noCC[:6]])
    cnt = {}
    for g in people:
        if g['name']:
            cnt[low(g['name'])] = cnt.get(low(g['name']), 0) + 1
    dups = [k for k, v in cnt.items() if v > 1]
    if dups:
        add('nama-ganda', 'warn', 'Nama karyawan muncul lebih dari sekali di sheet ini', '', [{'name': k} for k in dups])
    if out['empty']:
        add('kosong', 'info', 'Sheet ini belum berisi karyawan maupun tanda kehadiran')
    return out, None


# ---------- analisis seluruh workbook ----------
def analyze_workbook(raw, file_name=''):
    sheets, hidden = load_sheets(raw)
    res = {'file': file_name, 'sheets': [], 'ignored': [], 'hidden': hidden, 'findings': [], 'passed': [], 'period': None}
    for sh in sheets:
        r, skip = analyze_sheet(sh)
        if skip:
            res['ignored'].append({'name': sh.name, 'reason': skip})
        else:
            res['sheets'].append(r)

    fp = parse_period(file_name)
    labels = [(s, parse_period(s['periodLabel'])) for s in res['sheets']]
    exp, src = fp, 'nama file'
    if not exp:
        cnt = {}
        for _, p in labels:
            if p:
                k = p['startMonth'] + '-' + p['endMonth']
                cnt[k] = cnt.get(k, 0) + 1
        if cnt:
            top = sorted(cnt, key=lambda k: -cnt[k])[0]
            exp = next(p for _, p in labels if p and p['startMonth'] + '-' + p['endMonth'] == top)
            src = 'label mayoritas sheet'
    res['period'] = dict(exp, source=src) if exp else None
    if exp:
        for s, p in labels:
            if not p or p['startMonth'] != exp['startMonth'] or p['endMonth'] != exp['endMonth']:
                s['checks'].append({'id': 'periode', 'sev': 'warn',
                                    'title': 'Label periode di sheet tidak sama dengan %s (%d %s sampai %d %s)' % (src, exp['startDay'], exp['startMonth'], exp['endDay'], exp['endMonth']),
                                    'detail': 'Tertulis di sel A2: "%s". Perhitungan memakai kolom tanggal, bukan label ini.' % s['periodLabel'].strip(),
                                    'examples': [{'a': 'A2', 'teks': s['periodLabel'].strip()}]})
            else:
                s['checks'].append({'id': 'periode', 'sev': 'ok', 'title': 'Label periode sesuai (%s)' % s['periodLabel'].strip(), 'detail': '', 'examples': []})

    where = {}
    for s in res['sheets']:
        for e in s['employees']:
            where.setdefault(low(e['name']), []).append({'sheet': s['name'], 'name': e['name'], 'manDays': e['manDays']})
    multi = [k for k, v in where.items() if len(v) > 1 and len({x['sheet'] for x in v}) > 1 and not k.startswith('(tanpa nama')]
    for idx, s in enumerate(res['sheets']):
        mine = [low(e['name']) for e in s['employees']]
        shared = [k for k in mine if k in multi]
        if not shared:
            continue
        others = {}
        for k in shared:
            for x in where[k]:
                if x['sheet'] != s['name']:
                    others[x['sheet']] = others.get(x['sheet'], 0) + 1
        s['checks'].append({'id': 'lintas-sheet', 'sev': 'bad', 'title': '%d karyawan juga tercatat di sheet lain: %s' % (len(shared), ', '.join(others)),
                            'detail': 'Karyawan yang sama di dua sheet dapat terhitung dua kali pada total.',
                            'examples': [{'name': where[k][0]['name'], 'sheet': ' dan '.join('%s (%s hari)' % (x['sheet'], x['manDays']) for x in where[k])} for k in shared[:6]]})
        for o in others:
            si = next(i for i, x in enumerate(res['sheets']) if x['name'] == o)
            if si < idx and others[o] == len(mine) and mine:
                s['autoExclude'], s['dupOf'] = True, o
                break

    order = {'bad': 0, 'warn': 1, 'info': 2, 'ok': 3}
    for s in res['sheets']:
        s['checks'].sort(key=lambda c: order[c['sev']])
        for c in s['checks']:
            if c['sev'] == 'ok':
                res['passed'].append({'sheet': s['name'], 'title': c['title']})
            else:
                res['findings'].append(dict(c, sheet=s['name']))
    grp = {}
    for f in res['findings']:
        g = grp.setdefault(f['id'] + '|' + f['title'], {'id': f['id'], 'sev': f['sev'], 'title': f['title'], 'detail': f['detail'], 'sheets': [], 'examples': f['examples']})
        g['sheets'].append(f['sheet'])
    res['grouped'] = sorted(grp.values(), key=lambda g: (order[g['sev']], -len(g['sheets'])))
    res['findings'].sort(key=lambda f: order[f['sev']])
    return res


def aggregate(sheets):
    if not sheets:
        return None
    D = max(s['D'] for s in sheets)
    daily = [0] * D
    for s in sheets:
        for i, v in enumerate(s['daily']):
            daily[i] += v
    st = stats(daily)
    heads = sum(s['headcount'] for s in sheets)
    st.update({'daily': daily, 'headcount': heads, 'avgPerPerson': st['manDays'] / heads if heads else 0, 'days': sheets[0]['days']})
    return st
