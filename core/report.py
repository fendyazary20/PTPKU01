"""Laporan Eksekutif: konteks angka (satu sumber) + generator PPTX dan PDF.

Seluruh angka berasal dari ``build_report_context`` yang memakai fungsi yang sama
dengan dashboard (core.eda, core.pipeline), sehingga laporan = dashboard.
"""
from __future__ import annotations

import io
from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd

from . import eda
from .clustering import seg_col
from .constants import POLICY_NOTE, SEGMENT_ORDER
from .formatting import fmt_date, fmt_int, fmt_num, fmt_pct

LOGO = Path(__file__).resolve().parent.parent / "assets" / "logo.png"
TITLE = "Laporan Eksekutif: Analisis Tren Absensi dan Lembur Karyawan"
SUBTITLE = "PT Perkebunan Kaltim Utama 1 - K-Means & Hierarchical Clustering"


def build_report_context(clean: pd.DataFrame, analysis: dict) -> dict:
    """Hitung semua angka & teks laporan dari data bersih dan hasil analisis."""
    kp = eda.overall_kpis(clean)
    dept = eda.dept_summary(clean)
    month = eda.monthly_summary(clean)
    feats = analysis["features"]
    best = analysis["best_method"]
    sc = seg_col(best)
    total = kp["total_jam"]

    seg_counts = feats[sc].value_counts().reindex(SEGMENT_ORDER).fillna(0).astype(int)
    seg_tbl = pd.DataFrame({
        "SEGMEN": SEGMENT_ORDER, "JUMLAH": seg_counts.values,
        "PERSEN": seg_counts.values / max(seg_counts.sum(), 1) * 100,
        "RATA2_JAM": [feats.loc[feats[sc] == s, "TOTAL_JAM_LEMBUR"].mean() if (feats[sc] == s).any() else 0.0
                      for s in SEGMENT_ORDER],
        "RATA2_HARI": [feats.loc[feats[sc] == s, "TOTAL_HARI_LEMBUR"].mean() if (feats[sc] == s).any() else 0.0
                       for s in SEGMENT_ORDER],
    })
    top = dept.iloc[0]
    top_share = top["TOTAL_JAM"] / total * 100 if total else 0.0
    peak = month.loc[month["TOTAL_JAM"].idxmax()]
    low = month.loc[month["TOTAL_JAM"].idxmin()]
    cmp_df = analysis["comparison"]

    exec_summary = [
        f"Periode data {fmt_date(kp['tgl_awal'])} s.d. {fmt_date(kp['tgl_akhir'])}: {fmt_int(kp['n_karyawan'])} karyawan, "
        f"total {fmt_num(total)} jam lembur (rata-rata {fmt_num(kp['avg_jam'])} jam per karyawan).",
        f"Unit dengan lembur tertinggi: {top['DEPARTEMEN']} ({fmt_num(top['TOTAL_JAM'])} jam, {fmt_pct(top_share)} dari total).",
        "Segmentasi (" + best + "): " + "; ".join(
            f"{r.SEGMEN} {fmt_int(r.JUMLAH)} karyawan ({fmt_pct(r.PERSEN)})" for r in seg_tbl.itertuples()) + ".",
        f"Metode terbaik: {best} (Silhouette {fmt_num(cmp_df.set_index('Metode').loc[best, 'Silhouette Score'], 4)}, "
        f"DBI {fmt_num(cmp_df.set_index('Metode').loc[best, 'Davies-Bouldin Index'], 4)}).",
        f"Total lembur tertinggi pada bulan {peak['BULAN']} ({fmt_num(peak['TOTAL_JAM'])} jam) dan terendah pada "
        f"{low['BULAN']} ({fmt_num(low['TOTAL_JAM'])} jam).",
    ]

    # ---- rekomendasi otomatis (bahasa awam: judul tindakan, alasan, langkah) ---- #
    recs = []
    n_all = max(len(feats), 1)
    recs.append({
        "judul": f"Periksa beban kerja di {top['DEPARTEMEN']}",
        "alasan": (f"{top['DEPARTEMEN']} mencatat {fmt_num(top['TOTAL_JAM'])} jam lembur, atau {fmt_pct(top_share)} dari seluruh "
                   f"lembur perusahaan, sehingga menjadi unit yang paling banyak menyerap jam lembur. Rata-rata tiap karyawan "
                   f"di unit ini lembur {fmt_num(top['RATA2_JAM'])} jam selama periode data."),
        "langkah": ("Cek apakah lembur di unit ini memang dibutuhkan (misalnya karena musim sibuk) atau karena kekurangan "
                    "tenaga dan jadwal kerja yang kurang pas. Jika karena kekurangan tenaga, pertimbangkan tambahan "
                    "personel atau bantuan dari unit lain."),
    })
    vh, norm = "Lembur Sangat Tinggi", "Lembur Normal"
    ct = pd.crosstab(feats["DEPARTEMEN"], feats[sc]).reindex(columns=SEGMENT_ORDER, fill_value=0)
    n_vh = int(seg_counts[vh])
    if n_vh > 0:
        vh_df = feats[feats[sc] == vh]
        vh_hours = vh_df["TOTAL_JAM_LEMBUR"].sum()
        norm_df = feats[feats[sc] == norm]
        extra = (f", jauh di atas kelompok lembur normal yang rata-ratanya hanya {fmt_num(norm_df['TOTAL_JAM_LEMBUR'].mean())} jam"
                 if len(norm_df) else "")
        recs.append({
            "judul": "Kurangi ketergantungan pada sedikit karyawan",
            "alasan": (f"Hanya {fmt_int(n_vh)} karyawan ({fmt_pct(n_vh / n_all * 100)} dari seluruh karyawan) yang menanggung "
                       f"{fmt_pct(vh_hours / total * 100 if total else 0)} dari seluruh jam lembur, rata-rata "
                       f"{fmt_num(vh_df['TOTAL_JAM_LEMBUR'].mean())} jam per orang{extra}. Artinya beban lembur belum merata."),
            "langkah": ("Tetapkan batas maksimal jam lembur per orang per bulan dan atur lembur secara bergiliran, supaya "
                        "tidak selalu orang yang sama yang diminta lembur. Lembur yang terus-menerus berisiko "
                        "membuat karyawan kelelahan."),
        })
        d = ct[vh].idxmax()
        n_d_vh, n_d_norm = int(ct.loc[d, vh]), int(ct.loc[d, norm])
        avg_d_vh = feats[(feats["DEPARTEMEN"] == d) & (feats[sc] == vh)]["TOTAL_JAM_LEMBUR"].mean()
        if n_d_norm > 0:
            avg_n = feats[(feats["DEPARTEMEN"] == d) & (feats[sc] == norm)]["TOTAL_JAM_LEMBUR"].mean()
            recs.append({
                "judul": f"Bagi ulang tugas lembur di {d}",
                "alasan": (f"Di {d}, {fmt_int(n_d_vh)} karyawan lembur sangat banyak (rata-rata {fmt_num(avg_d_vh)} jam), "
                           f"sedangkan {fmt_int(n_d_norm)} karyawan lain di unit yang sama lemburnya rendah "
                           f"(rata-rata {fmt_num(avg_n)} jam)."),
                "langkah": ("Alihkan sebagian pekerjaan lembur dari karyawan yang sudah sangat sering lembur ke rekan "
                            "satu unit yang lemburnya rendah, selama jenis pekerjaan dan keahliannya memungkinkan."),
            })
        else:
            recs.append({
                "judul": f"Tambah bantuan tenaga di {d}",
                "alasan": (f"Di {d} terdapat {fmt_int(n_d_vh)} karyawan dengan lembur sangat banyak (rata-rata "
                           f"{fmt_num(avg_d_vh)} jam), dan tidak ada karyawan dengan lembur rendah di unit yang sama "
                           "yang bisa menggantikan."),
                "langkah": "Pertimbangkan bantuan tenaga dari unit lain atau penambahan personel di unit ini.",
            })
    lowest = dept.sort_values("RATA2_JAM").iloc[0]
    hi = dept.sort_values("RATA2_JAM", ascending=False).iloc[0]
    if hi["DEPARTEMEN"] != lowest["DEPARTEMEN"]:
        recs.append({
            "judul": "Seimbangkan beban lembur antar unit",
            "alasan": (f"Rata-rata lembur per karyawan paling tinggi di {hi['DEPARTEMEN']} ({fmt_num(hi['RATA2_JAM'])} jam) "
                       f"dan paling rendah di {lowest['DEPARTEMEN']} ({fmt_num(lowest['RATA2_JAM'])} jam)."),
            "langkah": ("Pada saat unit tertentu sedang sibuk, pertimbangkan meminjam tenaga dari unit yang lemburnya "
                        "rendah, bila jenis pekerjaannya sesuai."),
        })
    partial = set()
    if kp["tgl_awal"] is not None and kp["tgl_awal"].day > 1:
        partial.add(int(kp["tgl_awal"].month))
    if kp["tgl_akhir"] is not None and (kp["tgl_akhir"] + pd.offsets.MonthEnd(0)).normalize() != kp["tgl_akhir"]:
        partial.add(int(kp["tgl_akhir"].month))
    caveat = (" Catatan: sebagian bulan dalam data tidak penuh sebulan, jadi perbandingan antar bulan perlu dibaca hati-hati."
              if int(peak["BULAN_NO"]) in partial or int(low["BULAN_NO"]) in partial else "")
    recs.append({
        "judul": f"Siapkan tenaga lebih awal untuk bulan {peak['BULAN']}",
        "alasan": (f"Lembur paling banyak terjadi pada {peak['BULAN']} ({fmt_num(peak['TOTAL_JAM'])} jam), sedangkan yang "
                   f"paling sedikit pada {low['BULAN']} ({fmt_num(low['TOTAL_JAM'])} jam).{caveat}"),
        "langkah": ("Susun jadwal kerja dan kebutuhan tenaga sebelum bulan yang biasanya sibuk, supaya lembur tidak "
                    "menumpuk secara mendadak."),
    })
    n_long = int(clean["FLAG_LEMBUR_4JAM"].sum())
    if n_long:
        n_emp_long = int(clean.loc[clean["FLAG_LEMBUR_4JAM"], "NIK"].nunique())
        recs.append({
            "judul": "Pantau lembur yang sangat panjang",
            "alasan": (f"Tercatat {fmt_int(n_long)} hari dengan lembur 4 jam atau lebih, dialami oleh "
                       f"{fmt_int(n_emp_long)} karyawan."),
            "langkah": ("Pastikan lembur panjang ini memang perlu dan disetujui, serta perhatikan keselamatan dan "
                        "kesehatan karyawan yang sering mengalaminya. Jam ini tetap dihitung dalam laporan."),
        })
    n_na = int(clean["FLAG_LEMBUR_TIDAK_MASUK"].sum())

    return {
        "judul": TITLE, "subjudul": SUBTITLE,
        "periode": f"{fmt_date(kp['tgl_awal'])} - {fmt_date(kp['tgl_akhir'])}",
        "kpi": kp, "dept": dept, "top_dept": top, "monthly": month, "seg_tbl": seg_tbl,
        "method_used": best, "comparison": cmp_df, "best_method": best,
        "best_reason": analysis["best_reason"], "k_summary": analysis["k_text"]["summary"],
        "k_notes": analysis["k_text"]["notes"], "exec_summary": exec_summary,
        "policy_note": POLICY_NOTE, "n_non_attend": n_na, "n_long": n_long,
        "recommendations": recs,
        "rec_intro": ("Rekomendasi berikut disusun otomatis dari angka pada data. Gunakan sebagai bahan diskusi "
                      "dan sesuaikan dengan kondisi di lapangan."),
    }


# --------------------------------------------------------------------------- #
# Tabel teks bersama
# --------------------------------------------------------------------------- #
def _dept_rows(ctx):
    return [["Departemen/Unit", "Karyawan", "Total Jam", "Rata-rata/Karyawan"]] + [
        [r.DEPARTEMEN, fmt_int(r.N_KARYAWAN), fmt_num(r.TOTAL_JAM), fmt_num(r.RATA2_JAM)]
        for r in ctx["dept"].itertuples()]


def _seg_rows(ctx):
    return [["Segmen", "Jumlah Karyawan", "Persentase", "Rata-rata Total Jam", "Rata-rata Total Hari Lembur"]] + [
        [r.SEGMEN, fmt_int(r.JUMLAH), fmt_pct(r.PERSEN), fmt_num(r.RATA2_JAM), fmt_num(r.RATA2_HARI)]
        for r in ctx["seg_tbl"].itertuples()]


def _cmp_rows(ctx):
    return [["Metode", "Silhouette (naik=baik)", "DBI (turun=baik)", "Ukuran Klaster"]] + [
        [r["Metode"], fmt_num(r["Silhouette Score"], 4), fmt_num(r["Davies-Bouldin Index"], 4), r["Ukuran Klaster"]]
        for _, r in ctx["comparison"].iterrows()]


def _month_rows(ctx):
    return [["Bulan", "Total Jam Lembur", "Karyawan Lembur"]] + [
        [r.BULAN, fmt_num(r.TOTAL_JAM), fmt_int(r.N_KARYAWAN_LEMBUR)] for r in ctx["monthly"].itertuples()]


# --------------------------------------------------------------------------- #
# PPTX
# --------------------------------------------------------------------------- #
def build_pptx(ctx: dict) -> bytes:
    """Bangun laporan PowerPoint (16:9) dengan python-pptx."""
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.dml.color import RGBColor
    from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Inches, Pt

    DARK, RED, LIGHT = RGBColor(0x8E, 0x1B, 0x1F), RGBColor(0xDC, 0x24, 0x2B), RGBColor(0xFD, 0xEC, 0xEC)
    MID = RGBColor(0xE8, 0x77, 0x7B)
    WHITE, GREY = RGBColor(255, 255, 255), RGBColor(0x42, 0x42, 0x42)
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]

    def header(slide, text):
        bar = slide.shapes.add_shape(1, 0, 0, prs.slide_width, Inches(1.0))
        bar.fill.solid(); bar.fill.fore_color.rgb = DARK; bar.line.fill.background()
        tb = slide.shapes.add_textbox(Inches(0.5), Inches(0.15), Inches(12.3), Inches(0.7))
        p = tb.text_frame.paragraphs[0]; p.text = text
        p.font.size, p.font.bold, p.font.color.rgb = Pt(28), True, WHITE
        logo_chip(slide, Inches(12.25), Inches(0.12), Inches(0.76))

    def logo_chip(slide, x, y, d):
        """Logo di dalam lingkaran putih (agar terbaca di latar merah)."""
        if not LOGO.exists():
            return
        circ = slide.shapes.add_shape(9, x, y, d, d)
        circ.fill.solid(); circ.fill.fore_color.rgb = WHITE; circ.line.fill.background()
        pad = int(d * 0.14)
        slide.shapes.add_picture(str(LOGO), x + pad, y + pad, d - 2 * pad, d - 2 * pad)

    def bullets(slide, items, x, y, w, h, size=15):
        tb = slide.shapes.add_textbox(x, y, w, h); tf = tb.text_frame; tf.word_wrap = True
        for i, t in enumerate(items):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = "\u2022 " + t; p.font.size = Pt(size); p.font.color.rgb = GREY
            p.space_after = Pt(8)

    def table(slide, rows, x, y, w, col_w=None, size=11, row_h=0.32):
        shp = slide.shapes.add_table(len(rows), len(rows[0]), x, y, w, Inches(row_h * len(rows)))
        t = shp.table
        for ci in range(len(rows[0])):
            if col_w:
                t.columns[ci].width = Inches(col_w[ci])
        for ri, row in enumerate(rows):
            for ci, val in enumerate(row):
                c = t.cell(ri, ci); c.text = str(val)
                para = c.text_frame.paragraphs[0]; para.font.size = Pt(size)
                if ri == 0:
                    c.fill.solid(); c.fill.fore_color.rgb = RED; para.font.color.rgb = WHITE; para.font.bold = True
                else:
                    c.fill.solid(); c.fill.fore_color.rgb = LIGHT if ri % 2 else WHITE
                    para.font.color.rgb = GREY
                if ci > 0 and ri > 0 and len(rows[0]) > 2 and str(val).replace(".", "").replace(",", "").replace("%", "").isdigit():
                    para.alignment = PP_ALIGN.RIGHT

    # 1 Judul
    s = prs.slides.add_slide(blank)
    bg = s.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid(); bg.fill.fore_color.rgb = DARK; bg.line.fill.background()
    logo_chip(s, Inches(0.9), Inches(0.8), Inches(1.5))
    tb = s.shapes.add_textbox(Inches(0.9), Inches(2.5), Inches(11.5), Inches(3))
    tf = tb.text_frame; tf.word_wrap = True
    tf.paragraphs[0].text = ctx["judul"]
    tf.paragraphs[0].font.size, tf.paragraphs[0].font.bold, tf.paragraphs[0].font.color.rgb = Pt(38), True, WHITE
    for t, sz in ((ctx["subjudul"], 20), ("Periode data: " + ctx["periode"], 18)):
        p = tf.add_paragraph(); p.text = t; p.font.size = Pt(sz); p.font.color.rgb = RGBColor(0xF8, 0xC9, 0xCB)

    # 2 Ringkasan eksekutif
    s = prs.slides.add_slide(blank); header(s, "Ringkasan Eksekutif")
    k = ctx["kpi"]
    for i, (lab, val) in enumerate([("Karyawan", fmt_int(k["n_karyawan"])), ("Total Jam Lembur", fmt_num(k["total_jam"])),
                                    ("Rata-rata Jam/Karyawan", fmt_num(k["avg_jam"]))]):
        box = s.shapes.add_shape(1, Inches(0.5 + i * 4.2), Inches(1.3), Inches(3.9), Inches(1.2))
        box.fill.solid(); box.fill.fore_color.rgb = LIGHT; box.line.color.rgb = RED
        tf = box.text_frame; tf.paragraphs[0].text = val
        tf.paragraphs[0].font.size, tf.paragraphs[0].font.bold, tf.paragraphs[0].font.color.rgb = Pt(30), True, DARK
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        p = tf.add_paragraph(); p.text = lab; p.font.size = Pt(13); p.font.color.rgb = GREY; p.alignment = PP_ALIGN.CENTER
    bullets(s, ctx["exec_summary"], Inches(0.5), Inches(2.8), Inches(12.3), Inches(4.4), 15)

    # 3 Departemen tertinggi
    s = prs.slides.add_slide(blank); header(s, "Departemen/Unit dengan Lembur Tertinggi")
    cd = CategoryChartData()
    d = ctx["dept"]
    cd.categories = list(d["DEPARTEMEN"][::-1])
    cd.add_series("Total Jam Lembur", [round(float(v), 1) for v in d["TOTAL_JAM"][::-1]])
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.4), Inches(1.2), Inches(7.4), Inches(5.9), cd)
    ch = gf.chart; ch.has_legend = False; ch.has_title = False
    pl = ch.plots[0]; pl.has_data_labels = True
    pl.data_labels.font.size = Pt(10); pl.data_labels.number_format = '#,##0.0'; pl.data_labels.number_format_is_linked = False
    pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    ser = pl.series[0]; ser.format.fill.solid(); ser.format.fill.fore_color.rgb = MID
    pt = ser.points[len(d) - 1]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = DARK
    ch.category_axis.tick_labels.font.size = Pt(10); ch.value_axis.tick_labels.font.size = Pt(10)
    top = ctx["top_dept"]
    bullets(s, [f"Tertinggi: {top['DEPARTEMEN']} - {fmt_num(top['TOTAL_JAM'])} jam.",
                f"Rata-rata per karyawan di unit ini: {fmt_num(top['RATA2_JAM'])} jam."],
            Inches(8.0), Inches(1.4), Inches(5.0), Inches(2), 15)
    table(s, _month_rows(ctx), Inches(8.0), Inches(3.4), Inches(4.9), [1.6, 1.8, 1.5], 12, 0.4)

    # 4 Segmen
    s = prs.slides.add_slide(blank); header(s, f"Segmentasi Karyawan ({ctx['method_used']})")
    cd = CategoryChartData(); st = ctx["seg_tbl"]
    cd.categories = list(st["SEGMEN"]); cd.add_series("Jumlah Karyawan", [int(v) for v in st["JUMLAH"]])
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.5), Inches(1.3), Inches(6.2), Inches(5.6), cd)
    ch = gf.chart; ch.has_legend = False
    ch.plots[0].has_data_labels = True; ch.plots[0].data_labels.font.size = Pt(12)
    ser = ch.plots[0].series[0]
    for i, col in enumerate([(0x43, 0xA0, 0x47), (0xF9, 0xA8, 0x25), (0xC6, 0x28, 0x28)]):
        p_ = ser.points[i]; p_.format.fill.solid(); p_.format.fill.fore_color.rgb = RGBColor(*col)
    table(s, _seg_rows(ctx), Inches(6.9), Inches(1.5), Inches(6.1), [1.9, 0.9, 0.9, 1.2, 1.2], 11, 0.55)
    bullets(s, ["Segmen diberi nama berdasarkan rata-rata total jam lembur (rendah ke tinggi)."],
            Inches(6.9), Inches(4.4), Inches(6.1), Inches(1.5), 13)

    # 5 Perbandingan metode
    s = prs.slides.add_slide(blank); header(s, "Perbandingan Metode Clustering")
    table(s, _cmp_rows(ctx), Inches(0.5), Inches(1.3), Inches(12.3), [2.4, 2.4, 2.4, 5.1], 13, 0.5)
    bullets(s, ["Metode terbaik: " + ctx["best_method"], ctx["best_reason"], ctx["k_summary"]] + ctx["k_notes"],
            Inches(0.5), Inches(3.3), Inches(12.3), Inches(3.9), 14)

    # 6 Kebijakan
    s = prs.slides.add_slide(blank); header(s, "Catatan Kebijakan Mitra")
    bullets(s, [ctx["policy_note"],
                f"Pada data ini terdapat {fmt_int(ctx['n_non_attend'])} hari lembur pada status cuti/sakit/izin/mangkir "
                f"dan {fmt_int(ctx['n_long'])} hari lembur minimal 4 jam; seluruhnya tetap dihitung."],
            Inches(0.6), Inches(1.5), Inches(12.1), Inches(5), 18)

    # 7 Rekomendasi (3 per slide, bahasa awam)
    from pptx.util import Emu  # noqa: F401
    recs_all = ctx["recommendations"]
    chunks = [recs_all[i:i + 3] for i in range(0, len(recs_all), 3)]
    num = 0
    for ci, chunk in enumerate(chunks, 1):
        s = prs.slides.add_slide(blank)
        header(s, "Rekomendasi Pemerataan Tugas dan Alokasi Lembur" + (f" ({ci}/{len(chunks)})" if len(chunks) > 1 else ""))
        y = 1.15
        if ci == 1:
            tb = s.shapes.add_textbox(Inches(0.5), Inches(y), Inches(12.3), Inches(0.5)); tb.text_frame.word_wrap = True
            p0 = tb.text_frame.paragraphs[0]; p0.text = ctx["rec_intro"]; p0.font.size = Pt(13); p0.font.italic = True
            p0.font.color.rgb = GREY
            y += 0.55
        for rec in chunk:
            num += 1
            tb = s.shapes.add_textbox(Inches(0.5), Inches(y), Inches(12.3), Inches(1.9)); tf = tb.text_frame; tf.word_wrap = True
            p1 = tf.paragraphs[0]; p1.text = f"{num}. {rec['judul']}"; p1.font.size = Pt(17); p1.font.bold = True; p1.font.color.rgb = DARK
            for lab, key in (("Mengapa: ", "alasan"), ("Yang disarankan: ", "langkah")):
                pr = tf.add_paragraph(); pr.space_before = Pt(2)
                r1 = pr.add_run(); r1.text = lab; r1.font.bold = True; r1.font.size = Pt(14); r1.font.color.rgb = RED
                r2 = pr.add_run(); r2.text = rec[key]; r2.font.size = Pt(14); r2.font.color.rgb = GREY
            y += 1.95

    buf = io.BytesIO(); prs.save(buf)
    return buf.getvalue()


# --------------------------------------------------------------------------- #
# PDF
# --------------------------------------------------------------------------- #
def build_pdf(ctx: dict, compress: bool = True) -> bytes:
    """Bangun laporan PDF (A4) dengan reportlab."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from reportlab.graphics.charts.barcharts import HorizontalBarChart
    from reportlab.graphics.shapes import Drawing

    G, GD, GL = colors.HexColor("#DC242B"), colors.HexColor("#8E1B1F"), colors.HexColor("#FDECEC")
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], textColor=GD, fontSize=19, leading=23)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=GD, fontSize=13, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.5, leading=13)
    cell = ParagraphStyle("c", parent=body, fontSize=8.5, leading=10.5)
    cellh = ParagraphStyle("ch", parent=cell, textColor=colors.white, fontName="Helvetica-Bold")
    P = lambda t, st=body: Paragraph(escape(str(t)), st)

    def tbl(rows, widths):
        data = [[Paragraph(escape(str(c)), cellh if i == 0 else cell) for c in r] for i, r in enumerate(rows)]
        t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), G),
                               ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GL]),
                               ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#BDBDBD")),
                               ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        return t

    from reportlab.platypus import Image as RLImage
    head = P(ctx["judul"], h1)
    if LOGO.exists():
        head = Table([[RLImage(str(LOGO), 1.9 * cm, 1.9 * cm), head]], colWidths=[2.3 * cm, 14.7 * cm])
        head.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    story = [head, P(ctx["subjudul"]), P("Periode data: " + ctx["periode"]), Spacer(1, 6)]
    k = ctx["kpi"]
    story += [tbl([["Karyawan", "Total Jam Lembur", "Rata-rata Jam/Karyawan"],
                   [fmt_int(k["n_karyawan"]), fmt_num(k["total_jam"]), fmt_num(k["avg_jam"])]], [5.5, 5.5, 5.5])]
    story += [P("1. Ringkasan Eksekutif", h2)] + [P("- " + t) for t in ctx["exec_summary"]]

    story += [P("2. Departemen/Unit dengan Lembur Tertinggi", h2)]
    d = ctx["dept"]
    dr = Drawing(16 * cm, 6.2 * cm)
    bc = HorizontalBarChart(); bc.x, bc.y, bc.width, bc.height = 135, 8, 290, 160
    bc.data = [[float(v) for v in d["TOTAL_JAM"][::-1]]]
    bc.categoryAxis.categoryNames = [n[:26] for n in d["DEPARTEMEN"][::-1]]
    bc.categoryAxis.labels.fontSize = 7; bc.valueAxis.labels.fontSize = 7
    bc.bars[0].fillColor = colors.HexColor("#E8777B"); bc.bars[0].strokeColor = None
    bc.barLabelFormat = "%.0f"; bc.barLabels.fontSize = 7; bc.barLabels.nudge = 12
    dr.add(bc)
    story += [dr, tbl(_dept_rows(ctx), [6.0, 2.6, 3.4, 4.4])]

    story += [P("3. Fluktuasi Lembur per Bulan", h2), tbl(_month_rows(ctx), [5.5, 5.5, 5.5])]
    story += [P(f"4. Jumlah Karyawan per Segmen ({ctx['method_used']})", h2), tbl(_seg_rows(ctx), [4.4, 3.0, 2.6, 3.2, 3.3])]
    story += [P("5. Hasil Perbandingan Metode", h2), tbl(_cmp_rows(ctx), [3.8, 3.4, 3.2, 6.1]),
              Spacer(1, 4), P("Metode terbaik: " + ctx["best_method"]), P(ctx["best_reason"]), P(ctx["k_summary"])]
    story += [P("- " + t) for t in ctx["k_notes"]]
    story += [P("6. Catatan Kebijakan Mitra", h2), P(ctx["policy_note"]),
              P(f"Pada data ini terdapat {fmt_int(ctx['n_non_attend'])} hari lembur pada status cuti/sakit/izin/mangkir "
                f"dan {fmt_int(ctx['n_long'])} hari lembur minimal 4 jam; seluruhnya tetap dihitung.")]
    rt = ParagraphStyle("rt", parent=body, fontName="Helvetica-Bold", textColor=GD, spaceBefore=6, fontSize=10.5)
    story += [P("7. Rekomendasi Pemerataan Tugas dan Alokasi Lembur", h2), P(ctx["rec_intro"])]
    for i, rec in enumerate(ctx["recommendations"], 1):
        story += [P(f"{i}. {rec['judul']}", rt),
                  Paragraph("<b>Mengapa:</b> " + escape(rec["alasan"]), body),
                  Paragraph("<b>Yang disarankan:</b> " + escape(rec["langkah"]), body)]

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                            bottomMargin=1.8 * cm, title=ctx["judul"], pageCompression=1 if compress else 0)
    doc.build(story)
    return buf.getvalue()
